#! /usr/bin/env python3
#
# Copyright 2026 The ANGLE Project Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
'''
Summarizes per-frame times collected with:

  restricted_trace_perf.py --cold-run --compare-frame-times --output-tag <tag> ...

which saves frame_times.<tag>/<trace>.<renderer>.<loop>.csv (written by the trace tests'
--frame-times-file) and calls this script when it's done.  It can also be run directly on an
existing frame_times directory:

  python3 frame_times_summary.py frame_times.<tag> [frame_summary.<tag>.csv] [-f <trace>...]

which writes, next to the summary CSV:

  frame_summary.<tag>.csv                     native vs. ANGLE, if the run has both
  frame_summary.<tag>.frames.csv              every frame (average interval across loops), if both
  frame_summary.<tag>.<Native|ANGLE>.cold_vs_warm.csv
                                              cold vs. warm, for each renderer in the run
  frame_summary.<tag>.<Native|ANGLE>.all_frames.csv
                                              every row of every loop's frame times file

To run and compare multiple configurations (e.g. different builds or ANGLE feature overrides),
see compare_frame_times.py.
'''

import argparse
import csv
import fnmatch
import logging
import os
import shlex
import statistics
import sys

from collections import defaultdict

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ANGLE_ROOT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, '..', '..', '..'))

# Each run replays the trace at least twice in the same process.  The first pass through each frame
# is "cold" (e.g. with --cold-run, the blob cache starts empty), and later passes are "warm" (their
# median is used if there are several).  For each run, the following wall times are measured using
# interval_ms (end of previous frame to end of this frame, which includes swap):
#
#   setup                        the trace's setup (loading resources, linking programs), which runs
#                                once before the first frame
#   first frame cold / warm      the first frame, the first draws with every program linked during
#                                setup
#   remaining frames total       the sum of all the other frames
#   cold / warm
#
# As in restricted_trace_perf.py's summary, each is averaged across loops (dropping the high and
# low) and reported with its variance (stdev / mean) to show whether it is within the noise.
#
# Comparisons of two sets of runs (native vs. ANGLE, or A vs. B) have compare columns of A / B, so
# higher is better for B.  Cold vs. warm summaries have compare columns of warm / cold, so higher
# is better for the cold pass (100% means the cold pass is as fast as the warm one).  Setup only
# runs once, before the cold pass, so it has no warm counterpart.  Note that clocks may differ
# between the cold and warm passes; lock them if that becomes a concern.

FRAME_TIMES_METRIC = 'interval_ms'
FRAME_TIMES_RENDERERS = {'native': 'Native', 'vulkan': 'ANGLE'}
FRAME_TIMES_MEASURES = [
    ('setup', 'setup'),
    ('first_cold', 'first frame\ncold'),
    ('first_warm', 'first frame\nwarm'),
    ('remaining_cold', 'remaining\nframes\ntotal cold'),
    ('remaining_warm', 'remaining\nframes\ntotal warm'),
]
# (cold measure, warm measure, label) for the cold vs. warm summaries
COLD_VS_WARM_MEASURES = [
    ('first_cold', 'first_warm', 'first frame'),
    ('remaining_cold', 'remaining_warm', 'remaining\nframes\ntotal'),
]


def load_frame_times(path):
    # Returns (setup_ms, {frame: (cold, warm)}) for interval_ms, where cold is the first occurrence
    # of each frame and warm is the median of its later occurrences.  setup_ms is None if missing.
    setup_ms = None
    first = {}
    later = defaultdict(list)
    with open(path) as f:
        for row in csv.DictReader(f):
            if row['trial'] == 'setup':
                setup_ms = float(row['replay_ms'])
                continue
            frame = int(row['frame'])
            value = float(row[FRAME_TIMES_METRIC])
            if frame in first:
                later[frame].append(value)
            else:
                first[frame] = value
    return setup_ms, {
        frame: (first[frame], statistics.median(values)) for frame, values in later.items()
    }


def summarize_run(setup_ms, frames):
    # The measures of one run, from {frame: (cold, warm)}
    first = min(frames)
    remaining = [times for frame, times in frames.items() if frame != first]
    return {
        'setup': setup_ms,
        'first_cold': frames[first][0],
        'first_warm': frames[first][1],
        'remaining_cold': sum(cold for cold, _ in remaining),
        'remaining_warm': sum(warm for _, warm in remaining),
    }


