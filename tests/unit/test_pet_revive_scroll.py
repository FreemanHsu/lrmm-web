"""Historical received 67 preimages; all C3/A4/85/BE events are synthetic.

No transport, real scroll consumption, server confirmation or persistence.
"""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from gameplay import inventory_delta, inventory_entry
from equipment import equipment_event
from pet_lifecycle import PetLifecycle
from pet_revive_scroll import PetReviveScrollIntent, revive_scroll_request


FIXTURE = Path(__file__).resolve().parents[1] / 'fixtures/t287-pet-pocket-move/starter-records.json'


def records():
    raw = FIXTURE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == 'b265c024de3b66c9ea844c9e6926876bbaf90fc04ccb71a48566e8ae368a60b9'
    return [b'\x67' + bytes.fromhex(row) for row in json.loads(raw)['records']]


def item(slot=2, count=10, **changes):
    return dict(slot=slot, item=8115, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0, **changes)


def record_bytes(row):
    return struct.pack('<HHBBIBB', *(row[field] for field in
                       ('item', 'count', 'option', 'option_level', 'duration',
                        'synergy', 'synergy_level')))


def update(count, slot=2):
    return (bytes((0x85, slot, 1)) + record_bytes(item(slot, count))
            if count else bytes((0x85, slot, 0)))


def be(gold):
    return struct.pack('<BI', 0xbe, gold)


