#!/usr/bin/env python3
#
# Copyright 2026 The ANGLE Project Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
# generate_gn.py:
#   Generates and formats third_party/mesa/BUILD.gn. Usually run by
#   update_mesa.py. See README.md in this directory.
"""Generates third_party/mesa/BUILD.gn.

The input is compile_commands.json, next to this script: the compilation
database of the Meson build that update_mesa.py runs. Each entry is one
compiled source file, and its output path says which Meson library it belongs
to.

The generated BUILD.gn has:
  - mesa_internal_config, with the defines, include dirs and warning flags
    that most Mesa libraries share.
  - group("llvm"): the LLVM libraries Mesa uses. They are built by the targets
    in third_party/clspv/gn/llvm/sources/BUILD.gn, which ANGLE shares between
    clspv (OpenCL) and Mesa.
  - One static_library per Meson library, the libvulkan_lvp shared library
    that they are linked into, and the lvp_icd.json manifest that points the
    Vulkan loader at it.

Anything that doesn't come from the compilation database is in the tables at
the top of this file.

To try a change to this script without a full update:
  python3 third_party/mesa/gn_generator/generate_gn.py
"""

import collections
import json
import os
import re
import shlex
import shutil
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MESA_DIR = os.path.dirname(SCRIPT_DIR)
ANGLE_DIR = os.path.dirname(os.path.dirname(MESA_DIR))

COMPILE_COMMANDS = os.path.join(SCRIPT_DIR, 'compile_commands.json')
BUILD_GN = os.path.join(MESA_DIR, 'BUILD.gn')
CLSPV_LLVM_SOURCES = '//third_party/clspv/gn/llvm/sources'

# ------------------------------------------------------------------------------
# LLVM
# ------------------------------------------------------------------------------

# The LLVM libraries Mesa uses, as directories in upstream LLVM. These are the
# llvm_modules in Mesa's meson.build ('native' is the X86 backend), mapped to
# the matching clspv_* targets in third_party/clspv/gn/llvm/sources/BUILD.gn.
MESA_LLVM_LIBRARIES = [
    'llvm/lib/Bitcode/Writer',  # bitwriter
    'llvm/lib/ExecutionEngine',  # executionengine
    'llvm/lib/ExecutionEngine/MCJIT',  # mcjit
    'llvm/lib/IR',  # core
    'llvm/lib/MC/MCDisassembler',  # mcdisassembler
    'llvm/lib/Passes',  # gallivm runs LLVM's optimization passes with LLVMRunPasses
    'llvm/lib/Target/X86',  # native
    'llvm/lib/Target/X86/Disassembler',  # native
    'llvm/lib/Target/X86/MCTargetDesc',  # native
    'llvm/lib/Target/X86/TargetInfo',  # native
    'llvm/lib/Transforms/Coroutines',  # coroutines
    'llvm/lib/Transforms/InstCombine',  # instcombine
    'llvm/lib/Transforms/Scalar',  # scalaropts
    'llvm/lib/Transforms/Utils',  # transformutils
]

# The Mesa libraries that call into LLVM.
LLVM_USERS = ('libgallium', 'libllvmpipe', 'libvulkan_lvp')

# ------------------------------------------------------------------------------
# Mesa
# ------------------------------------------------------------------------------

# Meson compiles the sources of library src/util/libmesa_util.a into
# src/util/libmesa_util.a.p/, and similarly for shared libraries.
MESON_OBJECT_DIR_SUFFIXES = ('.a.p', '.so.p', '.so.lnk.p')

# A define or warning flag that at least this fraction of the Mesa libraries
# use goes into mesa_internal_config, which every Mesa library uses, instead of
# being listed in each library. This keeps BUILD.gn short; Mesa's libraries are
# built with nearly identical flags.
COMMON_FLAG_THRESHOLD = 0.8

# Added to mesa_internal_config on top of what the compilation database has.
EXTRA_MESA_INCLUDE_DIRS = [
    '//third_party/libdrm/include',
    '//third_party/libdrm/include/drm',
    '//third_party/libdrm/src',
    '//third_party/libdrm/src/include',
    '//third_party/libdrm/src/include/drm',
    '//third_party/mesa/generated/src/loader',
]
EXTRA_MESA_CFLAGS = [
    '-Wno-constant-conversion',
    # Mesa can call LLVM-C functions that the (newer) LLVM revision clspv pins
    # has deprecated.
    '-Wno-deprecated-declarations',
    '-Wno-implicit-function-declaration',
    '-Wno-microsoft-enum-value',
    '-Wno-parentheses-equality',
    '-Wno-pointer-arith',
    '-Wno-pointer-bool-conversion',
    '-Wno-sometimes-uninitialized',
    '-Wno-string-conversion',
    '-Wno-tautological-constant-out-of-range-compare',
    '-Wno-unknown-warning-option',
    '-Wno-unused-but-set-variable',
    '-Wno-unused-function',
    '-Wno-unused-variable',
]

