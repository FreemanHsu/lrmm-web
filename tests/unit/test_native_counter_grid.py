"""T323 explicit native calls only; no packet lifecycle or session acceptance."""
import _paths
from dataclasses import FrozenInstanceError
import hashlib
import json
from pathlib import Path
import random
import struct
import sys
import types
import unittest
from unittest.mock import patch

import map_regions
from map_regions import NativeCounterOperation as Op, PARTIAL_SCOPE, RegionGrid

ROOT = Path(__file__).resolve().parents[2]
SIZE = 256 * 256
KINDS = ('primary_in', 'primary_out', 'npc_place', 'channel0_switch',
         'channel0_in', 'channel0_out')


def rect(label=1, xmin=0, xmax=255, ymin=0, ymax=255):
    return dict(label=label, xmin=xmin, xmax=xmax, ymin=ymin, ymax=ymax)


def make_grid(flags=None, attrs=None, regions=(), static_label=0):
    return RegionGrid(256, 256, bytes(SIZE) if flags is None else flags,
                      (0,) * SIZE if attrs is None else attrs, list(regions), static_label)


def ee(mode, records):
    return bytes((238, mode)) + struct.pack('<H', len(records)) + b''.join(bytes(r) for r in records)


def literal_initial(flags, attrs, regions, static_label):
    """Independent cell layout: switch, primary0/1/2, attribute, secondary0."""
    cells = []
    for x in range(256):
        for y in range(256):
            i = x * 256 + y
            switch = 0
            for r in regions:
                if static_label != 0 and r['label'] == static_label:
                    if r['xmin'] <= x <= r['xmax'] and r['ymin'] <= y <= r['ymax']:
                        switch = 1
            cells.append([switch, int(flags[i] & 1 != 0), int(flags[i] & 2 != 0),
                          int(flags[i] & 4 != 0) + int(101 <= attrs[i] <= 32767), attrs[i], 0])
    return cells


def literal_native(cells, kind, x, y, value=0):
    """Literal one-call effects, independent of production transforms/helpers."""
    c = cells[x * 256 + y]
    if kind == 'npc_place':
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                a, b = x + dx, y + dy
                if a < 0 or a > 255 or b < 0 or b > 255:
                    continue
                for slot in (1, 2, 3):
                    cell = cells[a * 256 + b]
                    cell[slot] = (cell[slot] + 1) % 256
    elif kind == 'primary_in' or kind == 'primary_out':
        for slot in (1, 2, 3):
            if value & 2 ** (slot - 1):
                if kind == 'primary_in':
                    c[slot] = (c[slot] + 1) % 256
                elif c[slot] != 0:
                    c[slot] -= 1
    elif kind == 'channel0_switch':
        c[0] = value
    elif kind == 'channel0_in':
        if c[0] != 0:
            c[5] = (c[5] + 1) % 256
    elif kind == 'channel0_out':
        if c[0] != 0 and c[5] > 0:
            c[5] -= 1
    else:
        raise AssertionError('Invalid oracle event')


def literal_ee(cells, regions, raw):
    for start in range(4, len(raw), 4):
        label, operation, value, opaque = raw[start:start + 4]
        for r in regions:
            if r['label'] != label:
                continue
            for x in range(r['xmin'], r['xmax'] + 1):
                for y in range(r['ymin'], r['ymax'] + 1):
                    c = cells[x * 256 + y]
                    if operation == 1:
                        c[4] = value if raw[1] in (0, 1) else 0
                        if c[4] >= 101:
                            c[3] = (c[3] + 1) % 256
                    elif operation == 2:
                        for slot in (1, 2, 3):
                            if value & 2 ** (slot - 1):
                                if raw[1] in (0, 1):
                                    c[slot] = (c[slot] + 1) % 256
                                elif c[slot] > 0:
                                    c[slot] -= 1


