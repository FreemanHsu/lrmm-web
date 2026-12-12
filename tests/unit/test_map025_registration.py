"""Map 025 source pins, CLI registration and preservation of the 12 earlier maps."""
import _paths
import json
import unittest
from unittest.mock import patch

from build_world import MAPS
import build_playable_maps
import map_initial_reference as initial
import map_registered_regions as regions


class Map025RegistrationTest(unittest.TestCase):
    def test_exact_manifest_delta_and_projection(self):
        evidence = json.loads((_paths.ROOT/'tests/fixtures/map025.json').read_text())
        manifest = json.loads(regions.MANIFEST.read_bytes())
        self.assertEqual(set(manifest['maps']), set(MAPS))
        for mid in ('002', '063'):
            manifest['maps'].pop(mid)
        historical = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
        self.assertEqual(regions.sha(historical), evidence['manifest_sha256'])
        self.assertEqual(manifest['maps'].pop('025'), evidence['source'])
        previous = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
        self.assertEqual(regions.sha(previous), evidence['previous_manifest_sha256'])
        self.assertEqual(MAPS['025']['label'], '彼斯克罗')
        self.assertEqual(MAPS['025']['preview'], MAPS['014']['preview'])
        self.assertEqual(MAPS['025']['reference_profile'], initial.PROFILE)
        self.assertEqual([k for k, v in MAPS.items() if 'reference_profile' in v], ['025'])
        self.assertEqual(initial.diagnostic(initial.manifest(), '025')['map_sha256'], evidence['source']['sha256'])
        with self.assertRaisesRegex(ValueError, 'source identity'):
            regions.prepare('025', b'', {}, lambda _: self.fail('unexpected read'), profile=regions.PROFILE)
        with patch.object(build_playable_maps, 'build') as build:
            build_playable_maps.main(['--map', '025', '--output-dir', 'isolated'])
        build.assert_called_once_with('025', output_dir='isolated', region_profile=regions.PROFILE)