# Defines that depend on the GN build configuration rather than on the one
# configuration Meson ran with. Their values from the compilation database are
# dropped, and they're set from the GN variable instead.
BUILD_CONFIG_DEFINES = {
    'THREAD_SANITIZER': 'is_tsan',
}

# Defines added to a Meson library (keyed by GN target name) on top of what the
# compilation database has.
EXTRA_DEFINES = {
    # ANGLE's third_party/wayland has these functions. Meson can't find them:
    # its check links a test program against libwayland-client, which ANGLE
    # builds with GN and Meson can't link against. Without the defines,
    # loader_wayland_helper.c defines its own copies, which clash.
    'libloader_wayland_helper': [
        'HAVE_WL_CREATE_QUEUE_WITH_NAME',
        'HAVE_WL_DISPATCH_QUEUE_TIMEOUT',
    ],
}

# Link-time deps between libraries, which the compilation database doesn't
# have. libvulkan_lvp is handled separately: it depends on every Mesa library.
EXTRA_DEPS = {
    'liblavapipe_st': [':libvtn', ':libvulkan_runtime', ':libvulkan_util', ':libvulkan_wsi'],
    'libloader': ['//:angle_wayland', '//third_party/wayland:wayland_util'],
    'libloader_wayland_helper': ['//:angle_wayland', '//third_party/wayland:wayland_util'],
    'libvulkan_runtime': [':libvtn', ':libvulkan_util'],
    'libvulkan_wsi': [
        '//:angle_wayland',
        '//third_party/libdrm:libdrm',
        '//third_party/wayland:wayland_util',
    ],
}

# Libraries that Meson links into libvulkan_lvp with link_whole (directly, or
# through idep_vulkan_runtime and idep_vulkan_wsi). Much of their code is only
# reachable through weak symbols in Mesa's Vulkan entry point tables, or through
# the entry points the Vulkan loader looks up with dlsym, neither of which makes
# the linker pull an object file out of a static library. So these are
# source_sets, whose object files are always linked.
WHOLE_ARCHIVE_LIBS = (
    'liblavapipe_st',
    'libvulkan_instance',
    'libvulkan_lite_runtime',
    'libvulkan_runtime',
    'libvulkan_wsi',
)

# System libraries libvulkan_lvp links against.
LAVAPIPE_SYSTEM_LIBS = [
    'expat',
    'udev',
    'X11',
    'X11-xcb',
    'xcb',
    'xcb-xfixes',
    'xcb-shm',
    'xcb-randr',
    'xcb-present',
    'xcb-dri3',
    'xcb-sync',
    'xshmfence',
]

# Linked into libvulkan_lvp like Mesa's src/vulkan/meson.build does:
# vulkan.sym makes the Vulkan loader's three entry points the only exported
# symbols. Lavapipe links LLVM statically, and LLVM's symbols would otherwise
# be exported too and could clash with another copy of LLVM in the process.
LAVAPIPE_VERSION_SCRIPT = 'src/src/vulkan/vulkan.sym'

MESA_LIBRARY_CONFIGS = [
    '//build/config/compiler:no_chromium_code',
    f'{CLSPV_LLVM_SOURCES}:clspv_llvm_private_config',
    ':mesa_internal_config',
]

# ------------------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------------------


def fail(message):
    sys.exit(f'generate_gn.py: {message}')


def read_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def gn_list(name, values, operator='=', indent='  '):
    """Returns the lines of a GN list assignment, e.g. 'deps = [ ... ]'."""
    return ([f'{indent}{name} {operator} ['] + [f'{indent}  "{v}",' for v in values] +
            [f'{indent}]'])


def meson_library_for_output(output):
    """Returns the Meson library, e.g. 'src/util/libmesa_util.a', that compiles
    the given object file, or None if the object isn't part of a library."""
    parts = output.split('/')
    for i, part in enumerate(parts):
        if part.endswith(MESON_OBJECT_DIR_SUFFIXES):
            return '/'.join(parts[:i + 1])[:-len('.p')]
    return None


