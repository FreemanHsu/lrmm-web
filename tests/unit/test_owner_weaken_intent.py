"""T936 synthetic skill9 receipts and original archive; never live permission."""
import _paths
import copy
import itertools
import json
from pathlib import Path
import struct
import sys
import unittest

from owner_weaken_intent import OwnerWeaken
from owner_weaken_profiles import profile, validated_profile, CURRENT_CONFIGURATION_VERIFIED
from skill_cast import skill_alarm

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from research_owner_weaken import check, ARCHIVE

TARGET = dict(key='4:22', resource=269, entry_generation=3)


def intent(level=1, **changes):
    return OwnerWeaken(**(dict(request_id='weaken-1', target=TARGET, before_mp=100,
                              barrier=10, profile=profile(level)) | changes))


def alarm(result=1, tail=65535, **changes):
    return skill_alarm(struct.pack('<BHBHH', 0x99, (3 << 13) | (4 << 10) | 22,
                                   result, 9, tail)) | changes


class OwnerWeakenTests(unittest.TestCase):
    def test_exact_original_profiles_and_archive_not_deployment(self):
        evidence = check(json.loads(ARCHIVE.read_bytes()))
        self.assertFalse(evidence['current_configuration_verified'])
        self.assertFalse(CURRENT_CONFIGURATION_VERIFIED)
        for level, cost, duration, cooldown in ((1,40,5500,6000), (2,50,6000,6500),
                (3,60,6500,7000), (4,70,7000,7500), (5,80,7500,8000)):
            self.assertEqual(profile(level), dict(skill=9, level=level, target='monster',
                mp_cost=cost, max_distance=8, duration_ms=duration, cooldown_ms=cooldown))
        for level in (None, True, 0, 6, 1.0, '1'):
            self.assertIsNone(profile(level))
        for bad in (None, {}, profile(1) | {'mp_cost': 60}, profile(1) | {'level': True},
                    profile(1) | {'skill': 4}, profile(1) | {'cooldown_ms': 6000.0},
                    profile(1) | {'target': 'self'}, profile(1) | {'verified': True}):
            with self.assertRaises(ValueError): validated_profile(bad)
            with self.assertRaises(ValueError): intent(profile=bad)
        with self.assertRaises(ValueError): OwnerWeaken('x', TARGET, 100, 10)

    def test_five_level_both_orders_only_mp_and_matching_99(self):
        for level, first in itertools.product(range(1, 6), ('mp', 'alarm')):
            use = intent(level)
            for seq, channel in enumerate((first, 'alarm' if first == 'mp' else 'mp'), 11):
                result = (use.observe_alarm(alarm(), seq) if channel == 'alarm'
                          else use.observe_owner_stats({11: 100 - profile(level)['mp_cost']}, seq))
                self.assertEqual(result, None if seq == 11 else 'confirmed')
            self.assertEqual(use.public(), dict(kind='owner_weaken', request_id='weaken-1',
                skill=9, level=level, target=TARGET, expected=dict(mp=100, cost=profile(level)['mp_cost']),
                status='confirmed', mp_observed=True, success_observed=True,
                death_observed=False, raw_result=1))

    def test_recovery_requires_exact_adjacent_debit_not_total_or_old_cost(self):
        use = intent()
        for seq, values in enumerate(({11: 104}, {10: 1}, {}, {11: 64}, {11: 70}), 11):
            use.observe_owner_stats(values, seq)
        self.assertEqual(use.observe_alarm(alarm(), 16), 'confirmed')
        for values in ((80, 60), (104, 60), (100,), (39,), (61,), (50,)):
            use = intent()
            use.observe_alarm(alarm(), 11)
            for seq, mp in enumerate(values, 12): use.observe_owner_stats({11: mp}, seq)
            self.assertFalse(use.public()['mp_observed'])
            self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')

    def test_reject_random_resist_unknown_and_conflicting_partial_evidence(self):
        for result, first in itertools.product(range(256), (None, 'mp', 'success')):
            use = intent()
            if first == 'mp': use.observe_owner_stats({11: 60}, 11)
            if first == 'success': use.observe_alarm(alarm(), 11)
            expected = ((None if first != 'mp' else 'confirmed') if result == 1 else
                        ('conflict' if first else 'rejected') if 2 <= result <= 8 else 'unconfirmed')
            self.assertEqual(use.observe_alarm(alarm(result), 12), expected, (result, first))
            if result in (0, 14):
                self.assertNotEqual(use.public()['status'], 'rejected')
            self.assertNotIn('damage', use.public())
            self.assertNotIn('value', use.public())

    def test_wrong_owner_skill_target_never_contributes(self):
        for changed in ({'caster_kind': 0}, {'caster_kind': 2}, {'target_kind': 3},
                        {'target_id': 23}, {'skill': 4}, {'skill': 8}, {'skill': 20}, {'skill': 23}):
            use = intent()
            use.observe_owner_stats({11: 60}, 11)
            for seq, result in enumerate((0, 1, 2, 14, 255), 12):
                self.assertIsNone(use.observe_alarm(alarm(result, **changed), seq))
            self.assertFalse(use.public()['success_observed'])

    def test_no_99_tail_or_stat10_interpretation_duplicate_is_idempotent(self):
        use = intent()
        for seq, tail in enumerate((0, 180, 65535), 11):
            use.observe_alarm(alarm(tail=tail) | {'damage': object(), 'value': object()}, seq)
        use.observe_owner_stats({10: 0}, 14)
        self.assertEqual(use.public()['status'], 'pending')
        self.assertEqual(use.observe_owner_stats({11: 60}, 15), 'confirmed')
        frozen = use.public()
        self.assertEqual(use.observe_alarm(alarm(14), 16), 'confirmed')
        self.assertEqual(use.public(), frozen)
        self.assertFalse(set(frozen) & {'damage', 'value', 'active_skills', 'attack_reduction'})

    def test_timeout_latches_partial_and_never_backfills(self):
        for first in (None, 'mp', 'alarm', 'death'):
            use = intent()
            if first == 'mp': use.observe_owner_stats({11: 60}, 11)
            if first == 'alarm': use.observe_alarm(alarm(), 11)
            if first == 'death': use.observe_target_state(3, 1, 11)
            self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
            frozen = use.public()
            self.assertEqual(use.observe_alarm(None, None), 'unconfirmed')
            self.assertEqual(use.observe_owner_stats(None, None), 'unconfirmed')
            self.assertEqual(use.observe_target_state(None, None, None), 'unconfirmed')
            self.assertEqual(use.public(), frozen)

    def test_shared_watermark_and_same_generation_death_optional(self):
        use = intent()
        use.observe_alarm(alarm(skill=8), 12)
        use.observe_alarm(alarm(), 12)
        use.observe_owner_stats(None, 11)
        use.observe_target_state(None, None, 10)
        self.assertEqual(use.public(), intent().public())
        use.observe_target_state(4, 1, 13)
        self.assertFalse(use.public()['death_observed'])
        use.observe_target_state(3, 1, 14)
        use.observe_owner_stats({11: 60}, 15)
        self.assertEqual(use.observe_alarm(alarm(), 16), 'confirmed')
        self.assertTrue(use.public()['death_observed'])
        # Removal/replacement is the host's responsibility: close before routing.
        old = intent(); old.finish('unconfirmed')
        fresh = intent(target=TARGET | {'entry_generation': 4}, barrier=20)
        self.assertIsNone(fresh.observe_alarm(alarm(), 19))
        self.assertFalse(fresh.public()['success_observed'])

    def test_invalid_fresh_inputs_are_atomic(self):
        calls = (lambda u: u.observe_owner_stats({11: 60, 10: None}, 11),
                 lambda u: u.observe_owner_stats({11: True}, 11),
                 lambda u: u.observe_owner_stats({14: 60}, 11),
                 lambda u: u.observe_alarm(alarm(target_id=1024), 11),
                 lambda u: u.observe_alarm(alarm(raw_result=True), 11),
                 lambda u: u.observe_target_state(3, True, 11),
                 lambda u: u.observe_alarm(alarm(), True))
        for call in calls:
            use = intent()
            with self.assertRaises(ValueError): call(use)
            self.assertEqual(use.public(), intent().public())
            use.observe_owner_stats({11: 60}, 11)
            self.assertEqual(use.observe_alarm(alarm(), 12), 'confirmed')

    def test_bounds_and_frozen_inputs(self):
        for changes in ({'before_mp': 39}, {'before_mp': 65536}, {'before_mp': True},
                        {'barrier': -1}, {'barrier': True}, {'request_id': '中'},
                        {'target': TARGET | {'key': '4:1024'}},
                        {'target': TARGET | {'key': '4:01'}},
                        {'target': TARGET | {'entry_generation': 0}},
                        {'target': TARGET | {'resource': True}}):
            with self.assertRaises(ValueError): intent(**changes)
        target = copy.deepcopy(TARGET); p = profile(1)
        use = intent(target=target, profile=p)
        target['key'] = '4:23'; p['mp_cost'] = 0
        receipt = use.public(); receipt['target']['key'] = '4:24'
        receipt['expected']['cost'] = 0
        self.assertEqual(use.public(), intent().public())
        for bad in ('confirmed', 'rejected', None):
            with self.assertRaises(ValueError): use.finish(bad)
        self.assertEqual(use.finish('conflict'), 'conflict')


if __name__ == '__main__':
    unittest.main()