def average_and_variance(values):
    # Like drop_high_low_and_average in restricted_trace_perf.py, but only drops the high and low
    # with at least 5 loops, so that 3 loops still have a variance
    values = sorted(v for v in values if v is not None)
    if not values:
        return None, None
    if len(values) >= 5:
        values = values[1:-1]
    average = statistics.mean(values)
    # Undefined (reported blank) with a single loop
    variance = None
    if len(values) >= 2:
        variance = statistics.stdev(values) / abs(average) if average != 0 else 0
    return average, variance


def find_raw_data_for_frame_times(frame_times_dir):
    # frame_times.<tag> sits next to raw_data.<tag>.csv
    name = os.path.basename(os.path.normpath(frame_times_dir))
    if not name.startswith('frame_times.'):
        return None
    path = os.path.join(
        os.path.dirname(os.path.normpath(frame_times_dir)),
        'raw_data.%s.csv' % name[len('frame_times.'):])
    return path if os.path.exists(path) else None


def print_frame_times_table(header, rows):
    # Headers may span multiple lines, as in the summary spreadsheets
    header_lines = [h.split('\n') for h in header]
    height = max(len(lines) for lines in header_lines)
    header_lines = [[''] * (height - len(lines)) + lines for lines in header_lines]
    widths = [
        max([len(line)
             for line in lines] + [len(str(row[i]))
                                   for row in rows])
        for i, lines in enumerate(header_lines)
    ]
    fmt = '  '.join('{:>%d}' % w for w in widths)
    for i in range(height):
        print(fmt.format(*[lines[i] for lines in header_lines]))
    print(fmt.format(*['-' * w for w in widths]))
    for row in rows:
        print(fmt.format(*row))
    print()


def percent(x):
    return '%.2f%%' % (x * 100)


def fmt_ms(value):
    return '' if value is None else '%.1f' % value


def fmt_variance(value):
    return '' if value is None else percent(value)


def fmt_ms_with_variance(avg, variance):
    ms = fmt_ms(avg)
    var = fmt_variance(variance)
    return '%s (%s)' % (ms, var) if var else ms


def measure_headers(prefix, measure_label):
    return [
        '%s\n%s\n(ms)' % (prefix, measure_label),
        '%s\n%s\nvariance' % (prefix, measure_label),
    ]


def fmt_measure(stat):
    return [fmt_ms(stat[0]), fmt_variance(stat[1])]


def fmt_ratio(numerator, denominator):
    if numerator is None or not denominator:
        return ''
    return percent(numerator / denominator)


def parse_frame_times_name(name):
    # <trace>.<renderer>.<loop>.csv -> (trace, renderer, loop), or None
    parts = name[:-len('.csv')].rsplit('.', 2) if name.endswith('.csv') else []
    if len(parts) != 3 or not parts[2].isdigit():
        return None
    return parts[0], parts[1], int(parts[2])


def list_frame_times_files(frame_times_dir, trace_filters=None, renderer=None):
    # [(trace, renderer, loop, filename)], sorted
    if not os.path.isdir(frame_times_dir):
        return []
    files = []
    for name in os.listdir(frame_times_dir):
        parsed = parse_frame_times_name(name)
        if not parsed:
            continue
        if renderer and parsed[1] != renderer:
            continue
        if trace_filters and not any(fnmatch.fnmatch(parsed[0], f) for f in trace_filters):
            continue
        files.append(parsed + (name,))
    return sorted(files)


def load_runs(frame_times_dir, trace_filters=None, renderer=None):
    # {(trace, renderer): [(setup_ms, {frame: (cold, warm)}), ...]}, one entry per loop
    runs = defaultdict(list)
    for trace, r, _, name in list_frame_times_files(frame_times_dir, trace_filters, renderer):
        setup_ms, frames = load_frame_times(os.path.join(frame_times_dir, name))
        if not frames:
            logging.warning('Skipping %s: no frame was replayed more than once', name)
            continue
        runs[(trace, r)].append((setup_ms, frames))
    return runs


