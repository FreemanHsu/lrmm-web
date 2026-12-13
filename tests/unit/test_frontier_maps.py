"""Bind lazy script identities, collision data and directed travel to the same source."""
import _paths
from pathlib import Path
import json
import unittest
from frontier_index import index
from map_registered_regions import frontier, MAP_IDS, FRONTIER_IDS
from map_collision import load_collision

WEB = Path(__file__).resolve().parents[2] / 'web'


class FrontierTests(unittest.TestCase):
    def test_no_overlap(self):
        self.assertEqual(len(frontier()), 22)
        self.assertEqual(len(set(MAP_IDS + FRONTIER_IDS)), 37)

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
