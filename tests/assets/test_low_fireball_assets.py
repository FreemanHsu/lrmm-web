"""T767 complete pinned low fireball resources, frozen pack schema and corruption guards."""
import _paths
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import wave

import build_low_fireball_assets as builder
from fireball_effect import blend_rgb565, decode_fireball_an, decode_marked_an
from ina import FormatError, parse_ina_bytes
from protocol import TABLE, crypt

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))


class LowFireballAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not CLIENT.is_dir():
            raise unittest.SkipTest('Original client unavailable; set LRMM_CLIENT_ROOT')
        base = ROOT / 'var/t767-build/assets'
        base.mkdir(parents=True, exist_ok=True)
        cls.tmp = tempfile.TemporaryDirectory(dir=base)
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.base = Path(cls.tmp.name)
        cls.output = cls.base / 'pack'
        cls.pack = builder.build_low_fireball_assets(CLIENT, cls.output)
        cls.ref = builder.evidence()
        cls.sources = {name: (CLIENT / name).read_bytes() for name in builder.INPUTS}

    def test_exact_schema_all_15_source_pins_and_two_families(self):
        self.assertEqual(set(self.pack), {'schema_version', 'profile', 'tick_ms', 'pixel_fields', 'source_sha256',
                                         'resources', 'families', 'sounds', 'metadata'})
        self.assertEqual((self.pack['schema_version'], self.pack['profile'], self.pack['tick_ms']),
                         (1, 'fireball8-levels1to4-original-v1', 25))
        self.assertEqual(self.pack['pixel_fields'], ['x', 'y', 'keep', 'rgb555'])
        self.assertEqual(len(self.pack['source_sha256']), 15)
        self.assertEqual(self.pack['source_sha256'], self.ref['source_sha256'])
        for name, digest in self.pack['source_sha256'].items():
            self.assertEqual(hashlib.sha256(self.sources[name]).hexdigest(), digest)
        families = self.pack['families']
        self.assertEqual(set(families), {'1-2', '3-4'})
        for key, levels, scripts, count, ref_index in (('1-2', [1, 2], [170, 171], 3, 0),
                                                     ('3-4', [3, 4], [172, 173], 2, 2)):
            family = families[key]
            self.assertEqual(set(family), {'levels', 'scripts', 'speed', 'slots'})
            self.assertEqual((family['levels'], family['scripts'], family['speed']), (levels, scripts, 15))
            self.assertEqual(len(family['slots']), count)
            numeric = []
            for number in scripts:
                rows = crypt(self.sources[f'data/script/spl{number}.sct'], 123, TABLE[500]).decode('gb18030').splitlines()
                numeric.append([list(map(int, row.split())) for row in rows[1:13]])
            self.assertEqual(numeric[0], numeric[1])
            for slot, expected in zip(family['slots'], self.ref['scripts'][ref_index]['slots']):
                self.assertEqual(set(slot), {'slot', 'trigger', 'resource', 'action', 'attach', 'pass',
                                            'ticks_per_step', 'motion', 'posture', 'offset', 'sound'})
                self.assertEqual([1, slot['trigger'], slot['attach'], slot['motion'], slot['pass'], slot['action'],
                                  slot['ticks_per_step'], slot['motion'], slot['posture'], slot['offset'][1],
                                  slot['sound'], int(slot['resource'][2:])], expected)
                self.assertEqual(slot['slot'], slot['trigger'] - 1)
                self.assertEqual(slot['offset'][0], 0)

    def test_33_frames_160270_pixels_all_hashes_keep30_and_native_overflow(self):
        frames = pixels = keep30 = overflow = 0
        self.assertEqual(set(self.pack['resources']), {'ef002', 'ef011', 'ef010'})
        for resource, packed in self.pack['resources'].items():
            ref = self.ref['assets'][resource]
            self.assertEqual(set(packed), {'frames', 'actions', 'metadata'})
            self.assertEqual(len(packed['frames']), len(ref['frames']))
            counts = Counter()
            for frame, expected in zip(packed['frames'], ref['frames']):
                frames += 1
                self.assertEqual(set(frame), {'x', 'y', 'width', 'height', 'pixels'})
                for key in ('x', 'y', 'width', 'height'):
                    self.assertEqual(frame[key], expected[key])
                digest = hashlib.sha256(b''.join(struct.pack('<HHBH', *p) for p in frame['pixels'])).hexdigest()
                self.assertEqual(digest, expected['decoded_xy_keep_rgb555_sha256'])
                for _, _, keep, source in frame['pixels']:
                    pixels += 1
                    keep30 += keep == 30
                    counts[str(keep)] += 1
                    overflow += any(((source >> shift) & 31) + 31 * keep // 30 > 31 for shift in (10, 5, 0))
                    # Independent original multiply/shift division and final word store.
                    for destination in (0, 0x20, 0x4208, 0xffff):
                        channels = []
                        for ss, ds in ((10, 11), (5, 6), (0, 0)):
                            n = ((destination >> ds) & 31) * 8 * keep
                            quotient = ((((n * -2004318071) >> 32) + n) >> 4) >> 3
                            channels.append(((source >> ss) & 31) + quotient)
                        r, g, b = channels
                        self.assertEqual(blend_rgb565(source, keep, destination), ((r * 32 | g) * 64 | b) % 65536)
            self.assertEqual(dict(counts), ref['keep_counts'])
            self.assertEqual(packed['metadata']['keep_counts'], ref['keep_counts'])
        self.assertEqual((frames, pixels, overflow), (33, 160270, 10453))
        self.assertEqual(keep30, sum(a['keep_counts'].get('30', 0) for a in self.ref['assets'].values()))
        self.assertGreater(keep30, 0)

    def test_all_five_actions_and_three_exact_wavs_including_mono86(self):
        actions = 0
        for resource, packed in self.pack['resources'].items():
            expected_actions = self.ref['assets'][resource]['actions']
            self.assertEqual(set(packed['actions']), {str(a['id']) for a in expected_actions})
            for expected in expected_actions:
                actions += 1
                action = packed['actions'][str(expected['id'])]
                self.assertEqual(set(action), {'steps'})
                self.assertEqual(action['steps'], [dict(frame=frame, flags=flags, visible=True, events=[-1] * 5)
                                                   for frame, flags in zip(expected['frames_by_step'], expected['flags_by_step'])])
        self.assertEqual(actions, 5)
        self.assertEqual(set(self.pack['sounds']), {'85', '86', '87'})
        for expected in self.ref['sounds']:
            number = expected['slot']
            sound = self.pack['sounds'][str(number)]
            self.assertEqual(set(sound), {'id', 'file', 'sha256', 'sample_rate', 'sample_frames', 'channels',
                                          'sample_width', 'trigger'})
            self.assertEqual(sound['trigger'], 'effect_creation')
            raw = (self.output / sound['file']).read_bytes()
            self.assertEqual(raw, self.sources[f'data/effect/{number:04}.wav'])
            self.assertEqual(builder.sha(raw), sound['sha256'])
            with wave.open(str(self.output / sound['file'])) as wav:
                self.assertEqual((wav.getframerate(), wav.getnframes(), wav.getnchannels(), wav.getsampwidth()),
                                 (sound['sample_rate'], sound['sample_frames'], sound['channels'], sound['sample_width']))
        self.assertEqual(self.pack['sounds']['86']['channels'], 1)

    def test_deterministic_cli_manifest_and_browser_commonjs_exports(self):
        second = self.base / 'second'
        builder.build_low_fireball_assets(CLIENT, second)
        cli = self.base / 'cli'
        subprocess.run([sys.executable, '-B', str(ROOT / 'tools/build_low_fireball_assets.py'), '--client-root',
                        str(CLIENT), '--output-dir', str(cli)], check=True, capture_output=True, text=True)
        manifest = json.loads((self.output / 'manifest.json').read_text())
        for name in builder.OUTPUTS:
            raw = (self.output / name).read_bytes()
            self.assertEqual(raw, (second / name).read_bytes())
            self.assertEqual(raw, (cli / name).read_bytes())
            if name != 'manifest.json':
                self.assertEqual(builder.sha(raw), manifest['output_sha256'][name])
        subprocess.run(['node', '-e', 'const fs=require("fs"),vm=require("vm"),p=process.argv[1],c={window:{}};'
                        'vm.runInNewContext(fs.readFileSync(p,"utf8"),c);'
                        'if(JSON.stringify(c.window.LRMM_LOW_FIREBALL_ASSETS)!==JSON.stringify(require(p)))throw Error("global");',
                        str(self.output / 'low-fireball-assets.js')], check=True)

    def test_all_15_tampered_sources_and_bad_evidence_fail_without_output(self):
        fake = self.base / 'source-copy'
        for name, raw in self.sources.items():
            path = fake / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        rejected = self.base / 'rejected'
        for name, raw in self.sources.items():
            path = fake / name
            path.write_bytes(raw + b'\0')
            with self.subTest(name=name), self.assertRaisesRegex(FormatError, 'SHA256'):
                builder.build_low_fireball_assets(fake, rejected)
            self.assertFalse(rejected.exists())
            path.write_bytes(raw)
        with self.assertRaisesRegex(FormatError, 'profile'):
            builder.build_low_fireball_assets(CLIENT, rejected, profile='other')
        invalid_evidence = self.base / 'bad-evidence.json'
        invalid_evidence.write_bytes(builder.EVIDENCE.read_bytes() + b' ')
        with mock.patch.object(builder, 'EVIDENCE', invalid_evidence), self.assertRaisesRegex(FormatError, 'evidence SHA256'):
            builder.build_low_fireball_assets(CLIENT, rejected)
        self.assertFalse(rejected.exists())

    def test_truncated_frames_parser_guards_and_high_level_cap_unchanged(self):
        for resource in builder.RESOURCES:
            raw = self.sources[f'data/sprite/{resource}.an']
            for frame in self.ref['assets'][resource]['frames']:
                with self.subTest(resource=resource, frame=frame['index']), self.assertRaises(FormatError):
                    decode_marked_an(raw[:frame['next_offset'] - 1], max_frames=19, max_pixels=100000)
        with self.assertRaisesRegex(FormatError, 'frame count'):
            decode_fireball_an(self.sources['data/sprite/ef002.an'])
        with self.assertRaisesRegex(FormatError, 'profile'):
            decode_fireball_an(self.sources['data/sprite/ef010.an'], profile=builder.PROFILE)

    def test_ina_corruption_and_pixel_digest_checks_after_source_pin(self):
        resource = 'ef011'
        original = parse_ina_bytes(self.sources[f'data/sprite/{resource}.ina'])
        for edit in (lambda x: x.update(directions=2), lambda x: x['actions'][0]['steps'].pop(),
                     lambda x: x['actions'][0]['steps'][0]['events'].__setitem__(0, 86),
                     lambda x: x['actions'][0]['steps'][0]['layers'][0].update(flags=0),
                     lambda x: x['actions'][0]['steps'][0]['layers'][1].update(order=[1])):
            altered = copy.deepcopy(original)
            edit(altered)
            with mock.patch.object(builder, 'parse_ina_bytes', return_value=altered), self.assertRaises(FormatError):
                builder.resource_pack(resource, self.sources, self.ref['assets'][resource])
        ref = copy.deepcopy(self.ref['assets'][resource])
        ref['frames'][0]['decoded_xy_keep_rgb555_sha256'] = '0' * 64
        with self.assertRaisesRegex(FormatError, 'digest'):
            builder.resource_pack(resource, self.sources, ref)
        ref = copy.deepcopy(self.ref)
        ref['scripts'][1]['slots'][0][1] = 2
        with self.assertRaisesRegex(FormatError, 'slots/speed'):
            builder.family_packs(self.sources, ref)


if __name__ == '__main__':
    unittest.main()