def summarize_loops(loops):
    # The measures of a trace, averaged across loops: {measure: (average, variance)}, plus the
    # number of frames
    per_run = [summarize_run(setup_ms, frames) for setup_ms, frames in loops]
    result = {
        measure: average_and_variance([r[measure] for r in per_run])
        for measure, _ in FRAME_TIMES_MEASURES
    }
    result['frames'] = len(loops[0][1])
    return result


def per_frame_averages(loops):
    # {frame: (cold, warm)}, each averaged across loops (dropping high/low for >= 5 loops),
    # for frames in every loop
    frames = set.intersection(*[set(run) for _, run in loops])
    return {
        frame: (average_and_variance([run[frame][0] for _, run in loops])[0],
                average_and_variance([run[frame][1] for _, run in loops])[0]) for frame in frames
    }


def portable_path(path, base_dir=SCRIPT_DIR):
    # Converts paths inside the ANGLE checkout to a relative path from base_dir (typically
    # src/tests/restricted_traces, e.g. ../../../out/AndroidPerformance), and drops personal
    # home-directory prefixes from paths outside the checkout.
    if not path:
        return path
    abs_path = os.path.abspath(path)
    try:
        in_repo = os.path.commonpath([abs_path, ANGLE_ROOT_DIR]) == ANGLE_ROOT_DIR
    except ValueError:
        in_repo = False
    if in_repo:
        return os.path.relpath(abs_path, base_dir)
    home = os.path.expanduser('~')
    if abs_path == home or abs_path.startswith(home + os.sep):
        return os.path.basename(abs_path)
    return path


def format_perf_command_from_args(args_str):
    # Turns raw_data's "Args: ..." string into a portable copy/pasteable command, with relative
    # paths and without machine-specific --device or redundant --angle-version arguments.
    tokens = args_str.split()
    out = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok == '--device':
            i += 2
            continue
        if tok.startswith('--device='):
            i += 1
            continue
        if tok == '--angle-version' or tok.startswith('--angle-version='):
            # raw_data's Args line joins argv with spaces without quoting, so a multi-word
            # --angle-version value spans multiple tokens until the next flag.
            i += 1
            while i < len(tokens) and not tokens[i].startswith('-'):
                i += 1
            continue
        if tok == '--build-dir' and i + 1 < len(tokens):
            out += ['--build-dir', shlex.quote(portable_path(tokens[i + 1]))]
            i += 2
            continue
        if tok.startswith('--build-dir='):
            val = tok.split('=', 1)[1]
            out.append('--build-dir=' + shlex.quote(portable_path(val)))
            i += 1
            continue
        out.append(shlex.quote(tok))
        i += 1
    return 'vpython3 restricted_trace_perf.py' + (' ' + ' '.join(out) if out else '')


def read_metadata(sources, include_command=True):
    # The header of raw_data.<tag>.csv (device, ANGLE version, source and optionally command) for
    # each (label, frame_times_dir) in sources.  Lines are prefixed with the label if there are
    # several sources.
    lines = []
    for label, frame_times_dir in sources:
        raw_data = find_raw_data_for_frame_times(frame_times_dir)
        if not raw_data:
            source_lines = ['Source: %s' % os.path.basename(os.path.normpath(frame_times_dir))]
        else:
            with open(raw_data) as f:
                source_lines = [f.readline().strip().strip('"') for _ in range(4)]
            if len(source_lines) > 1 and source_lines[1].startswith('ANGLE: Native driver'):
                source_lines[1] = source_lines[1][len('ANGLE: '):]
            source_lines[2] = 'Source: ' + os.path.basename(raw_data)
            if len(source_lines) > 3 and source_lines[3].startswith('Args:'):
                if include_command:
                    args_str = source_lines[3][len('Args:'):].strip()
                    source_lines[3] = 'Command: ' + format_perf_command_from_args(args_str)
                else:
                    source_lines = source_lines[:3]
        prefix = '%s: ' % label if len(sources) > 1 else ''
        lines += [prefix + line for line in source_lines if line]
    return lines


def write_metadata_header(f, metadata):
    if metadata:
        f.write('"""' + '\n'.join(metadata) + '"""\n')


