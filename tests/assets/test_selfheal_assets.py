"""T068: independent full-source hashes, native arithmetic and strict failures."""
import _paths
from collections import Counter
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

from build_selfheal_assets import SOURCE_SHA256, build_selfheal_assets
from effect import blend_rgb565 as es017_blend, decode_effect_an
from ina import FormatError
from selfheal_effect import blend_rgb565, decode_selfheal_an, MAX_AN_BYTES

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))
OUTPUT = ROOT / 'var/t068-selfheal-assets/tests'


def sample(keep=30, color=0, high=0, skip=1, run=1, row_width=3, records=2):
    # First/last pixel skipped, middle is an explicit keep30 write.
    payload = (struct.pack('<HHHHBH', records, high, skip, run, keep, color)
               + struct.pack('<HHHH', 0, 1, 0xffff, row_width))
    return struct.pack('<IHhhHHI', 1, 0x7531, -1, -2, 3, 1, len(payload)) + payload


class SelfHealStrictTests(unittest.TestCase):
    def test_keep30_all_65536_destinations_are_writes_not_transparency(self):
        for destination in range(65536):
            self.assertEqual(blend_rgb565(0, 30, destination), destination & 0xffdf)
        frame = decode_selfheal_an(sample())['frames'][0]
        row = [0xffff] * 3
        for x, y, keep, color in frame['pixels']:
            row[x] = blend_rgb565(color, keep, row[x])
        self.assertEqual(row, [0xffff, 0xffdf, 0xffff])
        self.assertEqual(frame['pixels'], [[1, 0, 30, 0]])
        # No widening of production es017, including its AN parser.
        with self.assertRaises(FormatError):
            es017_blend(0, 30, 0xffff)
        with self.assertRaises(FormatError):
            decode_effect_an(sample())

    def test_blend_rejects_nonintegers_out_of_range_and_any_background_overflow(self):
        for args in [(True, 0, 0), (0, True, 0), (0, 0, False), (0., 0, 0),
                     (0, '1', 0), (0, 0, None), (-1, 0, 0), (32768, 0, 0),
                     (0, -1, 0), (0, 31, 0), (0, 0, -1), (0, 0, 65536),
                     (1, 30, 0), (32, 30, 0), (1024, 30, 0), (32767, 1, 0)]:
            with self.subTest(args=args), self.assertRaises(FormatError):
                blend_rgb565(*args)

    def test_every_truncation_and_trailing_data_rejected(self):
        raw = sample()
        for end in range(len(raw)):
            with self.subTest(end=end), self.assertRaises(FormatError):
                decode_selfheal_an(raw[:end])
        with self.assertRaises(FormatError):
            decode_selfheal_an(raw + b'\0')
        for value in (None, '', bytearray(raw), memoryview(raw)):
            with self.assertRaises(TypeError):
                decode_selfheal_an(value)

    def test_invalid_headers_record_boundaries_and_pixels_rejected(self):
        raw = sample()
        mutations = [(0, '<I', 0), (0, '<I', 22), (4, '<H', 0x7530),
                     (6, '<h', 0x7530), (10, '<H', 0), (10, '<H', 512),
                     (12, '<H', 0), (12, '<H', 512), (14, '<I', 1),
                     (14, '<I', 9999), (18, '<H', 0), (18, '<H', 3),
                     (31, '<H', 0)]
        bad = []
        for offset, fmt, value in mutations:
            changed = bytearray(raw)
            struct.pack_into(fmt, changed, offset, value)
            bad.append(bytes(changed))
        bad.extend([sample(high=1), sample(skip=4), sample(run=0), sample(run=3),
                    sample(row_width=2), sample(keep=31), sample(color=32768),
                    sample(color=1), sample(keep=29, color=32767),
                    b'\0' * (MAX_AN_BYTES + 1)])
        for i, data in enumerate(bad):
            with self.subTest(case=i), self.assertRaises(FormatError):
                decode_selfheal_an(data)


class SelfHealOriginalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not CLIENT.is_dir() and 'LRMM_CLIENT_ROOT' not in os.environ:
            raise unittest.SkipTest('Original client unavailable; set LRMM_CLIENT_ROOT')
        OUTPUT.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=OUTPUT)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.base = Path(cls.temp.name)
        cls.output = cls.base / 'built'
        cls.pack = build_selfheal_assets(CLIENT, cls.output)
        report = (ROOT / 'docs/research/selfheal-visual.md').read_text()
        cls.archive = json.loads(report.split('<!-- T064-ARCHIVE -->\n```json\n')[1].split('\n```')[0])

    def test_all_full_file_pins_match_independent_t064_archive(self):
        self.assertEqual(SOURCE_SHA256, self.archive['source_sha256'])
        self.assertEqual(self.pack['source_sha256'], SOURCE_SHA256)
        for name, expected in self.archive['source_sha256'].items():
            with self.subTest(name=name):
                self.assertEqual(hashlib.sha256((CLIENT / name).read_bytes()).hexdigest(), expected)

    def test_all_183322_pixels_bounds_hashes_and_24332_keep30_match_archive(self):
        frames = self.pack['frames']
        expected = self.archive['source_summary']['effect_frames']
        self.assertEqual(len(frames), 21)
        self.assertEqual(sum(len(f['pixels']) for f in frames), 183322)
        self.assertEqual(sum(p[2] == 30 for f in frames for p in f['pixels']), 24332)
        for frame, ref in zip(frames, expected):
            self.assertEqual([frame['x'], frame['y']], ref['anchor'])
            self.assertEqual([frame['width'], frame['height']], ref['dimensions'])
            self.assertEqual(len(frame['pixels']), ref['pixels'])
            self.assertEqual(len({(p[0], p[1]) for p in frame['pixels']}), len(frame['pixels']))
            self.assertEqual({str(k): v for k, v in Counter(p[2] for p in frame['pixels']).items()}, ref['keep_counts'])
            self.assertEqual([sum((p[3] >> shift) & 31 for p in frame['pixels']) for shift in (10, 5, 0)],
                             ref['rgb5_contribution_sums'])
            packed = b''.join(struct.pack('<HHBH', *p) for p in frame['pixels'])
            self.assertEqual(hashlib.sha256(packed).hexdigest(), ref['decoded_xy_keep_rgb555_sha256'])
            for x, y, keep, color in frame['pixels']:
                self.assertTrue(0 <= x < frame['width'] and 0 <= y < frame['height'])
                if keep == 30:
                    self.assertEqual(color, 0)
                # Independent transcription of native multiply/shift arithmetic,
                # over every exported pixel and low-green-bit-sensitive backgrounds.
                for destination in (0, 0x0020, 0x4208, 0xffff):
                    channels = []
                    for source_shift, dest_shift in ((10, 11), (5, 6), (0, 0)):
                        n = ((destination >> dest_shift) & 31) * 8 * keep
                        q = ((((n * -2004318071) >> 32) + n) >> 4) >> 3
                        channels.append(((color >> source_shift) & 31) + q)
                    r, g, b = channels
                    self.assertEqual(blend_rgb565(color, keep, destination), r * 2048 + g * 64 + b)

    def test_original_timeline_actor_sound_and_completion_rule(self):
        p = self.pack
        self.assertEqual(p['profile'], 'selfheal6-ef140-rgb565-v1')
        self.assertEqual(p['schema_version'], 1)
        self.assertEqual(p['steps'], [i for i in range(21) for _ in range(2)])
        self.assertEqual((p['tick_ms'], p['ticks_per_step'], p['completion_step']), (25, 2, 41))
        self.assertIs(p['cleanup_next_tick'], True)
        self.assertEqual(p['offset'], [0, 0])
        self.assertEqual(p['actor'], dict(type=0, action=3, direction=0, step_ms=[50, 25] * 10))
        self.assertEqual(p['sound'], dict(id=95, url='0095.wav', sample_rate=22050,
                                        sample_frames=49376, channels=2, sample_width=2))
        self.assertEqual(p['metadata']['bounds'], [-73, -204, 66, 8])
        self.assertEqual([p['metadata'][k] for k in ('completion_ms', 'cleanup_ms', 'nominal_duration_ms')],
                         [2050, 2075, 2100])
        self.assertEqual((self.output / '0095.wav').read_bytes(), (CLIENT / 'data/effect/0095.wav').read_bytes())

    def test_byte_reproducible_js_and_browser_global(self):
        second = self.base / 'second'
        self.assertEqual(build_selfheal_assets(CLIENT, second), self.pack)
        for name in ('selfheal-assets.js', '0095.wav'):
            self.assertEqual((self.output / name).read_bytes(), (second / name).read_bytes())
        script = ('const fs=require("fs"),vm=require("vm");'
                  'const p=process.argv[1],c={window:{}};'
                  'vm.runInNewContext(fs.readFileSync(p,"utf8"),c);'
                  'if(JSON.stringify(c.window.LRMM_SELF_HEAL)!==JSON.stringify(require(p)))throw Error("global differs");'
                  'process.stdout.write(JSON.stringify(c.window.LRMM_SELF_HEAL));')
        result = subprocess.run(['node', '-e', script, str(self.output / 'selfheal-assets.js')],
                                capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout), self.pack)

    def test_every_source_mutation_rejected_before_output(self):
        fake = self.base / 'fake'
        for name in SOURCE_SHA256:
            dest = fake / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(CLIENT / name, dest)
        rejected = self.base / 'rejected'
        for name in SOURCE_SHA256:
            path = fake / name
            raw = path.read_bytes()
            path.write_bytes(raw + b'\0')
            with self.subTest(name=name), self.assertRaisesRegex(FormatError, 'SHA256 differs'):
                build_selfheal_assets(fake, rejected)
            self.assertFalse(rejected.exists())
            path.write_bytes(raw)

    def test_output_scope_source_overlap_and_symlink_rejected(self):
        for output in (ROOT / 'web', ROOT / 'var/unrelated', CLIENT / 'data', self.base):
            source = self.base if output == self.base else CLIENT
            with self.subTest(output=output), self.assertRaises(FormatError):
                build_selfheal_assets(source, output)
        output = self.base / 'symlink'
        output.mkdir()
        (output / '0095.wav').symlink_to(CLIENT / 'data/effect/0095.wav')
        with self.assertRaisesRegex(FormatError, 'symlink'):
            build_selfheal_assets(CLIENT, output)
        self.assertFalse((output / 'selfheal-assets.js').exists())

    def test_partial_staging_write_failure_preserves_published_files_and_cleans_temps(self):
        original = {name: (self.output / name).read_bytes() for name in ('0095.wav', 'selfheal-assets.js')}
        write_bytes = Path.write_bytes

        def fail_js(path, data):
            if path.name.startswith('.selfheal-assets.js.') and path.suffix == '.tmp':
                write_bytes(path, data[:100])
                raise OSError('injected partial JS staging write')
            return write_bytes(path, data)

        with mock.patch.object(Path, 'write_bytes', fail_js):
            with self.assertRaisesRegex(OSError, 'partial JS staging'):
                build_selfheal_assets(CLIENT, self.output)
        for name, data in original.items():
            self.assertEqual((self.output / name).read_bytes(), data)
        self.assertEqual(sorted(p.name for p in self.output.iterdir()), sorted(original))


if __name__ == '__main__':
    unittest.main()
