# Mesa (Lavapipe) GN build generator

ANGLE builds Mesa's Lavapipe Vulkan driver with GN. Mesa itself builds with
Meson, so the GN build is generated: `update_mesa.py` configures and builds
Mesa with Meson once, and `generate_gn.py` turns the resulting compilation
database into `third_party/mesa/BUILD.gn`.

Lavapipe JIT-compiles shaders with LLVM (through Mesa's gallivm). All of
ANGLE's LLVM targets are in `third_party/clspv/gn/llvm/`, shared by clspv
(OpenCL) and Mesa. The LLVM libraries Mesa needs are listed in
`MESA_LLVM_LIBRARIES` in `generate_gn.py` and resolved to the matching
`clspv_*` targets in `third_party/clspv/gn/llvm/sources/BUILD.gn`.

## Files

Generated, don't edit by hand:

- `third_party/mesa/BUILD.gn`.
- `third_party/mesa/generated/`: Mesa's generated sources (NIR opcode tables,
  format tables, Vulkan entry points, ...), checked in so the GN build doesn't
  need Python/Mako.
- `compile_commands.json`: the Meson compilation database that `BUILD.gn` is
  generated from, with checkout and build directory paths replaced by
  `<ANGLE_ROOT>` and `<OUT_DIR>`.
- `revisions.json`: the `third_party/mesa/src` and `third_party/llvm/src`
  revisions from `DEPS` that `update_mesa.py` last ran against. `PRESUBMIT.py`
  checks this file (and `README.chromium`) against `DEPS` so Mesa isn't
  forgotten during Mesa or clspv/LLVM rolls.

Hand-written:

- `update_mesa.py`: runs the whole update for the Mesa revision checked out in
  `DEPS`. The Meson options and the list of skipped Meson libraries are at the
  top.
- `generate_gn.py`: `compile_commands.json` → `BUILD.gn`. Everything that
  isn't taken from the compilation database (the LLVM libraries Mesa uses,
  extra defines, deps, and warning flags) is in the tables at the top of the
  script, each with a comment saying why it's needed.

## Rolling and updating

Update `third_party/mesa/src` (and `third_party/meson` if needed) in `DEPS`
with `gclient setdep` and `gclient sync`, then run `update_mesa.py` on a Linux
x64 machine with `depot_tools` on `PATH`. It builds its prerequisites and Mesa
in an ANGLE build directory, `out/Default` unless you pass `--out-dir`, which
must be in `out/`. It must be a Linux x64 build with
`angle_enable_lavapipe = true` or `angle_enable_cl = true` so that the LLVM
targets exist. The script creates it with `angle_enable_cl = true` if it
doesn't exist, so a fresh directory is the safest choice:

```bash
gclient setdep -r third_party/mesa/src@<revision>
gclient sync
python3 third_party/mesa/gn_generator/update_mesa.py --out-dir out/MesaUpdate
```

To roll clspv and LLVM as well, update them first per
`third_party/clspv/gn/README.md`, then run `update_mesa.py` so Mesa picks up
the new LLVM version and headers (`PRESUBMIT.py` checks `revisions.json`
against `DEPS` to enforce this).

The script:

1. Builds what Meson needs from ANGLE's own build: `glslang_validator`,
   `wayland_scanner`, and the generated Wayland and LLVM headers.
2. Configures Mesa with Meson in `<out-dir>/mesa-build` (llvmpipe
   and Lavapipe only) and compiles the Mesa libraries ANGLE uses, which also
   produces Mesa's generated sources.
3. Copies the generated sources those libraries use to
   `third_party/mesa/generated/`.
4. Saves the filtered, path-sanitized `compile_commands.json`.
5. Runs `generate_gn.py` to rebuild and format `BUILD.gn`.
6. Updates `Revision`/`Version` in `third_party/mesa/README.chromium` and
   records the Mesa and LLVM revisions in `revisions.json`.

After changing only `generate_gn.py`, running it directly is enough:

```bash
python3 third_party/mesa/gn_generator/generate_gn.py
```

Meson runs with the same clang and Linux sysroot as ANGLE's GN build, and
finds libdrm, Wayland, and wayland-protocols in ANGLE's `third_party/`, so its
feature checks match what the GN build compiles and links against. The output
only depends on the revisions in DEPS, not on the machine doing the roll.

## What to commit

Commit everything the script changed, as is, in one CL: DEPS and the
submodule gitlinks, `third_party/mesa/README.chromium`,
`third_party/mesa/BUILD.gn`, `third_party/mesa/generated/`,
`compile_commands.json`, and `revisions.json`, plus any test expectation
updates.

## When something fails

- `meson setup` fails: usually a Mesa build option was renamed or removed.
  Update `MESON_OPTIONS` in `update_mesa.py`.
- The GN build fails after the update: compare the failing target with Mesa's
  `meson.build` and fix the matching table in `generate_gn.py`. If Mesa needs a
  new LLVM library, add it to `third_party/clspv/gn/llvm/sources/BUILD.gn` (see
  `third_party/clspv/gn/README.md`).
- Tip-of-tree Mesa is broken: pin it to a known good revision with
  `gclient setdep -r third_party/mesa/src@<revision>`, run `gclient sync`, and
  run `update_mesa.py`.

## Verification

Build and test Lavapipe (and OpenCL too if clspv/LLVM were also rolled):

```bash
gn gen out/Default --check --args='angle_enable_lavapipe=true angle_enable_cl=true'
autoninja -C out/Default angle_end2end_tests angle_deqp_gles3_tests angle_trace_tests angle_system_info_test third_party/clspv:clspv angle_oclcts_compiler
out/Default/angle_system_info_test --vulkan --lavapipe
out/Default/angle_end2end_tests --gtest_filter="*Lavapipe*"
out/Default/angle_deqp_gles3_tests --use-angle=lavapipe
out/Default/angle_trace_tests --use-angle=lavapipe --run-to-key-frame --gtest_filter="*among_us*"
```

`angle_system_info_test` should list one GPU with `"driverVendor": "Mesa"`
(`vendorId` `65541`). Then update
the test expectations for any new failures.
