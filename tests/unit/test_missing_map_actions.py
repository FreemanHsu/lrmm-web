"""T306 finite source evidence and rejection boundaries; no original assets needed."""
import copy
import importlib
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import research_missing_map_actions as research


class MissingMapActionsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.native, cls.manifest, cls.inas = research.load_fixtures()

    def code(self, address, length):
        w = next(w for w in self.native['windows']
                 if w['start'] <= address and address + length <= w['end'])
        offset = address - w['start']
        return bytes.fromhex(w['hex'])[offset:offset + length]

    def relative_target(self, address, opcode):
        code = self.code(address, len(opcode) + 4)
        self.assertEqual(code[:len(opcode)], opcode)
        return address + len(code) + struct.unpack('<i', code[len(opcode):])[0]

    def test_native_windows_and_vtable(self):
        result = research.verify_native(self.native)
        self.assertEqual((result['windows'], result['bytes']), (25, 3918))
        self.assertEqual(struct.unpack('<I', self.code(0x51bb74, 4))[0], 0x41b2f0)
        self.assertEqual(struct.unpack('<I', self.code(0x51bb7c, 4))[0], 0x41b4c0)

    def test_declared_count_read_and_action_slots(self):
        self.assertEqual(self.code(0x45b40c, 12).hex(), '556a018d830c0200006a0450')
        self.assertEqual(self.relative_target(0x45b418, b'\xe8'), 0x4f8cce)
        self.assertEqual(self.code(0x45b483, 7).hex(), '8b8c8380000000')
        for name, info in self.manifest['resources'].items():
            data = research.read_source(research.FIXTURES / (name + '.ina'))
            count = struct.unpack_from('<I', data, 444)[0]
            self.assertEqual(count, len(self.inas[name]['actions']))
            self.assertEqual([a['id'] for a in self.inas[name]['actions']], list(range(count)))

    def test_zero_extended_input_and_signed_upper_clamp(self):
        self.assertEqual(self.code(0x44fca7, 2), b'\x33\xf6')
        self.assertEqual(self.code(0x44fdb8, 8).hex(), '8974242889742444')
        self.assertEqual(self.code(0x44fea8, 10).hex(), '483bc87e068bc8894c24')
        self.assertEqual(self.relative_target(0x44fec0, b'\xe8'), 0x450ec0)
        self.assertEqual(self.code(0x450eca, 14).hex(), '6689414066c7414600006689513e')
        for raw, count, expected in [(0, 8, 0), (7, 8, 7), (8, 8, 7),
                                      (27, 8, 7), (65535, 8, 7), (0, 1, 0)]:
            self.assertEqual(research.initial_action(raw, count), expected)
        for raw, count in [(0, 0), (0, -1), (0, 100), (-1, 8), (65536, 8), (True, 8), (0, True)]:
            with self.assertRaises(ValueError):
                research.initial_action(raw, count)

    def test_animation_byte_route_and_null_dereference_boundary(self):
        # raw26's fread destination = base+18; after four reads stack delta64,
        # store [esp+4e9] = base+4a9 = temporary object+3d.
        self.assertEqual(self.code(0x44feff, 21).hex(),
                         '8a542448556a018d44244c6a0150889424e9040000')
        self.assertEqual(self.code(0x431afe, 10).hex(), '8a8c24d9000000884e3d')
        self.assertEqual(self.code(0x41b2f0, 9).hex(), '8a413d33d23ac2743e')
        self.assertEqual(0x41b2f9 + 0x3e, 0x41b337)
        self.assertEqual(self.code(0x41b31d, 9).hex(), '8bb4b7800000008b3e')
        self.assertTrue(all(o['raw'][26] == 0 for o in self.manifest['objects']))

    def test_draw_guards_relative_targets_and_wrapper(self):
        for address, target in [(0x45b8a5, 0x45bb27), (0x45bb75, 0x45bdc9)]:
            self.assertEqual(self.relative_target(address, b'\x0f\x84'), target)
        for address, target in [(0x45ba4c, 0x45baff), (0x45bd11, 0x45bda1)]:
            self.assertEqual(self.relative_target(address, b'\x0f\x8d'), target)
        self.assertEqual(self.relative_target(0x41b512, b'\xe8'), 0x45bb40)
        self.assertEqual(self.relative_target(0x41b542, b'\xe8'), 0x45b870)
        self.assertEqual(self.code(0x41b548, 6).hex(), 'b0015ec20400')

    def test_dimension_queries_clamp_separately_from_draw(self):
        self.assertEqual(self.code(0x4592e8, 7).hex(), '3bc87c038d48ff')
        self.assertEqual(self.code(0x459d84, 13).hex(), '3bc87c098d48ff85c97d0233c9')
        rows = research.analyze(self.manifest, self.inas)['objects']
        zero = [r for r in rows if not r['frame_in_bounds']]
        self.assertEqual([(r['map_id'], r['object_id'], r['effective_action'],
                           r['frame'], r['dimension_query_frame']) for r in zero],
                         [('056', 533, 7, 7, 5), ('056', 534, 7, 7, 5)])
        self.assertTrue(all(r['dimension_query']['dimensions'] == [22, 21] for r in zero))

    def test_all_seven_groups_and_seventy_objects(self):
        result = research.analyze(self.manifest, self.inas)
        self.assertEqual(result['object_count'], 70)
        self.assertEqual(result['outcomes'], {'valid_frame_reference': 68,
                                            'static_draw_bounds_no_write': 2})
        self.assertEqual([(g['source_action'], g['effective_action'], g['frame'], g['objects'])
                          for g in result['groups']],
                         [(8, 7, 7, 10), (10, 7, 7, 11), (12, 7, 28, 8),
                          (16, 7, 7, 2), (27, 7, 28, 37), (43, 23, 23, 1), (43, 23, 23, 1)])

    def test_shadow_upper_bound_and_category_preserved(self):
        self.assertEqual(self.code(0x41b489, 16).hex(), '0fbf5040568d72013bb10c0200007d1f')
        rows = research.analyze(self.manifest, self.inas)['objects']
        self.assertEqual(sum(r['shadow_requested'] for r in rows), 29)
        self.assertFalse(any(r['shadow_draw'] for r in rows))
        self.assertEqual([(r['map_id'], r['object_id'], r['category']) for r in rows
                          if r['category']], [('025', 1174, 1)])

    def test_source_actions_not_mutated(self):
        before = copy.deepcopy(self.manifest)
        research.analyze(self.manifest, self.inas)
        self.assertEqual(self.manifest, before)

    def test_all_predecessors_preserve_high_word_zero(self):
        proof = research.verify_predecessors(self.manifest)
        self.assertEqual((proof['maps'], proof['ina_count'], proof['prefix_objects']), (5, 28, 3263))
        self.assertEqual(proof['positive_count_range'], [2, 48])
        self.assertTrue(proof['initial_high_word_zero_preserved'])

    def test_zero_count_predecessor_and_coverage_gap_rejected(self):
        manifest = copy.deepcopy(self.manifest)
        info = manifest['predecessors']['resources']['ob302']
        header = bytearray.fromhex(info['header_hex'])
        struct.pack_into('<I', header, 444, 0)
        info.update(header_hex=header.hex(), declared_count=0, strict_parsed_actions=0)
        with self.assertRaisesRegex(ValueError, 'predecessor count'):
            research.analyze(manifest, self.inas)
        manifest = copy.deepcopy(self.manifest)
        manifest['predecessors']['prefixes'][0]['object_resource_runs'][0][0] = 1
        with self.assertRaisesRegex(ValueError, 'coverage gap'):
            research.analyze(manifest, self.inas)

    def test_reject_changed_placement_scope(self):
        for offset in (26, 29):
            obj = copy.deepcopy(next(o for o in self.manifest['objects'] if o['resource'] == 'ob016'))
            obj['raw'][offset] = 1
            ina = copy.deepcopy(self.inas['ob016'])
            if offset == 29:
                # Valid earlier action would expose an unreviewed shadow path.
                obj['raw'][19] = obj['action'] = 0
            with self.assertRaises(ValueError):
                research.analyze_object(obj, ina, self.manifest['resources']['ob016'])

    def test_sparse_missing_effective_action_rejected(self):
        obj = self.manifest['objects'][0]
        ina = copy.deepcopy(self.inas[obj['resource']])
        ina['actions'][-1]['id'] = 80
        with self.assertRaisesRegex(ValueError, 'slot missing'):
            research.analyze_object(obj, ina, self.manifest['resources'][obj['resource']])

    def test_invalid_step_and_multilayer_rejected(self):
        obj = copy.deepcopy(self.manifest['objects'][0])
        obj['step'] = obj['raw'][21] = 1
        with self.assertRaisesRegex(ValueError, 'step/direction'):
            research.analyze_object(obj, self.inas[obj['resource']], self.manifest['resources'][obj['resource']])
        obj = self.manifest['objects'][0]
        ina = copy.deepcopy(self.inas[obj['resource']])
        ina['enabled'][1] = 1
        with self.assertRaisesRegex(ValueError, 'single enabled layer'):
            research.analyze_object(obj, ina, self.manifest['resources'][obj['resource']])

    def test_native_corruption_and_unrecognized_exe_rejected(self):
        native = copy.deepcopy(self.native)
        native['windows'][0]['hex'] = '00' + native['windows'][0]['hex'][2:]
        with self.assertRaises(ValueError):
            research.verify_native(native)
        with self.assertRaisesRegex(ValueError, 'SHA differs'):
            research.verify_native(self.native, b'not an executable')

    def test_symlink_source_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / 'alias'
            p.symlink_to(research.FIXTURES / 'ob016.ina')
            with self.assertRaisesRegex(ValueError, 'symlink'):
                research.read_source(p)

    def test_import_does_not_read_sources(self):
        try:
            with patch('research_map_an_variants.read_source', side_effect=AssertionError('source IO')):
                importlib.reload(research)
        finally:
            importlib.reload(research)


if __name__ == '__main__':
    unittest.main()
