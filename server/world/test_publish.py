"""Offline import regression. Requires the local generated Web grids."""
import json
import unittest
from unittest.mock import patch
from publish import HERE, OPEN, build, read, rows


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
        self.assertEqual({r['map'] for r in ledger if r['version_check'] == 'reconciled'},
                         {'031', '038'})
        self.assertEqual({r['map'] for r in ledger if r['round_trip'] == '1'
                          and r['version_check'] == 'same'} - clean, {'067'})
        self.assertEqual({r['map'] for r in ledger if r['status'] == 'published'}, OPEN)
        # Retain the original clean-only dry run for comparison.
        outputs, _ = build(clean)
        zones = json.loads(outputs[HERE.parent / 'internal/maps/atlas.json'])['zones']
        self.assertEqual(set(zones), clean)
        self.assertEqual(sum(len(z['portals']) for z in zones.values()), 72)
        with self.assertRaisesRegex(ValueError, 'reachable component'):
            build({'057', '003', '006', '023', '025'})  # missing intermediate maps

    def test_reject_unreviewed_pair(self):
        def stale(path):
            data = read(path)
            if path.name == 'reconciled.json':
                data['038']['grid'] = '0'*64
            return data

        with patch('publish.read', side_effect=stale), self.assertRaisesRegex(ValueError, 'unreviewed'):
            build()


if __name__ == '__main__':
    unittest.main()
