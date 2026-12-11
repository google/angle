#!/usr/bin/env python3
#
# Copyright 2026 The ANGLE Project Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
# update_mesa.py:
#   Regenerates Mesa's checked-in generated sources, the sanitized compilation
#   database, third_party/mesa/BUILD.gn, revisions.json, and README.chromium
#   by configuring and building Mesa with Meson for the revision in DEPS.
#   See README.md in this directory for prerequisites and usage.
"""Updates ANGLE's GN build of Mesa (Lavapipe).

Steps, each a function below:
  1. build_prerequisites(): builds the tools and generated headers Meson needs
     from ANGLE's own build, in the --out-dir build directory (out/Default by
     default).
  2. configure_mesa(), read_compile_commands() and build_mesa(): configures
     Mesa with Meson, using ANGLE's clang, sysroot and third_party/ libraries,
     and compiles the object files of the Meson libraries ANGLE builds. This
     produces the generated sources they use.
  3. copy_generated_sources() and save_compile_commands(): copies the
     generated sources that were used, and the compile commands, into
     third_party/mesa/.
  4. Runs generate_gn.py to turn the compilation database into BUILD.gn.
  5. update_mesa_metadata(): syncs third_party/mesa/README.chromium and
     revisions.json to match DEPS (verified by PRESUBMIT.py).
"""

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys

import generate_gn

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MESA_DIR = os.path.dirname(SCRIPT_DIR)
ANGLE_DIR = os.path.dirname(os.path.dirname(MESA_DIR))

MESON_PY = os.path.join(ANGLE_DIR, 'third_party', 'meson', 'meson.py')
MESA_SRC = os.path.join(MESA_DIR, 'src')
MESA_GENERATED = os.path.join(MESA_DIR, 'generated')
DEFAULT_OUT_DIR = os.path.join(ANGLE_DIR, 'out', 'Default')
COMPILE_COMMANDS = os.path.join(SCRIPT_DIR, 'compile_commands.json')
REVISIONS_JSON = os.path.join(SCRIPT_DIR, 'revisions.json')
TRACKED_DEPS = ('third_party/llvm/src', 'third_party/mesa/src')

# Meson runs with the same clang and sysroot that ANGLE's GN build uses, and
# finds libdrm and Wayland in ANGLE's third_party/ rather than on the host. Its
# feature checks then match what the GN build compiles and links against, and
# the generated output doesn't depend on the machine doing the roll.
CLANG_BIN_DIR = os.path.join(ANGLE_DIR, 'third_party', 'llvm-build', 'Release+Asserts', 'bin')
FLEX_BISON_DIR = os.path.join(ANGLE_DIR, 'tools', 'flex-bison')
SYSROOT_GLOB = os.path.join(ANGLE_DIR, 'build', 'linux', 'debian_*_amd64-sysroot')

# Targets that Meson needs from ANGLE's own build in --out-dir: tools it runs
# and generated headers it compiles against.
PREREQUISITE_TARGETS = [
    'glslang_validator',
    'wayland_scanner',
    'third_party/wayland:wayland_protocol_c',
    'third_party/clspv/gn/llvm/config:abi-breaking',
    'third_party/clspv/gn/llvm/config:config',
    'third_party/clspv/gn/llvm/config:llvm-config',
    'third_party/clspv/gn/llvm/config:write_target_def_files',
    # The headers that LLVM's public headers include (Attributes.inc,
    # IntrinsicsX86.h, GenVT.inc, ...).
    'third_party/clspv/gn/llvm/tablegen:GenVT',
    'third_party/clspv/gn/llvm/tablegen:public_tablegen',
]

# The Meson options ANGLE builds Mesa with: just Lavapipe. No Gallium drivers
# are needed; Lavapipe brings in llvmpipe, which it is built on, by itself.
MESON_OPTIONS = [
    '-Dgallium-drivers=',
    '-Dvulkan-drivers=swrast',
    '-Dllvm=enabled',
    # ANGLE links LLVM statically.
    '-Dshared-llvm=disabled',
    '-Dvalgrind=disabled',
    '-Dzstd=disabled',
    '-Dplatforms=x11,wayland',
    '-Dglx=disabled',
    '-Dgbm=disabled',
    '-Degl=disabled',
    '-Dgles1=disabled',
    '-Dgles2=disabled',
    '-Dopengl=false',
]