def write_csv(path, metadata, header, rows):
    with open(path, 'w', newline='') as f:
        write_metadata_header(f, metadata)
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def print_comparison_table(a_label, a_results, b_label, b_results, traces):
    print(
        '\nFrame times (wall time, ms), averaged across loops with the variance in parentheses.  '
        'compare = %s / %s, higher is better for %s.\n' % (a_label, b_label, b_label))
    header = ['Trace', 'Frames']
    for _, label in FRAME_TIMES_MEASURES:
        header += ['%s\n%s' % (a_label, label), '%s\n%s' % (b_label, label), '%s\ncompare' % label]
    rows = []
    for t in traces:
        ra, rb = a_results[t], b_results[t]
        row = [t, rb['frames']]
        for measure, _ in FRAME_TIMES_MEASURES:
            row += [
                fmt_ms_with_variance(*ra[measure]),
                fmt_ms_with_variance(*rb[measure]),
                fmt_ratio(ra[measure][0], rb[measure][0]),
            ]
        rows.append(row)
    print_frame_times_table(header, rows)


def write_comparison(path, metadata, a, b, traces):
    # Compares two sets of runs, a and b, each (label, {trace: summarize_loops() result}).
    # compare = a / b, so higher is better for b.  Prints a condensed version, and writes the CSV
    # if path is set.
    (a_label, a_results), (b_label, b_results) = a, b
    header = ['Trace', 'Frames']
    for _, label in FRAME_TIMES_MEASURES:
        header += measure_headers(a_label, label) + measure_headers(b_label, label)
        header.append('%s\ncompare' % label)

    rows = []
    for t in traces:
        ra, rb = a_results[t], b_results[t]
        row = [t, rb['frames']]
        for measure, _ in FRAME_TIMES_MEASURES:
            row += fmt_measure(ra[measure]) + fmt_measure(rb[measure])
            row.append(fmt_ratio(ra[measure][0], rb[measure][0]))
        rows.append(row)

    print_comparison_table(a_label, a_results, b_label, b_results, traces)

    if path:
        write_csv(path, metadata, header, rows)
        print('Frame times comparison written to %s' % path)


def write_frames(path, metadata, inputs, traces):
    # Every frame of each trace, average interval_ms across loops, for each (label, {trace: loops})
    # in inputs.  Traces missing from one input leave those columns blank.
    averages = [{
        t: per_frame_averages(loops[t]) for t in traces if t in loops
    } for _, loops in inputs]
    header = ['Trace', 'Frame'] + [
        '%s\ninterval %s\naverage\n(ms)' % (label, kind)
        for kind in ('cold', 'warm')
        for label, _ in inputs
    ]
    rows = []
    for t in traces:
        frame_sets = [set(m[t]) for m in averages if t in m]
        if not frame_sets:
            continue
        frames = sorted(set.union(*frame_sets))
        for frame in frames:
            row = [t, frame]
            for kind_idx in (0, 1):
                for m in averages:
                    val = m.get(t, {}).get(frame)
                    row.append('%.4f' % val[kind_idx] if val is not None else '')
            rows.append(row)
    write_csv(path, metadata, header, rows)
    print('Per-frame times written to %s' % path)


def write_cold_vs_warm(path, metadata, label, results):
    # Cold vs. warm for one set of runs, (label, {trace: summarize_loops() result}).
    # warm/cold columns are higher is better for the cold pass.
    header = ['Trace', 'Frames'] + measure_headers(label, 'setup')
    labels = dict(FRAME_TIMES_MEASURES)
    for cold, warm, ratio_label in COLD_VS_WARM_MEASURES:
        header += measure_headers(label, labels[cold]) + measure_headers(label, labels[warm])
        header.append('%s\nwarm/cold' % ratio_label)

    rows = []
    for t in sorted(results):
        r = results[t]
        row = [t, r['frames']] + fmt_measure(r['setup'])
        for cold, warm, _ in COLD_VS_WARM_MEASURES:
            row += fmt_measure(r[cold]) + fmt_measure(r[warm])
            row.append(fmt_ratio(r[warm][0], r[cold][0]))
        rows.append(row)
    write_csv(path, metadata, header, rows)
    print('Cold vs. warm summary written to %s' % path)


