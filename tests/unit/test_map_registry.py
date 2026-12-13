"""Map registration and offline placement, without assets/configuration/builds."""
import _paths
import ast
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from build_world import ALL_MAP_IDS, MAPS, build, preview_positions
from map_registered_regions import FRONTIER_IDS, MAP_IDS


def grid(width=6, height=8, flag=0):
    return dict(width=width, height=height, cells=[(flag, 0, 0)] * (width * height))


class MapRegistryTests(unittest.TestCase):
    def test_registration_keeps_existing_preview_values(self):
        legacy = {
            '057': {'label': '马吉利塔', 'spawn': [101, 85], 'pet_spawn': [99, 85]},
            '111': {'label': '布迈', 'spawn': [202, 115], 'pet_spawn': [201, 115]},
            '112': {'label': '象牙海岸', 'spawn': [25, 182], 'pet_spawn': [26, 182]},
        }
        for map_id, spec in legacy.items():
            self.assertEqual(MAPS[map_id], spec)
            self.assertEqual(preview_positions({}, spec),
                             {key: spec[key] for key in ('spawn', 'pet_spawn')})
        self.assertIn('130', MAPS)
        self.assertEqual(MAPS['130']['label'], '地图130')

    def test_registry_import_does_not_require_decoder_pillow_or_file_reads(self):
        path = _paths.ROOT / 'tools/build_world.py'
        with patch.dict(sys.modules, {'decode': None, 'PIL': None}), \
                patch.object(Path, 'open', side_effect=AssertionError('Unexpected file read')):
            spec = importlib.util.spec_from_file_location('map_registry_no_resources', path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self.assertEqual(module.MAPS, MAPS)

    def test_unknown_map_rejected_before_decoder_import(self):
        with patch.dict(sys.modules, {'decode': None, 'PIL': None}):
            with self.assertRaisesRegex(ValueError, 'preview policy'):
                build('999')

    def test_preview_is_deterministic_adjacent_and_explicitly_offline(self):
        m = grid()
        before = list(m['cells'])
        positions = preview_positions(m, MAPS['130'])
        self.assertEqual(positions['spawn'], [2, 3])
        self.assertEqual(positions['pet_spawn'], [1, 3])
        self.assertEqual(positions, preview_positions(m, MAPS['130']))
        self.assertEqual(positions['preview']['purpose'], 'offline preview only, not server spawn')
        self.assertEqual(positions['preview']['blocked_mask'], 7)
        self.assertEqual(m['cells'], before)
        self.assertIsNot(positions['preview'], MAPS['130']['preview'])

    def test_each_channel_and_diagonal_neighbor_block_preview(self):
        for bit in (1, 2, 4):
            for blocked in (0, 4, 8):
                with self.subTest(bit=bit, blocked=blocked):
                    m = grid(3, 3)
                    m['cells'][blocked] = (bit, 0, 0)
                    with self.assertRaisesRegex(ValueError, 'No clear 3x3'):
                        preview_positions(m, MAPS['130'])
        self.assertEqual(preview_positions(grid(3, 3, 8), MAPS['130'])['spawn'], [1, 1])

    def test_placement_uses_x_major_cells_on_rectangular_grid(self):
        m = grid(6, 8, 7)
        for x in (3, 4, 5):
            for y in (1, 2, 3):
                m['cells'][x * 8 + y] = (0, 0, 0)
        result = preview_positions(m, MAPS['130'])
        self.assertEqual(result['spawn'], [4, 2])
        self.assertEqual(result['pet_spawn'], [3, 2])

    def test_missing_grid_and_insufficient_space_fail_closed(self):
        m = grid()
        m['cells'].pop()
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            preview_positions(m, MAPS['130'])
        with self.assertRaisesRegex(ValueError, 'No clear 3x3'):
            preview_positions(grid(2, 2), MAPS['130'])
        for change in ({'selection': 'server-spawn'}, {'blocked_mask': 1}):
            spec = dict(preview=dict(MAPS['130']['preview'], **change))
            with self.assertRaisesRegex(ValueError, 'Unsupported offline'):
                preview_positions(grid(), spec)

    def test_full_build_uses_registry_once_without_separate_map_list(self):
        tree = ast.parse((_paths.ROOT / 'tools/build_preview.py').read_text())
        self.assertCountEqual(MAPS.keys(), MAP_IDS)
        self.assertEqual(ALL_MAP_IDS, (*MAPS, *FRONTIER_IDS))
        sources = ast.parse('ALL_MAP_IDS', mode='eval').body
        loops = [node for node in ast.walk(tree) if isinstance(node, ast.For)
                 and ast.dump(node.iter) == ast.dump(sources)]
        self.assertEqual(len(loops), 1)
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == 'build_world']
        self.assertEqual(len(calls), 1)
        self.assertIn(calls[0], list(ast.walk(loops[0])))
        self.assertEqual(ast.dump(calls[0].args[0]), ast.dump(loops[0].target).replace('Store()', 'Load()'))


if __name__ == '__main__':
    unittest.main()
