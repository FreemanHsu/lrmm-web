"""Finite projection identity and rejection contract; no original client required."""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import re
import unittest

from build_world import build
from ina import parse_ina_bytes
import map_initial_reference as ref
from map_object_assets import static_bounds_texture

REPO = Path(__file__).resolve().parents[2]


class InitialReferenceTest(unittest.TestCase):
    def setUp(self):
        self.m = ref.manifest()

    def test_manifest_is_derived_from_unchanged_reviewed_evidence(self):
        for relative, digest in self.m['provenance'].items():
            self.assertEqual(hashlib.sha256((REPO/relative).read_bytes()).hexdigest(), digest)
        placements = json.loads((REPO/'tests/fixtures/t306-missing-map-actions/placements.json').read_text())
        for key in ('maps', 'objects', 'resources'):
            self.assertEqual(self.m[key], placements[key])
        evidence = json.loads((REPO/'docs/evidence/t306-root-original.json').read_text())
        self.assertEqual(self.m['outcomes'], evidence['analysis']['objects'])
        self.assertEqual(len(self.m['objects']), 70)

    def test_renderer_pins_match_production_manifest_exactly(self):
        script = (REPO/'web/map-object-renderer.js').read_text()
        table = re.search(r'const INITIAL_PINS=(.*);\n', script).group(1)
        self.assertEqual(json.loads(table), ref.browser_contract())

    def test_default_and_known_non_target_keep_strict_path(self):
        def forbidden(_):
            self.fail('unexpected resource read')
        self.assertIsNone(ref.prepare('056', b'', {}, forbidden))
        self.assertIsNone(ref.prepare('072', b'', {}, forbidden, profile=ref.PROFILE))
        self.assertIsNone(ref.prepare('057', b'', {}, forbidden, profile=ref.PROFILE))
        with self.assertRaisesRegex(ValueError, 'unknown profile'):
            build(reference_profile='unknown')
        with self.assertRaisesRegex(ValueError, 'map source identity'):
            ref.prepare('056', b'', {}, forbidden, profile=ref.PROFILE)

    def test_all_resolutions_preserve_original_fields(self):
        for source in self.m['objects']:
            row = next(r for r in self.m['outcomes'] if (r['map_id'], r['object_id']) == (source['map_id'], source['id']))
            obj = ref.projected_object(source, row)
            ina = parse_ina_bytes((REPO/'tests/fixtures/t306-missing-map-actions'/f"{source['resource']}.ina").read_bytes())
            ref.validate_resolution(obj, row, ina, row['frame'], False)
            for k, v in source.items():
                if k != 'map_id': self.assertEqual(obj[k], v)
            for key, value in [('step', 1), ('direction', 1), ('effective_action', 0),
                               ('animation_enabled', True), ('native_visible', False)]:
                with self.subTest(id=obj['id'], key=key), self.assertRaises(ValueError):
                    ref.validate_resolution(dict(obj, **{key: value}), row, ina, row['frame'], False)
            with self.assertRaises(ValueError):
                ref.validate_resolution(obj, row, ina, row['frame'], True)
            changed = copy.deepcopy(obj); changed['raw'][26] = 1
            with self.assertRaises(ValueError):
                ref.validate_resolution(changed, row, ina, row['frame'], False)

    def test_no_write_is_exact_two_placements_without_pixel_storage(self):
        for row in (r for r in self.m['outcomes'] if not r['frame_in_bounds']):
            source = next(o for o in self.m['objects'] if o['map_id'] == row['map_id'] and o['id'] == row['object_id'])
            obj = ref.projected_object(source, row)
            ina = parse_ina_bytes((REPO/'tests/fixtures/t306-missing-map-actions/ob016.ina').read_bytes())
            t = static_bounds_texture(obj, row, ina, 7, False)
            self.assertEqual((t['w'], t['h'], t['dx'], t['dy'], t['frame'], t['dimension_query_frame']), (22, 21, -10, -11, 7, 5))
            self.assertFalse({'image', 'sx', 'sy', 'sparse_frame'} & t.keys())
            for key, value in [('id', 532), ('category', 2), ('x', 0), ('action', 7)]:
                with self.assertRaises(ValueError):
                    static_bounds_texture(dict(obj, **{key: value}), row, ina, 7, False)
            with self.assertRaises(ValueError):
                static_bounds_texture(obj, dict(row, map_id='unknown'), ina, 7, False)
            with self.assertRaises(ValueError):
                static_bounds_texture(obj, row, ina, 5, False)

    def test_layer_direction_step_and_shadow_expansion_rejected(self):
        row = next(r for r in self.m['outcomes'] if r['resource'] == 'ob043')
        source = next(o for o in self.m['objects'] if o['map_id'] == row['map_id'] and o['id'] == row['object_id'])
        obj = ref.projected_object(source, row)
        original = parse_ina_bytes((REPO/'tests/fixtures/t306-missing-map-actions/ob043.ina').read_bytes())
        for field, value in [('rotation', 1), ('raw_aux', [1, 0, 0]), ('order', [1]), ('flags', 0), ('frame', 0)]:
            ina = copy.deepcopy(original); ina['actions'][7]['steps'][0]['layers'][0][field] = value
            with self.assertRaises(ValueError): ref.validate_resolution(obj, row, ina, 28, False)
        for field, value in [('directions', 2), ('banks', [1]*8), ('strides', [1]*8)]:
            with self.assertRaises(ValueError): ref.validate_resolution(obj, row, dict(original, **{field: value}), 28, False)


if __name__ == '__main__': unittest.main()