def write_all_frame_times(path, metadata, frame_times_dir, trace_filters=None, renderer=None):
    # Concatenates every loop's frame times file into one CSV, with the trace, 1-based loop, pass
    # (setup, cold for the first trial, warm for later ones) and 1-based trial number.
    columns = None
    with open(path, 'w', newline='') as out:
        write_metadata_header(out, metadata)
        writer = csv.writer(out)
        for trace, _, loop, name in list_frame_times_files(frame_times_dir, trace_filters,
                                                           renderer):
            with open(os.path.join(frame_times_dir, name), newline='') as f:
                reader = csv.DictReader(f)
                if columns is None:
                    columns = reader.fieldnames
                    writer.writerow(['trace', 'loop', 'pass'] + columns)
                elif reader.fieldnames != columns:
                    logging.warning('Skipping %s: unexpected columns %s', name, reader.fieldnames)
                    continue
                for row in reader:
                    trial = row['trial']
                    kind = 'setup' if trial == 'setup' else ('cold' if trial == '0' else 'warm')
                    values = [
                        (str(int(row[c]) + 1) if c == 'trial' and row[c].isdigit() else row[c])
                        for c in columns
                    ]
                    writer.writerow([trace, loop + 1, kind] + values)
    print('All frame times written to %s' % path)


def summarize_frame_times(frame_times_dir, summary_filename, trace_filters=None):
    # Summarizes one run (one frame_times directory).  Prints native vs. ANGLE if the run has both,
    # and if summary_filename is set, writes the files listed at the top of this script.
    runs = load_runs(frame_times_dir, trace_filters)
    if not runs:
        logging.warning('No frame times in %s', frame_times_dir)
        return

    results = {key: summarize_loops(loops) for key, loops in runs.items()}
    by_renderer = {}
    for (trace, renderer), result in results.items():
        by_renderer.setdefault(renderer, {})[trace] = result

    native, angle = 'native', 'vulkan'
    names = FRAME_TIMES_RENDERERS
    traces = sorted(set(by_renderer.get(native, {})) & set(by_renderer.get(angle, {})))
    metadata = read_metadata([(None, frame_times_dir)])
    base = os.path.splitext(summary_filename)[0] if summary_filename else None

    if traces:
        write_comparison(summary_filename, metadata, (names[native], by_renderer[native]),
                         (names[angle], by_renderer[angle]), traces)
        if base:
            write_frames(base + '.frames.csv', metadata, [(names[r], {
                t: runs[(t, r)] for t in traces
            }) for r in (native, angle)], traces)
    else:
        logging.info('No traces with both native and vulkan frame times in %s', frame_times_dir)

    if not base:
        return
    for renderer, renderer_results in sorted(by_renderer.items()):
        label = names.get(renderer, renderer)
        write_cold_vs_warm('%s.%s.cold_vs_warm.csv' % (base, label), metadata, label,
                           renderer_results)
        write_all_frame_times('%s.%s.all_frames.csv' % (base, label), metadata, frame_times_dir,
                              trace_filters, renderer)


def cold_pass_mean_ms(frame_times_path):
    # Mean interval_ms of the first trial (the cold pass with --cold-run), excluding setup
    with open(frame_times_path) as f:
        rows = [r for r in csv.DictReader(f) if r['trial'] == '0']
    if not rows:
        return None
    return sum(float(r['interval_ms']) for r in rows) / len(rows)


def default_summary_name(frame_times_dir):
    # frame_times.<tag> -> frame_summary.<tag>.csv, next to the directory
    path = os.path.normpath(frame_times_dir)
    name = os.path.basename(path)
    tag = name[len('frame_times'):] if name.startswith('frame_times') else '.' + name
    return os.path.join(os.path.dirname(path), 'frame_summary%s.csv' % tag)


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('frame_times_dir', help='frame_times.<tag> directory')
    parser.add_argument(
        'summary',
        nargs='?',
        help='Summary CSV to write.  Defaults to frame_summary.<tag>.csv next to the directory.')
    parser.add_argument(
        '-f',
        '--filter',
        nargs='+',
        help='Only summarize traces matching any of these patterns, e.g. -f ace_racer "asphalt*"')
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    summarize_frame_times(args.frame_times_dir, args.summary or
                          default_summary_name(args.frame_times_dir), args.filter)
    return 0


if __name__ == '__main__':
    sys.exit(main())