def get_llvm_version():
    """Returns the LLVM version, e.g. "24.0.0", from LLVM's CMake files."""
    cmake_file = os.path.join(ANGLE_DIR, 'third_party', 'llvm', 'src', 'cmake', 'Modules',
                              'LLVMVersion.cmake')
    version = dict(
        re.findall(r'set\(LLVM_VERSION_(MAJOR|MINOR|PATCH)\s+(\d+)\)', read_file(cmake_file)))
    if len(version) != 3:
        fail(f'could not parse the LLVM version from {cmake_file}')
    return '{MAJOR}.{MINOR}.{PATCH}'.format(**version)


def get_lavapipe_vulkan_version():
    """Returns the Vulkan version that Lavapipe reports in its ICD manifest,
    e.g. "1.4.362", the way Mesa's build computes it: the --api-version that
    src/gallium/targets/lavapipe/meson.build passes, and the patch version of
    Mesa's Vulkan headers."""
    meson_build = os.path.join(MESA_DIR, 'src', 'src', 'gallium', 'targets', 'lavapipe',
                               'meson.build')
    api_version = re.search(r"'--api-version',\s*'([0-9.]+)'", read_file(meson_build))
    vulkan_core_h = os.path.join(MESA_DIR, 'src', 'include', 'vulkan', 'vulkan_core.h')
    header_version = re.search(r'#define VK_HEADER_VERSION (\d+)', read_file(vulkan_core_h))
    if not api_version or not header_version:
        fail('could not find the Vulkan version for lvp_icd.json')
    return f'{api_version.group(1)}.{header_version.group(1)}'


def clspv_llvm_target(upstream_dir):
    """Returns the ANGLE target that builds an upstream LLVM library directory."""
    return f"{CLSPV_LLVM_SOURCES}:clspv_{upstream_dir.replace('/', '_').lower()}"


# ------------------------------------------------------------------------------
# Reading the compilation database
# ------------------------------------------------------------------------------


class MesaLibrary:
    """A Meson library from the compilation database."""

    def __init__(self, path):
        # E.g. 'src/util/libmesa_util.a'.
        self.path = path
        self.gn_name = re.sub(r'\.(a|so)$', '', os.path.basename(path))
        self.is_shared = path.endswith('.so')
        # Paths relative to the ANGLE root, or to the Meson build directory for
        # generated sources.
        self.sources = []
        self.defines = set()
        self.cflags = set()


def convert_define(arg, llvm_version):
    """Turns a -D argument into a GN define, or None if it is left out."""
    define = arg[len('-D'):]
    if define.split('=')[0] in BUILD_CONFIG_DEFINES:
        return None
    if define.startswith('MESA_LLVM_VERSION_STRING='):
        # Meson's value comes from the llvm-config stub in update_mesa.py.
        return f'MESA_LLVM_VERSION_STRING=\\"{llvm_version}\\"'
    return define.replace('"', '\\"')


def convert_include_dir(arg, meson_build_dir):
    """Turns a -I or -isystem argument into a GN include dir, or None if the GN
    build provides it some other way or it doesn't exist."""
    include_dir = arg.removeprefix('-isystem').removeprefix('-I').strip()
    # Relative paths are relative to the Meson build directory.
    include_dir = os.path.normpath(os.path.join(meson_build_dir, include_dir))
    if os.path.commonpath([include_dir, meson_build_dir]) == meson_build_dir:
        # Generated headers, which update_mesa.py copies to generated/.
        rel = os.path.join('third_party', 'mesa', 'generated',
                           os.path.relpath(include_dir, meson_build_dir))
    else:
        rel = os.path.relpath(include_dir, ANGLE_DIR)
        # LLVM's generated headers come with the LLVM deps, and the sysroot and
        # ANGLE's out/ and Wayland dirs come from other configs.
        if rel.startswith(('..', 'build/linux/', 'out/', 'third_party/wayland/')):
            return None
    # E.g. Meson's per-library object directories, which have no headers that
    # are copied.
    if not os.path.isdir(os.path.join(ANGLE_DIR, rel)):
        return None
    return f'//{os.path.normpath(rel)}'


def is_kept_cflag(arg):
    """Whether a compiler argument is a -m (target feature) or -W (warning) flag
    that the GN build should use too."""
    if arg.startswith('-m'):
        return not arg.startswith(('-m32', '-m64'))
    if arg.startswith('-W'):
        return not arg.startswith(('-Wl', '-Werror'))
    return False


