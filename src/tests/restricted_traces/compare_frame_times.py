#! /usr/bin/env python3
#
# Copyright 2026 The ANGLE Project Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
'''
Runs and compares cold vs. warm per-frame times across multiple configurations (e.g. Native,
ANGLE with different feature overrides, or different build directories), using
restricted_trace_perf.py --cold-run --compare-frame-times and frame_times_summary.py.

Each configuration is given with --config LABEL[:key=value,...], where keys are:

  renderer=native|vulkan  Renderer to run (default: vulkan; auto-detected when dir= is set).
  build=PATH              Build directory for this config (overrides --build-dir).
  enable=F1[:F2...]       ANGLE features to enable via debug.angle.feature_overrides_enabled
                          ('+' is also accepted as a separator).
  disable=F1[:F2...]      ANGLE features to disable via debug.angle.feature_overrides_disabled.
  dir=PATH                Existing frame_times.<tag> directory; skips running this config.
  version=TEXT            Custom --angle-version string recorded in the CSV metadata.

Any extra arguments (e.g. --tag, --loop-count, --sleep, --min-battery-level,
--custom-throttling-thermalservice-temp) are forwarded to restricted_trace_perf.py.

Examples:

  # Compare Native, ANGLE without GPL, and ANGLE with GPL on one build:
  vpython3 compare_frame_times.py --device <serial> --build-dir ../../../out/AndroidPerformance \\
      --tag representative --loop-count 5 --sleep 3 --min-battery-level 50 \\
      --custom-throttling-thermalservice-temp=40 --output-tag pixel8.20261207 \\
      --config Native:renderer=native \\
      --config NoGPL:disable=supportsGraphicsPipelineLibrary \\
      --config GPL

  # Compare two build directories:
  vpython3 compare_frame_times.py --device <serial> --tag representative --loop-count 5 \\
      --output-tag main_vs_cl \\
      --config Main:build=../../../out/AndroidMain \\
      --config CL:build=../../../out/AndroidCL

  # Re-summarize existing frame_times directories without running on a device:
  python3 compare_frame_times.py --output-tag pixel8.20261207 \\
      --config Native:dir=frame_times.native \\
      --config NoGPL:dir=frame_times.nogpl \\
      --config GPL:dir=frame_times.gpl

Outputs written to --output-dir (default '.'):

  <tag>.<a>_vs_<b>.csv             For each pair of configs (in order): setup, first frame
                                   cold/warm, remaining frames total cold/warm, variance, and
                                   compare = A / B (higher is better for B).
  <tag>.frames.csv                 Every frame's average interval_ms (cold and warm) across all
                                   configs side by side.
  <tag>.<label>.cold_vs_warm.csv   Cold vs. warm summary for each config (warm / cold).
  <tag>.<label>.all_frames.csv     Every raw row of every loop for each config.
  runs.<tag>/                      Raw restricted_trace_perf.py outputs (frame_times.*,
                                   raw_data.*, run.*.log).
'''

