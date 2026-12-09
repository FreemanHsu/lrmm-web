"""T951 synthetic packet/reducer tests, never live/epoch routing acceptance.

99/45 vectors exercise existing decoders only. The pure model has no send,
effect timer, source context or target replacement observer; these remain host
responsibilities. A raw 99 does not carry request ID, level or generation.
"""
import _paths
import copy
import itertools
import struct
import unittest

from owner_bind_intent import OwnerBind
from owner_bind_profiles import profile
from owner_weaken_intent import OwnerWeaken, _OwnerDebuffIntent
from owner_weaken_profiles import profile as weaken_profile
from skill_cast import skill_alarm
from skill_effects import skill_effects

TARGET = dict(key='4:57', resource=269, entry_generation=3)
COSTS = (40, 50, 60, 70, 80)


def intent(level=1, **changes):
    return OwnerBind(**(dict(request_id='bind-1', target=TARGET, before_mp=100,
                            barrier=10, profile=profile(level)) | changes))


def alarm(result=1, *, skill=10, tail=65535, **changes):
    packet = struct.pack('<BHBHH', 0x99, (3 << 13) | (4 << 10) | 57,
                         result, skill, tail)
    return skill_alarm(packet) | changes


class OwnerBindIntentTests(unittest.TestCase):
    def test_all_levels_both_orders_have_exact_receipt(self):
        for level, first in itertools.product(range(1, 6), ('mp', 'alarm')):
            with self.subTest(level=level, first=first):
                use = intent(level)
                operations = {
                    'mp': lambda seq: use.observe_owner_stats({11: 100 - COSTS[level-1]}, seq),
                    'alarm': lambda seq: use.observe_alarm(alarm(), seq),
                }
                self.assertIsNone(operations[first](11))
                second = 'alarm' if first == 'mp' else 'mp'
                self.assertEqual(operations[second](12), 'confirmed')
                self.assertEqual(use.public(), dict(kind='owner_bind', request_id='bind-1',
                    skill=10, level=level, target=TARGET, expected=dict(mp=100, cost=COSTS[level-1]),
                    status='confirmed', mp_observed=True, success_observed=True,
                    death_observed=False, raw_result=1))

    def test_mp_adjacency_survives_natural_recovery_and_unrelated_stats(self):
        for level, cost in enumerate(COSTS, 1):
            use = intent(level)
            use.observe_owner_stats({11: 120}, 11)
            use.observe_owner_stats({10: 0}, 12)
            use.observe_owner_stats({}, 13)
            use.observe_alarm(alarm(), 14)
            self.assertEqual(use.observe_owner_stats({11: 120-cost}, 15), 'confirmed')
            # A total cost split over two updates is not an adjacent debit.
            for series in ((100-cost//2, 100-cost), (120, 100-cost), (101-cost,)):
                use = intent(level)
                use.observe_alarm(alarm(), 11)
                for seq, mp in enumerate(series, 12):
                    self.assertIsNone(use.observe_owner_stats({11: mp}, seq))
                self.assertFalse(use.public()['mp_observed'])
                self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
        use = intent()
        use.observe_owner_stats({11: 60}, 11)
        use.observe_owner_stats({11: 70}, 12)
        self.assertEqual(use.observe_alarm(alarm(), 13), 'confirmed')

    def test_all_result_bytes_and_partial_evidence_follow_contract(self):
        for raw, partial in itertools.product(range(256), ('none', 'mp', 'success')):
            use = intent()
            if partial == 'mp': use.observe_owner_stats({11: 60}, 11)
            if partial == 'success': use.observe_alarm(alarm(), 11)
            if raw == 1:
                expected = 'confirmed' if partial == 'mp' else None
            elif raw in (2, 3, 4, 5, 6, 7, 8):
                expected = 'rejected' if partial == 'none' else 'conflict'
            else:
                expected = 'unconfirmed'
            self.assertEqual(use.observe_alarm(alarm(raw), 12), expected, (raw, partial))
            self.assertEqual(use.public()['raw_result'], raw)

    def test_every_terminal_latches_all_channels_and_invalid_finish(self):
        def terminal(state):
            use = intent()
            if state == 'confirmed':
                use.observe_alarm(alarm(), 11)
                use.observe_owner_stats({11: 60}, 12)
            elif state == 'rejected': use.observe_alarm(alarm(2), 11)
            elif state == 'conflict':
                use.observe_owner_stats({11: 60}, 11)
                use.observe_alarm(alarm(2), 12)
            else: use.finish('unconfirmed')
            return use
        for state in ('confirmed', 'rejected', 'conflict', 'unconfirmed'):
            use = terminal(state)
            frozen = use.public()
            for call in (lambda: use.observe_alarm(alarm(), 100),
                         lambda: use.observe_owner_stats({11: 60}, 101),
                         lambda: use.observe_target_state(3, 1, 102),
                         lambda: use.observe_alarm(None, None),
                         lambda: use.observe_owner_stats(None, None),
                         lambda: use.observe_target_state(None, None, None),
                         lambda: use.finish('confirmed'), lambda: use.finish(None)):
                self.assertEqual(call(), state)
                self.assertEqual(use.public(), frozen)

    def test_all_other_skills_are_unrelated_and_9_cannot_consume_10(self):
        for skill in range(1, 32):
            if skill == 10: continue
            use = intent()
            use.observe_owner_stats({11: 60}, 11)
            for seq, raw in enumerate((0, 1, 2, 8, 14, 255), 12):
                self.assertIsNone(use.observe_alarm(alarm(raw, skill=skill), seq))
            self.assertNotIn('raw_result', use.public())
            self.assertFalse(use.public()['success_observed'])
        weaken = OwnerWeaken('weaken-1', TARGET, 100, 10, profile=weaken_profile(1))
        weaken.observe_owner_stats({11: 60}, 11)
        self.assertIsNone(weaken.observe_alarm(alarm(), 12))
        self.assertEqual(weaken.observe_alarm(alarm(skill=9), 13), 'confirmed')
        self.assertEqual(weaken.public()['kind'], 'owner_weaken')
        self.assertEqual(weaken.public()['skill'], 9)

    def test_wrong_identity_advances_shared_watermark_without_evidence(self):
        for change in ({'caster_kind': 0}, {'caster_kind': 1}, {'caster_kind': 2},
                       {'target_kind': 0}, {'target_kind': 3}, {'target_id': 58}):
            use = intent()
            use.observe_alarm(alarm(**change), 15)
            use.observe_alarm(alarm(), 15)
            use.observe_owner_stats({11: 60}, 14)
            use.observe_target_state(None, None, 13)
            self.assertEqual(use.public(), intent().public())
            use.observe_alarm(alarm(), 16)
            self.assertEqual(use.observe_owner_stats({11: 60}, 17), 'confirmed')
        # Every valid channel, even empty stats or foreign generation, shares RX.
        for channel in ('stats', 'target', 'alarm'):
            use = intent()
            if channel == 'stats': use.observe_owner_stats({}, 20)
            if channel == 'target': use.observe_target_state(4, 1, 20)
            if channel == 'alarm': use.observe_alarm(alarm(skill=9), 20)
            use.observe_alarm(None, 20)
            use.observe_owner_stats(None, 19)
            self.assertEqual(use.public(), intent().public())

    def test_target_death_can_precede_confirmation_but_replacement_closes_window(self):
        use = intent()
        use.observe_target_state(4, 1, 11)
        self.assertFalse(use.public()['death_observed'])
        use.observe_target_state(3, 0, 12)
        self.assertFalse(use.public()['death_observed'])
        use.observe_target_state(3, 1, 13)
        use.observe_alarm(alarm(), 14)
        self.assertEqual(use.observe_owner_stats({11: 60}, 15), 'confirmed')
        self.assertTrue(use.public()['death_observed'])
        old = intent()
        old.observe_alarm(alarm(), 11)
        old.finish('unconfirmed')  # Host's required removal/replacement boundary.
        fresh = intent(target=TARGET | {'entry_generation': 4}, barrier=20)
        self.assertEqual(old.observe_owner_stats({11: 60}, 21), 'unconfirmed')
        self.assertIsNone(fresh.observe_alarm(alarm(), 19))
        self.assertFalse(fresh.public()['success_observed'])
        self.assertFalse(fresh.public()['death_observed'])

    def test_tail_and_effect7_never_become_damage_or_local_status(self):
        use = intent()
        for seq, tail in enumerate((0, 180, 65535), 11):
            use.observe_alarm(alarm(tail=tail) | {'damage': object(), 'value': object()}, seq)
        use.observe_owner_stats({10: 0}, 14)
        self.assertEqual(use.public()['status'], 'pending')
        self.assertEqual(skill_effects(bytes.fromhex('4504390001010a07')),
                         dict(kind=4, entity=57, action=1, effects=[dict(skill=10, effect=7)]))
        self.assertFalse(set(use.public()) & {'damage', 'value', 'hp', 'attack_speed',
                         'active_skills', 'duration_ms', 'effect', 'attack_reduction'})
        self.assertEqual(use.observe_owner_stats({11: 60}, 15), 'confirmed')

    def test_fresh_invalid_input_does_not_consume_watermark_or_evidence(self):
        calls = (lambda u: u.observe_owner_stats({11: 60, 10: None}, 11),
                 lambda u: u.observe_owner_stats({11: True}, 11),
                 lambda u: u.observe_owner_stats({14: 0}, 11),
                 lambda u: u.observe_alarm(alarm(target_id=1024), 11),
                 lambda u: u.observe_alarm(alarm(raw_result=True), 11),
                 lambda u: u.observe_alarm(alarm(skill=0), 11),
                 lambda u: u.observe_target_state(3, True, 11),
                 lambda u: u.observe_target_state(0, 1, 11),
                 lambda u: u.observe_alarm(alarm(), True),
                 lambda u: u.observe_owner_stats({}, -1))
        for call in calls:
            use = intent()
            with self.assertRaises(ValueError): call(use)
            self.assertEqual(use.public(), intent().public())
            use.observe_owner_stats({11: 60}, 11)
            self.assertEqual(use.observe_alarm(alarm(), 12), 'confirmed')

    def test_constructor_rejects_bad_profiles_identity_bounds_and_unknown_internal_skill(self):
        with self.assertRaises(ValueError): OwnerBind('x', TARGET, 100, 10)
        invalid = ({'profile': weaken_profile(1)}, {'profile': profile(1) | {'verified': True}},
                   {'before_mp': 39}, {'before_mp': 65536}, {'before_mp': True},
                   {'barrier': -1}, {'barrier': True}, {'request_id': '中'},
                   {'request_id': ''}, {'request_id': 'x'*81},
                   {'target': TARGET | {'key': '4:1024'}},
                   {'target': TARGET | {'key': '4:01'}},
                   {'target': TARGET | {'key': '3:57'}},
                   {'target': TARGET | {'resource': True}},
                   {'target': TARGET | {'entry_generation': 0}},
                   {'target': TARGET | {'entry_generation': 2**53}})
        for changes in invalid:
            with self.subTest(changes=changes), self.assertRaises(ValueError): intent(**changes)
        for skill in (None, True, 4, 8, 11, 31, '10', 10.0):
            with self.assertRaises(ValueError):
                _OwnerDebuffIntent('x', TARGET, 100, 10, skill=skill, profile=profile(1))
        with self.assertRaises(ValueError):
            OwnerWeaken('x', TARGET, 100, 10, profile=profile(1))

    def test_inputs_and_public_view_are_frozen_and_finish_cannot_invent_success(self):
        target = copy.deepcopy(TARGET)
        candidate = profile(1)
        use = intent(target=target, profile=candidate)
        target['entry_generation'] = 4
        candidate['skill'] = 9
        candidate['mp_cost'] = 0
        view = use.public()
        view['target']['key'] = '4:58'
        view['expected']['cost'] = 0
        self.assertEqual(use.public(), intent().public())
        for status in ('confirmed', 'rejected', 'failed', None):
            with self.assertRaises(ValueError): use.finish(status)
        self.assertEqual(use.finish('conflict'), 'conflict')


if __name__ == '__main__':
    unittest.main()
