"""Generated terrain caches, production route plans and synthetic failures."""
import unittest

import _paths
import client_terrain_audit as audit


class TerrainAuditTests(unittest.TestCase):
    def setUp(self):
        self.version = dict(id='038', changed_segments='cells,objects34', flag_bit0='11',
                            other_grid='11', attr='0')
        self.flags = bytearray(65536)
        for x, y in audit.DIFF_038:
            self.flags[256*x+y] = 7
        self.attrs = [0] * 65536

    def test_reject_new_differences_or_changed_exit_metadata(self):
        for key in ('flag_bit0', 'other_grid', 'attr', 'changed_segments'):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'delta count'):
                audit.verify('038', dict(self.version, **{key: '12'}), self.flags, self.attrs, [])

    def test_x_major_block_or_attr_change_fails(self):
        for layer, value in [(self.flags, 6), (self.attrs, 101)]:
            self.assertEqual(len(audit.verify('038', self.version, self.flags, self.attrs, [])), 11)
            idx = 109*256+68
            old, layer[idx] = layer[idx], value
            with self.assertRaisesRegex(ValueError, 'unexpected difference cell'):
                audit.verify('038', self.version, self.flags, self.attrs, [])
            layer[idx] = old

    def test_new_region_touching_a_difference_cell_fails(self):
        box = dict(label=1, xmin=100, xmax=109, ymin=62, ymax=68)
        with self.assertRaisesRegex(ValueError, 'region intersects'):
            audit.verify('038', self.version, self.flags, self.attrs, [box])

    def test_production_planner_all_gate_arrivals_and_exits(self):
        rows = audit.audit()
        self.assertEqual(len(rows), 20)
        self.assertEqual(sum(row['starts'] for row in rows), 704)
        for mode in ('base', 'npc'):
            actual = {(r['map'], r['layer'], r['to']): r for r in rows if r['mode'] == mode}
            for zone, counts in [('031', {101: 24, 102: 21}), ('038', {101: 56, 102: 35, 103: 40})]:
                for layer, starts in counts.items():
                    for to, attr in audit.CASES[zone][1].items():
                        row = actual[zone, layer, to]
                        self.assertEqual((row['starts'], row['attr']), (starts, attr))
                        self.assertLessEqual(row['segments'][1], 24)
                        self.assertTrue(row['ends'])
                        if zone == '031':
                            self.assertIsNone(row['clearance'])
                        else:
                            self.assertGreaterEqual(row['clearance'], 53 if layer == 102 else 81)
            self.assertEqual(actual['031', 102, '067']['ends'], [[223, 142]])
            self.assertEqual(actual['031', 101, '033']['ends'], [[29, 97]])
            self.assertEqual(actual['038', 101, '060']['ends'], [[68, 224]])
            self.assertEqual(actual['038', 103, '036']['ends'], [[226, 157]])
