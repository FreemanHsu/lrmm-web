"""Bind lazy script identities, collision data and directed travel to the same source."""
import _paths
from pathlib import Path
import json
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
import build_playable_maps
from frontier_index import checked_integrity, index
from map_registered_regions import frontier, MAP_IDS, FRONTIER_IDS, WALK_IDS, TRAVEL_IDS
from map_collision import load_collision

WEB = Path(__file__).resolve().parents[2] / 'web'


class FrontierTests(unittest.TestCase):
    def test_no_overlap(self):
        self.assertEqual(len(WALK_IDS), 22)
        self.assertEqual(TRAVEL_IDS, ('115', '183', '184'))
        self.assertEqual(len(frontier()), 25)
        self.assertEqual(len(set(MAP_IDS + FRONTIER_IDS)), 40)

    def test_frontier_build_scope(self):
        with patch.object(build_playable_maps, 'build') as build:
            build_playable_maps.main(['--frontier'])
            self.assertEqual(tuple(call.args[0] for call in build.call_args_list), FRONTIER_IDS)
            build.reset_mock()
            build_playable_maps.main(['--map', '015'])
            build.assert_called_once_with('015', output_dir=None, region_profile=build_playable_maps.PROFILE)

    def test_reject_mismatched_world_before_indexing(self):
        spec = frontier()['015']
        data = dict(map='015', label=spec['label'],
                    region_metadata={'source_sha256': {'map/015.xmp': spec['sha256']}})
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder / 'world.json').write_text(json.dumps(data))
            (folder / 'world-data.js').write_bytes(b'')
            for changes, reason in [({'label': 'wrong'}, '015 world identity'),
                                    ({'sha256': 'wrong'}, '015 XMP'),
                                    ({}, '015 world script')]:
                with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                    checked_integrity(folder, '015', {**spec, **changes})

    def test_caches(self):
        self.assertEqual(index(WEB), (WEB / 'frontier-index.js').read_text())
        for key in FRONTIER_IDS:
            with self.subTest(key=key):
                data = json.loads((WEB / 'maps' / key / 'world.json').read_bytes())
                self.assertIsNotNone(load_collision(data, key))
                with self.assertRaises(ValueError):
                    load_collision(data, '057')
                data['region_metadata']['decoder_provenance']['profile_manifest'] = 'tools/map-registered-regions.json'
                with self.assertRaises(ValueError):
                    load_collision(data, key)
