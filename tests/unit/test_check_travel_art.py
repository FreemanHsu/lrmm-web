"""Read-only generated web assets and synthetic grid/texture checks."""
import unittest
from copy import deepcopy

import _paths
import check_travel_art as art


class TravelArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reports = art.audit()

    def test_assets_by_namespace_and_separate_effects(self):
        for z, counts in {'057': (1, 0), '059': (1, 0), '115': (1, 5), '183': (5, 19),
                          '184': (5, 23), '031': (4, 4), '038': (3, 4)}.items():
            row = self.reports[z]
            self.assertEqual((row['npcs'], row['monsters']), counts)
            self.assertEqual(row['missing'], [])
            self.assertEqual(row['rejected'], ['npc:1147'] if z == '038' else [])
            self.assertEqual(row['separate_effects'], [1005, 1016, 1026, 1029, 1054] if z == '184' else [])

    def test_all_arrival_samples_have_a_route_off_npc_cells(self):
        for z in ('183', '184'):
            for r in self.reports[z]['probes']:
                self.assertEqual(r['samples'], 85)
                self.assertEqual(r['excluded'], [(205, 125), (205, 126), (205, 127)])
                self.assertEqual(r['steps'], [65, 82] if r['via'] in (368, 369) else [15, 32])
        self.assertEqual(self.reports['115']['probes'][0]['samples'], 182)
        self.assertEqual(self.reports['115']['probes'][0]['steps'], [137, 158])

    def test_older_worlds_use_only_the_selected_gate_pairs(self):
        self.assertEqual(self.reports['031']['flag_bit0'], 0)
        self.assertEqual(self.reports['038']['flag_bit0'], 11)
        for z, expected in [('031', [(102, ('067', 101), 21), (101, ('033', 102), 24)]),
                            ('038', [(101, ('060', 103), 56), (103, ('036', 101), 40)])]:
            self.assertEqual([(v['layer'], v['end'], v['samples']) for v in self.reports[z]['probes']],
                             expected)

    def test_malformed_png_rejected(self):
        data = (art.WEB / 'npc/355.png').read_bytes()
        self.assertTrue(all(n > 0 for n in art.png_size(data)))
        for changed in [data[:-1], data[:16] + b'\xff' + data[17:], data + b'junk']:
            with self.assertRaises(ValueError):
                art.png_size(changed)

    def test_missing_actions_bad_texture_bounds_and_indices(self):
        pack = {'textures': [dict(sx=1, sy=0, w=2, h=2)],
                'clips': {'0:0': {'steps': [dict(texture=0, ms=50)]}}}
        art.atlas(pack, (3, 2), False)
        with self.assertRaisesRegex(ValueError, 'Monster actions'):
            art.atlas(pack, (3, 2), True)
        with self.assertRaisesRegex(ValueError, 'bounds'):
            art.atlas(pack, (2, 2), False)
        for k in (-1, 1, False):
            broken = deepcopy(pack)
            broken['clips']['0:0']['steps'][0]['texture'] = k
            with self.assertRaisesRegex(ValueError, 'Clip'):
                art.atlas(broken, (3, 2), False)

    def test_x_major_no_wrapping_gates_or_corner_cutting(self):
        flags, attrs = bytearray(65536), [0] * 65536
        flags[9*256+8] = 1
        attrs[10*256+8] = 101
        cells = art.walkable(flags, attrs, [(0, 0)], [(17, 12)])
        for i in [0, 1, 256, 257, 9*256+8, 10*256+8, 17*256+12]:
            self.assertNotIn(i, cells)
        self.assertIn(8*256+9, cells)
        self.assertEqual(art.distances({255, 256}, {255}), {255: 0})
        self.assertEqual(art.distances({6, 263}, {6}), {6: 0})