# Meson libraries left out of compile_commands.json, because ANGLE doesn't
# build them: tests, Mesa's OpenGL frontend, standalone tools and stubs.
# libvulkan_lite_instance duplicates libvulkan_instance.
SKIPPED_LIBRARY_PREFIXES = ('src/gtest', 'src/compiler/glsl', 'src/mesa')
SKIPPED_LIBRARY_SUBSTRINGS = (
    'standalone',
    '_stub',
    'libvulkan_lite_instance',
    # Meson builds these, but nothing in libvulkan_lvp uses them (checked with
    # the linker's --why-extract option): video, a JSON parser, and alternative
    # cache flush and memcpy implementations.
    'libgalliumvl',
    'libisaspec',
    'libmesa_util_clflush',
    'libmesa_util_simd',
    'libparson',
)


class BuildDirs:
    """The directories that the Meson build uses, in an ANGLE build directory
    (--out-dir) that has ANGLE's own tools and generated headers."""

    def __init__(self, out_dir):
        self.out = os.path.abspath(out_dir)
        # Where Meson configures and builds Mesa.
        self.meson_build = os.path.join(self.out, 'mesa-build')
        # The llvm-config stub, pkg-config files and Meson native file.
        self.tools = os.path.join(self.out, 'mesa-tools')
        self.wayland_scanner = os.path.join(self.out, 'wayland_scanner')


def find_sysroot():
    """Returns ANGLE's Linux x64 sysroot, which `gclient runhooks` downloads."""
    sysroots = glob.glob(SYSROOT_GLOB)
    if len(sysroots) != 1:
        sys.exit(f'Expected one sysroot matching {SYSROOT_GLOB}, found {sysroots}; '
                 'run `gclient runhooks`')
    return sysroots[0]


# ------------------------------------------------------------------------------
# Metadata
# ------------------------------------------------------------------------------


def update_mesa_metadata():
    """Updates Revision and Version in third_party/mesa/README.chromium and
    records the DEPS revisions Mesa was generated with in revisions.json."""
    revisions = {}
    for dep in TRACKED_DEPS:
        revisions[dep] = subprocess.check_output(['gclient', 'getdep', '-r', dep],
                                                 cwd=ANGLE_DIR,
                                                 text=True).strip()
    with open(os.path.join(MESA_SRC, 'VERSION')) as f:
        version = f.read().strip()
    readme_path = os.path.join(MESA_DIR, 'README.chromium')
    with open(readme_path) as f:
        content = f.read()
    mesa_rev = revisions['third_party/mesa/src']
    content = re.sub(r'^(Revision:\s*).*$', rf'\g<1>{mesa_rev}', content, flags=re.MULTILINE)
    content = re.sub(r'^(Version:\s*).*$', rf'\g<1>{version}', content, flags=re.MULTILINE)
    with open(readme_path, 'w') as f:
        f.write(content)
    with open(REVISIONS_JSON, 'w') as f:
        json.dump(revisions, f, indent=2, sort_keys=True)
        f.write('\n')


# ------------------------------------------------------------------------------
# Building Mesa with Meson
# ------------------------------------------------------------------------------


def build_prerequisites(dirs):
    """Builds PREREQUISITE_TARGETS in the ANGLE build directory."""
    for path in (CLANG_BIN_DIR, os.path.join(FLEX_BISON_DIR, 'linux')):
        if not os.path.isdir(path):
            sys.exit(f'{path} not found; run `gclient runhooks` to download it')
    if not os.path.exists(os.path.join(dirs.out, 'build.ninja')):
        subprocess.check_call(['gn', 'gen', dirs.out, '--args=angle_enable_cl=true'],
                              cwd=ANGLE_DIR)
    print(f'Building the tools and headers Meson needs in {dirs.out}...')
    try:
        subprocess.check_call(['autoninja', '-C', dirs.out] + PREREQUISITE_TARGETS, cwd=ANGLE_DIR)
    except subprocess.CalledProcessError:
        sys.exit(f'Building the prerequisites in {dirs.out} failed. If the LLVM '
                 f'targets are unknown, add one of these to {dirs.out}/args.gn: '
                 'angle_enable_lavapipe = true, angle_enable_cl = true')


