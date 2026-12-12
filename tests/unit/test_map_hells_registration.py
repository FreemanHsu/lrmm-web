"""002 and 063 are explicit preview registrations. Retain all preceding specifications."""
import _paths
import json
import unittest
from unittest.mock import patch

from build_world import MAPS
import build_playable_maps
import map_registered_regions as regions


class HellsRegistrationTest(unittest.TestCase):
    def test_manifest_and_cli(self):
        evidence = json.loads((_paths.ROOT/'tests/fixtures/map-hells.json').read_bytes())
        manifest = json.loads(regions.MANIFEST.read_bytes())
        self.assertEqual(set(manifest['maps']), set(MAPS))
        self.assertEqual(set(regions.MAP_IDS), set(MAPS))
        self.assertEqual(regions.sha(regions.MANIFEST.read_bytes()), evidence['manifest_sha256'])
        self.assertEqual(regions.MANIFEST_SHA256, evidence['manifest_sha256'])
        for mid, name in [('002', '黑尔斯波入口'), ('063', '黑尔斯波')]:
            spec = manifest['maps'].pop(mid)
            self.assertEqual(spec, evidence['maps'][mid]['source'])
            row = bytes.fromhex(spec['sct_row']['hex']).decode('gb18030').rstrip().split('\t')
            self.assertEqual((int(row[0]), row[1], row[5]), (int(mid), name, '0'))
            self.assertEqual(MAPS[mid], {'label': name, 'preview': MAPS['006']['preview']})
            with self.assertRaisesRegex(ValueError, 'source identity'):
                regions.prepare(mid, b'', {}, lambda _: self.fail('unexpected read'), profile=regions.PROFILE)
            with patch.object(build_playable_maps, 'build') as build:
                build_playable_maps.main(['--map', mid, '--output-dir', 'isolated'])
            build.assert_called_once_with(mid, output_dir='isolated', region_profile=regions.PROFILE)
        previous = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
        self.assertEqual(regions.sha(previous), evidence['previous_manifest_sha256'])
