"""017 registration/CLI and fail-closed region pins; synthetic XMP for mutations."""
import _paths
import copy
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch, call

import build_playable_maps
from build_world import MAPS, preview_positions
import map_registered_regions as regions

REPO = Path(__file__).resolve().parents[2]


class Map017RegistrationTest(unittest.TestCase):
    def setUp(self):
        self.evidence = json.loads((REPO/'docs/evidence/t599-map017-source.json').read_text())
        self.manifest = json.loads(regions.MANIFEST.read_bytes())

    def test_explicit_registration_and_manifest_pins(self):
        self.assertEqual(set(MAPS), {'002', '003', '006', '014', '017', '023', '025', '057', '059', '063', '111', '112', '113', '114', '130'})
        self.assertEqual(set(MAPS), set(regions.MAP_IDS))
        self.assertEqual(MAPS['017']['label'], '米格瑞塔东海岸')
        self.assertEqual(MAPS['017']['preview'], MAPS['130']['preview'])
        self.assertNotIn('spawn', MAPS['017'])
        self.assertEqual(self.manifest['maps']['017'], self.evidence['source'])
        self.assertEqual(regions.sha(regions.MANIFEST.read_bytes()), regions.MANIFEST_SHA256)
        successor = json.loads((REPO/'docs/evidence/t604-route-assets-source.json').read_text())
        self.assertEqual(successor['previous_manifest_sha256'], self.evidence['manifest_sha256'])
        newest = json.loads((REPO/'docs/evidence/t795-map113-source.json').read_text())
        self.assertEqual(newest['previous_manifest_sha256'], successor['manifest_sha256'])
        current = json.loads((REPO/'docs/evidence/t803-map114-source.json').read_text())
        self.assertEqual(current['previous_manifest_sha256'], newest['manifest_sha256'])
        added = json.loads((REPO/'docs/evidence/t925-map006-source.json').read_text())
        self.assertEqual(added['previous_manifest_sha256'], current['manifest_sha256'])
        next_map = json.loads((REPO/'docs/evidence/t942-map014-source.json').read_text())
        self.assertEqual(next_map['previous_manifest_sha256'], added['manifest_sha256'])
        successor = json.loads((REPO/'tests/fixtures/map025.json').read_text())
        self.assertEqual(successor['previous_manifest_sha256'], next_map['manifest_sha256'])
        hells = json.loads((REPO/'tests/fixtures/map-hells.json').read_text())
        self.assertEqual(hells['previous_manifest_sha256'], successor['manifest_sha256'])
        self.assertEqual(regions.sha(regions.MANIFEST.read_bytes()), hells['manifest_sha256'])

    def test_preview_is_offline_and_uses_all_collision_bits(self):
        grid = dict(width=4, height=4, cells=[(0, 0, 0)]*16)
        self.assertEqual(preview_positions(grid, MAPS['017']), dict(
            spawn=[1, 1], pet_spawn=[0, 1], preview=MAPS['017']['preview']))
        for bit in (1, 2, 4):
            grid['cells'] = [(bit, 0, 0)]*16
            with self.assertRaisesRegex(ValueError, 'No clear 3x3'):
                preview_positions(grid, MAPS['017'])

    def test_targeted_cli_builds_only_requested_map_with_reviewed_profile(self):
        with patch.object(build_playable_maps, 'build') as build:
            build_playable_maps.main(['--map', '017', '--output-dir', 'isolated'])
        build.assert_called_once_with('017', output_dir='isolated', region_profile=regions.PROFILE)

    def test_default_cli_preserves_existing_maps_and_includes_017_once(self):
        with patch.object(build_playable_maps, 'build') as build:
            build_playable_maps.main(['--output-dir', 'isolated'])
        self.assertEqual(build.call_args_list, [call(mid, output_dir='isolated',
            region_profile=regions.PROFILE) for mid in MAPS])

    def synthetic(self, mutate=None):
        spec = self.manifest['maps']['017']
        tail = bytes.fromhex(self.evidence['tail_hex'])
        data = (struct.pack('<B4I2H', 0, 0, 0, 256, 256, 8, 0) + bytes(256*256*5)
                + struct.pack('<I', 6) + bytes(6*16) + struct.pack('<I', 1238)
                + bytes(1238*34) + tail)
        parsed = {k: spec[k] for k in ('header_flag', 'width', 'height', 'tile_set', 'second_set', 'tail_offset')}
        parsed.update(objects=[{}]*1238, tail=tail)
        row = bytes.fromhex(spec['sct_row']['hex'])
        prefix = b'x\n'*15
        plain = prefix + b'x'*(490-len(prefix)-1) + b'\n' + row
        manifest = copy.deepcopy(self.manifest)
        manifest['maps']['017']['sha256'] = regions.sha(data)
        if mutate:
            data, parsed, plain = mutate(data, parsed, plain)
        raw = json.dumps(manifest).encode()
        with patch.object(Path, 'read_bytes', return_value=raw), \
             patch.object(regions, 'MANIFEST_SHA256', regions.sha(raw)), \
             patch.object(regions, 'decode_static_sct', return_value=plain):
            return regions.prepare('017', data, parsed, lambda p: b'synthetic SCT', profile=regions.PROFILE)

    def test_017_order_repeated_labels_and_complete_tail(self):
        result = self.synthetic()
        self.assertEqual(result['ordered_regions'], self.evidence['ordered_regions'])
        self.assertEqual([r['label'] for r in result['ordered_regions']],
                         [2, 1, 3, 3, 4, 1, 254, 101, 101, 101, 101, 102, 103])
        self.assertEqual((result['static_label'], result['tail']['suffix_bytes'],
                          result['tail']['background_byte'], result['tail']['bytes']), (0, 0, 0, 132))
        self.assertEqual(result['tail']['scope'], 'region_background_layout')

    def test_unknown_source_tail_geometry_and_sct_never_silently_accepted(self):
        for at in (0, 21, 369897, 370028):
            with self.subTest(at=at), self.assertRaisesRegex(ValueError, 'source identity'):
                self.synthetic(lambda d, p, s: (d[:at]+bytes([d[at]^1])+d[at+1:], p, s))
        for key, value in (('width', True), ('tail_offset', 0), ('objects', []), ('tail', b'')):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'parsed registered'):
                self.synthetic(lambda d, p, s: (d, {**p, key:value}, s))
        row = bytes.fromhex(self.evidence['source']['sct_row']['hex'])
        with self.assertRaisesRegex(ValueError, 'SCT row'):
            self.synthetic(lambda d, p, s: (d, p, s+row))
        with self.assertRaisesRegex(ValueError, 'SCT row'):
            self.synthetic(lambda d, p, s: (d, p, s.replace(b'17\t', b'18\t')))


if __name__ == '__main__':
    unittest.main()
