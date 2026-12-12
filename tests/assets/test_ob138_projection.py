"""T297 explicit-source acceptance. All build/test output stays in var/t297."""
import _paths
from _map_catalog import REGISTERED_MAPS
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from ina import FormatError, parse_ina_bytes, resolve
import ina_enabled_projection as projection
from audit_map_references import Auditor
from build_world import MAPS, build
from verify_ob138_projection import verify
from test_map_object_build import EXPECTED

REPO = Path(__file__).resolve().parents[2]
OUT = REPO/'var/t297'


class Ob138ProjectionAssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if 'LRMM_CLIENT_ROOT' not in os.environ:
            raise RuntimeError('explicit LRMM_CLIENT_ROOT required; no config fallback')
        cls.client = Path(os.environ['LRMM_CLIENT_ROOT'])
        cls.root = cls.client/'data'
        cls.data = (cls.root/'objects/ob138.ina').read_bytes()
        cls.an = (cls.root/'objects/ob138.an').read_bytes()
        OUT.mkdir(parents=True, exist_ok=True)
        os.environ['LRMM_CONFIG'] = str(OUT/'config-must-not-exist.json')
        if Path(os.environ['LRMM_CONFIG']).exists():
            raise RuntimeError('config sentinel must not exist')

    def test_all_actions_omit_disabled_and_preserve_source(self):
        raw = bytes(self.data)
        with self.assertRaisesRegex(FormatError, 'truncated at 4597'):
            parse_ina_bytes(raw)
        result = projection.project_ob138_enabled(raw, self.an)
        self.assertEqual(result['kind'], 'enabled_layer_projection')
        self.assertEqual(result['projection']['disabled_tail_bytes_missing'], 12)
        self.assertTrue(result['projection']['source_incomplete'])
        self.assertEqual(len(result['actions']), 48)
        for aid, action in enumerate(result['actions']):
            self.assertEqual(action['id'], aid)
            step = action['steps'][0]
            self.assertEqual(step['layers'], [dict(layer=0, order=[0], frame=aid, rotation=0, raw_aux=[0, 0, 0], flags=32)])
            self.assertEqual(resolve(result, action, step, 0, 0), (aid, False))
        self.assertEqual(self.data, raw)
        with self.assertRaises(FormatError):
            projection.load_map_ina('ob138', raw, self.an)
        for profile in (None, projection.PROFILE):
            with self.assertRaises(FormatError):
                projection.load_map_ina('ob362', (self.root/'objects/ob362.ina').read_bytes(), b'', profile=profile)

    def test_modified_sources_and_semantic_guards_reject(self):
        # Ordinary identity gate; also test semantic guards under a test-only
        # repinned digest, ensuring accidentally changing a whitelist is insufficient.
        changes = {0: 2, 4: 0, 5: 1, 10: 1, 11: 1, 12: ord('x'),
                   412: 47, 444: 47, 448: 2, 452: 1, 484: 1, 488: 2,
                   492: 1, 496: 0, 506: 1, 507: 1, 509: 1, 510: 1, 513: 0,
                   4548: 1, 4551: 1, 4555: 0}
        for offset, value in changes.items():
            changed = bytearray(self.data); changed[offset] = value; changed = bytes(changed)
            with self.subTest(offset=offset):
                with self.assertRaisesRegex(FormatError, 'identity'):
                    projection.project_ob138_enabled(changed, self.an)
                with patch.object(projection, 'INA_SHA256', hashlib.sha256(changed).hexdigest()):
                    with self.assertRaises(FormatError):
                        projection.project_ob138_enabled(changed, self.an)
        for data in (self.data[:4548], self.data[:4555], self.data[:-1], self.data+b'\0'*12):
            with self.assertRaisesRegex(FormatError, 'identity'):
                projection.project_ob138_enabled(data, self.an)
        for an in (self.an[:-1], self.an[:10]+bytes([self.an[10]^1])+self.an[11:]):
            with self.assertRaisesRegex(FormatError, 'AN source identity'):
                projection.project_ob138_enabled(self.data, an)

    def test_bounded_evidence_audit_and_resource_pixels(self):
        report = verify(self.client)
        self.assertEqual((report['groups'], report['objects'], len(report['frames'])), (182, 2714, 48))
        self.assertEqual(report['objects_by_map'], {'072': 522, '073': 1111, '074': 319, '075': 762})
        (OUT/'asset-verification.json').write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))

    def test_registered_four_maps_byte_identical_under_explicit_profile(self):
        self.assertEqual(set(MAPS), REGISTERED_MAPS)
        for mid, (world_hash, atlas_hash) in EXPECTED.items():
            with self.subTest(map=mid), contextlib.redirect_stdout(io.StringIO()):
                build(mid, output_dir=OUT/'registered', ina_profile=projection.PROFILE)
            folder = OUT/'registered' if mid == '057' else OUT/'registered/maps'/mid
            for name, digest in [('world.json', world_hash), ('objects-atlas.png', atlas_hash)]:
                self.assertEqual(hashlib.sha256((folder/name).read_bytes()).hexdigest(), digest)

    def test_temporary_072_explicit_profile_keeps_provenance(self):
        spec = dict(label='T297 offline source 072', preview=dict(MAPS['130']['preview']))
        with patch.dict(MAPS, {'072': spec}), contextlib.redirect_stdout(io.StringIO()):
            result = build('072', output_dir=OUT/'preview', ina_profile=projection.PROFILE)
        self.assertNotIn('072', MAPS)
        diagnostic = result['ina_projections']['ob138']
        self.assertEqual(diagnostic['profile'], projection.PROFILE)
        self.assertTrue(diagnostic['source_incomplete'])
        self.assertEqual(diagnostic['ina_sha256'], projection.INA_SHA256)
        report = json.loads((OUT/'preview/maps/072/world-validation.json').read_text())
        self.assertEqual(report['ina_projections']['ob138'], diagnostic)
        self.assertEqual(sum(o['resource'] == 'ob138' for o in result['objects']), 522)
        for t in result['textures']:
            if t['source'] == 'ob138.an':
                self.assertNotIn('render_kind', t)
                self.assertFalse(t['mirror'])
        # Default strict path must still fail for this same temporary map.
        with patch.dict(MAPS, {'072': spec}), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(FormatError, 'truncated at 4597'):
                build('072', output_dir=OUT/'strict-rejected')


if __name__ == '__main__':
    unittest.main()
