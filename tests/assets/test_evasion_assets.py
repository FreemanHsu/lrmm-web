"""T447 source pins, original x86 arithmetic, full frames and isolated output."""
import _paths
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile
import unittest

from build_evasion_assets import SOURCE_SHA256, build_evasion_assets, build_pack, javascript
from evasion_effect import blend_rgb565, decode_evasion_an
from ina import FormatError
from selfheal_effect import blend_rgb565 as selfheal_blend, decode_selfheal_an
from research_evasion_presentation import native_oracle, source_summary
from research_inventory import virtual_read

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))
ARCHIVE = json.loads((ROOT / 'docs/evidence/t447-evasion-presentation.json').read_text())


class EvasionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not CLIENT.is_dir() and 'LRMM_CLIENT_ROOT' not in os.environ:
            raise unittest.SkipTest('Set LRMM_CLIENT_ROOT to authenticate original files')
        cls.pack, cls.wav = build_pack(CLIENT)
        cls.raw = (CLIENT / 'data/sprite/ef413.an').read_bytes()
        base = ROOT / 'var/t447-evasion/tests'
        base.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=base)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.base = Path(cls.temp.name)

    def test_pins_original_anchors_and_source_summary(self):
        self.assertEqual(SOURCE_SHA256, ARCHIVE['source_sha256'])
        self.assertEqual(source_summary(CLIENT), ARCHIVE['source_summary'])
        pe = (CLIENT / 'MixMaster.exe').read_bytes()
        for a in ARCHIVE['anchors']:
            raw = bytes.fromhex(a['hex'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), a['sha256'])
            self.assertEqual(virtual_read(pe, int(a['va'], 16), len(raw)), raw)

    def test_all_pixels_against_x86_register_oracle_on_different_backgrounds(self):
        pairs = {(p[3], p[2]) for f in self.pack['frames'] for p in f['pixels']}
        for color, keep in pairs:
            for background in (0, 0x20, 0x7e0, 0x1f, 0xf800, 0xffff, 0x4208, 0x7bef):
                self.assertEqual(blend_rgb565(color, keep, background), native_oracle(color, keep, background))
        for example in ARCHIVE['source_summary']['overflow_examples']:
            _, _, keep, color = example['pixel']
            self.assertEqual(struct.unpack_from('<BH', self.raw, example['source_offset']), (keep, color))
            for background in range(65536):
                self.assertEqual(blend_rgb565(color, keep, background), native_oracle(color, keep, background))
            with self.assertRaises(FormatError):
                selfheal_blend(color, keep, 0xffff)
        # 1 green contribution + background green31 spills into the red bit.
        self.assertEqual(blend_rgb565(32, 30, 0x7e0), 0x800)
        self.assertEqual(blend_rgb565(32, 30, 0xffff), 0xf81f)
        with self.assertRaises(FormatError):
            decode_selfheal_an(self.raw)

    def test_full_frames_empty_frame_last_step_and_native_timing(self):
        p = self.pack
        self.assertEqual(p['steps'], list(range(21)))
        self.assertEqual(p['frames'][0], dict(x=-400, y=-300, width=0, height=0, pixels=[]))
        self.assertEqual(sum(len(f['pixels']) for f in p['frames']), 166439)
        self.assertEqual(p['metadata']['overflow_possible_pixels'], 17411)
        self.assertEqual(p['metadata']['bounds'], [-69, -29, 69, 62])
        self.assertEqual(p['actor'], dict(type=0, action=3, direction=0, step_ms=[50, 25] * 10))
        self.assertEqual((p['tick_ms'], p['ticks_per_step'], p['completion_step']), (25, 2, 20))
        self.assertEqual(p['metadata']['completion_ms'], 1000)
        self.assertEqual(p['metadata']['cleanup_ms'], 1025)
        self.assertEqual(p['sound']['id'], 88)
        for f, expected in zip(p['frames'], ARCHIVE['source_summary']['frames']):
            raw = b''.join(struct.pack('<HHBH', *pixel) for pixel in f['pixels'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), expected['decoded_xy_keep_rgb555_sha256'])

    def test_truncated_frames_malformed_empty_and_tails_fail_closed(self):
        frames = ARCHIVE['source_summary']['frames']
        for end in sorted({0, 1, 3, 4, len(self.raw)-1} | {f['source_offset'] for f in frames}
                          | {f['next_offset']-1 for f in frames}):
            with self.assertRaises(FormatError):
                decode_evasion_an(self.raw[:end])
        for offset, fmt, value in [(0, '<I', 22), (4, '<H', 0), (10, '<H', 1),
                                   (18, '<H', 1), (20, '<H', 0), (30, '<I', 0xffffffff),
                                   (42, '<B', 31)]:
            raw = bytearray(self.raw)
            struct.pack_into(fmt, raw, offset, value)
            with self.assertRaises(FormatError):
                decode_evasion_an(bytes(raw))
        with self.assertRaises(FormatError):
            decode_evasion_an(self.raw + b'\0')
        for args in [(True, 0, 0), (0, True, 0), (0, 0, False), (32768, 0, 0), (0, 31, 0), (0, 0, 65536)]:
            with self.assertRaises(FormatError):
                blend_rgb565(*args)

    def test_build_byte_reproducible_and_output_restrictions(self):
        out = self.base / 'built'
        self.assertEqual(build_evasion_assets(CLIENT, out), self.pack)
        for name, expected in ARCHIVE['source_summary']['outputs'].items():
            self.assertEqual(hashlib.sha256((out / name).read_bytes()).hexdigest(), expected)
        self.assertEqual((out / '0088.wav').read_bytes(), self.wav)
        self.assertEqual((out / 'evasion-assets.js').read_text(), javascript(self.pack))
        for path in [ROOT / 'web/not-evasion', self.base / '../../../../escape', CLIENT]:
            with self.assertRaises(FormatError):
                build_evasion_assets(CLIENT, path)
        link = self.base / 'escape-link'
        link.symlink_to('/private/tmp', target_is_directory=True)
        with self.assertRaises(FormatError):
            build_evasion_assets(CLIENT, link / 'evasion')
        wav = out / '0088.wav'
        wav.unlink()
        wav.symlink_to(CLIENT / 'data/effect/0088.wav')
        with self.assertRaises(FormatError):
            build_evasion_assets(CLIENT, out)

    def test_every_source_mutation_rejected_before_output(self):
        fake = self.base / 'fake'
        for name in SOURCE_SHA256:
            dest = fake / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(CLIENT / name, dest)
        out = self.base / 'rejected'
        for name in SOURCE_SHA256:
            path = fake / name
            raw = path.read_bytes()
            path.write_bytes(raw + b'\0')
            with self.assertRaises(FormatError):
                build_evasion_assets(fake, out)
            self.assertFalse(out.exists())
            path.write_bytes(raw)


if __name__ == '__main__':
    unittest.main()