class NativeCounterTests(unittest.TestCase):
    def assert_cells(self, g, expected):
        s = g.snapshot()
        for actual, slot in ((s.channel0, 0), (s.primary_1, 1), (s.primary_2, 2),
                             (s.primary_4, 3), (s.secondary_0, 5)):
            self.assertEqual(actual, bytes(c[slot] for c in expected))
        self.assertEqual(s.attributes, tuple(c[4] for c in expected))

    def test_original_switch_initialization_and_static_label(self):
        flags = bytearray(SIZE); attrs = [0] * SIZE
        flags[:6] = bytes((0, 7, 4, 255, 248, 2))
        attrs[:6] = (100, 101, 32767, 32768, 65535, 0)
        regions = [rect(0, 0, 0, 0, 2), rect(2, 0, 1, 1, 2), rect(2, 1, 1, 2, 2)]
        for label in (0, 2, 3):
            g = make_grid(flags, attrs, regions, label)
            self.assert_cells(g, literal_initial(flags, attrs, regions, label))
            self.assertEqual(g.snapshot().secondary_0, bytes(SIZE))
            g.apply_native(Op('channel0_in', 0, 1))
            self.assertEqual(g.snapshot().secondary_0[1], int(label == 2))

    def test_npc_all_corners_edges_and_254_neighbourhoods(self):
        for x, y, count in ((0, 0, 4), (0, 255, 4), (255, 0, 4), (255, 255, 4),
                             (0, 70, 6), (255, 70, 6), (70, 0, 6), (70, 255, 6),
                             (254, 254, 9), (1, 1, 9), (100, 120, 9)):
            with self.subTest(x=x, y=y):
                g = make_grid(); expected = literal_initial(bytes(SIZE), (0,) * SIZE, [], 0)
                literal_native(expected, 'npc_place', x, y)
                g.apply_native(Op('npc_place', x, y))
                self.assert_cells(g, expected)
                self.assertEqual(sum(g.snapshot().primary_1), count)

    def test_repeated_identical_placement_and_overlapping_npcs_are_additive(self):
        g = make_grid(); expected = literal_initial(bytes(SIZE), (0,) * SIZE, [], 0)
        for x, y in ((4, 8), (4, 8), (5, 8), (5, 9)):
            event = Op('npc_place', x, y)
            self.assertIs(g.apply_native(event), event)
            literal_native(expected, event.kind, x, y)
        self.assert_cells(g, expected)
        self.assertEqual(g.snapshot().primary_1[4 * 256 + 8], 4)

    def test_npc_wrap_at_256_and_clear_floor(self):
        g = make_grid()
        for _ in range(255): g.apply_native(Op('npc_place', 0, 0))
        self.assertEqual(g.snapshot().primary_1[0], 255)
        g.apply_native(Op('npc_place', 0, 0))
        self.assertEqual(g.snapshot().primary_1, bytes(SIZE))
        for _ in range(2): g.apply_native(Op('primary_out', 0, 0, 7))
        self.assertEqual(g.snapshot().primary_4, bytes(SIZE))

    def test_all_primary_masks_and_preservation_of_switch_secondary_attributes(self):
        g = make_grid(attrs=(101,) * SIZE)
        for mask in range(256):
            g.apply_native(Op('channel0_switch', 0, mask, 255))
            g.apply_native(Op('channel0_in', 0, mask))
            g.apply_native(Op('primary_in', 0, mask, mask))
        s = g.snapshot()
        self.assertEqual(s.primary_1[:256], bytes(int(m & 1 != 0) for m in range(256)))
        self.assertEqual(s.primary_2[:256], bytes(int(m & 2 != 0) for m in range(256)))
        self.assertEqual(s.primary_4[:256], bytes(1 + int(m & 4 != 0) for m in range(256)))
        for mask in range(256): g.apply_native(Op('primary_out', 0, mask, mask))
        after = g.snapshot()
        self.assertEqual(after.primary_1, bytes(SIZE))
        self.assertEqual(after.primary_2, bytes(SIZE))
        self.assertEqual(after.primary_4, bytes([1]) * SIZE)
        self.assertEqual((after.channel0, after.secondary_0, after.attributes),
                         (s.channel0, s.secondary_0, s.attributes))

    def test_ee_clear_consumes_npc_without_enable_and_preserves_other_cells(self):
        regions = [rect(1, 10, 10, 12, 12)]
        g = make_grid(regions=regions)
        expected = literal_initial(bytes(SIZE), (0,) * SIZE, regions, 0)
        g.apply_native(Op('npc_place', 10, 12)); literal_native(expected, 'npc_place', 10, 12)
        raw = ee(2, ((1, 2, 7, 0),))
        g.apply(raw); literal_ee(expected, regions, raw)
        self.assert_cells(g, expected)
        self.assertEqual(g.channel0_counter(10, 12), 0)
        self.assertEqual(g.channel0_counter(9, 11), 1)

    def test_ee_enable_then_clear_leaves_npc_and_native_clear_consumes_static(self):
        flags = bytearray(SIZE); flags[0] = 7
        attrs = [0] * SIZE; attrs[0] = 101
        g = make_grid(flags, attrs, [rect(1, 0, 0, 0, 0)])
        g.apply_native(Op('npc_place', 0, 0))
        g.apply(ee(1, ((1, 2, 7, 0),)))
        g.apply(ee(2, ((1, 2, 7, 0),)))
        s = g.snapshot()
        self.assertEqual((s.primary_1[0], s.primary_2[0], s.primary_4[0]), (2, 2, 3))
        for _ in range(3): g.apply_native(Op('primary_out', 0, 0, 7))
        s = g.snapshot()
        self.assertEqual((s.primary_1[0], s.primary_2[0], s.primary_4[0], s.attributes[0]), (0, 0, 0, 101))

    def test_ee_attribute_counter_is_shared_and_clear_is_asymmetric(self):
        g = make_grid(regions=[rect(1, 0, 0, 0, 0)])
        g.apply_native(Op('npc_place', 0, 0))
        g.apply(ee(1, ((1, 1, 101, 0),)))
        g.apply_native(Op('primary_out', 0, 0, 4))
        g.apply(ee(2, ((1, 1, 101, 0),)))
        s = g.snapshot()
        self.assertEqual((s.primary_1[0], s.primary_4[0], s.attributes[0]), (1, 1, 0))

    def test_every_nonzero_switch_byte_enables_in_out_without_touching_primary(self):
        g = make_grid()
        for value in range(256):
            g.apply_native(Op('channel0_switch', 0, value, value))
            g.apply_native(Op('channel0_in', 0, value))
        s = g.snapshot()
        self.assertEqual(s.channel0[:256], bytes(range(256)))
        self.assertEqual(s.secondary_0[:256], b'\0' + b'\1' * 255)
        self.assertEqual(s.primary_1, bytes(SIZE))
        for value in range(256): g.apply_native(Op('channel0_out', 0, value))
        self.assertEqual(g.snapshot().secondary_0, bytes(SIZE))

    def test_closed_switch_retains_residue_blocks_out_and_reopen_does_not_scan(self):
        g = make_grid()
        g.apply_native(Op('channel0_in', 0, 0))
        self.assertEqual(g.snapshot().secondary_0[0], 0)
        for op in (Op('channel0_switch', 0, 0, 1), Op('channel0_in', 0, 0),
                   Op('channel0_in', 0, 0), Op('channel0_switch', 0, 0, 0),
                   Op('channel0_out', 0, 0), Op('channel0_in', 0, 0)):
            g.apply_native(op)
        self.assertEqual(g.channel0_counter(0, 0), 2)
        g.apply_native(Op('channel0_switch', 0, 0, 7))
        self.assertEqual(g.snapshot().secondary_0[0], 2)
        g.apply_native(Op('channel0_out', 0, 0))
        self.assertEqual(g.snapshot().secondary_0[0], 1)

    def test_secondary_wrap_zero_floor_and_query_uses_bitwise_or_not_sum(self):
        g = make_grid()
        g.apply_native(Op('channel0_switch', 255, 255, 1))
        for _ in range(255): g.apply_native(Op('channel0_in', 255, 255))
        self.assertEqual(g.channel0_counter(255, 255), 255)
        g.apply_native(Op('channel0_in', 255, 255))
        g.apply_native(Op('channel0_out', 255, 255))
        self.assertEqual(g.channel0_counter(255, 255), 0)
        for _ in range(3): g.apply_native(Op('channel0_in', 255, 255))
        for _ in range(2): g.apply_native(Op('primary_in', 255, 255, 1))
        self.assertEqual(g.channel0_counter(255, 255), 3)  # 2|3, not 2+3.
        g.apply_native(Op('channel0_switch', 255, 255, 0))
        self.assertEqual(g.channel0_counter(255, 255), 3)

    def test_explicit_old_out_new_in_is_ordered_and_preserves_primary(self):
        g = make_grid(flags=bytes([7]) * SIZE)
        for x, y in ((4, 5), (5, 6)):
            g.apply_native(Op('channel0_switch', x, y, 1))
        g.apply_native(Op('channel0_in', 4, 5))
        g.apply_native(Op('channel0_out', 4, 5))
        g.apply_native(Op('channel0_in', 5, 6))
        s = g.snapshot()
        self.assertEqual((s.secondary_0[4 * 256 + 5], s.secondary_0[5 * 256 + 6]), (0, 1))
        self.assertEqual(s.primary_1, bytes([1]) * SIZE)

    def test_operation_is_frozen_and_all_bad_fields_rejected(self):
        event = Op('npc_place', 1, 2)
        with self.assertRaises(FrozenInstanceError): event.x = 3
        class IntSubclass(int): pass
        class StrSubclass(str): pass
        for field in ('x', 'y', 'value'):
            for bad in (True, False, -1, 256, 1.0, None, '1', IntSubclass(1)):
                values = dict(kind='primary_in', x=1, y=2, value=7); values[field] = bad
                with self.subTest(field=field, bad=bad), self.assertRaises(ValueError): Op(**values)
        for bad in ('', 'npc_remove', 'channel1_in', 'channel2_out', 'move', 'batch', None,
                    [], 1, b'primary_in', StrSubclass('primary_in')):
            with self.subTest(kind=bad), self.assertRaises(ValueError): Op(bad, 0, 0)
        for kind in ('npc_place', 'channel0_in', 'channel0_out'):
            with self.assertRaises(ValueError): Op(kind, 0, 0, 1)

    def test_revalidation_of_tampered_operation_and_wrong_types_is_atomic(self):
        g = make_grid(); g.apply_native(Op('npc_place', 0, 0)); before = g.snapshot()
        class SubOp(Op): pass
        candidates = [None, {}, ('npc_place', 0, 0), b'', SubOp('npc_place', 0, 0)]
        for field, bad in (('kind', 'npc_remove'), ('x', 256), ('y', True), ('value', 7)):
            op = Op('npc_place', 0, 0); object.__setattr__(op, field, bad); candidates.append(op)
        for bad in candidates:
            with self.assertRaises(ValueError): g.apply_native(bad)
            self.assertEqual(g.snapshot(), before)

    def test_every_new_primitive_and_query_rejects_smaller_grids_before_mutation(self):
        for width, height in ((1, 1), (255, 256), (256, 255), (128, 128)):
            g = RegionGrid(width, height, bytes(width * height), [0] * (width * height), [])
            before = g.snapshot()
            for kind in KINDS:
                with self.assertRaises(ValueError): g.apply_native(Op(kind, 0, 0))
                self.assertEqual(g.snapshot(), before)
            with self.assertRaises(ValueError): g.channel0_counter(0, 0)
            self.assertEqual(g.snapshot(), before)
            self.assertEqual(g.snapshot().secondary_0, bytes(width * height))

    def test_query_strict_coordinates_do_not_mutate(self):
        g = make_grid(); before = g.snapshot()
        for bad in (-1, 256, True, 1.0, None, '0'):
            for coords in ((bad, 0), (0, bad)):
                with self.assertRaises(ValueError): g.channel0_counter(*coords)
                self.assertEqual(g.snapshot(), before)

    def test_mid_operation_and_allocation_failures_leave_state_unchanged(self):
        g = make_grid(); before = g.snapshot()
        class FailingBuffer(bytearray):
            writes = 0
            def __setitem__(self, key, value):
                type(self).writes += 1
                if self.writes == 5: raise RuntimeError('injected working-buffer failure')
                return super().__setitem__(key, value)
        with patch.object(map_regions, 'bytearray', FailingBuffer, create=True):
            with self.assertRaises(RuntimeError): g.apply_native(Op('npc_place', 50, 60))
        self.assertEqual(g.snapshot(), before)
        for kind in KINDS:
            with patch.object(map_regions, 'bytearray', side_effect=MemoryError, create=True):
                with self.assertRaises(MemoryError): g.apply_native(Op(kind, 0, 0))
            self.assertEqual(g.snapshot(), before)

    def test_inputs_snapshots_and_instances_are_isolated(self):
        flags, attrs, regions = bytearray(SIZE), [0] * SIZE, [rect(1, 0, 0, 0, 0)]
        g = make_grid(flags, attrs, regions, 1); other = make_grid(); untouched = other.snapshot()
        before = g.snapshot()
        flags[0] = 7; attrs[0] = 101; regions[0]['xmax'] = 255; regions.clear()
        g.apply_native(Op('channel0_in', 0, 0)); g.apply_native(Op('npc_place', 0, 0))
        g.apply(ee(2, ((1, 2, 7, 0),)))
        self.assertEqual(before.secondary_0, bytes(SIZE))
        self.assertEqual(before.primary_1, bytes(SIZE))
        self.assertEqual(g.snapshot().secondary_0[0], 1)
        self.assertEqual(other.snapshot(), untouched)
        with self.assertRaises(FrozenInstanceError): before.secondary_0 = b''
        with self.assertRaises(TypeError): before.secondary_0[0] = 1
        self.assertEqual(before.scope, PARTIAL_SCOPE)
        self.assertIn('complete_collision', before.unimplemented)
        self.assertIn('npc_entity_lifecycle_mapping', before.unimplemented)
        self.assertFalse(hasattr(before, 'flags'))

    def test_literal_oracle_mixed_native_ee_overlap_and_order(self):
        rng = random.Random(323)
        flags = bytes(rng.randrange(256) for _ in range(SIZE))
        attrs = [rng.choice((0, 100, 101, 32767, 32768, 65535)) for _ in range(SIZE)]
        regions = [rect(1, 0, 3, 0, 3), rect(1, 1, 4, 1, 4), rect(0, 254, 255, 254, 255)]
        g = make_grid(flags, attrs, regions, 1)
        expected = literal_initial(flags, attrs, regions, 1)
        for step in range(60):
            if step % 3 == 0:
                raw = ee(rng.choice((0, 1, 2, 255)), tuple(
                    (rng.randrange(3), rng.choice((1, 2, 2, 9)), rng.randrange(256), 17) for _ in range(4)))
                g.apply(raw); literal_ee(expected, regions, raw)
            else:
                kind = rng.choice(KINDS); x, y = rng.choice(((0, 0), (2, 3), (255, 255)))
                value = rng.randrange(256) if kind in ('primary_in', 'primary_out', 'channel0_switch') else 0
                g.apply_native(Op(kind, x, y, value)); literal_native(expected, kind, x, y, value)
            self.assert_cells(g, expected)
        # Distinguish operation order exactly at byte wrap, then zero floor.
        for _ in range(256):
            g.apply_native(Op('npc_place', 2, 3)); literal_native(expected, 'npc_place', 2, 3)
        raw = ee(2, ((1, 2, 7, 0), (1, 1, 101, 0)))
        g.apply(raw); literal_ee(expected, regions, raw)
        self.assert_cells(g, expected)

    def test_fixture_switch_initialization_and_primitive_windows_are_pinned(self):
        fixtures = (
            ('map-region-1707', '53b5507b81e42a9e3e5028d31ee4cb2a53e7fa09dfc9d8d9f640487ea0b56797',
             {'cell_flags_and_attribute_initialization': '4eaa18f7d3b6b3f8f4e3c008b902e6b6f08e2a273ce28c8d333348d481b7d34d',
              'region_channel0_write': '4bcf96299d624c638a68fb8a07d9862dc735e756e4a5980d5543470f5c575da3',
              'post_map_load_region_channel0': '2a56a3292eab0e5a322da226bd8bae4212fd7715cbd2856747199239b0d1ebe6'}),
            ('region-collision-1707', 'c82a6b53d81e8a8c75cb28573ef26245779007d581f0041f2b28ca42b4856558',
             {'secondary enter leave': 'cc5aba7c8669a32aee59c3be559fca1e0c4fd7e866237bd4bdd721d679790de5',
              'primary decrement': '7407f96262abf728857c7e42f7b0c3fb31bfc080d363ee45b7fed6b3dac5aba9'}))
        for directory, sha, windows in fixtures:
            raw = (ROOT / 'tests/fixtures' / directory / 'evidence.json').read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), sha)
            archive = json.loads(raw)
            for label, window_sha in windows.items():
                w = next(w for w in archive['windows'] if w['label'] == label)
                self.assertEqual(hashlib.sha256(bytes.fromhex(w['hex'])).hexdigest(), window_sha)
                self.assertEqual(w['sha256'], window_sha)

    def test_import_and_native_use_have_no_io_or_research_dependency(self):
        path = ROOT / 'gateway/map_regions.py'; source = path.read_text()
        module = types.ModuleType('_t323_pure_import')
        with patch.dict(sys.modules, {module.__name__: module}):
            with patch('builtins.open', side_effect=AssertionError('IO')), \
                 patch.object(Path, 'read_text', side_effect=AssertionError('IO')), \
                 patch.object(Path, 'read_bytes', side_effect=AssertionError('IO')):
                exec(compile(source, str(path), 'exec'), module.__dict__)
                g = module.RegionGrid(256, 256, bytes(SIZE), [0] * SIZE, [])
                for kind in KINDS:
                    g.apply_native(module.NativeCounterOperation(kind, 0, 0))
                self.assertEqual(g.channel0_counter(0, 0), 1)
                self.assertEqual(len(g.snapshot().secondary_0), SIZE)
        import ast
        tree = ast.parse(source)
        self.assertEqual([n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)], ['dataclasses'])
        self.assertFalse(any(isinstance(n, ast.Import) for n in ast.walk(tree)))


if __name__ == '__main__':
    unittest.main()