def write_llvm_config_stub(dirs):
    """Writes a stand-in for the llvm-config tool, and returns its path.

    Meson asks llvm-config for LLVM's version, include dirs and so on. ANGLE
    doesn't build or install llvm-config, so this script gives the answers for
    the LLVM in third_party/llvm. The components are the ones Mesa's
    meson.build asks for with llvmpipe and Lavapipe enabled.
    """
    path = os.path.join(dirs.tools, 'llvm-config')
    llvm_includes = [
        os.path.join(ANGLE_DIR, 'third_party', 'llvm', 'src', 'llvm', 'include'),
        os.path.join(dirs.out, 'gen', 'third_party', 'llvm', 'src'),
    ]
    with open(path, 'w') as f:
        f.write(f'''#!/usr/bin/env python3
import sys
args = sys.argv[1:]
if "--version" in args:
    print("{generate_gn.get_llvm_version()}")
elif "--components" in args or "--modules" in args:
    print("bitwriter core engine executionengine instcombine mcdisassembler mcjit native scalaropts transformutils coroutines lto target")
elif "--cflags" in args or "--cppflags" in args:
    print("-I{llvm_includes[0]} -I{llvm_includes[1]}")
elif "--has-rtti" in args:
    print("YES")
elif "--shared-mode" in args:
    print("static")
else:
    print("")
''')
    os.chmod(path, 0o755)
    return path


def read_meson_version(meson_build):
    """Returns the version: '...' of the project() in a meson.build file."""
    with open(meson_build) as f:
        m = re.search(r"version\s*:\s*'([0-9.]+)'", f.read())
    if not m:
        sys.exit(f'Could not parse project version from {meson_build}')
    return m.group(1)


def write_pkg_config_dir(dirs, sysroot):
    """Creates the only directory pkg-config searches while Meson runs.

    It holds the sysroot's .pc files, rewritten to point into the sysroot, plus
    .pc files for the copies of libdrm and Wayland in ANGLE's third_party/,
    which the GN build uses instead of the sysroot's older versions.
    """
    pc_dir = os.path.join(dirs.tools, 'pkgconfig')
    shutil.rmtree(pc_dir, ignore_errors=True)
    os.makedirs(pc_dir)

    def write_pc(name, content):
        with open(os.path.join(pc_dir, name), 'w') as f:
            f.write(content)

    for subdir in ('usr/lib/pkgconfig', 'usr/share/pkgconfig'):
        sysroot_pc_dir = os.path.join(sysroot, subdir)
        for name in os.listdir(sysroot_pc_dir):
            if name.endswith('.pc'):
                with open(os.path.join(sysroot_pc_dir, name)) as f:
                    content = f.read()
                # E.g. -I/usr/include -> -I<sysroot>/usr/include.
                write_pc(name, re.sub(r'(=|-I|-L)/usr\b', rf'\g<1>{sysroot}/usr', content))

    libdrm_dir = os.path.join(ANGLE_DIR, 'third_party', 'libdrm', 'src')
    write_pc(
        'libdrm.pc', f"""Name: libdrm
Description: ANGLE's third_party/libdrm
Version: {read_meson_version(os.path.join(libdrm_dir, 'meson.build'))}
Cflags: -I{libdrm_dir} -I{libdrm_dir}/include/drm
Libs: -ldrm
""")

    # Wayland protocol sources are generated from ANGLE's wayland-protocols
    # with ANGLE's wayland-scanner, so the checked-in output is reproducible.
    protocols_dir = os.path.join(ANGLE_DIR, 'third_party', 'wayland-protocols', 'src')
    write_pc(
        'wayland-protocols.pc', f"""pkgdatadir={protocols_dir}
Name: Wayland Protocols
Description: ANGLE's third_party/wayland-protocols
Version: {read_meson_version(os.path.join(protocols_dir, 'meson.build'))}
""")

    wayland_dir = os.path.join(ANGLE_DIR, 'third_party', 'wayland')
    wayland_version = read_meson_version(os.path.join(wayland_dir, 'src', 'meson.build'))
    wayland_gen_dir = os.path.join(dirs.out, 'gen', 'third_party', 'wayland', 'src', 'protocol')
    write_pc(
        'wayland-client.pc', f"""Name: Wayland Client
Description: ANGLE's third_party/wayland
Version: {wayland_version}
Cflags: -I{wayland_dir}/src/src -I{wayland_dir}/include/src -I{wayland_gen_dir}
Libs: -lwayland-client
""")
    write_pc(
        'wayland-scanner.pc', f"""wayland_scanner={dirs.wayland_scanner}
Name: Wayland Scanner
Description: ANGLE's wayland_scanner
Version: {wayland_version}
""")
    return pc_dir


