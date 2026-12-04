#! /usr/bin/env python3
#
# Copyright 2026 The ANGLE Project Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
'''
Unit tests for frame_times_summary.py, using synthetic --frame-times-file data.

  python3 frame_times_summary_unittest.py
'''

import contextlib
import csv
import io
import os
import tempfile
import unittest

import frame_times_summary

HEADER = 'trial,frame,begin_ms,replay_ms,frame_ms,interval_ms\n'


def frame_row(trial, frame, interval_ms):
    return '%s,%d,0.0,%.1f,%.1f,%.1f\n' % (trial, frame, interval_ms, interval_ms, interval_ms)


def write_run(path, setup_ms, cold, warm):
    # Writes a --cold-run style run: setup, then a cold and a warm pass over the same frames.
    with open(path, 'w') as f:
        f.write(HEADER)
        f.write(frame_row('setup', 0, setup_ms))
        for frame, ms in enumerate(cold, start=1):
            f.write(frame_row('0', frame, ms))
        for frame, ms in enumerate(warm, start=1):
            f.write(frame_row('1', frame, ms))


def read_rows(path):
    # The rows after the metadata block (a single quoted cell) at the top
    with open(path, newline='') as f:
        rows = list(csv.reader(f))
    if rows and len(rows[0]) == 1 and rows[0][0].startswith('"'):
        rows = rows[1:]
    return rows


def read_summary(path, key='Trace'):
    rows = read_rows(path)
    header = [h.replace('\n', ' ') for h in rows[0]]
    assert header[0] == key, header
    return {row[0]: dict(zip(header, row)) for row in rows[1:]}


class FrameTimesSummaryTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.frame_times_dir = os.path.join(self.tmp.name, 'frame_times.test')
        os.mkdir(self.frame_times_dir)

        for loop in range(2):
            write_run(
                os.path.join(self.frame_times_dir, 'trace_a.native.%d.csv' % loop), 100.0,
                [10.0, 3.0, 3.0], [2.0, 2.0, 2.0])
            write_run(
                os.path.join(self.frame_times_dir, 'trace_a.vulkan.%d.csv' % loop), 50.0,
                [40.0, 4.0, 4.0], [2.0, 2.0, 2.0])
            write_run(
                os.path.join(self.frame_times_dir, 'trace_b.native.%d.csv' % loop), 10.0,
                [1.0, 1.0], [1.0, 1.0])
            write_run(
                os.path.join(self.frame_times_dir, 'trace_b.vulkan.%d.csv' % loop), 10.0,
                [1.0, 1.0], [1.0, 1.0])

    def tearDown(self):
        self.tmp.cleanup()

    def summarize(self, trace_filters=None):
        summary = os.path.join(self.tmp.name, 'frame_summary.test.csv')
        with contextlib.redirect_stdout(io.StringIO()):
            frame_times_summary.summarize_frame_times(self.frame_times_dir, summary, trace_filters)
        return summary, read_summary(summary)

    def test_load_frame_times(self):
        setup_ms, frames = frame_times_summary.load_frame_times(
            os.path.join(self.frame_times_dir, 'trace_a.vulkan.0.csv'))
        self.assertEqual(setup_ms, 50.0)
        self.assertEqual(frames, {1: (40.0, 2.0), 2: (4.0, 2.0), 3: (4.0, 2.0)})

    def test_summary(self):
        _, rows = self.summarize()
        self.assertEqual(sorted(rows), ['trace_a', 'trace_b'])

        a = rows['trace_a']
        self.assertEqual(a['Frames'], '3')
        self.assertNotIn('Native loops', a)
        self.assertNotIn('ANGLE loops', a)
        self.assertEqual(a['Native setup (ms)'], '100.0')
        self.assertEqual(a['ANGLE setup (ms)'], '50.0')
        self.assertEqual(a['setup compare'], '200.00%')
        self.assertEqual(a['Native first frame cold (ms)'], '10.0')
        self.assertEqual(a['ANGLE first frame cold (ms)'], '40.0')
        self.assertEqual(a['first frame cold compare'], '25.00%')
        self.assertEqual(a['first frame warm compare'], '100.00%')
        self.assertEqual(a['Native remaining frames total cold (ms)'], '6.0')
        self.assertEqual(a['ANGLE remaining frames total cold (ms)'], '8.0')
        self.assertEqual(a['remaining frames total cold compare'], '75.00%')
        self.assertEqual(a['ANGLE remaining frames total warm (ms)'], '4.0')
        self.assertEqual(a['ANGLE setup variance'], '0.00%')

    def test_details(self):
        summary, _ = self.summarize()
        details = os.path.splitext(summary)[0] + '.frames.csv'
        rows = read_rows(details)
        self.assertEqual(len(rows), 1 + 3 + 2)
        self.assertEqual(rows[0], [
            'Trace',
            'Frame',
            'Native\ninterval cold\naverage\n(ms)',
            'ANGLE\ninterval cold\naverage\n(ms)',
            'Native\ninterval warm\naverage\n(ms)',
            'ANGLE\ninterval warm\naverage\n(ms)',
        ])
        self.assertEqual(rows[1], ['trace_a', '1', '10.0000', '40.0000', '2.0000', '2.0000'])

    def test_filter(self):
        _, rows = self.summarize(['trace_b'])
        self.assertEqual(list(rows), ['trace_b'])

    def test_average_and_variance(self):
        self.assertEqual(frame_times_summary.average_and_variance([1.0]), (1.0, None))
        average, variance = frame_times_summary.average_and_variance([1.0, 2.0, 3.0])
        self.assertEqual(average, 2.0)
        self.assertAlmostEqual(variance, 0.5)
        # With 5 or more loops, the high and low are dropped.
        average, _ = frame_times_summary.average_and_variance([0.0, 2.0, 2.0, 2.0, 100.0])
        self.assertEqual(average, 2.0)

    def test_cold_pass_mean_ms(self):
        mean = frame_times_summary.cold_pass_mean_ms(
            os.path.join(self.frame_times_dir, 'trace_a.native.0.csv'))
        self.assertAlmostEqual(mean, 16.0 / 3)

    def test_cold_vs_warm(self):
        summary, _ = self.summarize()
        base = os.path.splitext(summary)[0]
        rows = read_summary(base + '.ANGLE.cold_vs_warm.csv')
        a = rows['trace_a']
        self.assertNotIn('Loops', a)
        self.assertEqual(a['ANGLE setup (ms)'], '50.0')
        self.assertEqual(a['ANGLE first frame cold (ms)'], '40.0')
        self.assertEqual(a['ANGLE first frame warm (ms)'], '2.0')
        self.assertEqual(a['first frame warm/cold'], '5.00%')
        self.assertEqual(a['ANGLE remaining frames total cold (ms)'], '8.0')
        self.assertEqual(a['ANGLE remaining frames total warm (ms)'], '4.0')
        self.assertEqual(a['remaining frames total warm/cold'], '50.00%')
        native = read_summary(base + '.Native.cold_vs_warm.csv')
        self.assertEqual(native['trace_a']['first frame warm/cold'], '20.00%')

    def test_all_frames(self):
        summary, _ = self.summarize()
        base = os.path.splitext(summary)[0]
        rows = read_rows(base + '.Native.all_frames.csv')
        self.assertEqual(rows[0], [
            'trace', 'loop', 'pass', 'trial', 'frame', 'begin_ms', 'replay_ms', 'frame_ms',
            'interval_ms'
        ])
        # 2 traces x 2 loops, each with a setup row and a cold and warm pass.
        self.assertEqual(len(rows) - 1, 2 * (1 + 3 + 3) + 2 * (1 + 2 + 2))
        self.assertEqual(rows[1][:5], ['trace_a', '1', 'setup', 'setup', '0'])
        self.assertEqual(rows[2][:5], ['trace_a', '1', 'cold', '1', '1'])
        self.assertEqual(rows[5][:5], ['trace_a', '1', 'warm', '2', '1'])
        self.assertEqual(rows[2][-1], '10.0')
        self.assertTrue(os.path.exists(base + '.ANGLE.all_frames.csv'))

    def test_all_frames_renderer_filter(self):
        out = os.path.join(self.tmp.name, 'vulkan_only.csv')
        with contextlib.redirect_stdout(io.StringIO()):
            frame_times_summary.write_all_frame_times(
                out, [], self.frame_times_dir, renderer='vulkan')
        rows = read_rows(out)
        self.assertNotIn('renderer', rows[0])
        self.assertEqual(len(rows) - 1, 2 * (1 + 3 + 3) + 2 * (1 + 2 + 2))
        # First frame of trace_a is 40.0 on vulkan (10.0 on native)
        self.assertEqual(rows[2][-1], '40.0')

    def test_metadata_portable_command(self):
        raw_path = os.path.join(self.tmp.name, 'raw_data.test.csv')
        build_dir = os.path.join(frame_times_summary.ANGLE_ROOT_DIR, 'out', 'AndroidTest')
        with open(raw_path, 'w') as f:
            f.write('"""Android: test/dev\n')
            f.write('ANGLE: abcdef\n')
            f.write('Source: raw_data.test.csv\n')
            f.write('Args: --cold-run --build-dir %s --device SERIAL1 '
                    '--angle-version abcdef (GPL) --loop-count 5"""\n' % build_dir)
        meta = frame_times_summary.read_metadata([(None, self.frame_times_dir)])
        self.assertEqual(
            meta[-1], 'Command: vpython3 restricted_trace_perf.py --cold-run '
            '--build-dir ../../../out/AndroidTest --loop-count 5')

    def test_metadata_native_no_angle_prefix(self):
        raw_path = os.path.join(self.tmp.name, 'raw_data.test.csv')
        with open(raw_path, 'w') as f:
            f.write('"""Android: test/dev\n')
            f.write('ANGLE: Native driver (trace replay app built from abcdef)\n')
            f.write('Source: raw_data.test.csv\n')
            f.write('Args: --cold-run --renderer native"""\n')
        meta = frame_times_summary.read_metadata([(None, self.frame_times_dir)],
                                                 include_command=False)
        self.assertEqual(meta[1], 'Native driver (trace replay app built from abcdef)')
        self.assertEqual(meta[2], 'Source: raw_data.test.csv')

    def test_single_renderer_run(self):
        # A run with only one renderer has no native vs. ANGLE summary, but has the rest.
        for name in os.listdir(self.frame_times_dir):
            if '.vulkan.' in name:
                os.remove(os.path.join(self.frame_times_dir, name))
        summary = os.path.join(self.tmp.name, 'frame_summary.test.csv')
        with contextlib.redirect_stdout(io.StringIO()):
            frame_times_summary.summarize_frame_times(self.frame_times_dir, summary)
        base = os.path.splitext(summary)[0]
        self.assertFalse(os.path.exists(summary))
        self.assertFalse(os.path.exists(base + '.frames.csv'))
        self.assertTrue(os.path.exists(base + '.Native.cold_vs_warm.csv'))
        self.assertFalse(os.path.exists(base + '.ANGLE.cold_vs_warm.csv'))
        self.assertTrue(os.path.exists(base + '.Native.all_frames.csv'))
        self.assertFalse(os.path.exists(base + '.ANGLE.all_frames.csv'))

    def test_default_summary_name(self):
        self.assertEqual(
            frame_times_summary.default_summary_name(os.path.join('a', 'frame_times.tag')),
            os.path.join('a', 'frame_summary.tag.csv'))


if __name__ == '__main__':
    unittest.main()