import argparse
from dataclasses import dataclass, field
import logging
import os
import re
import shlex
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PY_UTILS_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '..', 'py_utils'))
for _p in (SCRIPT_DIR, PY_UTILS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import frame_times_summary

FEATURE_OVERRIDES_ENABLED_PROP = 'debug.angle.feature_overrides_enabled'
FEATURE_OVERRIDES_DISABLED_PROP = 'debug.angle.feature_overrides_disabled'
LIBS_SUFFIX_PROP = 'debug.angle.libs.suffix'

DISALLOWED_EXTRA_FLAGS = {
    '--angle-version',
    '--renderer',
    '--output-tag',
    '--summarize-only',
    '--summarize-frame-times-only',
}


@dataclass
class RunConfig:
    label: str
    slug: str
    renderer: str = None  # 'native' or 'vulkan'; None only allowed with frame_times_dir
    build_dir: str = None
    enabled_features: list = field(default_factory=list)
    disabled_features: list = field(default_factory=list)
    frame_times_dir: str = None
    angle_version: str = None


@dataclass
class ResolvedRun:
    config: RunConfig
    frame_times_dir: str
    renderer: str
    loops: dict  # {trace: [(setup_ms, {frame: (cold, warm)}), ...]}
    results: dict  # {trace: summarize_loops() result}


def slugify(label):
    slug = re.sub(r'[^A-Za-z0-9]+', '_', label).strip('_').lower()
    if not slug:
        raise ValueError('Config label %r has no alphanumeric characters' % label)
    return slug


def split_features(value):
    features = [f.strip() for f in re.split(r'[:+]', value) if f.strip()]
    if not features:
        raise ValueError('Empty feature list in %r' % value)
    return features


def apply_config_option(cfg, key, val, spec):
    if key == 'renderer':
        if val not in frame_times_summary.FRAME_TIMES_RENDERERS:
            raise ValueError(
                'Unknown renderer %r in --config %r (choose from %s)' %
                (val, spec, ', '.join(sorted(frame_times_summary.FRAME_TIMES_RENDERERS))))
        cfg.renderer = val
    elif key == 'build':
        if not val:
            raise ValueError('Empty build path in --config %r' % spec)
        cfg.build_dir = os.path.abspath(val)
    elif key == 'enable':
        cfg.enabled_features.extend(split_features(val))
    elif key == 'disable':
        cfg.disabled_features.extend(split_features(val))
    elif key == 'dir':
        if not val:
            raise ValueError('Empty dir path in --config %r' % spec)
        cfg.frame_times_dir = os.path.abspath(val)
    elif key == 'version':
        cfg.angle_version = val
    else:
        raise ValueError('Unknown option %r in --config %r' % (key, spec))


def parse_config(spec):
    if ':' in spec:
        label, rest = spec.split(':', 1)
    else:
        label, rest = spec, ''
    label = label.strip()
    if not label:
        raise ValueError('Missing label in --config %r' % spec)

    cfg = RunConfig(label=label, slug=slugify(label))
    for item in rest.split(','):
        item = item.strip()
        if not item:
            continue
        if '=' not in item:
            raise ValueError('Expected key=value in --config %r, got %r' % (spec, item))
        key, val = item.split('=', 1)
        apply_config_option(cfg, key.strip(), val.strip(), spec)

    if cfg.frame_times_dir:
        if cfg.build_dir or cfg.enabled_features or cfg.disabled_features:
            raise ValueError(
                '--config %r: dir= cannot be combined with build=, enable=, or disable=' % spec)
    elif cfg.renderer is None:
        cfg.renderer = 'vulkan'

    return cfg


def validate_configs(configs, default_build_dir, summarize_only):
    if not configs:
        raise ValueError('At least one --config is required')
    seen_labels = set()
    seen_slugs = set()
    for cfg in configs:
        if cfg.label in seen_labels:
            raise ValueError('Duplicate config label %r' % cfg.label)
        if cfg.slug in seen_slugs:
            raise ValueError('Config labels collide in output filenames: %r' % cfg.label)
        seen_labels.add(cfg.label)
        seen_slugs.add(cfg.slug)
        if not cfg.frame_times_dir and not summarize_only and not cfg.build_dir:
            if not default_build_dir:
                raise ValueError(
                    '--config %r requires build=, --build-dir, dir=, or --summarize-only' %
                    cfg.label)
    if default_build_dir and not summarize_only:
        abs_default = os.path.abspath(default_build_dir)
        for cfg in configs:
            if not cfg.frame_times_dir and not cfg.build_dir:
                cfg.build_dir = abs_default


def expand_filters(filter_args):
    if not filter_args:
        return None
    patterns = []
    for arg in filter_args:
        patterns.extend(p for p in arg.split(',') if p)
    return patterns or None


def check_extra_args(extra_args):
    cleaned = []
    for arg in extra_args:
        flag = arg.split('=', 1)[0]
        if flag in DISALLOWED_EXTRA_FLAGS:
            raise ValueError('%s is managed by compare_frame_times.py (configure per --config)' %
                             flag)
        if flag in ('--cold-run', '--compare-frame-times'):
            continue
        cleaned.append(arg)
    return cleaned


def get_git_revision():
    angle_root = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..', '..'))
    try:
        return subprocess.check_output(['git', '-C', angle_root, 'rev-parse', 'HEAD'],
                                       stderr=subprocess.DEVNULL).decode().strip()
    except (OSError, subprocess.CalledProcessError):
        return 'unknown'


def format_angle_version(cfg, git_rev):
    if cfg.angle_version:
        return cfg.angle_version
    if cfg.renderer == 'native':
        return 'Native driver (trace replay app built from %s)' % git_rev
    parts = [cfg.label]
    if cfg.enabled_features:
        parts.append('enable=%s' % ':'.join(cfg.enabled_features))
    if cfg.disabled_features:
        parts.append('disable=%s' % ':'.join(cfg.disabled_features))
    return '%s (%s)' % (git_rev, '; '.join(parts))


def find_adb():
    import android_helper
    return android_helper.FindAdb()


def read_libs_suffix(build_dir):
    # Returns the build's non-empty angle_libs_suffix (without leading '_') from args.gn.
    # Android's loader needs debug.angle.libs.suffix to match (e.g. 'sideload' for '_sideload'),
    # otherwise it fails to load the sideloaded libraries (crashing or falling back to system
    # ANGLE).
    args_gn = os.path.join(build_dir, 'args.gn')
    if not os.path.exists(args_gn):
        raise ValueError('args.gn not found in %s; cannot determine angle_libs_suffix' % build_dir)
    with open(args_gn) as f:
        match = re.search(r'^\s*angle_libs_suffix\s*=\s*"([^"]*)"', f.read(), re.MULTILINE)
    suffix = match.group(1).lstrip('_') if match else ''
    if not suffix:
        raise ValueError('angle_libs_suffix must be set to a non-empty value in %s/args.gn '
                         '(e.g. angle_libs_suffix = "_sideload") to avoid loading system ANGLE' %
                         build_dir)
    return suffix


def make_adb_runner(device, adb_runner=None):
    prefix = ['-s', device] if device else []
    if adb_runner is not None:
        return lambda args: adb_runner(prefix + args)
    adb = find_adb()

    def run(args):
        return subprocess.check_output([adb] + prefix + args).decode('utf-8', errors='replace')

    return run


def set_prop(run_adb, prop, value):
    run_adb(['shell', 'setprop %s %s' % (prop, shlex.quote(value))])


def get_prop(run_adb, prop):
    out = run_adb(['shell', 'getprop %s' % prop])
    return (out or '').strip()


def set_feature_overrides(run_adb, enabled, disabled):
    enabled_str = ':'.join(enabled)
    disabled_str = ':'.join(disabled)
    logging.info('Setting feature overrides: enabled=[%s] disabled=[%s]', enabled_str,
                 disabled_str)
    set_prop(run_adb, FEATURE_OVERRIDES_ENABLED_PROP, enabled_str)
    set_prop(run_adb, FEATURE_OVERRIDES_DISABLED_PROP, disabled_str)


def build_perf_command(cfg, run_tag, device, filter_args, extra_args, git_rev):
    perf_script = os.path.join(SCRIPT_DIR, 'restricted_trace_perf.py')
    cmd = [
        sys.executable,
        perf_script,
        '--cold-run',
        '--compare-frame-times',
        '--renderer',
        cfg.renderer,
        '--output-tag',
        run_tag,
        '--build-dir',
        cfg.build_dir,
        '--angle-version',
        format_angle_version(cfg, git_rev),
    ]
    if device:
        cmd += ['--device', device]
    patterns = expand_filters(filter_args)
    if patterns:
        cmd += ['--filter', ','.join(patterns)]
    cmd += list(extra_args)
    return cmd


def run_perf_command(cmd, cwd, log_path, device=''):
    logging.info('Running: %s', ' '.join(shlex.quote(c) for c in cmd))
    env = os.environ.copy()
    # Keep restricted_trace_perf.py output unbuffered so progress and thermal waits appear live.
    env['PYTHONUNBUFFERED'] = '1'
    if device:
        # android_helper.Initialize() calls adb without -s, so ANDROID_SERIAL must be set when
        # multiple devices are attached.
        env['ANDROID_SERIAL'] = device
    with open(log_path, 'w') as log_file:
        proc = subprocess.Popen(
            cmd,
            cwd=cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1)
        for line in proc.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            log_file.write(line)
        ret = proc.wait()
    if ret != 0:
        raise RuntimeError('restricted_trace_perf.py failed (exit %d); see %s' % (ret, log_path))


def run_configs(configs,
                output_tag,
                runs_dir,
                device,
                filter_args,
                extra_args,
                command_runner=run_perf_command,
                adb_runner=None):
    to_run = [cfg for cfg in configs if not cfg.frame_times_dir]
    if not to_run:
        return

    suffixes = {cfg.slug: read_libs_suffix(cfg.build_dir) for cfg in to_run}

    os.makedirs(runs_dir, exist_ok=True)
    git_rev = get_git_revision()
    run_adb = make_adb_runner(device, adb_runner)
    saved_libs_suffix = get_prop(run_adb, LIBS_SUFFIX_PROP)
    try:
        for cfg in to_run:
            suffix = suffixes[cfg.slug]
            logging.info('Setting %s=%s (from %s/args.gn)', LIBS_SUFFIX_PROP, suffix,
                         cfg.build_dir)
            set_prop(run_adb, LIBS_SUFFIX_PROP, suffix)
            set_feature_overrides(run_adb, cfg.enabled_features, cfg.disabled_features)
            run_tag = '%s.%s' % (output_tag, cfg.slug)
            cmd = build_perf_command(cfg, run_tag, device, filter_args, extra_args, git_rev)
            log_path = os.path.join(runs_dir, 'run.%s.log' % cfg.slug)
            command_runner(cmd, runs_dir, log_path, device)
    finally:
        restores = [
            (FEATURE_OVERRIDES_ENABLED_PROP, ''),
            (FEATURE_OVERRIDES_DISABLED_PROP, ''),
            (LIBS_SUFFIX_PROP, saved_libs_suffix),
        ]
        for prop, val in restores:
            try:
                logging.info('Restoring %s=%r', prop, val)
                set_prop(run_adb, prop, val)
            except Exception as e:
                logging.warning('Failed to restore %s=%r: %s', prop, val, e)


def resolve_config_runs(configs, output_tag, runs_dir, trace_filters):
    resolved = []
    for cfg in configs:
        ft_dir = cfg.frame_times_dir or os.path.join(runs_dir, 'frame_times.%s.%s' %
                                                     (output_tag, cfg.slug))
        if not os.path.isdir(ft_dir):
            raise ValueError('Frame times directory not found for %r: %s' % (cfg.label, ft_dir))
        runs = frame_times_summary.load_runs(ft_dir, trace_filters)
        renderers = sorted({r for _, r in runs})
        renderer = cfg.renderer
        if renderer is None:
            if len(renderers) != 1:
                raise ValueError('%s has frame times for %s; set renderer= on --config %s' %
                                 (ft_dir, ', '.join(renderers) or 'no renderer', cfg.label))
            renderer = renderers[0]
        loops = {t: l for (t, r), l in runs.items() if r == renderer}
        if not loops:
            raise ValueError('%s has no %s frame times for config %r' %
                             (ft_dir, renderer, cfg.label))
        results = {t: frame_times_summary.summarize_loops(l) for t, l in loops.items()}
        resolved.append(ResolvedRun(cfg, ft_dir, renderer, loops, results))
    return resolved


def format_config_spec(cfg, default_build_dir=None):
    opts = []
    # Omit the default renderer=vulkan for normal runs (parse_config defaults to vulkan), but
    # keep it explicit for dir= configs where renderer is otherwise auto-detected or needed to
    # disambiguate a directory containing both native and vulkan frame times.
    if cfg.renderer and (cfg.renderer != 'vulkan' or cfg.frame_times_dir):
        opts.append('renderer=%s' % cfg.renderer)
    if cfg.frame_times_dir:
        opts.append('dir=%s' % frame_times_summary.portable_path(cfg.frame_times_dir))
    else:
        abs_default = os.path.abspath(default_build_dir) if default_build_dir else None
        if cfg.build_dir and cfg.build_dir != abs_default:
            opts.append('build=%s' % frame_times_summary.portable_path(cfg.build_dir))
    if cfg.enabled_features:
        opts.append('enable=%s' % ':'.join(cfg.enabled_features))
    if cfg.disabled_features:
        opts.append('disable=%s' % ':'.join(cfg.disabled_features))
    if cfg.angle_version:
        opts.append('version=%s' % cfg.angle_version)
    return '%s:%s' % (cfg.label, ','.join(opts)) if opts else cfg.label


def format_repro_command(configs, output_tag, default_build_dir, filter_args, extra_args):
    # Portable, copy/pasteable command runnable from src/tests/restricted_traces/ (relative paths,
    # no --device or --output-dir).
    parts = ['vpython3', 'compare_frame_times.py']
    if default_build_dir:
        parts += ['--build-dir', frame_times_summary.portable_path(default_build_dir)]
    parts += ['--output-tag', output_tag]
    if filter_args:
        parts += ['-f'] + list(filter_args)
    parts += list(extra_args)
    for cfg in configs:
        parts += ['--config', format_config_spec(cfg, default_build_dir)]
    return ' '.join(shlex.quote(p) for p in parts)


def generate_reports(configs,
                     output_tag,
                     output_dir,
                     runs_dir,
                     trace_filters=None,
                     repro_command=None):
    os.makedirs(output_dir, exist_ok=True)
    resolved = resolve_config_runs(configs, output_tag, runs_dir, trace_filters)
    written = []
    cmd_prefix = ['Command: ' + repro_command] if repro_command else []
    include_sub_cmd = not bool(repro_command)

    def build_metadata(sources):
        return cmd_prefix + frame_times_summary.read_metadata(
            sources, include_command=include_sub_cmd)

    def output_csv(suffix):
        path = os.path.join(output_dir, '%s.%s.csv' % (output_tag, suffix))
        written.append(path)
        return path

    # Pairwise comparisons (every ordered pair i < j, compare = A / B, higher is better for B).
    for i, run_a in enumerate(resolved):
        for run_b in resolved[i + 1:]:
            traces = sorted(set(run_a.results) & set(run_b.results))
            for missing in sorted(set(run_a.results) ^ set(run_b.results)):
                logging.warning('Skipping %s in %s vs. %s: only in one of the runs', missing,
                                run_a.config.label, run_b.config.label)
            if not traces:
                logging.warning('No traces in common between %s and %s', run_a.config.label,
                                run_b.config.label)
                continue
            sources = [
                (run_a.config.label, run_a.frame_times_dir),
                (run_b.config.label, run_b.frame_times_dir),
            ]
            meta = build_metadata(sources)
            out_path = output_csv('%s_vs_%s' % (run_a.config.slug, run_b.config.slug))
            frame_times_summary.write_comparison(out_path, meta,
                                                 (run_a.config.label, run_a.results),
                                                 (run_b.config.label, run_b.results), traces)

    # Combined per-frame average interval sheet across all configs.
    all_traces = sorted(set().union(*(set(r.loops) for r in resolved)))
    all_meta = build_metadata([(r.config.label, r.frame_times_dir) for r in resolved])
    frame_times_summary.write_frames(
        output_csv('frames'), all_meta, [(r.config.label, r.loops) for r in resolved], all_traces)

    # Per-config cold vs. warm and raw all-frames sheets.
    for run in resolved:
        meta = build_metadata([(None, run.frame_times_dir)])
        frame_times_summary.write_cold_vs_warm(
            output_csv('%s.cold_vs_warm' % run.config.label), meta, run.config.label, run.results)
        frame_times_summary.write_all_frame_times(
            output_csv('%s.all_frames' % run.config.label), meta, run.frame_times_dir,
            trace_filters, run.renderer)

    return written


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        '--config',
        action='append',
        required=True,
        metavar='SPEC',
        help='Configuration to run/compare: LABEL[:renderer=native|vulkan,build=PATH,'
        'enable=F1[:F2],disable=F1[:F2],dir=PATH,version=TEXT]. Pass multiple times.')
    parser.add_argument(
        '--output-tag',
        required=True,
        help='Tag/prefix for output CSV files and the runs.<tag>/ directory.')
    parser.add_argument(
        '--output-dir',
        default='.',
        help='Directory to write comparison CSVs into (default: current directory).')
    parser.add_argument(
        '--build-dir', help='Default build directory for configs that do not specify build=.')
    parser.add_argument(
        '--device',
        default=os.environ.get('ANDROID_SERIAL', ''),
        help='Android device serial (default: ANDROID_SERIAL env var, or single attached device).')
    parser.add_argument(
        '-f',
        '--filter',
        nargs='+',
        help='Trace filter patterns, forwarded to restricted_trace_perf.py and applied to '
        'summarization.')
    parser.add_argument(
        '--summarize-only',
        action='store_true',
        help='Do not run restricted_trace_perf.py; summarize existing frame_times directories.')
    args, extra_args = parser.parse_known_args(argv)

    logging.basicConfig(level=logging.INFO)

    try:
        configs = [parse_config(spec) for spec in args.config]
        validate_configs(configs, args.build_dir, args.summarize_only)
        extra_args = check_extra_args(extra_args)
    except ValueError as e:
        parser.error(str(e))

    output_dir = os.path.abspath(args.output_dir)
    runs_dir = os.path.join(output_dir, 'runs.%s' % args.output_tag)
    # Persist the portable repro command (written into cell A1 of each CSV) under runs.<tag>/ so
    # a later --summarize-only run can reuse the original run's command instead of replacing it
    # with a --summarize-only invocation.
    cmd_file = os.path.join(runs_dir, 'command.txt')
    repro_command = format_repro_command(configs, args.output_tag, args.build_dir, args.filter,
                                         extra_args)
    if not args.summarize_only:
        os.makedirs(runs_dir, exist_ok=True)
        with open(cmd_file, 'w') as f:
            f.write(repro_command + '\n')
        run_configs(configs, args.output_tag, runs_dir, args.device, args.filter, extra_args)
    elif os.path.exists(cmd_file) and not args.build_dir and not extra_args:
        with open(cmd_file) as f:
            repro_command = f.read().strip()

    written = generate_reports(configs, args.output_tag, output_dir, runs_dir,
                               expand_filters(args.filter), repro_command)
    print('\nGenerated %d CSV files in %s:' % (len(written), output_dir))
    for path in written:
        print('  %s' % os.path.basename(path))
    return 0


if __name__ == '__main__':
    sys.exit(main())
