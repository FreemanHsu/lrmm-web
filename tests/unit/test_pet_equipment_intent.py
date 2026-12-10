"""Original 785 pet fixture; all transactions are synthetic and offline."""
import _paths
import copy
import hashlib
import struct
import unittest
from unittest.mock import patch

from equipment import equipment_event
from gameplay import inventory_delta, inventory_entry
from owner_pet_session import _rows
from pet_equipment_intent import PetEquipmentIntent
from pet_equipment_profiles import PROFILE, profile
from pet_lifecycle import PetLifecycle
from pet_revive_scroll import _put
from test_pet_equipment_projection import ORIGIN, ORIGIN_SHA, EQUIP, TIMER, REMOVE, pocket_stats
from test_pet_lifecycle import packet, stats, delta


def item_bytes(item):
    return struct.pack('<HHBBIBB', *(item[key] for key in
        ('item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')))


def inventory_packet(inv):
    result = b'\x68'
    for container in ('pocket', 'equipment'):
        result += bytes((len(inv[container]),))
        for row in inv[container].values():
            result += bytes((row['slot'],)) + item_bytes(row)
    return result


class PetEquipmentIntentTests(unittest.TestCase):
    def setUp(self):
        self.life = PetLifecycle(7)
        self.life.apply(b'\x67' + ORIGIN, 7, 1)
        # An unrelated active pet with received complete stats is permitted.
        self.life.apply(packet(0, 2), 7, 2)
        self.inventory = {'pocket': {'23': dict(slot=23, item=3709, count=1,
            option=0, option_level=0, duration=36000, synergy=0, synergy_level=0),
            '7': dict(slot=7, item=8115, count=9, option=0, option_level=0,
                      duration=0, synergy=0, synergy_level=0)}, 'equipment': {}}
        self.gold = 1000
        self.seq = 2
        self.intent = self.make()

    def make(self, **changes):
        args = dict(request_id='equip_1', pocket_slot=0, equipment_slot=0,
                    bag_slot=23, lifecycle=self.life,
                    expected_pet=_rows(self.life.snapshot()['records'])['1:0'],
                    expected_item=copy.deepcopy(self.inventory['pocket']['23']),
                    inventory=self.inventory, gold=self.gold, sequence=self.seq,
                    entry_generation=4, profile_id=PROFILE)
        args.update(changes)
        return PetEquipmentIntent(**args)

    def observe(self, body, *, owner_equipment=False, owned_state=False):
        before = copy.copy(self.life)
        inv = copy.deepcopy(self.inventory)
        gold = self.gold
        self.seq += 1
        op = body[0]
        if op == 0x85:
            slot, row = inventory_delta(body)
            _put(self.inventory, 'pocket', slot, row)
        elif op == 0x68:
            self.inventory = inventory_entry(body)
        elif op in (0x8a, 0x8b) and owner_equipment:
            event = equipment_event(body)
            _put(self.inventory, 'equipment', event['slot'], event['item'])
        elif op == 0xbe:
            self.gold = int.from_bytes(body[1:], 'little')
        elif op == 0x6e and owned_state:
            self.life.observe_state(int.from_bytes(body[1:3], 'little') >> 13,
                                    body[3], 7, self.seq)
        elif op in (0x67, 0x4e, 0x4c, 0x3d, 0x4b, 0x53, 0x8e, 0x8f,
                    0x90, 0x91, 0xa4) or (
                    op in (0xbc, 0xbd, 0xb6, 0xb8) and body[1] != 3):
            self.life.apply(body, 7, self.seq)
        return self.intent.observe(body, before, self.life, 7, self.seq,
            inventory_before=inv, inventory_after=self.inventory,
            gold_before=gold, gold_after=self.gold)

    def consume(self):
        return self.observe(bytes((0x85, 23, 0)))

    def success(self):
        self.assertIsNone(self.consume())
        self.assertIsNone(self.observe(EQUIP))
        self.assertEqual(self.observe(pocket_stats()), 'confirmed')

    def atomic(self, body, before=None, after=None, **changes):
        args = dict(inventory_before=self.inventory, inventory_after=self.inventory,
                    gold_before=self.gold, gold_after=self.gold)
        args.update(changes)
        saved = copy.deepcopy(self.intent.__dict__)
        with self.assertRaises(ValueError):
            self.intent.observe(body, before or self.life, after or self.life,
                                7, self.seq + 1, **args)
        self.assertEqual(self.intent.__dict__, saved)

    def test_normal_three_receipts_preserve_original_and_exact_public_shape(self):
        original = self.life.snapshot()['records']['1:0']
        self.assertEqual(hashlib.sha256(ORIGIN).hexdigest(), ORIGIN_SHA)
        self.assertEqual(self.intent.payload, bytes.fromhex('4f000017'))
        self.success()
        public = self.intent.public()
        self.assertEqual(set(public), {'kind', 'request_id', 'epoch', 'entry_generation',
            'pocket_slot', 'equipment_slot', 'bag_slot', 'source_generation', 'profile_id',
            'expected_pet', 'expected_item', 'status', 'inventory_observed',
            'equipment_observed', 'stats_observed', 'partial_observed', 'observations'})
        self.assertEqual(public['observations'], {
            'inventory': {'sequence': 3, 'source_after': None},
            'equipment': {'sequence': 4, 'item': 3709, 'duration': 36000},
            'stats': {'sequence': 5, 'stats': list(range(100, 114)), 'synergy': 23},
            'rejection': None})
        self.assertTrue(all(public[key] for key in
            ('inventory_observed', 'equipment_observed', 'stats_observed')))
        self.assertFalse(public['partial_observed'])
        final = self.life.snapshot()['records']['1:0']
        self.assertEqual(final['generation'], original['generation'])
        self.assertEqual(final['projection']['origin'], original['projection']['origin'])
        self.assertEqual(self.gold, 1000)
        self.assertEqual(self.inventory['pocket']['7']['count'], 9)

    def test_caller_and_public_mutations_cannot_change_frozen_preimages(self):
        item = copy.deepcopy(self.inventory['pocket']['23'])
        pet = _rows(self.life.snapshot()['records'])['1:0']
        inv = copy.deepcopy(self.inventory)
        self.intent = self.make(expected_item=item, expected_pet=pet, inventory=inv)
        item['duration'] = 600
        pet['origin']['record_hex'] = '00'
        inv['pocket'].clear()
        public = self.intent.public()
        public['expected_pet']['stats'][0] = 999
        public['expected_item']['duration'] = 1
        public['observations']['inventory'] = {'sequence': 1}
        self.success()
        self.assertEqual(self.intent.public()['expected_item']['duration'], 36000)

    def test_actual_source_duration_is_not_config_600(self):
        for duration in (1, 17, 0xffffffff):
            with self.subTest(duration=duration):
                self.setUp()
                self.inventory['pocket']['23']['duration'] = duration
                self.intent = self.make()
                self.consume()
                self.assertIsNone(self.observe(struct.pack('<BBBHI', 0x4e, 0, 0, 3709, duration)))
                self.assertEqual(self.observe(pocket_stats()), 'confirmed')
                self.assertEqual(self.intent.public()['observations']['equipment']['duration'], duration)
        self.assertEqual(profile(3709)['duration'], 600)

    def test_constructor_strict_types_bounds_and_expected_public_row(self):
        for key in ('pocket_slot', 'equipment_slot', 'bag_slot', 'gold', 'sequence', 'entry_generation'):
            for value in (True, 0.0, '0', -1, None, 2 ** 53):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    self.make(**{key: value})
        for values in ({'pocket_slot': 20}, {'equipment_slot': 3}, {'bag_slot': 80},
                       {'sequence': 1}, {'gold': 0x100000000},
                       {'request_id': ''}, {'request_id': 'x' * 81}, {'request_id': 'a b'},
                       {'profile_id': None}, {'profile_id': 't1128-unknown'},
                       {'lifecycle': self.life.snapshot()},
                       {'expected_pet': self.life.snapshot()['records']['1:0']},
                       {'expected_pet': {}}, {'expected_item': {}}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                self.make(**values)
        pet = _rows(self.life.snapshot()['records'])['1:0']
        pet['generation'] = True
        with self.assertRaises(ValueError):
            self.make(expected_pet=pet)

    def test_only_complete_ordinary_single_source_admitted(self):
        for key, value in (('count', 0), ('count', 2), ('item', 8115), ('duration', 0),
                           ('duration', -1), ('duration', 0x100000000), ('option', 1),
                           ('option_level', 1), ('synergy', 1), ('synergy_level', 1),
                           ('count', True), ('slot', 22)):
            with self.subTest(key=key, value=value):
                self.setUp()
                self.inventory['pocket']['23'][key] = value
                with self.assertRaises(ValueError):
                    self.make()
        self.setUp()
        self.inventory['pocket']['23']['extra'] = 1
        with self.assertRaises(ValueError):
            self.make()

    def test_first_opened_empty_slot_both_fields_required(self):
        for slots, equipment, requested, allowed in (
                (0, [(0, 0)] * 3, 0, False), (1, [(3709, 1), (0, 0), (0, 0)], 1, False),
                (3, [(3709, 1), (0, 0), (0, 0)], 1, True),
                (3, [(0, 5), (0, 0), (0, 0)], 1, True),
                (3, [(0, 0), (0, 0), (0, 0)], 1, False),
                (3, [(0, 5)] * 3, 0, False), (3, [(3709, 0)] * 3, 0, False)):
            with self.subTest(slots=slots, equipment=equipment, requested=requested):
                self.setUp()
                record = bytearray(ORIGIN)
                record[101] = slots
                for i, pair in enumerate(equipment):
                    struct.pack_into('<HI', record, 102 + i * 6, *pair)
                self.seq += 1
                self.life.apply(b'\x67' + record, 7, self.seq)
                if allowed:
                    self.assertEqual(self.make(equipment_slot=requested).payload[2], requested)
                else:
                    with self.assertRaises(ValueError):
                        self.make(equipment_slot=requested)

    def test_dead_incomplete_retired_and_level_sources_rejected(self):
        for change in ('variant', 'hp', 'incomplete', 'retired', 'level'):
            with self.subTest(change=change):
                self.setUp()
                self.seq += 1
                if change in ('variant', 'hp'):
                    record = bytearray(ORIGIN)
                    if change == 'variant':
                        record[30] = 1
                    else:
                        struct.pack_into('<H', record, 82, 0)
                    self.life.apply(b'\x67' + record, 7, self.seq)
                elif change == 'incomplete':
                    self.life.apply(EQUIP, 7, self.seq)
                    self.seq += 1
                    self.life.apply(REMOVE, 7, self.seq)
                elif change == 'retired':
                    self.life.apply(b'\x53\x02', 7, self.seq)
                with patch('pet_equipment_intent.profile', return_value=dict(profile(3709),
                        require_level=17 if change == 'level' else 0)):
                    with self.assertRaises(ValueError):
                        self.make()

    def test_known_rejections_keep_raw_codes_without_consumption(self):
        for code in (1, 2, 255):
            with self.subTest(code=code):
                self.setUp()
                assets = copy.deepcopy(self.inventory)
                self.assertEqual(self.observe(bytes((0x4b, 1, code))), 'rejected')
                public = self.intent.public()
                self.assertEqual(public['observations']['rejection'], dict(sequence=3, kind=1, code=code))
                self.assertFalse(public['partial_observed'])
                self.assertEqual(self.inventory, assets)
                self.assertEqual(self.intent.finish('conflict'), 'rejected')

    def test_unknown_rejections_are_unconfirmed_and_partial_rejections_conflict(self):
        for prefix in (0, 1, 2):
            for kind, code in ((1, 0), (2, 1), (255, 255), (1, 1)):
                with self.subTest(prefix=prefix, kind=kind, code=code):
                    self.setUp()
                    if prefix:
                        self.consume()
                    if prefix == 2:
                        self.observe(EQUIP)
                    expected = 'conflict' if prefix else ('rejected' if (kind, code) == (1, 1) else 'unconfirmed')
                    self.assertEqual(self.observe(bytes((0x4b, kind, code))), expected)
                    self.assertEqual(self.intent.public()['partial_observed'], bool(prefix))

    def test_finish_before_send_and_after_partial_never_invents_receipts(self):
        for prefix in (0, 1, 2):
            with self.subTest(prefix=prefix):
                self.setUp()
                if prefix:
                    self.consume()
                if prefix == 2:
                    self.observe(EQUIP)
                self.assertEqual(self.intent.finish(), 'unconfirmed')
                public = self.intent.public()
                self.assertEqual(public['partial_observed'], bool(prefix))
                self.assertFalse(public['stats_observed'])
                self.assertEqual(self.intent.finish('conflict'), 'unconfirmed')
                self.assertEqual(self.intent.public(), public)
        for invalid in ('pending', 'confirmed', 'rejected', None, True):
            with self.assertRaises(ValueError):
                self.intent.finish(invalid)

    def test_out_of_order_and_duplicate_transaction_receipts_conflict(self):
        for bodies in ((EQUIP,), (pocket_stats(),), (b'\x85\x17\x00', pocket_stats()),
                       (b'\x85\x17\x00', b'\x85\x17\x00'),
                       (b'\x85\x17\x00', EQUIP, EQUIP)):
            with self.subTest(bodies=[b.hex() for b in bodies]):
                self.setUp()
                for body in bodies[:-1]:
                    self.assertIsNone(self.observe(body))
                self.assertEqual(self.observe(bodies[-1]), 'conflict')

    def test_wrong_bag_mode_item_duration_and_target_conflict(self):
        for body in (b'\x85\x07\x00', b'\x85\x17\x02',
                     struct.pack('<BBBHI', 0x4e, 0, 0, 3708, 36000),
                     struct.pack('<BBBHI', 0x4e, 0, 0, 3709, 600),
                     struct.pack('<BBBHI', 0x4e, 1, 0, 3709, 36000)):
            with self.subTest(body=body.hex()):
                self.setUp()
                if body[0] == 0x4e:
                    if body[1] == 1:
                        record = bytearray(ORIGIN)
                        record[1] = 1
                        self.seq += 1
                        self.life.apply(b'\x67' + record, 7, self.seq)
                        self.intent = self.make()
                    self.consume()
                self.assertEqual(self.observe(body), 'conflict')

    def test_full_67_or_68_after_any_partial_is_unconfirmed_not_ack(self):
        for prefix in (0, 1, 2):
            for opcode in (0x67, 0x68):
                with self.subTest(prefix=prefix, opcode=opcode):
                    self.setUp()
                    if prefix:
                        self.consume()
                    if prefix == 2:
                        self.observe(EQUIP)
                    body = b'\x67' + ORIGIN if opcode == 0x67 else inventory_packet(self.inventory)
                    self.assertEqual(self.observe(body), 'unconfirmed')
                    public = self.intent.public()
                    self.assertFalse(public['stats_observed'])
                    self.assertEqual(public['partial_observed'], bool(prefix))

    def test_non_target_natural_and_passive_packets_preserve_continuity(self):
        bodies = (stats(2), delta(2), struct.pack('<BBQ', 0xb6, 2, 100),
                  struct.pack('<BBHHQQ14H', 0xb8, 2, 38, 999, 1, 2, *range(100, 114)),
                  struct.pack('<BBBBI', 0x3d, 0, 2, 2, 41),
                  bytes((0x4c, 0, 2, 2, 255)))
        self.consume()
        for body in bodies:
            self.assertIsNone(self.observe(body))
        self.assertIsNone(self.observe(EQUIP))
        self.assertIsNone(self.observe(stats(2)))
        self.assertEqual(self.observe(pocket_stats()), 'confirmed')

    def test_target_timer_removal_and_container_changes_conflict(self):
        for body in (TIMER, REMOVE, b'\x91\x00', b'\x53\x02'):
            with self.subTest(body=body.hex()):
                self.setUp()
                self.consume()
                self.observe(EQUIP)
                self.assertEqual(self.observe(body), 'conflict')
                self.assertTrue(self.intent.public()['partial_observed'])

    def test_unrelated_successful_packets_and_player_stats_are_noops(self):
        for body in (b'\x00', bytes.fromhex('7807600102030405'),
                     struct.pack('<BB15HB', 0xbc, 3, *range(15), 0),
                     struct.pack('<BBBH', 0xbd, 3, 10, 42),
                     struct.pack('<BBQ', 0xb6, 3, 123),
                     struct.pack('<BBHHQQ14H', 0xb8, 3, 9, 1, 2, 3, *range(14))):
            self.assertIsNone(self.observe(body))
        self.success()

    def test_remote_equipment_is_noop_but_actual_owner_change_conflicts(self):
        body = struct.pack('<BHB', 0x8a, 777, 2) + item_bytes(self.inventory['pocket']['23']) + b'\x00\x00'
        self.assertIsNone(self.observe(body))
        removal = struct.pack('<BHHBB', 0x8b, 777, 0, 2, 255)
        self.assertIsNone(self.observe(removal))
        self.consume()
        self.assertEqual(self.observe(body, owner_equipment=True), 'conflict')
        self.assertFalse(self.intent.public()['equipment_observed'])

    def test_gold_change_conflicts_equal_balance_does_not_supply_proof(self):
        self.assertIsNone(self.observe(struct.pack('<BI', 0xbe, 1000)))
        self.assertFalse(self.intent.public()['inventory_observed'])
        self.consume()
        self.assertEqual(self.observe(struct.pack('<BI', 0xbe, 999)), 'conflict')

    def test_6e_remote_unchanged_and_exact_owned_transition_boundary(self):
        body = struct.pack('<BHB7B', 0x6e, 2 << 13 | 123, 1, *range(7))
        self.assertIsNone(self.observe(body))
        self.consume()
        self.assertEqual(self.observe(body, owned_state=True), 'conflict')
        self.assertEqual(self.life.snapshot()['records']['0:2']['projection']['view']['hp'], 0)

    def test_malformed_and_fabricated_transitions_raise_without_progress(self):
        for body in (b'', b'\x85\x17', b'\x68', EQUIP[:-1], b'\x4b\x01',
                     b'\xbc', b'\xbd\x03\xff\x00\x00', b'\xb6\x03', b'\x6e',
                     b'\x8a', b'\x8b', b'\xbe\x01', '4b0101'):
            with self.subTest(body=body):
                self.atomic(body)
        self.atomic(EQUIP)  # Genuine packet with unapplied actual after.
        changed = copy.deepcopy(self.inventory)
        del changed['pocket']['23']
        self.atomic(b'\x00', inventory_after=changed)
        self.atomic(b'\x85\x17\x00')
        self.atomic(inventory_packet(changed))
        self.atomic(struct.pack('<BI', 0xbe, 999))
        after = copy.copy(self.life)
        after.apply(EQUIP, 7, 3)
        self.atomic(b'\x00', after=after)
        self.atomic(b'\x85\x17\x00', after=after, inventory_after=changed)
        self.atomic(struct.pack('<BHB7B', 0x6e, 2 << 13 | 123, 1, *range(7)), after=after)
        self.success()  # Failed probes never consumed sequence or evidence.

    def test_skipped_legal_observation_cannot_supply_continuity(self):
        self.seq += 1
        self.life.apply(stats(2), 7, self.seq)
        self.assertEqual(self.consume(), 'conflict')
        self.assertFalse(self.intent.public()['inventory_observed'])

    def test_old_epoch_sequence_ignored_before_parsing_and_terminal_latches(self):
        saved = copy.deepcopy(self.intent.__dict__)
        for epoch, sequence in ((6, 100), (8, 100), (7, 2), (7, 0)):
            self.assertIsNone(self.intent.observe(None, None, None, epoch, sequence,
                inventory_before=None, inventory_after=None, gold_before=None, gold_after=None))
        self.assertEqual(self.intent.__dict__, saved)
        self.success()
        public = self.intent.public()
        self.assertEqual(self.observe(TIMER), 'confirmed')
        self.assertEqual(self.intent.public(), public)
        self.assertEqual(self.intent.finish('conflict'), 'confirmed')
        self.assertEqual(self.intent.public(), public)

    def test_fresh_wrong_lifecycle_epoch_and_counter_types_raise(self):
        other = PetLifecycle(8)
        other.apply(b'\x67' + ORIGIN, 8, 1)
        self.atomic(b'\x00', before=other, after=other)
        for field in ('gold_before', 'gold_after'):
            self.atomic(b'\x00', **{field: True})
        for epoch, sequence in ((True, 3), (7, 3.0), (7, True), (7, -1)):
            with self.assertRaises(ValueError):
                self.intent.observe(b'\x00', self.life, self.life, epoch, sequence,
                    inventory_before=self.inventory, inventory_after=self.inventory,
                    gold_before=self.gold, gold_after=self.gold)


if __name__ == '__main__':
    unittest.main()