class ReviveScrollTests(unittest.TestCase):
    def setUp(self):
        self.life = PetLifecycle(7)
        for sequence, body in enumerate(records(), 1):
            self.life.apply(body, 7, sequence)
        self.inventory = {'pocket': {'2': item(), '3': {**item(3, 1), 'item': 5904}},
                          'equipment': {'1': {**item(1, 1), 'item': 106}}}
        self.gold, self.sequence = 0, 6
        self.intent = self.prepare()

    def prepare(self, **changes):
        args = dict(request_id='scroll_1', item_slot=2, pocket_slot=1,
                    lifecycle=self.life, expected_item=self.inventory['pocket']['2'],
                    expected_source=self.life.snapshot()['records'].get('1:1'),
                    inventory=self.inventory, gold=self.gold, sequence=self.sequence)
        args.update(changes)
        return PetReviveScrollIntent(**args)

    def observe(self, body, **changes):
        before, inventory_before, gold_before = (copy.copy(self.life),
                                                copy.deepcopy(self.inventory), self.gold)
        self.sequence += 1
        if body[0] == 0x85:
            slot, row = inventory_delta(body)
            if row is None:
                self.inventory['pocket'].pop(str(slot), None)
            else:
                self.inventory['pocket'][str(slot)] = row
        elif body[0] == 0x68:
            self.inventory = inventory_entry(body)
        elif body[0] in (0x8a, 0x8b):
            event = equipment_event(body)
            if event['item'] is None:
                self.inventory['equipment'].pop(str(event['slot']), None)
            else:
                self.inventory['equipment'][str(event['slot'])] = event['item']
        elif body[0] == 0xbe:
            self.gold = int.from_bytes(body[1:], 'little')
        else:
            self.life.apply(body, 7, self.sequence)
        args = dict(inventory_before=inventory_before, inventory_after=self.inventory,
                    gold_before=gold_before, gold_after=self.gold)
        args.update(changes)
        snapshots = (before.snapshot(), self.life.snapshot(), copy.deepcopy(self.inventory))
        result = self.intent.observe(body, before, self.life, 7, self.sequence, **args)
        self.assertEqual(snapshots, (before.snapshot(), self.life.snapshot(), self.inventory))
        return result

    def test_historical_full_hp_a4_then_exact_85_double_evidence(self):
        original = self.life.snapshot()
        old = original['records']['1:1']
        self.assertEqual(old['projection']['view']['hp'], old['projection']['view']['max_hp'])
        self.assertEqual(self.intent.payload.hex(), 'c3010102')
        with patch('pet_view.pet_entry', side_effect=AssertionError('invented 67')):
            self.assertIsNone(self.observe(b'\xa4\x01'))
            self.assertEqual(self.observe(update(9)), 'confirmed')
        current = self.life.snapshot()['records']
        self.assertEqual(current['1:1']['generation'], old['generation'])
        self.assertEqual(current['1:1']['projection']['origin'], old['projection']['origin'])
        self.assertEqual(current['1:1']['projection']['view']['variant'], 0)
        self.assertEqual({k: v for k, v in current.items() if k != '1:1'},
                         {k: v for k, v in original['records'].items() if k != '1:1'})
        self.assertEqual(self.inventory['pocket']['2']['count'], 9)
        self.assertEqual(self.gold, 0)
        self.assertEqual(self.intent.finish_unconfirmed(), 'confirmed')

    def test_count_one_only_mode_zero_removes_and_count_max_decrements(self):
        for count in (1, 999):
            self.setUp()
            self.inventory['pocket']['2']['count'] = count
            self.intent = self.prepare()
            self.assertIsNone(self.observe(b'\xa4\x01'))
            self.assertEqual(self.observe(update(count - 1)), 'confirmed')
        self.setUp()
        self.inventory['pocket']['2']['count'] = 1
        self.intent = self.prepare()
        self.observe(b'\xa4\x01')
        self.assertEqual(self.observe(b'\x85\x02\x02'), 'conflict')

    def test_strict_codec_slots_and_public_frozen(self):
        self.assertEqual(revive_scroll_request(79, 19), b'\xc3\x01\x13\x4f')
        for index, limit in ((0, 79), (1, 19)):
            for value in (True, False, None, '0', 0.0, -1, limit + 1):
                args = [2, 1]
                args[index] = value
                with self.assertRaises(ValueError):
                    revive_scroll_request(*args)
        expected = dict(kind='pet_revive_scroll', request_id='scroll_1', epoch=7,
                        item_slot=2, pocket_slot=1, source_generation=2,
                        item_count_before=10, gold_before=0)
        self.assertEqual(self.intent.public(), expected)
        self.intent.public().clear()
        self.inventory['pocket']['2']['count'] = 8
        self.assertEqual(self.intent.public(), expected)
        with self.assertRaises(AttributeError):
            self.intent.payload = b'bad'

    def test_constructor_requires_complete_strict_item_source_and_inventory(self):
        for field in self.inventory['pocket']['2']:
            expected = copy.deepcopy(self.inventory['pocket']['2'])
            expected.pop(field)
            with self.assertRaises(ValueError):
                self.prepare(expected_item=expected)
        for field, value in (('count', 0), ('count', 1000), ('count', True),
                             ('item', 3704), ('duration', 1), ('option', 1),
                             ('option_level', 1), ('synergy', 1), ('synergy_level', 1)):
            self.setUp()
            self.inventory['pocket']['2'][field] = value
            with self.assertRaises(ValueError):
                self.prepare()
        self.setUp()
        for field, value in (('gold', True), ('gold', -1), ('gold', 2 ** 32),
                             ('sequence', 5), ('sequence', True), ('request_id', 'x/y'),
                             ('expected_source', {}), ('lifecycle', {})):
            with self.assertRaises(ValueError):
                self.prepare(**{field: value})
        for mutate in (lambda x: x.pop('equipment'),
                       lambda x: x['pocket'].update({'02': x['pocket'].pop('2')}),
                       lambda x: x['equipment']['1'].update(slot=15)):
            inventory = copy.deepcopy(self.inventory)
            mutate(inventory)
            with self.assertRaises(ValueError):
                self.prepare(inventory=inventory)

    def test_complete_pet_preimage_variant_and_current_stats_required(self):
        for mutate in (lambda x: x.update(generation=True),
                       lambda x: x['projection']['origin'].update(raw_hash='0' * 64),
                       lambda x: x['projection']['view'].update(hp=0),
                       lambda x: x['projection'].pop('origin')):
            source = self.life.snapshot()['records']['1:1']
            mutate(source)
            with self.assertRaises(ValueError):
                self.prepare(expected_source=source)
        self.life.apply(b'\xa4\x01', 7, 7)
        with self.assertRaises(ValueError):
            self.prepare(sequence=7)
        self.life.apply(b'\x91\x01', 7, 8)
        with self.assertRaises(ValueError):
            self.prepare(sequence=8)

    def test_reverse_order_wrong_target_source_replaced_or_removed_conflict(self):
        for body in (update(9), b'\xa4\0', b'\x91\x01', records()[1]):
            self.setUp()
            self.assertEqual(self.observe(body), 'conflict')
            self.assertEqual(self.intent.finish_unconfirmed(), 'conflict')
        self.setUp()
        self.observe(b'\xa4\x01')
        self.assertEqual(self.observe(records()[1]), 'conflict')

    def test_wrong_decrement_other_inventory_and_equipment_changes_conflict(self):
        for body in (update(8), update(11), update(0), update(1, slot=4),
                     b'\x85\x03\0', struct.pack('<BHHBB', 0x8b, 12, 0, 1, 0)):
            self.setUp()
            self.observe(b'\xa4\x01')
            self.assertEqual(self.observe(body), 'conflict')

    def test_equal_updates_and_other_pet_events_supply_no_missing_proof(self):
        self.assertIsNone(self.observe(be(0)))
        self.assertIsNone(self.observe(update(10)))
        self.assertIsNone(self.observe(records()[0]))
        self.assertIsNone(self.observe(b'\xa4\x01'))
        self.assertIsNone(self.observe(be(0)))
        self.assertIsNone(self.observe(update(10)))
        self.assertEqual(self.observe(update(9)), 'confirmed')

    def test_unexpected_gold_and_unobserved_inventory_or_lifecycle_gap_conflict(self):
        self.assertEqual(self.observe(be(1)), 'conflict')
        self.setUp()
        self.gold = 1
        self.assertEqual(self.observe(b'\xa4\x01'), 'conflict')
        self.setUp()
        self.inventory['pocket']['3']['count'] = 2
        self.assertEqual(self.observe(b'\xa4\x01'), 'conflict')
        self.setUp()
        self.sequence += 1
        self.life.apply(records()[0], 7, self.sequence)
        self.assertEqual(self.observe(b'\xa4\x01'), 'conflict')

    def test_silent_and_a4_partial_timeout_latch_without_asset_rollback(self):
        for partial in (False, True):
            self.setUp()
            if partial:
                self.observe(b'\xa4\x01')
            self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')
            if not partial:
                self.assertEqual(self.observe(b'\xa4\x01'), 'unconfirmed')
            self.assertEqual(self.observe(update(9)), 'unconfirmed')
            self.assertEqual(self.inventory['pocket']['2']['count'], 9)
            self.assertEqual(self.life.snapshot()['records']['1:1']['projection']['view']['variant'], 0)

    def test_old_epoch_sequence_ignored_and_fresh_duplicate_a4_rejected(self):
        args = dict(inventory_before=None, inventory_after=None, gold_before=None, gold_after=None)
        for epoch, sequence in ((6, 7), (8, 7), (7, 6)):
            self.assertIsNone(self.intent.observe(None, None, None, epoch, sequence, **args))
        self.observe(b'\xa4\x01')
        self.assertIsNone(self.intent.observe(None, None, None, 7, 7, **args))
        snapshot = self.life.snapshot()
        with self.assertRaises(ValueError):
            self.life.apply(b'\xa4\x01', 7, 8)
        self.assertEqual(self.life.snapshot(), snapshot)
        self.assertEqual(self.observe(update(9)), 'confirmed')

    def test_fresh_malformed_packets_and_spoofed_transitions_reject_atomically(self):
        kwargs = dict(inventory_before=self.inventory, inventory_after=self.inventory,
                      gold_before=0, gold_after=0)
        for body in (None, b'', b'\xa4', b'\xa4\x01\0', b'\x85\x02',
                     b'\x85\x02\0\0', b'\xbe\0', b'\x8b', b'\x68', memoryview(be(0))):
            with self.assertRaises(ValueError):
                self.intent.observe(body, self.life, self.life, 7, 7, **kwargs)
        with self.assertRaises(ValueError):
            self.intent.observe(update(9), self.life, self.life, 7, 7, **kwargs)
        after = copy.copy(self.life)
        after.apply(b'\xa4\0', 7, 7)
        with self.assertRaises(ValueError):
            self.intent.observe(b'\xa4\x01', self.life, after, 7, 7, **kwargs)
        with self.assertRaises(ValueError):
            self.intent.observe(be(1), self.life, self.life, 7, 7, **kwargs)
        self.assertIsNone(self.observe(b'\xa4\x01'))
        self.assertEqual(self.observe(update(9)), 'confirmed')

    def test_full_inventory_snapshot_never_replaces_85_receipt(self):
        for decrement in (False, True):
            self.setUp()
            self.observe(b'\xa4\x01')
            inventory = copy.deepcopy(self.inventory)
            if decrement:
                inventory['pocket']['2']['count'] = 9
            body = b'\x68'
            for container in ('pocket', 'equipment'):
                body += bytes((len(inventory[container]),))
                for row in inventory[container].values():
                    body += bytes((row['slot'],)) + record_bytes(row)
            self.assertEqual(self.observe(body), 'conflict' if decrement else 'unconfirmed')


if __name__ == '__main__':
    unittest.main()
