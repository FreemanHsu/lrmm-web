"""Guard NPC positions and the boundary between scenery and account data."""
import csv
import json
from pathlib import Path
import tempfile
import unittest

from build_npc_assets import PLACEMENTS, build, sheet


class NPCAssets(unittest.TestCase):
    def test_catalog_matches_published_maps_and_omits_missing_script(self):
        root = PLACEMENTS.parents[1]
        zones = json.loads((root / 'server/internal/maps/atlas.json').read_text())['zones']
        index = json.loads(PLACEMENTS.read_text())
        positions = {}
        for zone, rows in index.items():
            self.assertIn(zone, zones)
            self.assertEqual(len({(x, y) for _, x, y in rows}), len(rows))
            for resource, x, y in rows:
                self.assertNotIn(resource, positions)
                self.assertTrue(0 <= x < 256 and 0 <= y < 256)
                positions[resource] = (zone, x, y)
        with (root / 'server/content/inventory/npc.tsv').open() as source:
            catalog = {int(r['key']): r['refs'].split('/')[0].zfill(3)
                       for r in csv.DictReader(source, delimiter='\t')}
        expected = {k: v for k, v in catalog.items() if v in zones and k != 1128}
        self.assertEqual(expected, {k: p[0] for k, p in positions.items()})
        self.assertEqual(positions[90], ('057', 100, 104))
        self.assertEqual(positions[57], ('057', 97, 104))
        self.assertEqual(positions[84], ('057', 72, 82))
        self.assertEqual(positions[210], ('057', 163, 89))
        self.assertEqual(positions[963], ('003', 28, 176))

    def test_no_output_for_missing_sources(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, 'Missing NPC source'):
                build(Path(tmp), Path(tmp))
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_big_banks_are_not_part_of_town_sheet(self):
        town = {sheet(i) for i in (1, 4, 5, 24, 44, 618, 620)}
        self.assertEqual(town, {'npc-atlas.png'})
        self.assertEqual(len({sheet(i) for i in (607, 612, 613, 614)} - town), 4)
