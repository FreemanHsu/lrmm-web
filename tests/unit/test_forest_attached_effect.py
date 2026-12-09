"""Finite ef810 pin/export and RGB565 checks; no config, network or PE disassembly."""
import _paths
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from build_forest_attached_effect import build_pack, build_forest_attached_effect, javascript
from forest_attached_effect import PROFILE, RESOURCES, SOURCE_SHA256, pack_from_sources, blend_rgb565
from ina import FormatError

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT/'docs/evidence/t860-forest-effect-source/ef810-pack.json'
CLIENT = Path(os.environ['LRMM_CLIENT_ROOT']) if os.environ.get('LRMM_CLIENT_ROOT') else None


class ForestPixelTests(unittest.TestCase):
    def test_archived_six_frames_against_independent_integer_oracle(self):
        fixture = json.loads(FIXTURE.read_text())
        self.assertEqual(fixture['source_sha256'], SOURCE_SHA256)
        self.assertEqual(fixture['steps'], list(range(6)))
        self.assertEqual(sum(len(f['pixels']) for f in fixture['frames']), 23334)
        for frame in fixture['frames']:
            for _, _, keep, color in frame['pixels']:
                for destination in (0, 0x20, 0x7e0, 0xffff, 0xf800, 0x1f, 0x4208):
                    red = (color//1024 % 32) + (destination//2048 % 32)*keep//30
                    green = (color//32 % 32) + (destination//64 % 32)*keep//30
                    blue = (color % 32) + (destination % 32)*keep//30
                    self.assertEqual(blend_rgb565(color, keep, destination),
                                     (red*2048 | green*64 | blue) % 65536)

    def test_incomplete_source_set_rejected(self):
        with self.assertRaises(FormatError):
            pack_from_sources({})


class ForestBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if CLIENT is None or not CLIENT.is_dir():
            raise unittest.SkipTest('Explicit LRMM_CLIENT_ROOT absent; fixture pixel test still runs')
        cls.sources = {name: (CLIENT/name).read_bytes() for name in SOURCE_SHA256}
        cls.pack = pack_from_sources(cls.sources)
        cls.base = Path(os.environ.get('LRMM_FOREST_TEST_TMP', ROOT/'var/t889/tests'))
        cls.base.mkdir(parents=True, exist_ok=True)

    def test_original_export_matches_t860_pixels_anchors_and_timeline(self):
        fixture = json.loads(FIXTURE.read_text())
        for key in ('frames', 'steps', 'offset', 'tick_ms', 'period_ms', 'action', 'direction',
                    'effect', 'source', 'draw_order', 'clock', 'pixel_fields', 'source_sha256'):
            self.assertEqual(self.pack[key], fixture[key], key)
        self.assertEqual(self.pack['profile'], PROFILE)
        self.assertEqual(self.pack['schema_version'], 2)
        self.assertEqual(self.pack['resources'], [385, 422])
        self.assertEqual(RESOURCES, (385, 422))
        self.assertNotIn('resource', self.pack)
        self.assertEqual(self.pack['metadata']['bounds'], [-46, -32, 47, 22])
        for frame, digest in zip(self.pack['frames'], self.pack['metadata']['decoded_frame_sha256']):
            import struct
            raw = b''.join(struct.pack('<HHBH', x, y, keep, color) for x, y, keep, color in frame['pixels'])
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)

    def test_every_original_file_pin_rejects_truncation_or_changed_bytes(self):
        for name in SOURCE_SHA256:
            for value in (self.sources[name][:-1], self.sources[name]+b'\0'):
                sources = dict(self.sources, **{name: value})
                with self.subTest(name=name), self.assertRaises(FormatError):
                    pack_from_sources(sources)

    def test_explicit_reproducible_output_manifest_and_safe_destination(self):
        with tempfile.TemporaryDirectory(dir=self.base) as temporary:
            output = Path(temporary)/'assets'
            manifest = build_forest_attached_effect(CLIENT, output)
            first = {f.name: f.read_bytes() for f in output.iterdir()}
            self.assertEqual(first['forest-attached-assets.js'], javascript(self.pack).encode())
            self.assertEqual(json.loads(first['ef810-pack.json']), self.pack)
            self.assertEqual(manifest['outputs'], {n: hashlib.sha256(first[n]).hexdigest()
                                                 for n in ('forest-attached-assets.js', 'ef810-pack.json')})
            build_forest_attached_effect(CLIENT, output)
            self.assertEqual(first, {f.name: f.read_bytes() for f in output.iterdir()})
            (output/'ef810-pack.json').unlink()
            (output/'ef810-pack.json').symlink_to(FIXTURE)
            with self.assertRaises(FormatError):
                build_forest_attached_effect(CLIENT, output)
        with self.assertRaises(FormatError):
            build_forest_attached_effect(CLIENT, CLIENT/'never-write')
        with self.assertRaises(FormatError):
            build_forest_attached_effect(CLIENT, CLIENT.parent)

    def test_missing_input_never_creates_output(self):
        with tempfile.TemporaryDirectory(dir=self.base) as temporary:
            output = Path(temporary)/'output'
            with self.assertRaises(FileNotFoundError):
                build_forest_attached_effect(Path(temporary)/'absent-client', output)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
