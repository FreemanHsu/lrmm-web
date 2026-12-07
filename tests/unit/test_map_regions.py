"""T321 pure partial engine; synthetic packets, no map/session acceptance."""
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

from map_regions import (MAX_REGION_BODY, MAX_REGION_RECORDS, PARTIAL_SCOPE,
                         RegionGrid, RegionRecord, RegionUpdate, parse_region_update)
from protocol import MAX_FRAME

ROOT = Path(__file__).resolve().parents[2]


def body(mode=1, records=((1, 2, 7, 0),)):
    return bytes((238, mode)) + struct.pack('<H', len(records)) + b''.join(bytes(r) for r in records)


def rect(label=1, xmin=0, xmax=0, ymin=0, ymax=0):
    return dict(label=label, xmin=xmin, xmax=xmax, ymin=ymin, ymax=ymax)


def grid(flags=(0,), attributes=(0,), regions=None, **kwargs):
    return RegionGrid(kwargs.pop('width', 1), kwargs.pop('height', 1), flags,
                      attributes, [rect()] if regions is None else regions, **kwargs)


def cells(snapshot):
    return tuple(zip(snapshot.channel0, snapshot.primary_1, snapshot.primary_2,
                     snapshot.primary_4, snapshot.attributes))


def literal_oracle(state, height, regions, packet):
    """Independent literal record/rectangle/x/y interpreter, no span transform."""
    result = [list(c) for c in state]
    for offset in range(4, len(packet), 4):
        label, op, value, opaque = packet[offset:offset+4]
        for r in regions:
            if label != r['label']:
                continue
            for x in range(r['xmin'], r['xmax'] + 1):
                for y in range(r['ymin'], r['ymax'] + 1):
                    c = result[x * height + y]
                    if op == 1:
                        c[4] = value if packet[1] < 2 else 0
                        if c[4] >= 101:
                            c[3] = (c[3] + 1) % 256
                    elif op == 2:
                        for slot in (1, 2, 3):
                            if value & (1 << (slot - 1)):
                                c[slot] = (c[slot] + 1) % 256 if packet[1] < 2 else max(c[slot] - 1, 0)
    return tuple(tuple(c) for c in result)


