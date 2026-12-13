"""Offline import regression. Requires the local generated Web grids."""
import json
import unittest
from publish import HERE, OPEN, build, rows


class PublicationTests(unittest.TestCase):
    def test_rebuild(self):
        outputs, _ = build()
        for path, data in outputs.items():
            self.assertEqual(path.read_text(), data, str(path))

    def test_isolation(self):
        ledger = rows(HERE / 'maps.tsv', '\t')
        self.assertEqual(len(ledger), 37)
        clean = {r['map'] for r in ledger if r['clean_round_trip'] == '1'}
        self.assertEqual(len(clean), 29)
        self.assertEqual({r['map'] for r in ledger if r['status'] == 'version_conflict'},
                         {'031', '038'})
        self.assertEqual({r['map'] for r in ledger if r['status'] == 'through_conflict'},
                         {'067'})
        # Dry run only, ensuring the publication guard works beyond the initial four.
        outputs, _ = build(clean)
        zones = json.loads(outputs[HERE.parent / 'internal/maps/atlas.json'])['zones']
        self.assertEqual(set(zones), clean)
        self.assertEqual(sum(len(z['portals']) for z in zones.values()), 72)
        with self.assertRaisesRegex(ValueError, 'pinned versions'):
            build(clean | {'031'})
        with self.assertRaisesRegex(ValueError, 'reachable component'):
            build(OPEN | {'025'})  # no intermediate maps in this selection


if __name__ == '__main__':
    unittest.main()
