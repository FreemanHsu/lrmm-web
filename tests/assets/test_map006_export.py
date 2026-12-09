"""006 original grids, placements, ordered regions and all atlas pixels.

Reuses the established T604 reference checks, including independent object RLE.
Only reads isolated LRMM_MAP006_EXPORT_ROOT (or the configured web cache).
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


class Map006ExportTest(RouteMapChecks, unittest.TestCase):
    MID = '006'

    @classmethod
    def setUpClass(cls):
        cls.output = Path(os.environ.get('LRMM_MAP006_EXPORT_ROOT', str(OUT)))
        cls.folder = cls.output/'maps/006'
        cls.world = json.loads((cls.folder/'world.json').read_text())
        cls.report = json.loads((cls.folder/'world-validation.json').read_text())
        cls.evidence = json.loads((REPO/'docs/evidence/t925-map006-source.json').read_text())
        cls.raw = (ROOT/'map/006.xmp').read_bytes()
        cls.original = parse_map(cls.raw)

    def test_original_006_counts_and_published_file_hashes(self):
        from hashlib import sha256
        self.assertEqual((len(self.raw),len(self.world['objects']),len(self.world['textures'])),
                         (399883,2114,83))
        self.assertEqual(self.evidence['ground_frame_count'],208)
        self.assertEqual(self.evidence['actual_resources'],['ob008', 'ob009', 'ob024', 'ob043', 'ob045', 'ob046', 'ob086', 'ob087', 'ob351', 'ob352', 'ob353'])
        self.assertEqual(len(self.report['source_sha256']),25)
        self.assertEqual(set(self.evidence['output_sha256']),
                         {'world.json','world-data.js','world-validation.json','ground-atlas.png','objects-atlas.png'})
        for name,digest in self.evidence['output_sha256'].items():
            self.assertEqual(sha256((self.folder/name).read_bytes()).hexdigest(),digest,name)