class RegionPacketTests(unittest.TestCase):
    def test_roundtrip_retains_unknown_and_opaque(self):
        raw = bytes.fromhex('eeff0300fe0165a5010207ff00092a01')
        packet = parse_region_update(raw)
        self.assertEqual((packet.mode, packet.count), (255, 3))
        self.assertEqual(packet.body, raw)
        self.assertEqual(packet.records[0].raw, bytes.fromhex('fe0165a5'))
        self.assertFalse(packet.native_apply)
        self.assertFalse(packet.mode_reviewed)
        self.assertEqual(packet.unknown_operation_indices, (2,))
        self.assertEqual(packet.nonzero_opaque_indices, (0, 1, 2))

    def test_all_modes_and_zero_records(self):
        for mode in range(256):
            packet = parse_region_update(body(mode, ()))
            self.assertEqual(packet.native_apply, mode in (0, 1))
            self.assertEqual(packet.mode_reviewed, mode in (0, 1, 2))
            self.assertEqual((packet.count, packet.records), (0, ()))

    def test_all_truncations_wrong_opcode_count_and_suffix(self):
        raw = body(records=((1, 2, 1, 0), (2, 1, 101, 0)))
        bad = [raw[:n] for n in range(len(raw))]
        bad += [raw+b'\0', b'\xef'+raw[1:], b'\xee\x00\xff\xff', raw[:2]+b'\x01\x00'+raw[4:]]
        for candidate in bad:
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                parse_region_update(candidate)

    def test_strict_body_types(self):
        class SubBytes(bytes): pass
        for candidate in (None, 7, [], {}, '', bytearray(body()), memoryview(body()), SubBytes(body())):
            with self.subTest(candidate=type(candidate)), self.assertRaises(ValueError):
                parse_region_update(candidate)

    def test_native_frame_bound_includes_header(self):
        self.assertEqual(MAX_REGION_BODY, MAX_FRAME)
        self.assertEqual(MAX_REGION_RECORDS, 1398)
        largest = body(records=((1, 2, 7, 0),) * MAX_REGION_RECORDS)
        self.assertEqual(len(largest), 5596)
        self.assertEqual(parse_region_update(largest).count, 1398)
        for raw in (largest+b'xx', body(records=((1, 2, 7, 0),) * 1399)):
            with self.assertRaises(ValueError): parse_region_update(raw)

    def test_public_packet_construction_rejects_invalid_fields(self):
        for field in range(4):
            for value in (-1, 256, True, 1.0, None):
                values = [1, 2, 7, 0]; values[field] = value
                with self.assertRaises(ValueError): RegionRecord(*values)
        r = RegionRecord(1, 2, 7, 0)
        for args in ((True, 1, (r,)), (256, 1, (r,)), (1, True, (r,)),
                     (1, 1399, (r,)*1399), (1, 0, (r,)), (1, 1, [r]),
                     (1, 1, ({},)), (1, 1, ((1, 2, 7, 0),))):
            with self.assertRaises(ValueError): RegionUpdate(*args)

    def test_packet_is_deeply_immutable(self):
        p = parse_region_update(body())
        with self.assertRaises(FrozenInstanceError): p.mode = 2
        with self.assertRaises(FrozenInstanceError): p.records[0].value = 2
        with self.assertRaises(TypeError): p.records[0] = RegionRecord(0, 0, 0, 0)

    def test_fixture_packet_vectors_independent_expected_values(self):
        raw = (ROOT/'tests/fixtures/map-region-1707/evidence.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), '53b5507b81e42a9e3e5028d31ee4cb2a53e7fa09dfc9d8d9f640487ea0b56797')
        vectors = json.loads(raw)['synthetic_packets']
        expected = [(0, ((1, 2, 5, 0), (2, 1, 101, 0))),
                    (1, ((1, 2, 5, 0),)), (2, ((1, 2, 5, 0),)), (0, ())]
        for vector, (mode, records) in zip(vectors, expected, strict=True):
            p = parse_region_update(bytes.fromhex(vector['hex']))
            self.assertEqual((p.mode, tuple(tuple(r.raw) for r in p.records)), (mode, records))


class RegionGridTests(unittest.TestCase):
    def test_static_signed_attribute_boundary_and_raw_flags(self):
        attrs = (0, 100, 101, 32767, 32768, 65535)
        s = grid((0, 255, 4, 0, 7, 248), attrs, [], width=6).snapshot()
        self.assertEqual(s.primary_1, bytes((0, 1, 0, 0, 1, 0)))
        self.assertEqual(s.primary_2, bytes((0, 1, 0, 0, 1, 0)))
        self.assertEqual(s.primary_4, bytes((0, 1, 2, 1, 1, 0)))
        self.assertEqual(s.attributes, attrs)

    def test_static_zero_skips_label_zero_but_dynamic_zero_matches(self):
        g = grid(regions=[rect(0)], static_label=0)
        g.apply(body(records=((0, 2, 1, 0),)))
        self.assertEqual(cells(g.snapshot()), ((0, 1, 0, 0, 0),))

    def test_nonzero_static_channel0_uses_inclusive_x_major_geometry(self):
        regions = [rect(2, 0, 1, 1, 2), rect(2, 1, 1, 2, 2)]
        g = grid((0,)*6, (0,)*6, regions, width=2, height=3, static_label=2)
        self.assertEqual(g.snapshot().channel0, bytes((0, 1, 1, 0, 1, 1)))
        g.apply(body(records=((2, 2, 1, 0),)))
        self.assertEqual(g.snapshot().primary_1, bytes((0, 1, 1, 0, 1, 2)))

    def test_repeated_mode0_and_repeated_body_are_additive(self):
        g = grid(); raw = body(0)
        for _ in range(2): g.apply(raw)
        self.assertEqual(cells(g.snapshot()), ((0, 2, 2, 2, 0),))

    def test_all_modes_apply_or_clear_native_branches(self):
        for mode in range(256):
            g = grid((7,), (101,))
            g.apply(body(mode, ((1, 2, 7, 0), (1, 1, 110, 0))))
            expected = (0, 2, 2, 4, 110) if mode in (0, 1) else (0, 0, 0, 1, 0)
            self.assertEqual(cells(g.snapshot()), (expected,))

    def test_attribute_clear_never_restores_or_decrements_previous_count(self):
        g = grid((4,), (32767,))
        g.apply(body(records=((1, 1, 101, 0), (1, 1, 100, 0))))
        self.assertEqual(cells(g.snapshot()), ((0, 0, 0, 3, 100),))
        g.apply(body(2, ((1, 1, 255, 0),)))
        self.assertEqual(cells(g.snapshot()), ((0, 0, 0, 3, 0),))

    def test_cross_record_order_controls_wrap_and_attribute(self):
        g = grid(regions=[rect()] * 255)
        g.apply(body(records=((1, 2, 4, 0), (1, 1, 101, 0), (1, 1, 9, 0))))
        self.assertEqual(cells(g.snapshot()), ((0, 0, 0, 254, 9),))
        g.apply(body(2, ((1, 2, 4, 0),)))
        self.assertEqual(g.snapshot().primary_4, b'\0')

    def test_overlap_wrap_and_disable_zero_floor(self):
        g = grid((7,), regions=[rect()] * 255)
        g.apply(body())
        self.assertEqual(cells(g.snapshot()), ((0, 0, 0, 0, 0),))
        g.apply(body(2))
        self.assertEqual(cells(g.snapshot()), ((0, 0, 0, 0, 0),))

    def test_all_mask_values_ignore_high_bits_and_preserve_other_channels(self):
        for mask in range(256):
            g = grid((7,))
            g.apply(body(records=((1, 2, mask, 255),)))
            self.assertEqual(cells(g.snapshot()), ((0, 1+bool(mask&1), 1+bool(mask&2), 1+bool(mask&4), 0),))
            g.apply(body(2, ((1, 2, mask, 17),)))
            self.assertEqual(cells(g.snapshot()), ((0, 1, 1, 1, 0),))

    def test_all_unknown_operations_and_missing_label_are_noops(self):
        g = grid((7,), (101,)); before = g.snapshot()
        for op in range(256):
            if op not in (1, 2): g.apply(body(records=((1, op, 255, 255),)))
        g.apply(body(records=((2, 1, 7, 1), (2, 2, 7, 255))))
        self.assertEqual(g.snapshot(), before)

    def test_copies_inputs_and_snapshot_cannot_mutate_state(self):
        flags, attrs, regions = bytearray([1]), [101], [rect()]
        g = grid(flags, attrs, regions)
        before = g.snapshot()
        flags[0] = 0; attrs[0] = 0; regions[0]['label'] = 9; regions.clear()
        g.apply(body())
        self.assertEqual(cells(before), ((0, 1, 0, 1, 101),))
        self.assertEqual(cells(g.snapshot()), ((0, 2, 1, 2, 101),))
        with self.assertRaises(FrozenInstanceError): before.width = 2
        with self.assertRaises(TypeError): before.primary_1[0] = 2
        self.assertEqual(before.scope, PARTIAL_SCOPE)
        self.assertIn('complete_collision', before.unimplemented)
        self.assertFalse(hasattr(before, 'flags'))
        self.assertFalse(hasattr(g, 'navflags'))

    def test_independent_instances_share_no_mutable_buffers(self):
        a, b = grid(), grid(); before = b.snapshot()
        a.apply(body())
        self.assertEqual(b.snapshot(), before)

    def test_rejection_is_atomic_including_tampered_packet_last_record(self):
        g = grid(); before = g.snapshot()
        p = parse_region_update(body(records=((1, 2, 7, 0), (1, 1, 101, 0))))
        object.__setattr__(p.records[1], 'value', True)
        for bad in (p, body()+b'\0', {}, None, bytearray(body())):
            with self.assertRaises(ValueError): g.apply(bad)
            self.assertEqual(g.snapshot(), before)

    def test_validated_packet_and_bytes_have_equal_effect_and_return_value(self):
        p = parse_region_update(body()); a, b = grid(), grid()
        self.assertIs(a.apply(p), p)
        self.assertEqual(b.apply(p.body), p)
        self.assertEqual(a.snapshot(), b.snapshot())

    def test_invalid_dimensions_and_static_label(self):
        for bad in (True, 0, -1, 257, 1.0, None):
            for key in ('width', 'height'):
                with self.assertRaises(ValueError): grid(**{key: bad})
        for bad in (True, -1, 256, 1.0, None):
            with self.assertRaises(ValueError): grid(static_label=bad)

    def test_invalid_cell_containers_values_and_lengths(self):
        for bad in (None, '0', {0: 0}, iter([0]), [], [0, 0], [True], [-1], [256], [0.0]):
            with self.assertRaises(ValueError): grid(flags=bad)
        for bad in (None, '0', b'\0', bytearray([0]), {0: 0}, iter([0]), [], [0, 0], [True], [-1], [65536], [0.0]):
            with self.assertRaises(ValueError): grid(attributes=bad)

    def test_invalid_region_containers_fields_labels_and_coordinates(self):
        for bad in ({}, iter([rect()]), 'x', [rect()]*256, [None], [[0]*5],
                    [dict(rect(), extra=1)], [dict(label=1)], [rect(label=True)],
                    [rect(label=-1)], [rect(label=256)], [rect(xmin=-1)],
                    [rect(xmax=1)], [rect(ymax=1)], [rect(ymin=True)],
                    [rect(xmin=0.0)]):
            with self.assertRaises(ValueError): grid(regions=bad)
        for bad in (rect(xmin=1, xmax=0), rect(ymin=1, ymax=0)):
            with self.assertRaises(ValueError): grid((0,)*4, (0,)*4, [bad], width=2, height=2)

    def test_seeded_literal_oracle_over_mixed_overlapping_records(self):
        rng = random.Random(321)
        regions = []
        for _ in range(35):
            x0, x1 = sorted((rng.randrange(7), rng.randrange(7)))
            y0, y1 = sorted((rng.randrange(5), rng.randrange(5)))
            regions.append(rect(rng.randrange(4), x0, x1, y0, y1))
        g = grid([rng.randrange(256) for _ in range(35)], [rng.randrange(65536) for _ in range(35)], regions, width=7, height=5)
        expected = cells(g.snapshot())
        for _ in range(80):
            raw = body(rng.choice((0, 1, 1, 2, 128)), tuple((rng.randrange(5), rng.choice((0, 1, 2, 2, 9)), rng.randrange(256), rng.randrange(256)) for _ in range(12)))
            expected = literal_oracle(expected, 5, regions, raw)
            g.apply(raw)
            self.assertEqual(cells(g.snapshot()), expected)

    def test_176_original_rectangles_against_independent_literal_oracle(self):
        raw = (ROOT/'tests/fixtures/map-tail-1707/evidence.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), 'cbce9605f19955dcf4550b03f6cea28d689e6f68e64ed213f02eae51b07a7a8a')
        original = next(m for m in json.loads(raw)['maps'] if m['file'] == '176.xmp')['inspection']['tail']['regions']
        regions = [{k: r[k] for k in ('label', 'xmin', 'xmax', 'ymin', 'ymax')} for r in original]
        self.assertEqual(len(regions), 41)
        g = grid(bytes(65536), (0,)*65536, regions, width=256, height=256, static_label=0)
        expected = cells(g.snapshot())
        for raw in (body(0, ((254, 2, 7, 0), (1, 1, 101, 255))), body(2, ((254, 2, 5, 0), (1, 1, 101, 9)))):
            expected = literal_oracle(expected, 256, regions, raw)
            g.apply(raw)
            self.assertEqual(cells(g.snapshot()), expected)

    def test_maximum_body_grid_and_dense_repeated_rectangles(self):
        g = grid(bytes([7])*65536, (101,)*65536, [rect(1, 0, 255, 0, 255)]*255, width=256, height=256)
        raw = body(0, ((1, 2, 7, 255),)*1398)
        g.apply(raw)
        s = g.snapshot()
        self.assertEqual(s.primary_1, bytes([(1+255*1398)%256])*65536)
        self.assertEqual(s.primary_2, s.primary_1)
        self.assertEqual(s.primary_4, bytes([(2+255*1398)%256])*65536)
        self.assertEqual(s.attributes, (101,)*65536)
        g.apply(body(2, ((1, 2, 7, 0),)*1398))
        self.assertEqual(g.snapshot().primary_1, bytes(65536))
        self.assertEqual(g.snapshot().primary_4, bytes(65536))

    def test_import_has_no_io_or_research_dependencies(self):
        path = ROOT/'gateway/map_regions.py'
        source = path.read_text()
        module = types.ModuleType('_t321_pure_import')
        with patch.dict(sys.modules, {module.__name__: module}):
            with patch('builtins.open', side_effect=AssertionError('IO')), patch.object(Path, 'read_text', side_effect=AssertionError('IO')), patch.object(Path, 'read_bytes', side_effect=AssertionError('IO')):
                exec(compile(source, str(path), 'exec'), module.__dict__)
                instance = module.RegionGrid(1, 1, [0], [0], [rect()])
                instance.apply(body())
                self.assertEqual(instance.snapshot().primary_1, b'\1')
        import ast
        imports = [n.module for n in ast.walk(ast.parse(source)) if isinstance(n, ast.ImportFrom)]
        self.assertEqual(imports, ['dataclasses'])
        self.assertFalse(any(isinstance(n, ast.Import) for n in ast.walk(ast.parse(source))))


if __name__ == '__main__':
    unittest.main()
