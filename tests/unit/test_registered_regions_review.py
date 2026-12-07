"""T327 independent synthetic oracles; never reads original client/configuration."""
import _paths
import copy
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

import build_world
import map_region_assets as legacy
import map_registered_regions as regions


class RegisteredRegionsReview(unittest.TestCase):
    def prepare(self, *, records=None, background=9, suffix=None, fields=None,
                change_spec=None):
        # Deliberately synthetic complete envelope. No production/fixture pins are reused.
        records = records if records is not None else [(255, 2, 7, 11, 19), (0, 0, 0, 255, 255), (255, 3, 8, 12, 20)]
        suffix = bytes(range(108)) if suffix is None else suffix
        fields = fields or [b'57', b'synthetic', b'31', b'41', b'51', b'0', b'71', b'81']
        row = b'\t'.join(fields) + b'\r\n'
        tail = bytes([len(records)]) + b''.join(struct.pack('<5h', *r) for r in records) + bytes([background]) + suffix
        data = struct.pack('<B4I2H', 3, 0, 0, 256, 256, 2, 3) + bytes(256*256*5) + bytes(8) + tail
        spec = dict(header_flag=3, width=256, height=256, tile_set=2, second_set=3,
                    name_count=0, object_count=0, tail_offset=len(data)-len(tail),
                    bytes=len(data), sha256=regions.sha(data), region_count=len(records),
                    tail_sha256=regions.sha(tail), background_byte=background,
                    suffix_bytes=len(suffix), suffix_sha256=regions.sha(suffix),
                    sct_row=dict(line=2, offset=2, hex=row.hex()))
        parsed = {k: spec[k] for k in ('header_flag', 'width', 'height', 'tile_set', 'second_set', 'tail_offset')}
        parsed.update(objects=[], tail=tail)
        if change_spec:
            change_spec(spec)
        raw = json.dumps({'maps': {'057': spec}}).encode()
        before = copy.deepcopy(parsed)
        with patch.object(Path, 'read_bytes', return_value=raw), \
             patch.object(regions, 'MANIFEST_SHA256', regions.sha(raw)), \
             patch.object(regions, 'decode_static_sct', return_value=b'x\n'+row):
            result = regions.prepare('057', data, parsed, lambda p: b'explicit synthetic ciphertext', profile=regions.PROFILE)
        self.assertEqual(parsed, before)
        return result

    def test_asymmetric_five_fields_duplicate_and_zero_labels_keep_order(self):
        result = self.prepare()
        self.assertEqual(result['ordered_regions'], [
            {'label': 255, 'xmin': 2, 'xmax': 7, 'ymin': 11, 'ymax': 19},
            {'label': 0, 'xmin': 0, 'xmax': 0, 'ymin': 255, 'ymax': 255},
            {'label': 255, 'xmin': 3, 'xmax': 8, 'ymin': 12, 'ymax': 20},
        ])
        for row in result['ordered_regions']:
            self.assertEqual(tuple(row), ('label', 'xmin', 'xmax', 'ymin', 'ymax'))
            self.assertTrue(all(type(v) is int for v in row.values()))
        self.assertEqual(result['tail']['background_byte'], 9)
        self.assertEqual(bytes.fromhex(result['tail']['suffix_hex']), bytes(range(108)))
        self.assertEqual(result['tail']['suffix_bytes'], 108)

    def test_label_is_sixth_field_not_neighboring_numeric_columns(self):
        self.assertEqual(self.prepare()['static_label'], 0)
        for label in (b'1', b'-1', b'256', b'00'):
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, 'static label'):
                self.prepare(fields=[b'57', b'synthetic', b'0', b'0', b'0', label, b'0', b'0'])

    def test_deep_signed_geometry_rejects_invalid_words_despite_synthetic_pins(self):
        for record in ((-1, 2, 7, 11, 19), (256, 2, 7, 11, 19),
                       (1, -1, 7, 11, 19), (1, 8, 7, 11, 19),
                       (1, 2, 256, 11, 19), (1, 2, 7, 20, 19),
                       (1, 2, 7, 11, 256)):
            with self.subTest(record=record), self.assertRaisesRegex(ValueError, 'region geometry'):
                self.prepare(records=[record])

    def test_pinned_background_and_suffix_cannot_drift(self):
        for change in (lambda s: s.update(background_byte=1),
                       lambda s: s.update(suffix_sha256=regions.sha(bytes(108)))):
            with self.assertRaisesRegex(ValueError, 'tail remainder'):
                self.prepare(change_spec=change)
        for change in (lambda s: s.update(suffix_bytes=0), lambda s: s.update(region_count=2)):
            with self.assertRaisesRegex(ValueError, 'tail identity'):
                self.prepare(change_spec=change)

    def test_default_region_path_is_zero_io(self):
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('unexpected read')), \
             patch.object(Path, 'read_text', side_effect=AssertionError('unexpected read')):
            self.assertIsNone(legacy.prepare('057', object(), object(), lambda _: self.fail('read')))

    def test_both_profiles_reject_even_falsey_mixes_before_io(self):
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('unexpected read')), \
             patch.object(Path, 'mkdir', side_effect=AssertionError('unexpected write')):
            for profile, mid in ((regions.PROFILE, '057'), (legacy.PROFILE, '176')):
                for field in ('ina_profile', 'reference_profile'):
                    for value in (False, 0, '', [], {}):
                        with self.subTest(profile=profile, field=field, value=value), self.assertRaisesRegex(ValueError, 'mixed profiles'):
                            build_world.build(mid, region_profile=profile, **{field: value})


if __name__ == '__main__':
    unittest.main()