def write_meson_native_file(dirs, sysroot, llvm_config):
    """Writes a Meson native file that selects ANGLE's toolchain and sysroot."""
    sysroot_flag = f"'--sysroot={sysroot}'"
    native_file = os.path.join(dirs.tools, 'angle-native.ini')
    with open(native_file, 'w') as f:
        f.write(f"""[binaries]
c = '{os.path.join(CLANG_BIN_DIR, 'clang')}'
cpp = '{os.path.join(CLANG_BIN_DIR, 'clang++')}'
ar = '{os.path.join(CLANG_BIN_DIR, 'llvm-ar')}'
c_ld = 'lld'
cpp_ld = 'lld'
llvm-config = '{llvm_config}'
wayland-scanner = '{dirs.wayland_scanner}'
# Don't let Meson fall back to CMake, which searches the host's /usr.
cmake = 'false'

[built-in options]
c_args = [{sysroot_flag}]
cpp_args = [{sysroot_flag}]
c_link_args = [{sysroot_flag}]
cpp_link_args = [{sysroot_flag}]
""")
    return native_file


def configure_mesa(dirs):
    """Runs `meson setup` in dirs.meson_build. Returns the environment to run Meson's
    ninja build with."""
    os.makedirs(dirs.tools, exist_ok=True)
    sysroot = find_sysroot()
    llvm_config = write_llvm_config_stub(dirs)
    native_file = write_meson_native_file(dirs, sysroot, llvm_config)
    # Mesa's meson.build looks for glslangValidator on PATH.
    glslang_link = os.path.join(dirs.tools, 'glslangValidator')
    if not os.path.lexists(glslang_link):
        os.symlink(os.path.join(dirs.out, 'glslang_validator'), glslang_link)

    shutil.rmtree(dirs.meson_build, ignore_errors=True)

    # Mesa needs flex and bison; ANGLE has prebuilt ones.
    env = os.environ.copy()
    env['PATH'] = os.pathsep.join(
        [dirs.tools, os.path.join(FLEX_BISON_DIR, 'linux'),
         env.get('PATH', '')])
    env['BISON_PKGDATADIR'] = os.path.join(FLEX_BISON_DIR, 'third_party')
    env['LLVM_CONFIG'] = llvm_config
    env['PKG_CONFIG_LIBDIR'] = write_pkg_config_dir(dirs, sysroot)
    env.pop('PKG_CONFIG_PATH', None)
    # Mesa's code generators need Mako and PyYAML, which ANGLE's vpython spec
    # provides. Meson runs them with the Python it runs on.
    vpython_spec = os.path.join(ANGLE_DIR, 'vpython.toml')

    subprocess.check_call(
        [
            'vpython3', '-vpython-spec', vpython_spec, MESON_PY, 'setup', dirs.meson_build,
            MESA_SRC, f'--native-file={native_file}'
        ] + MESON_OPTIONS,
        env=env)
    return env


