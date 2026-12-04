#! /usr/bin/env python3
#
# Copyright 2026 The ANGLE Project Authors. All rights reserved.
# Use of this source code is governed by a BSD-style license that can be
# found in the LICENSE file.
#
'''
Unit tests for compare_frame_times.py, using synthetic --frame-times-file data.

  python3 compare_frame_times_unittest.py
'''

import contextlib
import csv
import io
import os
import tempfile
import unittest

import compare_frame_times
from frame_times_summary_unittest import read_rows, read_summary, write_run


class CompareFrameTimesTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def make_dir(self, name, specs):
        # specs: [(trace, renderer, loops, setup_ms, cold, warm)]
        ft_dir = os.path.join(self.tmp.name, name)
        os.mkdir(ft_dir)
        for trace, renderer, loops, setup_ms, cold, warm in specs:
            for loop in range(loops):
                write_run(
                    os.path.join(ft_dir, '%s.%s.%d.csv' % (trace, renderer, loop)), setup_ms, cold,
                    warm)
        return ft_dir

    def test_parse_config(self):
        cfg = compare_frame_times.parse_config('GPL')
        self.assertEqual(cfg.label, 'GPL')
        self.assertEqual(cfg.slug, 'gpl')
        self.assertEqual(cfg.renderer, 'vulkan')
        self.assertEqual(cfg.enabled_features, [])
        self.assertEqual(cfg.disabled_features, [])

        cfg = compare_frame_times.parse_config(
            'NoGPL:renderer=vulkan,disable=featA:featB+featC,enable=featD,build=/tmp/out')
        self.assertEqual(cfg.slug, 'nogpl')
        self.assertEqual(cfg.disabled_features, ['featA', 'featB', 'featC'])
        self.assertEqual(cfg.enabled_features, ['featD'])
        self.assertEqual(cfg.build_dir, os.path.abspath('/tmp/out'))

        cfg = compare_frame_times.parse_config('Native:dir=/tmp/ft')
        self.assertIsNone(cfg.renderer)
        self.assertEqual(cfg.frame_times_dir, os.path.abspath('/tmp/ft'))

        for bad in [
                '',
                ':renderer=native',
                'A:bogus=1',
                'A:renderer=gl',
                'A:noequals',
                'A:dir=/tmp/x,disable=foo',
                'A:dir=/tmp/x,build=/tmp/b',
        ]:
            with self.assertRaises(ValueError, msg=bad):
                compare_frame_times.parse_config(bad)

    def test_validate_configs(self):
        c1 = compare_frame_times.parse_config('NoGPL')
        c2 = compare_frame_times.parse_config('nogpl')
        with self.assertRaises(ValueError):
            compare_frame_times.validate_configs([c1, c2], '/tmp/b', False)
        with self.assertRaises(ValueError):
            compare_frame_times.validate_configs([c1], None, False)
        compare_frame_times.validate_configs([c1], None, True)

    def test_check_extra_args(self):
        for bad in [
            ['--renderer', 'vulkan'],
            ['--output-tag=foo'],
            ['--angle-version', 'abc'],
            ['--angle-version=abc'],
            ['--summarize-only'],
            ['--summarize-frame-times-only'],
        ]:
            with self.assertRaises(ValueError, msg=bad):
                compare_frame_times.check_extra_args(bad)
        self.assertEqual(
            compare_frame_times.check_extra_args(['--cold-run', '--loop-count', '5']),
            ['--loop-count', '5'])

    def test_three_way_report(self):
        # Native skips trace_b (e.g. missing extension), while NoGPL and GPL have both traces.
        native_dir = self.make_dir('frame_times.native', [
            ('trace_a', 'native', 2, 100.0, [10.0, 2.0, 2.0], [2.0, 2.0, 2.0]),
        ])
        nogpl_dir = self.make_dir('frame_times.nogpl', [
            ('trace_a', 'vulkan', 2, 50.0, [40.0, 4.0, 4.0], [2.0, 2.0, 2.0]),
            ('trace_b', 'vulkan', 2, 20.0, [20.0, 2.0], [2.0, 2.0]),
        ])
        gpl_dir = self.make_dir('frame_times.gpl', [
            ('trace_a', 'vulkan', 3, 60.0, [20.0, 2.0, 2.0], [2.0, 2.0, 2.0]),
            ('trace_b', 'vulkan', 3, 25.0, [10.0, 2.0], [2.0, 2.0]),
        ])

        out_dir = os.path.join(self.tmp.name, 'out')
        with contextlib.redirect_stdout(io.StringIO()):
            rc = compare_frame_times.main([
                '--output-tag',
                'pixel8',
                '--output-dir',
                out_dir,
                '--config',
                'Native:dir=%s' % native_dir,
                '--config',
                'NoGPL:dir=%s' % nogpl_dir,
                '--config',
                'GPL:dir=%s' % gpl_dir,
            ])
        self.assertEqual(rc, 0)

        # Pairwise comparison sheets (3 pairs)
        nv_gpl = read_summary(os.path.join(out_dir, 'pixel8.native_vs_gpl.csv'))
        self.assertEqual(list(nv_gpl), ['trace_a'])
        self.assertNotIn('Native loops', nv_gpl['trace_a'])
        self.assertNotIn('GPL loops', nv_gpl['trace_a'])
        self.assertEqual(nv_gpl['trace_a']['first frame cold compare'], '50.00%')
        self.assertEqual(nv_gpl['trace_a']['remaining frames total warm compare'], '100.00%')

        ng_gpl = read_summary(os.path.join(out_dir, 'pixel8.nogpl_vs_gpl.csv'))
        self.assertEqual(sorted(ng_gpl), ['trace_a', 'trace_b'])
        self.assertEqual(ng_gpl['trace_a']['first frame cold compare'], '200.00%')
        self.assertEqual(ng_gpl['trace_b']['first frame cold compare'], '200.00%')

        self.assertTrue(os.path.exists(os.path.join(out_dir, 'pixel8.native_vs_nogpl.csv')))

        # Combined per-frame sheet (all 3 configs; trace_b has blank Native cells)
        frames = read_rows(os.path.join(out_dir, 'pixel8.frames.csv'))
        self.assertEqual(frames[0], [
            'Trace',
            'Frame',
            'Native\ninterval cold\naverage\n(ms)',
            'NoGPL\ninterval cold\naverage\n(ms)',
            'GPL\ninterval cold\naverage\n(ms)',
            'Native\ninterval warm\naverage\n(ms)',
            'NoGPL\ninterval warm\naverage\n(ms)',
            'GPL\ninterval warm\naverage\n(ms)',
        ])
        self.assertEqual(
            frames[1],
            ['trace_a', '1', '10.0000', '40.0000', '20.0000', '2.0000', '2.0000', '2.0000'])
        trace_b_f1 = [r for r in frames[1:] if r[0] == 'trace_b' and r[1] == '1'][0]
        self.assertEqual(trace_b_f1,
                         ['trace_b', '1', '', '20.0000', '10.0000', '', '2.0000', '2.0000'])

        # Cold vs. warm and all_frames per config
        gpl_cw = read_summary(os.path.join(out_dir, 'pixel8.GPL.cold_vs_warm.csv'))
        self.assertEqual(sorted(gpl_cw), ['trace_a', 'trace_b'])
        self.assertEqual(gpl_cw['trace_a']['first frame warm/cold'], '10.00%')

        gpl_raw = read_rows(os.path.join(out_dir, 'pixel8.GPL.all_frames.csv'))
        self.assertNotIn('renderer', gpl_raw[0])
        # 3 loops x (trace_a: 1+3+3, trace_b: 1+2+2)
        self.assertEqual(len(gpl_raw) - 1, 3 * (7 + 5))

        # Cell zero includes only the copy/pasteable compare_frame_times.py command (not sub-commands)
        with open(os.path.join(out_dir, 'pixel8.nogpl_vs_gpl.csv')) as f:
            cell0 = next(csv.reader(f))[0]
        self.assertIn('Command: vpython3 compare_frame_times.py', cell0)
        self.assertEqual(cell0.count('Command:'), 1)
        self.assertNotIn('--output-dir', cell0)
        self.assertNotIn('--device', cell0)

    def test_ambiguous_dir_requires_renderer(self):
        both_dir = self.make_dir('frame_times.both', [
            ('trace_a', 'native', 1, 10.0, [5.0, 2.0], [2.0, 2.0]),
            ('trace_a', 'vulkan', 1, 10.0, [5.0, 2.0], [2.0, 2.0]),
        ])
        cfg = compare_frame_times.parse_config('A:dir=%s' % both_dir)
        with self.assertRaises(ValueError):
            compare_frame_times.resolve_config_runs([cfg], 't', self.tmp.name, None)

        # Selecting renderer=vulkan succeeds and all_frames filters to vulkan only
        cfg_vk = compare_frame_times.parse_config('A:dir=%s,renderer=vulkan' % both_dir)
        out_dir = os.path.join(self.tmp.name, 'out_vk')
        with contextlib.redirect_stdout(io.StringIO()):
            compare_frame_times.generate_reports([cfg_vk], 't', out_dir, self.tmp.name)
        raw = read_rows(os.path.join(out_dir, 't.A.all_frames.csv'))
        self.assertNotIn('renderer', raw[0])
        self.assertEqual(len(raw) - 1, 1 + 2 + 2)

    def test_format_repro_command_uses_relative_paths(self):
        build_dir = os.path.join(compare_frame_times.frame_times_summary.ANGLE_ROOT_DIR, 'out',
                                 'AndroidGPL')
        configs = [
            compare_frame_times.parse_config('Native:renderer=native'),
            compare_frame_times.parse_config('NoGPL:disable=supportsGraphicsPipelineLibrary'),
            compare_frame_times.parse_config('GPL'),
        ]
        compare_frame_times.validate_configs(configs, build_dir, False)
        cmd = compare_frame_times.format_repro_command(configs, 'pixel8', build_dir, ['ace_racer'],
                                                       ['--loop-count', '5'])
        self.assertEqual(
            cmd, 'vpython3 compare_frame_times.py --build-dir ../../../out/AndroidGPL '
            '--output-tag pixel8 -f ace_racer --loop-count 5 '
            '--config Native:renderer=native '
            '--config NoGPL:disable=supportsGraphicsPipelineLibrary --config GPL')

    def test_run_configs_overrides_and_cleanup(self):
        adb_calls = []
        perf_calls = []

        def fake_adb(args):
            adb_calls.append(args)

        def fake_run(cmd, cwd, log_path, device):
            perf_calls.append((cmd, cwd, device))
            # Simulate a failure on the second config (NoGPL) to verify cleanup still runs.
            if any('nogpl' in arg for arg in cmd):
                raise RuntimeError('boom')

        build_dir = os.path.join(self.tmp.name, 'build')
        os.mkdir(build_dir)
        with open(os.path.join(build_dir, 'args.gn'), 'w') as f:
            f.write('angle_libs_suffix = "_sideload"\n')

        configs = [
            compare_frame_times.parse_config('GPL:enable=foo'),
            compare_frame_times.parse_config('NoGPL:disable=bar'),
        ]
        compare_frame_times.validate_configs(configs, build_dir, False)
        runs_dir = os.path.join(self.tmp.name, 'runs')

        with self.assertRaises(RuntimeError):
            compare_frame_times.run_configs(
                configs,
                'tag',
                runs_dir,
                'SERIAL1', ['ace_racer', 'sonic_the_hedgehog'], ['--loop-count', '3'],
                command_runner=fake_run,
                adb_runner=fake_adb)

        # First config ran with --cold-run, --compare-frame-times, --device, comma-joined --filter
        cmd0, cwd0, dev0 = perf_calls[0]
        self.assertEqual(cwd0, runs_dir)
        self.assertEqual(dev0, 'SERIAL1')
        self.assertIn('--cold-run', cmd0)
        self.assertIn('--compare-frame-times', cmd0)
        self.assertIn('--device', cmd0)
        self.assertIn('SERIAL1', cmd0)
        self.assertEqual(cmd0[cmd0.index('--filter') + 1], 'ace_racer,sonic_the_hedgehog')
        self.assertIn('--loop-count', cmd0)

        # libs.suffix was saved, set to sideload, and restored; feature overrides set & cleared
        self.assertIn(['-s', 'SERIAL1', 'shell', 'getprop debug.angle.libs.suffix'], adb_calls)
        self.assertIn(['-s', 'SERIAL1', 'shell', 'setprop debug.angle.libs.suffix sideload'],
                      adb_calls)
        self.assertIn(
            ['-s', 'SERIAL1', 'shell', 'setprop debug.angle.feature_overrides_enabled foo'],
            adb_calls)
        self.assertIn(
            ['-s', 'SERIAL1', 'shell', 'setprop debug.angle.feature_overrides_disabled bar'],
            adb_calls)
        self.assertEqual(adb_calls[-3:], [
            ['-s', 'SERIAL1', 'shell', "setprop debug.angle.feature_overrides_enabled ''"],
            ['-s', 'SERIAL1', 'shell', "setprop debug.angle.feature_overrides_disabled ''"],
            ['-s', 'SERIAL1', 'shell', "setprop debug.angle.libs.suffix ''"],
        ])

    def test_libs_suffix_required_and_switched_between_configs(self):
        adb_calls = []

        def fake_adb(args):
            adb_calls.append(args)
            return 'orig\n'

        build_a = os.path.join(self.tmp.name, 'build_a')
        build_b = os.path.join(self.tmp.name, 'build_b')
        plain_build = os.path.join(self.tmp.name, 'build_plain')
        missing_build = os.path.join(self.tmp.name, 'build_missing')
        for d in (build_a, build_b, plain_build, missing_build):
            os.mkdir(d)
        with open(os.path.join(build_a, 'args.gn'), 'w') as f:
            f.write('angle_libs_suffix = "_sideload_a"\n')
        with open(os.path.join(build_b, 'args.gn'), 'w') as f:
            f.write('angle_libs_suffix = "_sideload_b"\n')
        with open(os.path.join(plain_build, 'args.gn'), 'w') as f:
            f.write('is_debug = false\n')

        # Missing angle_libs_suffix or missing args.gn fails fast before running adb.
        for bad_dir in (plain_build, missing_build):
            bad_cfgs = [compare_frame_times.parse_config('Bad:build=%s' % bad_dir)]
            compare_frame_times.validate_configs(bad_cfgs, None, False)
            with self.assertRaises(ValueError):
                compare_frame_times.run_configs(
                    bad_cfgs,
                    'tag',
                    os.path.join(self.tmp.name, 'runs_bad'),
                    'SERIAL1',
                    None, [],
                    command_runner=lambda *args: None,
                    adb_runner=fake_adb)
        self.assertEqual(adb_calls, [])

        configs = [
            compare_frame_times.parse_config('A:build=%s' % build_a),
            compare_frame_times.parse_config('B:build=%s' % build_b),
        ]
        compare_frame_times.validate_configs(configs, None, False)
        compare_frame_times.run_configs(
            configs,
            'tag',
            os.path.join(self.tmp.name, 'runs'),
            'SERIAL1',
            None, [],
            command_runner=lambda *args: None,
            adb_runner=fake_adb)

        suffix_calls = [c for c in adb_calls if 'debug.angle.libs.suffix' in c[-1]]
        self.assertEqual(suffix_calls, [
            ['-s', 'SERIAL1', 'shell', 'getprop debug.angle.libs.suffix'],
            ['-s', 'SERIAL1', 'shell', 'setprop debug.angle.libs.suffix sideload_a'],
            ['-s', 'SERIAL1', 'shell', 'setprop debug.angle.libs.suffix sideload_b'],
            ['-s', 'SERIAL1', 'shell', 'setprop debug.angle.libs.suffix orig'],
        ])

    def test_cleanup_continues_after_adb_error(self):
        adb_calls = []

        def flaky_adb(args):
            adb_calls.append(args)
            if args[-1] == "setprop debug.angle.feature_overrides_enabled ''":
                raise OSError('adb lost')
            return 'orig\n'

        build_dir = os.path.join(self.tmp.name, 'build')
        os.mkdir(build_dir)
        with open(os.path.join(build_dir, 'args.gn'), 'w') as f:
            f.write('angle_libs_suffix = "_sideload"\n')

        configs = [compare_frame_times.parse_config('GPL:enable=foo')]
        compare_frame_times.validate_configs(configs, build_dir, False)

        def fail_run(*args):
            raise RuntimeError('trace failed')

        with self.assertRaisesRegex(RuntimeError, 'trace failed'):
            compare_frame_times.run_configs(
                configs,
                'tag',
                os.path.join(self.tmp.name, 'runs'),
                'SERIAL1',
                None, [],
                command_runner=fail_run,
                adb_runner=flaky_adb)

        # Original error propagated and subsequent cleanup properties were still restored.
        self.assertEqual(adb_calls[-3:], [
            ['-s', 'SERIAL1', 'shell', "setprop debug.angle.feature_overrides_enabled ''"],
            ['-s', 'SERIAL1', 'shell', "setprop debug.angle.feature_overrides_disabled ''"],
            ['-s', 'SERIAL1', 'shell', 'setprop debug.angle.libs.suffix orig'],
        ])


if __name__ == '__main__':
    unittest.main()