def read_mesa_libraries():
    """Reads the compilation database. Returns ({library path: MesaLibrary},
    the set of include dirs used by any library)."""
    llvm_version = get_llvm_version()
    commands = json.loads(read_file(COMPILE_COMMANDS).replace('<ANGLE_ROOT>', ANGLE_DIR))

    libraries = {}
    include_dirs = set()
    for command in commands:
        library_path = meson_library_for_output(command['output'])
        if not library_path:
            continue
        library = libraries.setdefault(library_path, MesaLibrary(library_path))

        source = command['file']
        if 'third_party/mesa/' in source:
            source = source[source.find('third_party/mesa/'):]
        if source not in library.sources:
            library.sources.append(source)

        args = command.get('arguments') or shlex.split(command['command'])
        for arg in args:
            if arg.startswith('-D'):
                define = convert_define(arg, llvm_version)
                if define:
                    library.defines.add(define)
            elif arg.startswith(('-I', '-isystem')):
                include_dir = convert_include_dir(arg, command['directory'])
                if include_dir:
                    include_dirs.add(include_dir)
            elif is_kept_cflag(arg):
                library.cflags.add(arg)

    by_gn_name = {}
    for library in libraries.values():
        if library.gn_name in by_gn_name:
            fail(f'duplicate GN target name {library.gn_name}: '
                 f'{by_gn_name[library.gn_name].path} and {library.path}')
        by_gn_name[library.gn_name] = library

    for table_name, names in (
        ('LLVM_USERS', LLVM_USERS),
        ('EXTRA_DEFINES', EXTRA_DEFINES),
        ('EXTRA_DEPS', EXTRA_DEPS),
        ('WHOLE_ARCHIVE_LIBS', WHOLE_ARCHIVE_LIBS),
    ):
        missing = sorted(set(names) - set(by_gn_name))
        if missing:
            fail(f'{table_name} references unknown Mesa libraries: {", ".join(missing)}')

    for gn_name, defines in EXTRA_DEFINES.items():
        by_gn_name[gn_name].defines.update(defines)

    # Meson can compile a source into more than one static library. Keep only
    # the first, so that linking them all into libvulkan_lvp doesn't define a
    # symbol twice.
    seen = set()
    for library_path in sorted(libraries):
        library = libraries[library_path]
        if library.is_shared:
            continue
        unique_sources = []
        for source in library.sources:
            if source not in seen:
                seen.add(source)
                unique_sources.append(source)
        library.sources = unique_sources

    return libraries, include_dirs


# ------------------------------------------------------------------------------
# Writing BUILD.gn
# ------------------------------------------------------------------------------


def common_flags(libraries, attr):
    """Returns the flags (attr is 'defines' or 'cflags') that at least
    COMMON_FLAG_THRESHOLD of the libraries use."""
    counts = collections.Counter(flag for lib in libraries for flag in getattr(lib, attr))
    return {flag for flag, n in counts.items() if n >= len(libraries) * COMMON_FLAG_THRESHOLD}


def gn_path(path):
    """Returns a path relative to the ANGLE root as a path relative to
    third_party/mesa/ if it is in there, or as a source-absolute path."""
    if path.startswith('//third_party/mesa/'):
        return path[len('//third_party/mesa/'):]
    return path


def gn_source_path(source):
    """Returns the path to a source relative to third_party/mesa/."""
    if source.startswith('third_party/mesa/'):
        return source[len('third_party/mesa/'):]
    return f'generated/{source}'


def write_mesa_internal_config(config_defines, include_dirs, config_cflags):
    out = ['config("mesa_internal_config") {']
    out += gn_list('defines', sorted(config_defines))
    out += gn_list('include_dirs',
                   sorted({gn_path(d) for d in include_dirs | set(EXTRA_MESA_INCLUDE_DIRS)}))
    out += gn_list('cflags', sorted(config_cflags))
    for define, gn_variable in sorted(BUILD_CONFIG_DEFINES.items()):
        out += [
            f'  if ({gn_variable}) {{', f'    defines += [ "{define}=1" ]', '  } else {',
            f'    defines += [ "{define}=0" ]', '  }'
        ]
    out += ['}']
    return out


