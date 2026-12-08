"""T738 whole original dual-effect/PCM contract and isolated builder checks."""
import _paths
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import build_fireball_assets as builder
from fireball_effect import blend_rgb565, decode_fireball_an, PROFILE
from ina import FormatError, parse_ina_bytes

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))
OUTPUT = ROOT / 'var/t738-assets/tests'
FILES = ('0094.wav', 'fireball-assets.js', 'manifest.json')


class FireballOriginalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not CLIENT.is_dir() and 'LRMM_CLIENT_ROOT' not in os.environ:
            raise unittest.SkipTest('Original client unavailable; set LRMM_CLIENT_ROOT')
        OUTPUT.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=OUTPUT)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.base = Path(cls.temp.name)
        cls.output = cls.base / 'built'
        cls.pack = builder.build_fireball_assets(CLIENT, cls.output)
        report = (ROOT / 'docs/tasks/T735-fireball-visual-contract.md').read_text()
        cls.archive = json.loads(report.split('<!-- T735-ARCHIVE -->\n```json\n')[1].split('\n```')[0])

    def test_whole_file_pins_match_independent_t735_archive(self):
        self.assertEqual(builder.SOURCE_SHA256, self.archive['source_sha256'])
        self.assertEqual(self.pack['source_sha256'], self.archive['source_sha256'])
        for name, expected in self.archive['source_sha256'].items():
            self.assertEqual(hashlib.sha256((CLIENT / name).read_bytes()).hexdigest(), expected)

    def test_all_89347_sparse_pixels_11_anchors_hashes_and_native_arithmetic(self):
        self.assertEqual(sum(len(e['frames']) for e in self.pack['effects']), 11)
        self.assertEqual(sum(len(f['pixels']) for e in self.pack['effects'] for f in e['frames']), 89347)
        for effect in self.pack['effects']:
            expected = self.archive['effects'][effect['resource']]
            counts = Counter()
            overflow = 0
            for frame, ref in zip(effect['frames'], expected['frames']):
                self.assertEqual([frame['x'], frame['y']], ref['anchor'])
                self.assertEqual([frame['width'], frame['height']], ref['dimensions'])
                self.assertEqual(len(frame['pixels']), ref['pixels'])
                self.assertEqual(len({(p[0], p[1]) for p in frame['pixels']}), len(frame['pixels']))
                digest = hashlib.sha256(b''.join(struct.pack('<HHBH', *p) for p in frame['pixels'])).hexdigest()
                self.assertEqual(digest, ref['decoded_xy_keep_rgb555_sha256'])
                for x, y, keep, color in frame['pixels']:
                    self.assertTrue(0 <= x < frame['width'] and 0 <= y < frame['height'])
                    counts[str(keep)] += 1
                    overflow += any(((color >> shift) & 31) + 31 * keep // 30 > 31 for shift in (10, 5, 0))
                    if keep == 30:
                        self.assertEqual(color, 0x0400)
                    for destination in (0, 0x0020, 0x4208, 0xffff):
                        components = []
                        for source_shift, dest_shift in ((10, 11), (5, 6), (0, 0)):
                            n = ((destination >> dest_shift) & 31) * 8 * keep
                            q = ((((n * -2004318071) >> 32) + n) >> 4) >> 3
                            components.append(((color >> source_shift) & 31) + q)
                        r, g, b = components
                        self.assertEqual(blend_rgb565(color, keep, destination),
                                         ((r * 32 | g) * 64 | b) % 65536)
            self.assertEqual(dict(counts), expected['keep_counts'])
            self.assertEqual(overflow, expected['overflow_pixels_on_white'])
        self.assertEqual([e['metadata']['bounds'] for e in self.pack['effects']],
                         [[-70, -300, 183, 41], [-75, -42, 81, 46]])

    def test_complete_ina_flags_events_independent_clocks_and_pcm(self):
        p = self.pack
        self.assertEqual((p['schema_version'], p['profile'], p['tick_ms']), (1, PROFILE, 25))
        for effect, completion, calls, draw_pass in zip(p['effects'], (17, 15), (1, 2), (1, 4)):
            ref = self.archive['effects'][effect['resource']]
            ina = parse_ina_bytes((CLIENT / f"data/sprite/{effect['resource']}.ina").read_bytes())
            self.assertEqual([s['frame'] for s in effect['steps']], ref['frames_by_step'])
            self.assertEqual([s['flags'] for s in effect['steps']], ref['flags_by_step'])
            self.assertEqual([s['events'] for s in effect['steps']],
                             [s['events'] for s in ina['actions'][0]['steps']])
            self.assertEqual([s['visible'] for s in effect['steps']],
                             [(f & 0xf0) > 0x10 for f in ref['flags_by_step']])
            self.assertEqual((effect['attach'], effect['action'], effect['direction'], effect['offset']),
                             (2, 0, 0, [0, 0]))
            self.assertEqual((effect['completion_step'], effect['ticks_per_step'],
                              effect['timer_calls_per_tick'], effect['pass']), (completion, 2, calls, draw_pass))
            self.assertEqual(effect['completion_frame'], 0)
            self.assertEqual(effect['cleanup_rule'], 'target_completed_check')
        self.assertEqual(p['sound'], dict(id=94, file='0094.wav',
                         sha256=self.archive['source_sha256']['data/effect/0094.wav'],
                         sample_rate=22050, sample_frames=40435, channels=2, sample_width=2,
                         trigger='effect_creation'))
        self.assertEqual((self.output / '0094.wav').read_bytes(), (CLIENT / 'data/effect/0094.wav').read_bytes())

    def test_manifest_reproducible_bytes_and_browser_global(self):
        second = self.base / 'second'
        self.assertEqual(builder.build_fireball_assets(CLIENT, second), self.pack)
        for name in FILES:
            self.assertEqual((self.output / name).read_bytes(), (second / name).read_bytes())
        manifest = json.loads((self.output / 'manifest.json').read_text())
        self.assertEqual(manifest['source_sha256'], self.archive['source_sha256'])
        self.assertEqual(manifest['output_sha256'], {
            name: hashlib.sha256((self.output / name).read_bytes()).hexdigest()
            for name in ('0094.wav', 'fireball-assets.js')})
        script = ('const fs=require("fs"),vm=require("vm");const p=process.argv[1],c={window:{}};'
                  'vm.runInNewContext(fs.readFileSync(p,"utf8"),c);'
                  'if(JSON.stringify(c.window.LRMM_FIREBALL_ASSETS)!==JSON.stringify(require(p)))throw Error("global differs");'
                  'process.stdout.write(JSON.stringify(c.window.LRMM_FIREBALL_ASSETS));')
        result = subprocess.run(['node', '-e', script, str(self.output / 'fireball-assets.js')],
                                capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout), self.pack)

    def test_every_mutated_source_rejected_before_output_or_existing_changes(self):
        fake = self.base / 'fake'
        for name in builder.SOURCE_SHA256:
            dest = fake / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(CLIENT / name, dest)
        rejected = self.base / 'rejected'
        original = {name: (self.output / name).read_bytes() for name in FILES}
        for name in builder.SOURCE_SHA256:
            path = fake / name
            raw = path.read_bytes()
            path.write_bytes(raw + b'\0')
            for target in (rejected, self.output):
                with self.subTest(name=name), self.assertRaisesRegex(FormatError, 'SHA256 differs'):
                    builder.build_fireball_assets(fake, target)
            self.assertFalse(rejected.exists())
            self.assertEqual({name: (self.output / name).read_bytes() for name in FILES}, original)
            path.write_bytes(raw)

    def test_unknown_profile_source_overlap_scope_symlink_and_cli_rejected(self):
        for output in (ROOT / 'web', ROOT / 'var/unrelated', CLIENT / 'data', self.base):
            source = self.base if output == self.base else CLIENT
            with self.subTest(output=output), self.assertRaises(FormatError):
                builder.build_fireball_assets(source, output)
        rejected = self.base / 'bad-profile'
        with self.assertRaisesRegex(FormatError, 'profile'):
            builder.build_fireball_assets(CLIENT, rejected, profile='unknown')
        self.assertFalse(rejected.exists())
        output = self.base / 'symlink'
        output.mkdir()
        (output / '0094.wav').symlink_to(CLIENT / 'data/effect/0094.wav')
        with self.assertRaisesRegex(FormatError, 'symlink'):
            builder.build_fireball_assets(CLIENT, output)
        self.assertFalse((output / 'fireball-assets.js').exists())
        alias = self.base / 'alias'
        alias.symlink_to(self.output, target_is_directory=True)
        with self.assertRaisesRegex(FormatError, 'symlink'):
            builder.build_fireball_assets(CLIENT, alias)
        for args in ([], ['--output-dir', str(rejected), '--profile', 'unknown']):
            result = subprocess.run([sys.executable, '-B', str(ROOT / 'tools/build_fireball_assets.py'),
                                     '--client-root', str(CLIENT), *args], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
        self.assertFalse(rejected.exists())

    def test_truncated_original_frame_boundaries_and_ina_changes_fail_closed(self):
        for resource, ref in self.archive['effects'].items():
            raw = (CLIENT / f'data/sprite/{resource}.an').read_bytes()
            for frame in ref['frames']:
                for end in (frame['offset'], frame['end'] - 1):
                    with self.assertRaises(FormatError):
                        decode_fireball_an(raw[:end])
        original = parse_ina_bytes((CLIENT / 'data/sprite/ef021.ina').read_bytes())
        for mutate in (lambda i: i.update(directions=2),
                       lambda i: i['actions'][0]['steps'].pop(),
                       lambda i: i['actions'][0]['steps'][0]['events'].__setitem__(0, 94),
                       lambda i: i['actions'][0]['steps'][0]['layers'][0].update(flags=0),
                       lambda i: i['actions'][0]['steps'][0]['layers'][1].update(frame=0),
                       lambda i: i['actions'][0]['steps'][0]['layers'][0].update(rotation=1)):
            changed = copy.deepcopy(original)
            mutate(changed)
            rejected = self.base / 'invalid-ina'
            with mock.patch.object(builder, 'parse_ina_bytes', return_value=changed):
                with self.assertRaises(FormatError):
                    builder.build_fireball_assets(CLIENT, rejected)
            self.assertFalse(rejected.exists())

    def test_partial_staging_failure_preserves_existing_package_and_cleans_temps(self):
        original = {name: (self.output / name).read_bytes() for name in FILES}
        write_bytes = Path.write_bytes
        for failed in FILES:
            def fail(path, data):
                if path.name.startswith('.' + failed + '.') and path.suffix == '.tmp':
                    write_bytes(path, data[:100])
                    raise OSError('injected partial staging write')
                return write_bytes(path, data)
            for target in (self.output, self.base / 'empty'):
                with mock.patch.object(Path, 'write_bytes', fail):
                    with self.assertRaisesRegex(OSError, 'partial staging'):
                        builder.build_fireball_assets(CLIENT, target)
                self.assertEqual(sorted(p.name for p in target.iterdir()),
                                 sorted(FILES) if target == self.output else [])
            self.assertEqual({name: (self.output / name).read_bytes() for name in FILES}, original)


if __name__ == '__main__':
    unittest.main()
