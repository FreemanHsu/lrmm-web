"""T754 exact source pins, 34 frames, native pixels and isolated atomic outputs."""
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
import tempfile
import unittest
from unittest import mock

import build_stun_assets as builder
from stun_effect import decode_stun_an, blend_rgb565
from fireball_effect import decode_fireball_an
from ina import FormatError, parse_ina_bytes

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))
FILES = ('0092.wav', '0093.wav', 'stun-assets.js', 'manifest.json')


class StunAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not CLIENT.is_dir():
            raise unittest.SkipTest('Original client unavailable; set LRMM_CLIENT_ROOT')
        base = ROOT / 'var/t754-build/tests'
        base.mkdir(parents=True, exist_ok=True)
        cls.tmp = tempfile.TemporaryDirectory(dir=base)
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.base = Path(cls.tmp.name)
        cls.output = cls.base / 'pack'
        cls.pack = builder.build_stun_assets(CLIENT, cls.output)
        cls.ref = json.loads((ROOT / 'docs/evidence/t750-original-source/evidence.json').read_text())

    def test_all_source_pins_and_34_frames_223617_sparse_writes(self):
        self.assertEqual(len(self.pack['source_sha256']), 10)
        for name, digest in self.pack['source_sha256'].items():
            self.assertEqual(digest, self.ref['source_sha256'][name])
            self.assertEqual(hashlib.sha256((CLIENT / name).read_bytes()).hexdigest(), digest)
        frames = pixels = keep30 = overflows = 0
        for effect in self.pack['effects']:
            ref = self.ref['effects'][effect['resource']]
            counts = Counter()
            frames += len(effect['frames'])
            for frame, expected in zip(effect['frames'], ref['frames']):
                for key in ('x', 'y', 'width', 'height'):
                    self.assertEqual(frame[key], expected[key])
                digest = hashlib.sha256(b''.join(struct.pack('<HHBH', *p) for p in frame['pixels'])).hexdigest()
                self.assertEqual(digest, expected['decoded_xy_keep_rgb555_sha256'])
                for _, _, keep, source in frame['pixels']:
                    pixels += 1
                    keep30 += keep == 30
                    counts[str(keep)] += 1
                    overflows += any(((source >> s) & 31) + 31 * keep // 30 > 31 for s in (10, 5, 0))
                    for destination in (0, 0x20, 0x4208, 0xffff):
                        values = []
                        for ss, ds in ((10, 11), (5, 6), (0, 0)):
                            n = ((destination >> ds) & 31) * 8 * keep
                            q = ((((n * -2004318071) >> 32) + n) >> 4) >> 3
                            values.append(((source >> ss) & 31) + q)
                        r, g, b = values
                        self.assertEqual(blend_rgb565(source, keep, destination), ((r * 32 | g) * 64 | b) % 65536)
            self.assertEqual(dict(counts), ref['keep_counts'])
        self.assertEqual((frames, pixels, keep30, overflows), (34, 223617, 14433, 14378))

    def test_original_ina_slot_trigger_hidden_steps_completion_and_sounds(self):
        for i, effect in enumerate(self.pack['effects']):
            self.assertEqual([effect[k] for k in ('slot', 'trigger', 'attach', 'pass', 'action', 'ticks_per_step', 'completion_step', 'creation_sound')],
                             [i, i + 1, 2, 1, i, 2, (25, 78)[i], 92 + i])
            original = next(a for a in self.ref['effects'][effect['resource']]['actions'] if a['id'] == i)
            self.assertEqual([{k: s[k] for k in ('frame', 'flags')} for s in effect['steps']], original['steps'])
            self.assertTrue(all(s['events'] == [-1] * 5 for s in effect['steps']))
            self.assertEqual(effect['completion_frame'], 0)
        self.assertEqual([s['visible'] for s in self.pack['effects'][1]['steps']], [False] * 15 + [True] * 64)
        for sound in self.pack['sounds']:
            self.assertEqual((self.output / sound['file']).read_bytes(), (CLIENT / 'data/effect' / sound['file']).read_bytes())
            self.assertEqual(sound['sample_frames'], (15126, 19784)[sound['id'] - 92])

    def test_reproducible_manifest_and_js_global(self):
        second = self.base / 'second'
        builder.build_stun_assets(CLIENT, second)
        for name in FILES:
            self.assertEqual((self.output / name).read_bytes(), (second / name).read_bytes())
        manifest = json.loads((self.output / 'manifest.json').read_text())
        for name, digest in manifest['output_sha256'].items():
            self.assertEqual(hashlib.sha256((self.output / name).read_bytes()).hexdigest(), digest)
        subprocess.run(['node', '-e', 'const fs=require("fs"),vm=require("vm"),p=process.argv[1],c={window:{}};vm.runInNewContext(fs.readFileSync(p,"utf8"),c);if(JSON.stringify(c.window.LRMM_STUN_ASSETS)!==JSON.stringify(require(p)))throw Error("global");', str(self.output / 'stun-assets.js')], check=True)

    def test_all_tampered_sources_and_unsupported_profile_fail_before_output(self):
        fake = self.base / 'fake'
        for name in self.pack['source_sha256']:
            path = fake / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(CLIENT / name, path)
        rejected = self.base / 'rejected'
        for name in self.pack['source_sha256']:
            path = fake / name
            raw = path.read_bytes()
            path.write_bytes(raw + b'\0')
            with self.assertRaisesRegex(FormatError, 'SHA256'):
                builder.build_stun_assets(fake, rejected)
            self.assertFalse(rejected.exists())
            path.write_bytes(raw)
        with self.assertRaisesRegex(FormatError, 'profile'):
            builder.build_stun_assets(CLIENT, rejected, profile='other')

    def test_scope_new_directory_symlink_and_staging_failure(self):
        for path in (self.output, ROOT / 'web/stun', ROOT / 'var/t754-build', CLIENT / 'data/stun'):
            with self.assertRaises(FormatError):
                builder.build_stun_assets(CLIENT, path)
        alias = self.base / 'alias'
        alias.symlink_to(self.output, target_is_directory=True)
        with self.assertRaises(FormatError):
            builder.build_stun_assets(CLIENT, alias)
        original = Path.write_bytes
        for failed in FILES:
            def fail(path, data):
                if path.name == failed:
                    original(path, data[:10])
                    raise OSError('injected staging failure')
                return original(path, data)
            with mock.patch.object(Path, 'write_bytes', fail), self.assertRaises(OSError):
                builder.build_stun_assets(CLIENT, self.base / 'bad-stage')
            self.assertFalse((self.base / 'bad-stage').exists())
            self.assertFalse(list(self.base.glob('.stun-*')))

    def test_native_truncation_ina_tampering_and_old_profile_bounds(self):
        for resource in ('ef170', 'ef171'):
            raw = (CLIENT / f'data/sprite/{resource}.an').read_bytes()
            for frame in self.ref['effects'][resource]['frames']:
                with self.assertRaises(FormatError):
                    decode_stun_an(raw[:frame['next_offset'] - 1])
        with self.assertRaises(FormatError):
            decode_fireball_an((CLIENT / 'data/sprite/ef170.an').read_bytes())
        original = parse_ina_bytes((CLIENT / 'data/sprite/ef170.ina').read_bytes())
        for edit in (lambda x: x.update(directions=2), lambda x: x['actions'][0]['steps'].pop(),
                     lambda x: x['actions'][0]['steps'][0]['layers'][0].update(flags=0),
                     lambda x: x['actions'][0]['steps'][0]['events'].__setitem__(0, 92)):
            altered = copy.deepcopy(original)
            edit(altered)
            with mock.patch.object(builder, 'parse_ina_bytes', return_value=altered), self.assertRaises(FormatError):
                builder.build_stun_assets(CLIENT, self.base / 'invalid-ina')
            self.assertFalse((self.base / 'invalid-ina').exists())


if __name__ == '__main__':
    unittest.main()
