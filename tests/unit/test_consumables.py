"""Pure synthetic HP-use tests; no network, configuration or asset-cache access."""
import _paths
import copy
import struct
import unittest

from consumables import HpItemUse, hp_use_request
from gameplay import inventory_delta, inventory_entry


ITEM = {'slot': 18, 'item': 3704, 'count': 988, 'option': 0,
        'option_level': 0, 'duration': 0, 'synergy': 0, 'synergy_level': 0}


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


class HpUseRequestTests(unittest.TestCase):
    def test_three_byte_layout_and_boundaries(self):
        for slot, expected in ((0, '840003'), (18, '841203'), (79, '844f03')):
            with self.subTest(slot=slot):
                self.assertEqual(hp_use_request(slot), bytes.fromhex(expected))
                self.assertEqual(len(hp_use_request(slot)), 3)

    def test_invalid_slots_are_not_coerced(self):
        for slot in (-1, 80, 256, True, False, 1.0, '1', None, [], {}):
            with self.subTest(slot=slot), self.assertRaises(ValueError):
                hp_use_request(slot)
            with self.subTest(source=slot), self.assertRaises(ValueError):
                HpItemUse('hp-1', slot, ITEM)


class HpItemUseTests(unittest.TestCase):
    def setUp(self):
        self.use = HpItemUse('hp-1', 18, ITEM)
        self.pocket = {'18': copy.deepcopy(ITEM)}
        self.consumed = b'\x85\x12\x01' + record({**ITEM, 'count': 987})

    def test_source_and_public_are_copied_and_stable(self):
        original = copy.deepcopy(ITEM)
        use = HpItemUse('hp-1', 18, original)
        expected = {'kind': 'use_hp', 'request_id': 'hp-1',
                    'source_slot': 18, 'item': copy.deepcopy(ITEM)}
        original['count'] = 1
        self.assertEqual(use.source, 18)
        self.assertEqual(use.request_id, 'hp-1')
        self.assertEqual(use.public(), expected)
        public = use.public()
        public['item']['option'] = 9
        public['request_id'] = 'changed'
        use.observe_hp(self.pocket, 1000)
        use.observe(self.pocket, full=True)
        self.assertEqual(use.public(), expected)

    def test_requires_complete_ordinary_3704_source(self):
        bad_items = [None, [], '3704', {}, {**ITEM, 'item': 3705},
                     {**ITEM, 'slot': 19}, {**ITEM, 'unknown': 0}]
        for field in ITEM:
            bad_items.append({key: value for key, value in ITEM.items() if key != field})
            for value in (True, False, float(ITEM[field]), str(ITEM[field]), None, [], {}):
                bad_items.append({**ITEM, field: value})
        for field in ('duration', 'option', 'option_level', 'synergy', 'synergy_level'):
            for value in (-1, 1):
                bad_items.append({**ITEM, field: value})
        for count in (-1, 0, 1000, 65535):
            bad_items.append({**ITEM, 'count': count})
        for item in bad_items:
            with self.subTest(item=item), self.assertRaises(ValueError):
                HpItemUse('hp-1', 18, item)
        for count in (1, 999):
            self.assertEqual(HpItemUse('hp-1', 18, {**ITEM, 'count': count})
                             .public()['item']['count'], count)

    def test_hp_only_and_slot_only_do_not_confirm(self):
        self.assertIsNone(self.use.observe_hp(self.pocket, 1000))
        self.assertFalse(self.use.observed_slot)
        self.assertEqual(self.use.hp_value, 1000)
        use = HpItemUse('hp-2', 18, ITEM)
        slot = apply_delta(self.pocket, self.consumed)
        self.assertIsNone(use.observe(self.pocket, slot))
        self.assertTrue(use.observed_slot)
        self.assertIsNone(use.hp_value)

    def test_both_event_orders_confirm(self):
        for hp_first in (True, False):
            with self.subTest(hp_first=hp_first):
                use = HpItemUse('hp-1', 18, ITEM)
                pocket = {'18': copy.deepcopy(ITEM)}
                if hp_first:
                    self.assertIsNone(use.observe_hp(pocket, 1000))
                    slot = apply_delta(pocket, self.consumed)
                    result = use.observe(pocket, slot)
                else:
                    slot = apply_delta(pocket, self.consumed)
                    self.assertIsNone(use.observe(pocket, slot))
                    result = use.observe_hp(pocket, 1000)
                self.assertEqual(result, 'confirmed')
                self.assertEqual(pocket['18']['count'], 987)

    def test_last_item_requires_clear_slot_in_both_orders(self):
        for hp_first in (True, False):
            with self.subTest(hp_first=hp_first):
                item = {**ITEM, 'count': 1}
                use = HpItemUse('hp-1', 18, item)
                pocket = {'18': item}
                if hp_first:
                    self.assertIsNone(use.observe_hp(pocket, 1000))
                slot = apply_delta(pocket, b'\x85\x12\x00')
                self.assertEqual(use.observe(pocket, slot), 'confirmed' if hp_first else None)
                self.assertEqual(use.observe_hp(pocket, 1000), 'confirmed')
                self.assertEqual(pocket, {})

    def test_duplicate_updates_replace_without_extra_consumption(self):
        self.use.observe_hp(self.pocket, 1000)
        for _ in range(3):
            slot = apply_delta(self.pocket, self.consumed)
            before = copy.deepcopy(self.pocket)
            self.assertEqual(self.use.observe(self.pocket, slot), 'confirmed')
            self.assertEqual(self.use.observe_hp(self.pocket, 1000), 'confirmed')
            self.assertEqual(self.pocket, before)
            self.assertEqual(self.pocket['18']['count'], 987)
            self.assertEqual(self.use.public()['item']['count'], 988)

    def test_full_snapshot_unchanged_stays_pending(self):
        snapshot = b'\x68\x01\x12' + record(ITEM) + b'\x00'
        pocket = inventory_entry(snapshot)['pocket']
        self.assertIsNone(self.use.observe(pocket, full=True))
        self.assertIsNone(self.use.observe_hp(pocket, 1000))
        self.assertIsNone(self.use.observe(pocket, full=True))
        self.assertIsNone(self.use.observe(pocket, 18))

    def test_full_snapshot_consumption_requires_hp(self):
        for count in (1, 988):
            with self.subTest(count=count):
                item = {**ITEM, 'count': count}
                use = HpItemUse('hp-1', 18, item)
                snapshot = (b'\x68\x00\x00' if count == 1 else
                            b'\x68\x01\x12' + record({**item, 'count': count - 1}) + b'\x00')
                pocket = inventory_entry(snapshot)['pocket']
                self.assertIsNone(use.observe(pocket, full=True))
                self.assertEqual(use.observe_hp(pocket, 1000), 'confirmed')

    def test_unrelated_or_missing_slot_updates_never_resolve(self):
        self.use.observe_hp(self.pocket, 1000)
        for pocket in ({'18': {**ITEM, 'count': 987}}, {}, {'18': {'item': 107}}):
            for slot in (None, 0, 19, True, 18.0, '18'):
                with self.subTest(pocket=pocket, slot=slot):
                    self.assertIsNone(self.use.observe(pocket, slot))
                    self.assertFalse(self.use.observed_slot)
        self.use.observe(self.pocket, 18)
        for pocket in ({}, {'18': {**ITEM, 'count': 987}}):
            self.assertIsNone(self.use.observe(pocket, 19))

    def test_wrong_record_or_quantity_conflicts_even_without_hp(self):
        bad_records = [None, {}, [], {**ITEM, 'count': 986}, {**ITEM, 'count': 989},
                       {**ITEM, 'count': 0}, {**ITEM, 'count': True},
                       {**ITEM, 'count': 987.0}, {**ITEM, 'unknown': 0}]
        for field in ('slot', 'item', 'duration', 'option', 'option_level', 'synergy', 'synergy_level'):
            bad_records.append({**ITEM, 'count': 987, field: ITEM[field] + 1})
            bad_records.append({**ITEM, 'count': 987, field: float(ITEM[field])})
            bad_records.append({key: value for key, value in ITEM.items() if key != field})
        for current in bad_records:
            with self.subTest(current=current):
                use = HpItemUse('hp-1', 18, ITEM)
                pocket = {'18': current} if current is not None else {}
                self.assertEqual(use.observe(pocket, 18), 'conflict')
                self.assertEqual(use.observe_hp(pocket, 1000), 'conflict')
        use = HpItemUse('hp-1', 18, {**ITEM, 'count': 1})
        self.assertEqual(use.observe({'18': {**ITEM, 'count': 0}}, full=True), 'conflict')

    def test_hp_range_and_full_hp_same_value_allow_observed_consumption(self):
        for hp in (0, 1000, 65535):
            with self.subTest(hp=hp):
                use = HpItemUse('hp-1', 18, ITEM)
                pocket = {'18': copy.deepcopy(ITEM)}
                self.assertIsNone(use.observe_hp(pocket, hp))
                self.assertIsNone(use.observe_hp(pocket, hp))
                slot = apply_delta(pocket, self.consumed)
                self.assertEqual(use.observe(pocket, slot), 'confirmed')
                self.assertEqual(use.hp_value, hp)
        # Admission/death checks belong to the gateway; an observed absolute HP
        # need not increase or equal the maximum to describe synchronized state.

    def test_invalid_hp_does_not_change_observation(self):
        self.use.observe_hp(self.pocket, 1000)
        for value in (-1, 65536, True, False, 1.0, '1', None, [], {}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.use.observe_hp(self.pocket, value)
            self.assertEqual(self.use.hp_value, 1000)
            self.assertFalse(self.use.observed_slot)


if __name__ == '__main__':
    unittest.main()
