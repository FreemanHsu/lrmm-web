"""T854 finite delayed-pet model tests; synthetic observations, no live use."""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from consumable_profiles import consumable_profile
from delayed_consumable_provider import profile as trusted_profile
from pet_stat_consumables import (DELAYED_ITEMS, DELAYED_PROFILE_ID, ITEMS,
                                  PROFILE_ID, PetStatItemUse,
                                  pet_consumable_profile, pet_consumable_profiles,
                                  pet_stat_use_request)


def record(number, count=2):
    return dict(slot=18, item=number, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


PET = dict(status=0, hp=990, mp=90, max_hp=1000, max_mp=100)


class DelayedPetConsumableTests(unittest.TestCase):
    def test_exact_56_mapping_and_retained_current_evidence(self):
        raw = (Path(__file__).resolve().parents[2] / 'docs/evidence/'
               't846-delayed-source/delayed-consumables-source.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         '25de3aeeb281be6736efc7c9989632184c6430ee59730a8082b353876dfa2c79')
        rows = json.loads(raw)['accepted']
        self.assertEqual(DELAYED_ITEMS, tuple(sorted(row['item'] for row in rows)))
        self.assertEqual(len(DELAYED_ITEMS), 56)
        self.assertFalse(set(ITEMS) & set(DELAYED_ITEMS))
        self.assertEqual([p['item'] for p in pet_consumable_profiles()],
                         list(ITEMS + DELAYED_ITEMS))
        for row in rows:
            with self.subTest(item=row['item']):
                self.assertEqual(row['client_row'][8], '1')
                actual = pet_consumable_profile(row['item'])
                expected = trusted_profile(row['item'])
                original_evidence = copy.deepcopy(expected['evidence'])
                expected.update(profile_id=DELAYED_PROFILE_ID, target='own_active_pet')
                expected['evidence'].update(
                    pet_source='T853 pinned own-active-pet branch and 56 original target rows',
                    pet_scope_evidence='docs/tasks/T853-delayed-pet-scope.md',
                    live_pet_use_verified=False,
                )
                self.assertEqual(actual, expected)
                self.assertEqual(actual['client_delay_ms'], row['client_delay_ms'])
                self.assertEqual(actual['effect'], dict(zip(
                    ('effective_type', 'effective_sub_type', 'effective_value'), row['effect'])))
                self.assertEqual(actual['configuration'], row['configuration'])
                self.assertTrue(actual['evidence']['current_server_row_verified'])
                self.assertFalse(actual['evidence']['live_pet_use_verified'])
                self.assertEqual({k: actual['evidence'][k] for k in original_evidence},
                                 original_evidence)

    def test_nested_clone_isolation_for_every_delayed_profile(self):
        for number in DELAYED_ITEMS:
            with self.subTest(item=number):
                original = pet_consumable_profile(number)
                value = pet_consumable_profile(number)
                value['configuration']['type'] = -1
                value['effect']['effective_value'] = -1
                value['evidence']['current_server_row_verified'] = False
                value['evidence']['live_pet_use_verified'] = True
                value['client_delay_ms'] = 0
                self.assertEqual(pet_consumable_profile(number), original)
                self.assertTrue(trusted_profile(number)['evidence']['current_server_row_verified'])
        catalog = pet_consumable_profiles()
        catalog[-1]['configuration'].clear()
        catalog.clear()
        self.assertEqual(len(pet_consumable_profiles()), 66)

    def test_unknowns_do_not_inherit_future_provider_approval(self):
        with patch('pet_stat_consumables.delayed_profile') as delayed, \
                patch('pet_stat_consumables.consumable_profile') as old:
            for number in (True, 164.0, '164', None, {}, [], -1, 0, 65536,
                           4371, 8115, 9392, 9999):
                self.assertIsNone(pet_consumable_profile(number))
            delayed.assert_not_called()
            old.assert_not_called()
        with patch('pet_stat_consumables.delayed_profile', return_value=None):
            self.assertIsNone(pet_consumable_profile(164))

    def test_old_ten_profiles_remain_exactly_compatible(self):
        for number in ITEMS:
            expected = consumable_profile(number)
            expected.update(profile_id=PROFILE_ID, target='own_active_pet')
            expected['evidence'] = {
                'source': 'T743 pinned own-active-pet branch and ten original item rows',
                'live_pet_use_verified': False,
            }
            self.assertEqual(pet_consumable_profile(number), expected)
            use = PetStatItemUse('old', 18, record(number),
                                  target=dict(slot=0, generation=2, resource=269),
                                  pet=PET, barrier=10)
            self.assertEqual(use.public()['profile_id'], PROFILE_ID)

    def test_hp_mp_all_active_targets_wire_and_two_actual_evidence_orders(self):
        for number, stat, index in ((164, 'hp', 10), (4376, 'mp', 11)):
            for slot in range(3):
                for first in ('source', 'stat'):
                    with self.subTest(item=number, slot=slot, first=first):
                        count = 1 if first == 'stat' else 3
                        source = record(number, count)
                        target = dict(slot=slot, generation=2, resource=269)
                        use = PetStatItemUse('delayed', 18, source, target=target,
                                              pet=PET, barrier=10)
                        self.assertEqual(pet_stat_use_request(use.source, slot),
                                         bytes((0x84, 18, slot)))
                        public = use.public()
                        self.assertEqual(public['profile_id'], DELAYED_PROFILE_ID)
                        self.assertEqual(public['stat'], stat)
                        self.assertEqual(public['state_before']['expected_after'], PET['max_' + stat])
                        pocket = {'18': source}

                        def source85(sequence):
                            if count == 1:
                                pocket.clear()
                            else:
                                pocket['18'] = dict(source, count=count - 1)
                            return use.observe_source(pocket, 18, sequence, opcode=0x85)

                        def pet_bd(sequence):
                            # Actual absolute value is retained, not replaced with preview.
                            return use.observe_pet_stat(pocket, target, index, 0,
                                                        sequence, opcode=0xBD)

                        first_call, second_call = ((source85, pet_bd) if first == 'source'
                                                   else (pet_bd, source85))
                        self.assertIsNone(first_call(11))
                        self.assertEqual(use.public()['status'], 'pending')
                        self.assertEqual(second_call(12), 'confirmed')
                        receipt = use.public()
                        self.assertEqual(receipt['observed'], dict(source=True, stat=True, value=0))
                        self.assertEqual(receipt['profile_id'], DELAYED_PROFILE_ID)
                        receipt['observed']['value'] = 999
                        self.assertEqual(use.public()['observed']['value'], 0)

    def test_receipt_uses_frozen_profile_after_provider_changes(self):
        use = PetStatItemUse('frozen', 18, record(4376),
                              target=dict(slot=2, generation=2, resource=269),
                              pet=PET, barrier=10)
        before = use.public()
        with patch('pet_stat_consumables.pet_consumable_profile', return_value=None):
            self.assertEqual(use.public(), before)
            self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
            self.assertEqual(use.public()['profile_id'], DELAYED_PROFILE_ID)

    def test_new_family_still_requires_complete_ordinary_source(self):
        for source in (dict(record(164), duration=1), dict(record(4376), count=True),
                       dict(record(164), option=1), dict(record(164), slot=17),
                       {'slot': 18, 'item': 164, 'count': 2}, record(4371)):
            with self.subTest(source=source), self.assertRaises(ValueError):
                PetStatItemUse('invalid', 18, source,
                               target=dict(slot=0, generation=2, resource=269),
                               pet=PET, barrier=10)


if __name__ == '__main__':
    unittest.main()
