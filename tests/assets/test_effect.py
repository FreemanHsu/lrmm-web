"""Pinned originals checked against the committed independent T008 report."""
import _paths
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest

from PIL import Image
from build_effect import build_effect, reference_frame
from effect import ES017_AN_SHA256, ES017_INA_SHA256, decode_effect_an, parse_effect_ina
from ina import FormatError, parse_ina, parse_ina_bytes

PROJECT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))
OUTPUT = PROJECT / 'var/effect-build/tests'


class EffectAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sprite = CLIENT / 'data/sprite'
        missing = [name for name in ('es017.an', 'es017.ina', 'hg000.ina') if not (cls.sprite / name).is_file()]
        if missing:
            raise unittest.SkipTest('Original resources unavailable; set LRMM_CLIENT_ROOT: ' + ', '.join(missing))
        OUTPUT.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=OUTPUT)
        cls.addClassCleanup(cls.temp.cleanup)
        cls.output = Path(cls.temp.name) / 'first'
        cls.report = json.loads((PROJECT / 'docs/evidence/t008-effect-offline.json').read_text())
        cls.an_data = (cls.sprite / 'es017.an').read_bytes()
        cls.ina_data = (cls.sprite / 'es017.ina').read_bytes()
        cls.an = decode_effect_an(cls.an_data)
        cls.ina = parse_effect_ina(cls.sprite / 'es017.ina')
        cls.manifest = build_effect(CLIENT, cls.output)

    def test_every_frame_hash_boundary_and_record_against_independent_report(self):
        self.assertEqual(hashlib.sha256(self.an_data).hexdigest(), ES017_AN_SHA256)
        self.assertEqual(hashlib.sha256(self.ina_data).hexdigest(), ES017_INA_SHA256)
        frames, expected = self.an['frames'], self.report['an']['frames']
        self.assertEqual(len(frames), 20)
        self.assertEqual(sum(len(f['pixels']) for f in frames), 101649)
        for frame, evidence in zip(frames, expected):
            with self.subTest(frame=frame['index']):
                self.assertEqual(frame['source_offset'], evidence['offset'])
                self.assertEqual(frame['next_offset'], evidence['next_offset'])
                self.assertEqual([frame['x'], frame['y']], evidence['anchor'])
                self.assertEqual([frame['width'], frame['height']], evidence['dimensions'])
                self.assertEqual(frame['records'], evidence['records'])
                self.assertEqual(frame['payload_bytes'], evidence['payload_bytes'])
                self.assertEqual(len(frame['pixels']), evidence['pixels'])
                # Repack exported pixels, not just trusting the parser's hash field.
                packed = b''.join(struct.pack('<HHBH', *p) for p in frame['pixels'])
                digest = hashlib.sha256(packed).hexdigest()
                self.assertEqual(digest, evidence['decoded_xy_keep_rgb555_sha256'])
                self.assertEqual(frame['decoded_xy_keep_rgb555_sha256'], digest)
                for record, ref in zip(frame['record_stream'], evidence['first_records']):
                    self.assertEqual(record['source_offset'], ref['offset'])
                    self.assertEqual(record['next_offset'] - record['source_offset'], ref['bytes'])
                    self.assertEqual((record['skip'], record['run']), (ref['skip'], ref['run']))

    def test_ina_pinned_tail_raw_schema_and_normal_parser_regression(self):
        self.assertEqual((self.ina['size'], self.ina['consumed_bytes'], self.ina['trailer_hex']), (6419, 6416, '000000'))
        self.assertEqual(self.ina['compatibility'], 'es017-pinned-three-zero-tail')
        self.assertEqual([a['id'] for a in self.ina['actions']], [0])
        self.assertEqual([s['layers'][0]['frame'] for s in self.ina['actions'][0]['steps']],
                         self.report['ina']['layer0_frame_refs'])
        with self.assertRaisesRegex(FormatError, 'Unexpected tail'):
            parse_ina(self.sprite / 'es017.ina')
        with self.assertRaisesRegex(FormatError, 'Unexpected tail'):
            parse_ina_bytes(self.ina_data)
        raw = parse_ina_bytes(self.ina_data[:6416], source='es017.ina')
        self.assertEqual({k: v for k, v in self.ina.items() if k in raw and k != 'size'},
                         {k: v for k, v in raw.items() if k != 'size'})
        normal = parse_ina(self.sprite / 'hg000.ina')
        wrapped = parse_effect_ina(self.sprite / 'hg000.ina')
        self.assertEqual({k: wrapped[k] for k in normal}, normal)
        self.assertEqual([len(a['steps']) for a in normal['actions']], [15, 24, 18, 20, 18, 1, 19, 21, 17])
        path = Path(self.temp.name) / 'renamed.ina'
        path.write_bytes(self.ina_data)
        self.assertEqual(parse_effect_ina(path)['compatibility'], 'es017-pinned-three-zero-tail')
        for bad in (self.ina_data + b'\0', self.ina_data[:-1], self.ina_data[:-3] + b'\0\0\1',
                    self.ina_data[:12] + b'x' + self.ina_data[13:]):
            path.write_bytes(bad)
            with self.assertRaises(FormatError):
                parse_effect_ina(path)

    def test_manifest_raw_export_and_reproducible_build(self):
        result = self.manifest
        self.assertEqual(result['timeline']['step_count'], 80)
        self.assertEqual(result['timeline']['frame_count'], 20)
        self.assertIsNone(result['timeline']['milliseconds_per_step'])
        self.assertEqual([s['frame'] for s in result['timeline']['steps']], [i // 4 for i in range(80)])
        self.assertEqual(result['draw']['passes'][1], dict(action=1, position='after_actor', missing=True, behavior='no-op'))
        self.assertEqual(result['draw']['logical_offset'], [0, 85])
        self.assertEqual(json.loads((self.output / 'pixels.json').read_text()), self.an)
        self.assertEqual(json.loads((self.output / 'effect.json').read_text()), result)
        second = Path(self.temp.name) / 'second'
        self.assertEqual(build_effect(CLIENT, second), result)
        for filename in ('pixels.json', 'effect.json', 'rgb565-reference-contact-sheet.png'):
            self.assertEqual((self.output / filename).read_bytes(), (second / filename).read_bytes())
        with Image.open(self.output / 'rgb565-reference-contact-sheet.png') as image:
            self.assertEqual(image.mode, 'RGB')
            self.assertGreater(image.width, 500)
            self.assertGreater(image.height, 400)

    def test_reference_keeps_skip_and_applies_recorded_black(self):
        image = reference_frame(self.an['frames'][0], 0xffff)
        self.assertEqual(image.getpixel((0, 0)), (255, 255, 255))  # Skip retains low green bit too.
        self.assertEqual(image.getpixel((23, 0)), (239, 235, 239))  # Black keep29 => 0xef5d.
        self.assertEqual(image.getpixel((28, 1)), (231, 235, 239))  # Known 0xe75d.
        # Independently evaluate all 101649 samples and both reference backgrounds.
        for frame in self.an['frames']:
            for destination in (0, 0x4208, 0xffff):
                preview = reference_frame(frame, destination)
                for x, y, k, color in frame['pixels']:
                    channel5 = []
                    for ss, ds in ((10, 11), (5, 6), (0, 0)):
                        d = (destination >> ds) & 31
                        v = d * 8 * k
                        q = ((((v * -2004318071) >> 32) + v) >> 4) >> 3
                        channel5.append(((color >> ss) & 31) + q)
                    r, g, b = channel5
                    # Green output is 2*g in its native six-bit channel.
                    expected = ((r << 3) | (r >> 2), (g << 3) | (g >> 3), (b << 3) | (b >> 2))
                    self.assertEqual(preview.getpixel((x, y)), expected)

    def test_unknown_source_and_output_locations_rejected_before_writing(self):
        fake = Path(self.temp.name) / 'fake'
        sprite = fake / 'data/sprite'
        sprite.mkdir(parents=True)
        (sprite / 'es017.an').write_bytes(self.an_data + b'\0')
        (sprite / 'es017.ina').write_bytes(self.ina_data)
        output = Path(self.temp.name) / 'rejected'
        with self.assertRaisesRegex(FormatError, 'AN SHA-256'):
            build_effect(fake, output)
        self.assertFalse(output.exists())
        (sprite / 'es017.an').write_bytes(self.an_data)
        (sprite / 'es017.ina').write_bytes(self.ina_data[:-3])
        with self.assertRaisesRegex(FormatError, 'INA SHA-256'):
            build_effect(fake, output)
        self.assertFalse(output.exists())
        for location in (PROJECT / 'web', CLIENT / 'data', fake):
            with self.assertRaises(ValueError):
                build_effect(fake, location)


if __name__ == '__main__':
    unittest.main()
