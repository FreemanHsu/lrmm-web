"""Display-only static registry. No client files, game sessions or services."""
import _paths
import unittest

from review_frontier_art import actor_sources, npc_sources, records, registry


class FrontierArtTests(unittest.TestCase):
    def test_exact_maps_and_quest_records(self):
        data = registry()
        self.assertEqual(len(data['maps']), 22)
        self.assertEqual(data['quest_mobs'], [['023', 61, 44, 18588, 0, 2, 12]])
        self.assertEqual(data['extra']['311'][0], '059')
        self.assertEqual(data['extra']['271'][0], '111')
        self.assertIn(268, [r for r, offset in data['maps']['084']['npcs']])
        self.assertIn(320, [r for r, offset in data['maps']['015']['npcs']])
        self.assertIn(497, [row[0] for row in data['maps']['015']['mobs']])
        self.assertIn(254, [row[0] for row in data['maps']['161']['mobs']])
        self.assertEqual([r[0] for r in data['maps']['021']['mobs'] if r[-1] == 0], [497])
        self.assertEqual(data['rejected']['1147'][0], 1800)
        self.assertNotIn('1147', data['npcs'])

    def test_every_actor_and_npc_has_pinned_banks_and_keeps_its_own_namespace(self):
        data = registry()
        mobs, npcs = actor_sources(data), npc_sources(data)
        self.assertEqual((len(mobs), len(npcs)), (78, 95))
        self.assertEqual(mobs[61][0], 22)
        self.assertEqual(npcs[61]['sprite'], 19)
        self.assertEqual(mobs[268][0], 231)
        self.assertEqual(npcs[268]['sprite'], 56)
        self.assertEqual(npcs[320]['sprite'], 79)
        for mapping in (data['ina'], data['an']):
            for pin in mapping.values():
                self.assertRegex(pin, '^[0-9a-f]{64}$')
        for key, record in npcs.items():
            self.assertEqual(len(record['files']), 3)
            self.assertIn(f'data/script/N{key:04d}.sct', record['files'])
        self.assertEqual(set(data['an'])-set(data['ina']), {'mh264'})

    def test_return_route_map_rows_namespaces_and_exclusions(self):
        d = registry(routes=True)
        self.assertEqual({k: (len(v['mobs']), len(v['npcs'])) for k, v in d['maps'].items()},
                         {'003': (13, 7), '006': (9, 1), '023': (16, 2), '057': (7, 62),
                          '059': (0, 36), '063': (0, 32)})
        for key, row in [('003', [85, 16, 2328, 0, 4, 20]), ('023', [193, 54, 19900, 0, 6, 13]),
                         ('006', [194, 70, 5251, 0, 1, 25]), ('006', [216, 64, 4671, 0, 3, 17]),
                         ('006', [257, 68, 4963, 0, 2, 25])]:
            self.assertIn(row, d['maps'][key]['mobs'])
        mobs, npcs = actor_sources(d), npc_sources(d)
        self.assertEqual((len(mobs), len(npcs)), (46, 137))
        self.assertEqual(d['recipe_mobs'], [['017', 245, 41, 17260, 0, 4, 15]])
        self.assertEqual(mobs[245][0], 112)
        self.assertEqual((mobs[85][0], npcs[85]['sprite']), (28, 4))
        self.assertEqual(set(d['rejected']), {'1128', '1348', '1420'})
        self.assertFalse(set(npcs) & {1128, 1348, 1420})
        self.assertEqual(d['static'], registry()['static'])

    def test_reject_fragmented_bad_bitmap_non_numeric_and_incomplete_rows(self):
        payload = b'\0\xfc' + b'\x011' * 10
        one = b'\x01\0\x16' + payload
        padded = b'\x03\0\x16\x02' + payload + b'\0\0'
        self.assertEqual([v[0] for v in records(one + padded, 10, 1)], [5, 31])
        for blob in (one[:-1], one + b'\x02', padded[:-1], one[:3]+b'\xff'+one[4:],
                     one[:-1]+b'X', one[:2]+b'\x17'+one[3:]+b'\0', b'\x02\0\0\0'):
            with self.subTest(blob=blob), self.assertRaises(ValueError):
                list(records(blob, 10, 1))
