"""Original 785 fixture with explicit synthetic equipment; no live 4D proof."""
import _paths
import copy
import struct
import unittest
from unittest.mock import patch

import test_pet_equipment_intent as equip_tests
from owner_pet_session import _rows
from pet_equipment_profiles import PROFILE, profile
from pet_unequip_intent import PetUnequipIntent
from pet_lifecycle import PetLifecycle
from test_pet_equipment_projection import ORIGIN, EQUIP, TIMER, pocket_stats
from test_pet_lifecycle import packet, stats, delta


REMOVE = bytes.fromhex('4c01000000')
FLAGS = ('inventory_observed', 'stats_before_observed', 'removal_observed', 'stats_after_observed')


class PetUnequipIntentTests(unittest.TestCase):
    # Exercise exactly the same real lifecycle/inventory application as 4F.
    observe = equip_tests.PetEquipmentIntentTests.observe
    atomic = equip_tests.PetEquipmentIntentTests.atomic

    def setUp(self):
        self.life = PetLifecycle(7)
        record = bytearray(ORIGIN)
        struct.pack_into('<HI', record, 102, 3709, 36000)
        self.source_packet = b'\x67' + record
        self.life.apply(self.source_packet, 7, 1)
        self.life.apply(packet(0, 2), 7, 2)
        self.inventory = {'pocket': {'0': dict(slot=0, item=8115, count=9,
            option=0, option_level=0, duration=0, synergy=0, synergy_level=0)}, 'equipment': {}}
        self.returned = dict(slot=1, item=3709, count=1, option=0, option_level=0,
                             duration=36000, synergy=0, synergy_level=0)
        self.seq, self.gold = 2, 1000
        self.intent = self.make()

    def make(self, **changes):
        args = dict(request_id='unequip_1', pocket_slot=0, equipment_slot=0,
                    lifecycle=self.life, expected_pet=_rows(self.life.snapshot()['records'])['1:0'],
                    expected_bag_slot=1, inventory=self.inventory, gold=self.gold,
                    sequence=self.seq, entry_generation=4, profile_id=PROFILE)
        args.update(changes)
        return PetUnequipIntent(**args)

    def return_packet(self, **changes):
        item = dict(self.returned, **changes)
        return bytes((0x85, item['slot'], 1)) + equip_tests.item_bytes(item)

    def prefix(self, count):
        for body in (self.return_packet(), pocket_stats(), REMOVE)[:count]:
            self.assertIsNone(self.observe(body))

    def success(self):
        self.prefix(3)
        self.assertEqual(self.observe(pocket_stats()), 'confirmed')

    def test_four_receipts_identical_bc_have_distinct_sequences_and_exact_public(self):
        original = self.life.snapshot()['records']['1:0']
        self.assertEqual(self.intent.payload, bytes.fromhex('4d0000'))
        self.success()
        public = self.intent.public()
        self.assertEqual(set(public), {'kind', 'request_id', 'epoch', 'entry_generation',
            'pocket_slot', 'equipment_slot', 'source_generation', 'profile_id', 'expected_pet',
            'expected_bag_slot', 'item', 'duration', 'status', *FLAGS,
            'partial_observed', 'hidden_source_fields_verified', 'observations'})
        self.assertEqual(public['observations'], {
            'inventory': dict(sequence=3, item=self.returned),
            'stats_before': dict(sequence=4, stats=list(range(100, 114)), synergy=23),
            'removal': dict(sequence=5, storage=1, slot=0, equipment_slot=0, reason=0),
            'stats_after': dict(sequence=6, stats=list(range(100, 114)), synergy=23),
            'rejection': None})
        self.assertTrue(all(public[key] for key in FLAGS))
        self.assertFalse(public['partial_observed'])
        self.assertFalse(public['hidden_source_fields_verified'])
        final = self.life.snapshot()['records']['1:0']
        self.assertEqual(final['generation'], original['generation'])
        self.assertEqual(final['projection']['origin'], original['projection']['origin'])
        self.assertEqual(final['projection']['view']['equipment_items'], [0, 0, 0])
        self.assertEqual(self.gold, 1000)
        self.assertEqual(self.inventory['pocket']['0']['count'], 9)

    def test_first_bc_does_not_remove_source_or_finish(self):
        self.prefix(2)
        self.assertEqual(self.life.snapshot()['records']['1:0']['projection']['view']['equipment_items'][0], 3709)
        self.assertEqual(self.intent.public()['status'], 'pending')
        self.assertIsNone(self.observe(REMOVE))
        self.assertEqual(self.intent.public()['status'], 'pending')
        self.assertFalse(self.intent.public()['stats_after_observed'])
        self.assertEqual(self.observe(pocket_stats(list(range(200, 214)))), 'confirmed')
        self.assertEqual(self.intent.public()['observations']['stats_after']['stats'], list(range(200, 214)))

    def test_nonzero_actual_aux_fields_are_preserved_without_hidden_source_claim(self):
        actual = dict(self.returned, option=255, option_level=37, synergy=18, synergy_level=255)
        self.assertIsNone(self.observe(self.return_packet(**actual)))
        for body in (pocket_stats(), REMOVE):
            self.assertIsNone(self.observe(body))
        self.assertEqual(self.observe(pocket_stats()), 'confirmed')
        self.assertEqual(self.intent.public()['observations']['inventory']['item'], actual)
        self.assertFalse(self.intent.public()['hidden_source_fields_verified'])

    def test_partial_finish_never_fabricates_later_evidence_and_latches(self):
        for count in range(4):
            with self.subTest(count=count):
                self.setUp()
                self.prefix(count)
                self.assertEqual(self.intent.finish(), 'unconfirmed')
                public = self.intent.public()
                self.assertEqual([public[k] for k in FLAGS], [i < count for i in range(4)])
                self.assertEqual(public['partial_observed'], bool(count))
                self.assertEqual(self.intent.finish('conflict'), 'unconfirmed')
                self.assertEqual(self.intent.public(), public)
        for status in (None, True, 'confirmed', 'rejected', 'pending'):
            with self.assertRaises(ValueError):
                self.intent.finish(status)

    def test_missing_85_nonatomic_and_passive_removal_are_never_confirmation(self):
        for bodies in ((pocket_stats(), REMOVE, pocket_stats()), (REMOVE, pocket_stats())):
            self.setUp()
            for body in bodies:
                self.assertEqual(self.observe(body), 'conflict')
            self.assertEqual(self.inventory['pocket'], {'0': self.inventory['pocket']['0']})
            self.assertFalse(any(self.intent.public()[key] for key in FLAGS))
            self.assertIsNone(self.intent.public()['observations']['inventory'])

    def test_out_of_order_and_duplicate_prefix_stops_at_actual_prefix(self):
        for prefix, body in ((1, REMOVE), (1, self.return_packet()),
                             (2, pocket_stats()), (3, REMOVE), (0, EQUIP)):
            with self.subTest(prefix=prefix, body=body.hex()):
                self.setUp()
                self.prefix(prefix)
                self.assertEqual(self.observe(body), 'conflict')
                self.assertEqual([self.intent.public()[k] for k in FLAGS], [i < prefix for i in range(4)])

    def test_wrong_return_address_item_count_duration_or_mode_conflicts(self):
        for changes in ({'slot': 2}, {'slot': 0}, {'item': 3708}, {'count': 2},
                        {'duration': 600}, {'duration': 35999}, {'duration': 0}):
            with self.subTest(changes=changes):
                self.setUp()
                self.assertEqual(self.observe(self.return_packet(**changes)), 'conflict')
                self.assertFalse(self.intent.public()['inventory_observed'])
        self.setUp()
        self.assertEqual(self.observe(b'\x85\x01\x00'), 'conflict')

    def test_wrong_target_equipment_or_reason_cannot_complete(self):
        for body in (bytes((0x4c, 1, 0, 1, 0)), bytes((0x4c, 1, 0, 0, 255))):
            self.setUp()
            # Slot 1 must exist for a real wrong-slot removal projection.
            record = bytearray(self.source_packet[1:])
            record[101] = 2
            struct.pack_into('<HI', record, 108, 3709, 36000)
            self.seq += 1
            self.life.apply(b'\x67' + record, 7, self.seq)
            self.intent = self.make()
            self.prefix(2)
            self.assertEqual(self.observe(body), 'conflict')
            self.assertFalse(self.intent.public()['removal_observed'])

    def test_clean_rejections_only_kind2_codes2_and255(self):
        for kind, code in ((2, 2), (2, 255), (2, 1), (2, 0), (1, 2), (255, 255)):
            with self.subTest(kind=kind, code=code):
                self.setUp()
                expected = 'rejected' if kind == 2 and code in (2, 255) else 'unconfirmed'
                self.assertEqual(self.observe(bytes((0x4b, kind, code))), expected)
                public = self.intent.public()
                self.assertEqual(public['observations']['rejection'], dict(sequence=3, kind=kind, code=code))
                self.assertFalse(public['partial_observed'])
                self.assertEqual(self.intent.finish('conflict'), expected)

    def test_any_rejection_after_each_partial_is_conflict_with_actual_sequence(self):
        for count in (1, 2, 3):
            for kind, code in ((2, 2), (2, 255), (2, 1), (1, 1)):
                with self.subTest(count=count, kind=kind, code=code):
                    self.setUp()
                    self.prefix(count)
                    self.assertEqual(self.observe(bytes((0x4b, kind, code))), 'conflict')
                    public = self.intent.public()
                    self.assertEqual(public['observations']['rejection']['sequence'], 3 + count)
                    self.assertTrue(public['partial_observed'])

    def test_new_67_or_68_never_completes_old_receipts(self):
        for count in range(4):
            for opcode in (0x67, 0x68):
                with self.subTest(count=count, opcode=opcode):
                    self.setUp()
                    self.prefix(count)
                    body = self.source_packet if opcode == 0x67 else equip_tests.inventory_packet(self.inventory)
                    self.assertEqual(self.observe(body), 'unconfirmed')
                    self.assertFalse(self.intent.public()['stats_after_observed'])

    def test_legitimate_nontarget_stats_and_passive_equipment_preserve_continuity(self):
        self.prefix(1)
        for body in (stats(2), delta(2), struct.pack('<BBQ', 0xb6, 2, 100),
                     struct.pack('<BBHHQQ14H', 0xb8, 2, 38, 999, 1, 2, *range(100, 114)),
                     struct.pack('<BBBBI', 0x3d, 0, 2, 2, 41), bytes((0x4c, 0, 2, 2, 255)),
                     b'\x00', struct.pack('<BB15HB', 0xbc, 3, *range(15), 0)):
            self.assertIsNone(self.observe(body))
        self.assertIsNone(self.observe(pocket_stats()))
        self.assertIsNone(self.observe(REMOVE))
        self.assertEqual(self.observe(pocket_stats()), 'confirmed')

    def test_target_timer_container_extra_inventory_and_gold_changes_stop(self):
        for body in (TIMER, b'\x91\x00', b'\x53\x02', b'\x85\x00\x00', struct.pack('<BI', 0xbe, 999)):
            with self.subTest(body=body.hex()):
                self.setUp()
                self.prefix(1)
                self.assertEqual(self.observe(body), 'conflict')
        self.setUp()
        self.assertIsNone(self.observe(struct.pack('<BI', 0xbe, 1000)))
        self.success()

    def test_strict_constructor_first_free_inventory_and_full_current_identity(self):
        for key in ('pocket_slot', 'equipment_slot', 'expected_bag_slot', 'gold', 'sequence', 'entry_generation'):
            for value in (True, 0.0, '0', -1, None, 2 ** 53):
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    self.make(**{key: value})
        for change in ({'expected_bag_slot': 2}, {'expected_bag_slot': 0}, {'sequence': 1},
                       {'expected_pet': {}}, {'lifecycle': self.life.snapshot()},
                       {'profile_id': 'unknown'}, {'request_id': 'x y'}, {'request_id': ''}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.make(**change)
        full = {'pocket': {str(i): dict(self.returned, slot=i) for i in range(80)}, 'equipment': {}}
        with self.assertRaises(ValueError):
            self.make(inventory=full)
        invalid = copy.deepcopy(self.inventory)
        invalid['pocket']['0']['count'] = True
        with self.assertRaises(ValueError):
            self.make(inventory=invalid)

    def test_capacity_double_zero_unknown_dependency_and_living_current_requirements(self):
        for capacity, pairs, allowed in (
                (0, [(3709, 1), (0, 0), (0, 0)], False),
                (1, [(3709, 1), (3709, 1), (0, 0)], False),
                (3, [(3709, 1), (3709, 2), (0, 0)], True),
                (3, [(3709, 1), (9999, 2), (0, 0)], False),
                (3, [(3709, 1), (0, 2), (0, 0)], False),
                (3, [(3709, 1), (3709, 0), (0, 0)], False),
                (1, [(0, 0), (0, 0), (0, 0)], False)):
            with self.subTest(capacity=capacity, pairs=pairs):
                self.setUp()
                record = bytearray(ORIGIN)
                record[101] = capacity
                for slot, pair in enumerate(pairs):
                    struct.pack_into('<HI', record, 102 + slot * 6, *pair)
                self.seq += 1
                self.life.apply(b'\x67' + record, 7, self.seq)
                if allowed:
                    self.assertEqual(self.make().public()['duration'], 1)
                else:
                    with self.assertRaises(ValueError):
                        self.make()
        for change in ('dead', 'variant', 'incomplete', 'retired'):
            self.setUp()
            self.seq += 1
            if change in ('dead', 'variant'):
                record = bytearray(self.source_packet[1:])
                if change == 'dead':
                    struct.pack_into('<H', record, 82, 0)
                else:
                    record[30] = 1
                self.life.apply(b'\x67' + record, 7, self.seq)
            else:
                self.life.apply(EQUIP if change == 'incomplete' else b'\x53\x02', 7, self.seq)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.make()

    def test_no_equip_level_requirement_or_historical_receipt_and_actual_duration(self):
        with patch('pet_unequip_intent.profile', return_value=dict(profile(3709), require_level=65535)):
            self.assertEqual(self.make().public()['item'], 3709)
        for duration in (1, 17, 0xffffffff):
            self.setUp()
            self.seq += 1
            self.life.apply(struct.pack('<BBBBI', 0x3d, 1, 0, 0, duration), 7, self.seq)
            self.returned['duration'] = duration
            self.intent = self.make()
            self.success()
            self.assertEqual(self.intent.public()['duration'], duration)

    def test_inputs_and_public_are_detached_and_terminal_cannot_be_downgraded(self):
        pet, inv = _rows(self.life.snapshot()['records'])['1:0'], copy.deepcopy(self.inventory)
        self.intent = self.make(expected_pet=pet, inventory=inv)
        pet['origin']['record_hex'] = '00'
        inv['pocket'].clear()
        public = self.intent.public()
        public['expected_pet']['equipment_items'][0] = 999
        self.success()
        saved = self.intent.public()
        public = self.intent.public()
        public['observations']['inventory']['item']['option'] = 42
        self.assertEqual(self.intent.finish('conflict'), 'confirmed')
        self.assertEqual(self.observe(pocket_stats()), 'confirmed')
        self.assertEqual(self.intent.public(), saved)

    def test_stale_context_ignored_before_parse_fresh_malformed_atomic(self):
        saved = copy.deepcopy(self.intent.__dict__)
        for epoch, seq in ((6, 100), (8, 100), (7, 2), (7, 0)):
            self.assertIsNone(self.intent.observe(None, None, None, epoch, seq,
                inventory_before=None, inventory_after=None, gold_before=None, gold_after=None))
        self.assertEqual(self.intent.__dict__, saved)
        for body in (b'', b'\x85\x01', b'\x68', b'\x4c\x01', b'\xbc', b'\x4b\x02',
                     b'\x6e', b'\x8a', b'\x8b', b'\xbe', '4b0202', REMOVE, self.return_packet()):
            self.atomic(body)
        changed = copy.deepcopy(self.inventory)
        changed['pocket'].clear()
        self.atomic(b'\x00', inventory_after=changed)
        self.atomic(b'\xbe\xe7\x03\x00\x00')
        self.atomic(b'\x00', gold_before=True)
        self.success()

    def test_missed_before_snapshot_cannot_be_laundered_as_receipt(self):
        self.seq += 1
        self.life.apply(stats(2), 7, self.seq)  # Missed observe; legitimate but discontinuous.
        self.assertEqual(self.observe(self.return_packet()), 'conflict')
        self.assertFalse(self.intent.public()['inventory_observed'])


if __name__ == '__main__':
    unittest.main()
