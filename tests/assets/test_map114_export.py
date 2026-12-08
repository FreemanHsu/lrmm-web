"""114 original grids, placements, ordered regions and all atlas pixels.

Reuses the established T604 reference checks, including independent object RLE.
Only reads isolated LRMM_MAP114_EXPORT_ROOT (or the configured web cache).
"""
import _paths
import json
import os
from pathlib import Path
import unittest
from decode import ROOT, OUT
from build_world import parse_map
from test_quest2_maps_export import RouteMapChecks

REPO = Path(__file__).resolve().parents[2]


class Map114ExportTest(RouteMapChecks, unittest.TestCase):
    MID = '114'

    @classmethod
    def setUpClass(cls):
        cls.output = Path(os.environ.get('LRMM_MAP114_EXPORT_ROOT', str(OUT)))
        cls.folder = cls.output/'maps/114'
        cls.world = json.loads((cls.folder/'world.json').read_text())
        cls.report = json.loads((cls.folder/'world-validation.json').read_text())
        cls.evidence = json.loads((REPO/'docs/evidence/t803-map114-source.json').read_text())
        cls.raw = (ROOT/'map/114.xmp').read_bytes()
        cls.original = parse_map(cls.raw)

    def test_original_114_counts_and_published_file_hashes(self):
        from hashlib import sha256
        self.assertEqual((len(self.raw),len(self.world['objects']),len(self.world['textures'])),
                         (348515,602,54))
        self.assertEqual(self.evidence['ground_frame_count'],272)
        self.assertEqual(self.evidence['actual_resources'],['ob043', 'ob207', 'ob209', 'ob218', 'ob225', 'ob226', 'ob227', 'ob230', 'ob231', 'ob242', 'ob243', 'ob245', 'ob256', 'ob258'])
        self.assertEqual(len(self.report['source_sha256']),31)
        self.assertEqual(set(self.evidence['output_sha256']),
                         {'world.json','world-data.js','world-validation.json','ground-atlas.png','objects-atlas.png'})
        for name,digest in self.evidence['output_sha256'].items():
            self.assertEqual(sha256((self.folder/name).read_bytes()).hexdigest(),digest,name)
