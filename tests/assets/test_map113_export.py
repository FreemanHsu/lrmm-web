"""113 original grids, placements, ordered regions and all atlas pixels.

Reuses the established T604 reference checks, including independent object RLE.
Only reads isolated LRMM_MAP113_EXPORT_ROOT (or the configured web cache).
"""
import _paths
import json
import os
from pathlib import Path
import unittest
from decode import ROOT, OUT
from build_world import parse_map
import map_registered_regions as regions
from test_quest2_maps_export import RouteMapChecks

REPO = Path(__file__).resolve().parents[2]


class Map113ExportTest(RouteMapChecks, unittest.TestCase):
    MID = '113'

    @classmethod
    def setUpClass(cls):
        cls.output = Path(os.environ.get('LRMM_MAP113_EXPORT_ROOT', str(OUT)))
        cls.folder = cls.output/'maps/113'
        cls.world = json.loads((cls.folder/'world.json').read_text())
        cls.report = json.loads((cls.folder/'world-validation.json').read_text())
        cls.evidence = json.loads((REPO/'docs/evidence/t795-map113-source.json').read_text())
        cls.raw = (ROOT/'map/113.xmp').read_bytes()
        cls.original = parse_map(cls.raw)

    def test_original_113_counts_and_published_file_hashes(self):
        from hashlib import sha256
        self.assertEqual((len(self.raw),len(self.world['objects']),len(self.world['textures'])),
                         (380999,1562,77))
        self.assertEqual(self.evidence['ground_frame_count'],272)
        self.assertEqual(self.evidence['actual_resources'],['ob043','ob256','ob257','ob258','ob259'])
        self.assertEqual(len(self.report['source_sha256']),13)
        self.assertEqual(set(self.evidence['output_sha256']),
                         {'world.json','world-data.js','world-validation.json','ground-atlas.png','objects-atlas.png'})
        expected = regions.prepare('113', self.raw, self.original,
                                   lambda relative: (ROOT/relative).read_bytes(), profile=regions.PROFILE)
        for name,digest in self.evidence['output_sha256'].items():
            raw = (self.folder/name).read_bytes()
            if name in ('world.json', 'world-data.js', 'world-validation.json'):
                if name == 'world-data.js':
                    prefix = b'window.MAP_WORLDS = window.MAP_WORLDS || {}; window.MAP_WORLDS["113"] = '
                    self.assertTrue(raw.startswith(prefix))
                    self.assertTrue(raw.endswith(b';\n'))
                    value = json.loads(raw[len(prefix):-2])
                else:
                    value = json.loads(raw)
                self.assertEqual(value['region_metadata'], expected)
                current = regions.MANIFEST_SHA256.encode('ascii')
                historical = self.evidence['manifest_sha256'].encode('ascii')
                self.assertEqual(raw.count(current), 1, name)
                if current != historical:
                    self.assertNotIn(historical, raw, name)
                # Restore this sole provenance value; every other original byte
                # still has to match the complete pinned T795 output digest.
                raw = raw.replace(current, historical, 1)
            self.assertEqual(sha256(raw).hexdigest(),digest,name)
