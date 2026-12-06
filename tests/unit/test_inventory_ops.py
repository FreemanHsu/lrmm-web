"""Synthetic packet/state regressions only; no server or configuration access."""
import _paths
import copy
import struct
import unittest

from gameplay import inventory_delta, inventory_entry
from inventory_ops import InventoryMove, move_request


ITEM = {'slot': 5, 'item': 6162, 'count': 256, 'option': 2, 'option_level': 3,
        'duration': 1200, 'synergy': 4, 'synergy_level': 5}


def record(item):
    return struct.pack('<HHBBIBB', *(item[field] for field in (
        'item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')))


def apply_delta(pocket, body):
    slot, item = inventory_delta(body)
    if item is None:
        pocket.pop(str(slot), None)
    else:
        pocket[str(slot)] = item
    return slot


class MoveRequestTests(unittest.TestCase):
    def test_exact_layout_and_boundaries(self):
        for source, target, count, expected in (
            (5, 79, 1, '8300054f0100'),
            (0, 79, 256, '8300004f0001'),
            (79, 0, 65535, '83004f00ffff'),
        ):
            with self.subTest(source=source, target=target, count=count):
                self.assertEqual(move_request(source, target, count), bytes.fromhex(expected))

    def test_rejects_invalid_slots_without_coercion(self):
        for invalid in (-1, 80, 256, True, False, 1.0, '1', None, [], {}):
            for args in ((invalid, 79, 1), (0, invalid, 1)):
                with self.subTest(args=args), self.assertRaises(ValueError):
                    move_request(*args)
        for slot in (0, 5, 79):
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                move_request(slot, slot, 1)

    def test_rejects_invalid_counts_without_coercion(self):
        for count in (-1, 0, 65536, True, False, 1.0, '1', None, [], {}):
            with self.subTest(count=count), self.assertRaises(ValueError):
                move_request(0, 79, count)


class InventoryMoveTests(unittest.TestCase):
    def setUp(self):
        self.move = InventoryMove('move-1', 5, 79, ITEM)
        self.pocket = {'5': copy.deepcopy(ITEM)}

    def test_two_deltas_in_both_orders(self):
        source = b'\x85\x05\x00'
        target = b'\x85\x4f\x01' + record({**ITEM, 'duration': 1198})
        for packets in ((source, target), (target, source)):
            with self.subTest(packets=packets):
                move = InventoryMove(1, 5, 79, ITEM)
                pocket = {'5': copy.deepcopy(ITEM)}
                self.assertIsNone(move.observe(pocket))
                self.assertEqual(move.observed, set())
                slot = apply_delta(pocket, packets[0])
                self.assertIsNone(move.observe(pocket, slot))
                slot = apply_delta(pocket, packets[1])
                self.assertEqual(move.observe(pocket, slot), 'confirmed')
                self.assertEqual(move.observed, {5, 79})
                self.assertEqual(pocket['79']['count'], 256)

    def test_duplicate_source_and_unrelated_updates_are_not_confirmation(self):
        for body in (b'\x85\x05\x00', b'\x85\x05\x00',
                     b'\x85\x06\x01' + record(ITEM)):
            self.assertIsNone(self.move.observe(self.pocket, apply_delta(self.pocket, body)))
        # Even a matching visible target needs its own observed update.
        self.pocket['79'] = {**ITEM, 'slot': 79}
        self.assertIsNone(self.move.observe(self.pocket, 5))
        self.assertIsNone(self.move.observe(self.pocket, 6))
        self.assertEqual(self.move.observed, {5})

    def test_full_snapshot_confirms_or_rejects_from_server_state(self):
        for slot, expected in ((79, 'confirmed'), (5, 'rejected')):
            with self.subTest(slot=slot):
                move = InventoryMove(1, 5, 79, ITEM)
                body = bytes((0x68, 1, slot)) + record({**ITEM, 'duration': 1190}) + b'\0'
                pocket = inventory_entry(body)['pocket']
                self.assertEqual(move.observe(pocket, full=True), expected)
                self.assertEqual(move.observed, {5, 79})

    def test_two_unchanged_slots_reject(self):
        self.assertIsNone(self.move.observe(self.pocket, 79))
        self.assertEqual(self.move.observe(self.pocket, 5), 'rejected')

    def test_conflicts_for_missing_duplicate_and_different_items(self):
        for pocket in ({}, {'5': dict(ITEM), '79': dict(ITEM)},
                       {'5': {**ITEM, 'count': 255}},
                       {'79': {**ITEM, 'item': 107}}, {'79': {'count': 256}}):
            with self.subTest(pocket=pocket):
                move = InventoryMove(1, 5, 79, ITEM)
                self.assertEqual(move.observe(pocket, full=True), 'conflict')

    def test_each_identity_field_must_match(self):
        for field in ('item', 'count', 'option', 'option_level', 'synergy', 'synergy_level'):
            with self.subTest(field=field):
                move = InventoryMove(1, 5, 79, ITEM)
                target = {**ITEM, 'slot': 79, field: ITEM[field] + 1}
                self.assertEqual(move.observe({'79': target}, full=True), 'conflict')

    def test_snapshot_and_public_data_are_isolated_and_world_is_not_modified(self):
        item = {**ITEM, 'metadata': {'labels': ['original']}}
        move = InventoryMove('move-1', 5, 79, item)
        item['count'] = 999
        item['metadata']['labels'].append('changed')
        public = move.public()
        self.assertEqual(set(public), {'request_id', 'source_slot', 'target_slot', 'item'})
        self.assertEqual(public['item']['count'], 256)
        self.assertEqual(public['item']['metadata']['labels'], ['original'])
        public['item']['count'] = 1
        public['item']['metadata']['labels'].clear()
        self.assertEqual(move.public()['item']['count'], 256)
        self.assertEqual(move.public()['item']['metadata']['labels'], ['original'])
        before = copy.deepcopy(self.pocket)
        self.assertEqual(move.observe(self.pocket, full=True), 'rejected')
        self.assertEqual(self.pocket, before)


if __name__ == '__main__':
    unittest.main()