def read_compile_commands(dirs):
    """Returns the compile commands of the Meson libraries ANGLE builds."""
    with open(os.path.join(dirs.meson_build, 'compile_commands.json')) as f:
        commands = json.load(f)

    kept = []
    for command in commands:
        library = generate_gn.meson_library_for_output(command.get('output', ''))
        if not library or library.startswith(SKIPPED_LIBRARY_PREFIXES):
            continue
        if any(s in library for s in SKIPPED_LIBRARY_SUBSTRINGS):
            continue
        kept.append(command)
    return kept


def build_mesa(dirs, env, commands):
    """Compiles exactly the object files ANGLE builds. This generates every
    generated source they use, and lets ninja record which ones those are."""
    print('Generating Mesa source files...')
    subprocess.check_call(
        ['ninja', '-C', dirs.meson_build] + [c['output'] for c in commands], env=env)


def get_used_generated_files(dirs):
    """Returns the generated files, relative to the Meson build directory, that
    build_mesa() compiled or included. Ninja records these (as the
    header dependencies of each object file it built)."""
    deps = subprocess.check_output(['ninja', '-C', dirs.meson_build, '-t', 'deps'], text=True)
    used = set()
    for line in deps.splitlines():
        # Dependencies are indented, and anything outside the build directory
        # (Mesa's sources, the sysroot, ...) is a relative path up or absolute.
        path = line.strip()
        if line.startswith(' ') and not path.startswith(('../', '/')):
            used.add(path)
    return used


def copy_generated_sources(dirs):
    """Copies the generated sources the build used from the Meson build
    directory to third_party/mesa/generated/."""
    print('Syncing generated files to third_party/mesa/generated...')
    shutil.rmtree(MESA_GENERATED, ignore_errors=True)
    os.makedirs(MESA_GENERATED)
    # Keep `git cl format` away from the generated files.
    with open(os.path.join(MESA_GENERATED, '.clang-format'), 'w') as f:
        f.write('---\nLanguage: Cpp\nDisableFormat: true\n---\n')

    for rel_path in sorted(get_used_generated_files(dirs)):
        if not rel_path.endswith(('.h', '.c', '.cpp')):
            continue
        dest_path = os.path.join(MESA_GENERATED, rel_path)
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        with open(
                os.path.join(dirs.meson_build, rel_path), encoding='utf-8', errors='replace') as f:
            # ANGLE's presubmit doesn't allow tabs.
            content = f.read().replace('\t', '    ')
        with open(dest_path, 'w', encoding='utf-8') as f:
            f.write(content)


def save_compile_commands(dirs, commands):
    """Saves the compile commands to COMPILE_COMMANDS, replacing the checkout
    and build directory paths with placeholders so the output doesn't depend on
    the checkout location or --out-dir."""
    print('Sanitizing compile_commands.json...')
    sanitized = json.dumps(commands, indent=2)
    sanitized = sanitized.replace(dirs.out, '<ANGLE_ROOT>/out/<OUT_DIR>')
    sanitized = sanitized.replace(ANGLE_DIR, '<ANGLE_ROOT>')
    with open(COMPILE_COMMANDS, 'w') as f:
        f.write(sanitized + '\n')


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        '--out-dir',
        default=DEFAULT_OUT_DIR,
        help='ANGLE build directory to build the prerequisites and Mesa in. It must be a '
        'Linux x64 build, and is created with angle_enable_cl=true if it does not exist. '
        'Default: out/Default.',
    )
    args = parser.parse_args()
    dirs = BuildDirs(args.out_dir)
    if not dirs.out.startswith(os.path.join(ANGLE_DIR, 'out') + os.sep):
        # compile_commands.json only has paths relative to the checkout, and
        # generate_gn.py leaves out include dirs under out/.
        sys.exit('--out-dir must be a directory in out/')

    build_prerequisites(dirs)
    env = configure_mesa(dirs)
    commands = read_compile_commands(dirs)
    build_mesa(dirs, env, commands)
    copy_generated_sources(dirs)
    save_compile_commands(dirs, commands)

    print('Generating and formatting BUILD.gn...')
    generate_gn.main()

    update_mesa_metadata()

    print('Mesa update completed successfully!')
    return 0


if __name__ == '__main__':
    sys.exit(main())