def write_library(library, config_defines, config_cflags, static_libraries):
    deps = list(EXTRA_DEPS.get(library.gn_name, []))
    if library.gn_name == 'libvulkan_lvp':
        deps += static_libraries + ['//third_party/libdrm:libdrm', '//:angle_wayland']
    if library.gn_name in LLVM_USERS:
        deps.append(':llvm')

    if library.is_shared:
        target_type = 'shared_library'
    elif library.gn_name in WHOLE_ARCHIVE_LIBS:
        target_type = 'source_set'
    else:
        target_type = 'static_library'

    out = [f'{target_type}("{library.gn_name}") {{']
    out += gn_list('sources', sorted(gn_source_path(s) for s in library.sources))
    out += ['', '  configs -= [ "//build/config/compiler:chromium_code" ]']
    out += gn_list('configs', MESA_LIBRARY_CONFIGS, '+=')
    if library.defines - config_defines:
        out += gn_list('defines', sorted(library.defines - config_defines))
    if library.cflags - config_cflags:
        out += gn_list('cflags', sorted(library.cflags - config_cflags))
    if deps:
        out += gn_list('deps', sorted(deps))
    if library.gn_name == 'libvulkan_lvp':
        out += [f'  inputs = [ "{LAVAPIPE_VERSION_SCRIPT}" ]']
        out += ['  ldflags = [']
        out += [
            f'    "-Wl,--version-script=" + rebase_path("{LAVAPIPE_VERSION_SCRIPT}", '
            'root_build_dir),'
        ]
        out += ['    "-Wl,-Bsymbolic",', '  ]']
        out += gn_list('libs', LAVAPIPE_SYSTEM_LIBS)
    out += ['}']
    return out


def write_build_gn(libraries, include_dirs):
    config_defines = common_flags(libraries.values(), 'defines')
    config_cflags = common_flags(libraries.values(), 'cflags') | set(EXTRA_MESA_CFLAGS)
    static_libraries = [f':{lib.gn_name}' for lib in libraries.values() if not lib.is_shared]

    out = [
        '# Copyright 2026 The ANGLE Project Authors. All rights reserved.',
        '# Use of this source code is governed by a BSD-style license that can be',
        '# found in the LICENSE file.',
        '#',
        '# GENERATED FILE - DO NOT EDIT.',
        '# Generated by gn_generator/generate_gn.py from gn_generator/compile_commands.json.',
        '# See gn_generator/README.md.',
        '',
        'import("//gni/angle.gni")',
        '',
        'assert(is_linux && current_cpu == "x64",',
        '       "The generated Mesa build only supports Linux x64")',
        '',
    ]
    out += write_mesa_internal_config(config_defines, include_dirs, config_cflags)
    out += ['', '# The LLVM libraries Mesa uses. See MESA_LLVM_LIBRARIES in generate_gn.py.']
    out += ['group("llvm") {']
    out += gn_list('public_deps', sorted(clspv_llvm_target(d) for d in MESA_LLVM_LIBRARIES))
    out += ['}', '']
    for library_path in sorted(libraries):
        out += write_library(libraries[library_path], config_defines, config_cflags,
                             static_libraries)
        out += ['']
    out += [
        'generated_file("icd_file") {',
        '  outputs = [ "$root_out_dir/lvp_icd.json" ]',
        '  contents = {',
        '    file_format_version = "1.0.0"',
        '    ICD = {',
        '      library_path = "./libvulkan_lvp.so"',
        f'      api_version = "{get_lavapipe_vulkan_version()}"',
        '    }',
        '  }',
        '  output_conversion = "json"',
        '  data = [ "$root_out_dir/lvp_icd.json" ]',
        '}',
        '',
        'group("mesa") {',
        '  public_deps = [',
        '    ":icd_file",',
        '    ":libvulkan_lvp",',
        '  ]',
        '}',
        '',
    ]
    return '\n'.join(out)


def main():
    print(f'Reading {os.path.relpath(COMPILE_COMMANDS, ANGLE_DIR)}...')
    libraries, include_dirs = read_mesa_libraries()
    print(f'  {len(libraries)} Mesa libraries')

    with open(BUILD_GN, 'w', encoding='utf-8') as f:
        f.write(write_build_gn(libraries, include_dirs))
    gn_bin = shutil.which('gn') or os.path.join(ANGLE_DIR, 'buildtools', 'linux64', 'gn')
    subprocess.check_call([gn_bin, 'format', BUILD_GN], cwd=ANGLE_DIR)
    print(f'Wrote {os.path.relpath(BUILD_GN, ANGLE_DIR)}')


if __name__ == '__main__':
    main()
