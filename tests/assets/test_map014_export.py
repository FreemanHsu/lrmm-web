"""014 original grids, placements, ordered regions and all atlas pixels.

Reuses the established T604 reference checks, including independent object RLE.
Only reads isolated LRMM_MAP014_EXPORT_ROOT (or the configured web cache).
"""
import _paths
import map_registered_regions as regions
import json
import os
from pathlib import Path
import unittest
from decode import ROOT, OUT
from build_world import parse_map
from test_quest2_maps_export import RouteMapChecks

REPO = Path(__file__).resolve().parents[2]


class Map014ExportTest(RouteMapChecks, unittest.TestCase):
    MID = '014'

    @classmethod
    def setUpClass(cls):
        cls.output = Path(os.environ.get('LRMM_MAP014_EXPORT_ROOT', str(OUT)))
        cls.folder = cls.output/'maps/014'
        cls.world = json.loads((cls.folder/'world.json').read_text())
        cls.report = json.loads((cls.folder/'world-validation.json').read_text())
        cls.evidence = json.loads((REPO/'docs/evidence/t942-map014-source.json').read_text())
        cls.raw = (ROOT/'map/014.xmp').read_bytes()
        cls.original = parse_map(cls.raw)

    def test_original_014_counts_and_published_file_hashes(self):
        from hashlib import sha256
        self.assertEqual((len(self.raw),len(self.world['objects']),len(self.world['textures'])),
                         (385787,1702,79))
        self.assertEqual(self.evidence['ground_frame_count'],128)
        self.assertEqual(self.evidence['actual_resources'],['ob043', 'ob086', 'ob087', 'ob301', 'ob302', 'ob303', 'ob304', 'ob305'])
        self.assertEqual(len(self.report['source_sha256']),19)
        self.assertEqual(set(self.evidence['output_sha256']),
                         {'world.json','world-data.js','world-validation.json','ground-atlas.png','objects-atlas.png'})
        expected = regions.prepare('014', self.raw, self.original,
                                   lambda relative: (ROOT/relative).read_bytes(), profile=regions.PROFILE)
        for name,digest in self.evidence['output_sha256'].items():
            raw = (self.folder/name).read_bytes()
            if name in ('world.json', 'world-data.js', 'world-validation.json'):
                if name == 'world-data.js':
                    prefix = b'window.MAP_WORLDS = window.MAP_WORLDS || {}; window.MAP_WORLDS["014"] = '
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
                # still has to match the complete pinned T942 output digest.
                raw = raw.replace(current, historical, 1)
            self.assertEqual(sha256(raw).hexdigest(),digest,name)
