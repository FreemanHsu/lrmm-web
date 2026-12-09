"""Offline skill25 casting and non-causal per-target effect-end evidence."""
import _paths
import copy
import itertools
import unittest

from owner_cleanse_intent import OwnerCleanse
from owner_cleanse_profiles import profile
from skill_effects import skill_effects


POISONS = [dict(skill=23, effect=8), dict(skill=31, effect=15)]


def target(kind=3, **changes):
    return dict(kind=kind, id=22, generation=0 if kind == 3 else 7,
                resource=0 if kind == 3 else 543) | changes


def intent(**changes):
    return OwnerCleanse(**(dict(request_id='cleanse-1', target=target(),
                              before_mp=100, barrier=10, profile=profile(1)) | changes))


def alarm(result=1, **changes):
    return dict(caster_kind=3, target_kind=3, target_id=22,
                skill=25, raw_result=result, extra=b'\xff\xff') | changes


def end(rows=None, **changes):
    return dict(kind=3, entity=22, action=1,
                effects=copy.deepcopy(POISONS if rows is None else rows)) | changes


def event(use, name, seq):
    t = use.public()['target']
    if name == 'mp':
        return use.observe_owner_stats({11: 100 - use.public()['expected']['cost']}, seq)
    if name == 'alarm':
        return use.observe_alarm(alarm(target_kind=t['kind']), seq)
    row = POISONS[0 if name == 'end8' else 1]
    return use.observe_effect_end(end([row], kind=t['kind']), seq, target=t)


class OwnerCleanseEvidenceTests(unittest.TestCase):
    def test_all_levels_targets_and_evidence_orders(self):
        for kind, level, order in itertools.product(range(4), range(1, 4),
                                                     itertools.permutations(('mp', 'alarm', 'end8', 'end15'))):
            with self.subTest(kind=kind, level=level, order=order):
                use = intent(target=target(kind), profile=profile(level), expected_effects=POISONS)
                seen = set()
                for seq, name in enumerate(order, 11):
                    seen.add(name)
                    self.assertEqual(event(use, name, seq),
                                     'confirmed' if {'mp', 'alarm'} <= seen else None)
                public = use.public()
                self.assertTrue(public['cast_confirmed'])
                self.assertEqual(public['ended_effects_observed'], POISONS)
                self.assertEqual(public['expected_effects_ended_observed'], POISONS)
                self.assertTrue(public['expected_effects_all_ended_observed'])
                self.assertFalse(public['effects_complete'])
                self.assertFalse(public['effect_end_causality_proven'])

    def test_unpoisoned_cast_needs_no_45_or_preimage(self):
        for order in itertools.permutations(('mp', 'alarm')):
            use = intent()
            for seq, name in enumerate(order, 11):
                self.assertEqual(event(use, name, seq), 'confirmed' if seq == 12 else None)
            self.assertEqual(use.public()['ended_effects_observed'], [])
            self.assertFalse(use.public()['expected_effects_all_ended_observed'])

    def test_all_incomplete_subsets_do_not_confirm(self):
        for count in range(4):
            for names in itertools.permutations(('mp', 'alarm', 'end8', 'end15'), count):
                if {'mp', 'alarm'} <= set(names):
                    continue
                use = intent(expected_effects=POISONS)
                for seq, name in enumerate(names, 11):
                    self.assertIsNone(event(use, name, seq))
                self.assertEqual(use.finish('unconfirmed'), 'unconfirmed')
                self.assertFalse(use.public()['cast_confirmed'])

    def test_start_25_10_cannot_confirm_or_supply_poison_end(self):
        use = intent(expected_effects=POISONS)
        use.observe_alarm(alarm(), 11)
        for seq, action in enumerate((0, 1, 0, 1), 12):
            use.observe_effect_end(end([dict(skill=25, effect=10)], action=action), seq, target=target())
        public = use.public()
        self.assertEqual(public['status'], 'pending')
        self.assertEqual(public['ended_effects_observed'], [dict(skill=25, effect=10)])
        self.assertEqual(public['expected_effects_ended_observed'], [])
        self.assertFalse(public['expected_effects_all_ended_observed'])
        self.assertEqual(event(use, 'mp', 16), 'confirmed')

    def test_exact_preimage_match_does_not_change_authoritative_slot_rules(self):
        use = intent(expected_effects=POISONS, effects_complete=True)
        use.observe_effect_end(end([dict(skill=25, effect=8), dict(skill=24, effect=9)]), 11, target=target())
        self.assertEqual(use.public()['expected_effects_ended_observed'], [])
        event(use, 'end8', 12)
        public = use.public()
        self.assertEqual(public['expected_effects_ended_observed'], POISONS[:1])
        self.assertFalse(public['expected_effects_all_ended_observed'])
        self.assertTrue(public['effects_complete'])
        self.assertEqual(public['status'], 'pending')
        # Even a complete preimage + all matching ends never proves causality.
        event(use, 'end15', 13)
        self.assertFalse(use.public()['effect_end_causality_proven'])
        self.assertEqual(use.public()['status'], 'pending')

    def test_complete_flag_never_upgraded_and_empty_preimage_never_poison_proof(self):
        for complete, rows in itertools.product((False, True), ([], POISONS)):
            use = intent(expected_effects=rows, effects_complete=complete)
            for seq, ends in enumerate(([], POISONS, POISONS, []), 11):
                use.observe_effect_end(end(ends), seq, target=target())
            self.assertIs(use.public()['effects_complete'], complete)
            self.assertEqual(use.public()['expected_effects_all_ended_observed'], bool(rows))
            self.assertFalse(use.public()['effect_end_causality_proven'])

    def test_arbitrary_original_skill_in_poison_slot_is_supported(self):
        rows = [dict(skill=0, effect=8), dict(skill=255, effect=15)]
        use = intent(expected_effects=rows)
        use.observe_effect_end(end(rows), 11, target=target())
        self.assertEqual(use.public()['expected_effects_ended_observed'], rows)

    def test_raw45_decoding_keeps_duplicates_and_receipt_deduplicates(self):
        packet = bytes((0x45, 2, 22, 0, 1, 5, 31, 15, 23, 8, 23, 8, 25, 10, 24, 9))
        decoded = skill_effects(packet)
        saved = copy.deepcopy(decoded)
        use = intent(target=target(2), expected_effects=POISONS)
        use.observe_effect_end(decoded, 11, target=target(2))
        use.observe_effect_end(decoded, 12, target=target(2))
        self.assertEqual(decoded, saved)
        self.assertEqual(use.public()['ended_effects_observed'],
                         [POISONS[0], dict(skill=24, effect=9), dict(skill=25, effect=10), POISONS[1]])
        self.assertTrue(use.public()['expected_effects_all_ended_observed'])

    def test_natural_mp_growth_advances_adjacent_baseline(self):
        use = intent()
        use.observe_owner_stats({11: 107}, 11)
        use.observe_owner_stats({10: 0, 13: 65535}, 12)
        use.observe_owner_stats({}, 13)
        use.observe_owner_stats({11: 67}, 14)
        self.assertEqual(event(use, 'alarm', 15), 'confirmed')
        self.assertEqual(use.public()['expected']['mp'], 100)

    def test_net_difference_or_partial_debits_do_not_count(self):
        for values in ((105, 60), (90, 60), (80, 60), (59,), (61,), (0,), (100,), (65535,)):
            use = intent()
            event(use, 'alarm', 11)
            for seq, value in enumerate(values, 12):
                self.assertIsNone(use.observe_owner_stats({11: value}, seq))
            self.assertFalse(use.public()['mp_observed'])

    def test_duplicate_success_cannot_multiply_cost_or_use_opaque_tail(self):
        use = intent()
        for seq, tail in enumerate((b'\x00\x00', b'\xff\xff', None, {'opaque': True}), 11):
            use.observe_alarm(alarm(extra=tail, damage=65535, hp=65535), seq)
        self.assertEqual(event(use, 'mp', 15), 'confirmed')
        public = use.public()
        self.assertFalse({'damage', 'hp', 'heal', 'hp_after', 'refund', 'extra'} & set(public))
        self.assertEqual(public['ended_effects_observed'], [])

    def test_all_result_codes_and_evidence_conflicts(self):
        for result, prior in itertools.product(range(256), ('none', 'mp', 'alarm', 'end8')):
            use = intent(expected_effects=POISONS)
            if prior != 'none':
                event(use, prior, 11)
            actual = use.observe_alarm(alarm(result), 12)
            if result == 1:
                expected = 'confirmed' if prior == 'mp' else None
            elif 2 <= result <= 8:
                expected = 'conflict' if prior in ('mp', 'alarm') else 'rejected'
            else:
                expected = 'unconfirmed'
            self.assertEqual(actual, expected, (result, prior))
            self.assertEqual(use.public()['raw_result'], result)
            if prior == 'end8':
                self.assertEqual(use.public()['ended_effects_observed'], POISONS[:1])

    def test_14_preserves_observed_effects_and_cost_without_refund(self):
        use = intent(expected_effects=POISONS)
        event(use, 'end8', 11)
        event(use, 'mp', 12)
        self.assertEqual(use.observe_alarm(alarm(14), 13), 'unconfirmed')
        public = use.public()
        self.assertTrue(public['mp_observed'])
        self.assertEqual(public['ended_effects_observed'], POISONS[:1])
        self.assertEqual(public['expected_effects_ended_observed'], POISONS[:1])
        self.assertFalse(public['cast_confirmed'])
        self.assertNotIn('refund', public)

    def test_rejected_conflict_unconfirmed_never_revive(self):
        for state in ('rejected', 'conflict', 'unconfirmed'):
            use = intent(expected_effects=POISONS)
            event(use, 'end8', 11)
            if state == 'rejected':
                use.observe_alarm(alarm(2), 12)
            else:
                use.finish(state)
            saved = use.public()
            for seq, name in enumerate(('mp', 'alarm', 'end8', 'end15'), 20):
                self.assertEqual(event(use, name, seq), state)
            self.assertEqual(use.finish('confirmed'), state)
            self.assertEqual(use.public(), saved)

    def test_confirmed_cast_latches_but_accepts_late_ends(self):
        use = intent(expected_effects=POISONS)
        event(use, 'alarm', 11)
        event(use, 'mp', 12)
        saved = use.public()
        for seq, result in enumerate((0, 2, 14, 1, 255), 13):
            self.assertEqual(use.observe_alarm(alarm(result), seq), 'confirmed')
        use.observe_owner_stats({11: 0, 10: 0}, 18)
        self.assertEqual(use.public(), saved)
        self.assertEqual(use.finish('unconfirmed'), 'confirmed')
        self.assertEqual(event(use, 'end8', 19), 'confirmed')
        self.assertEqual(event(use, 'end15', 20), 'confirmed')
        self.assertTrue(use.public()['expected_effects_all_ended_observed'])
        self.assertEqual(use.public()['raw_result'], 1)

    def test_barrier_and_old_sequences_shared_across_channels(self):
        for name in ('mp', 'alarm', 'end8'):
            use = intent(expected_effects=POISONS)
            saved = use.public()
            for seq in (0, 9, 10):
                self.assertIsNone(event(use, name, seq))
            self.assertEqual(use.public(), saved)
        for first, duplicate in itertools.permutations(('mp', 'alarm', 'end8'), 2):
            use = intent(expected_effects=POISONS)
            event(use, first, 15)
            saved = use.public()
            event(use, duplicate, 15)
            event(use, duplicate, 14)
            self.assertEqual(use.public(), saved)

    def test_unrelated_events_advance_watermark_even_after_confirmation(self):
        for confirm in (False, True):
            use = intent(expected_effects=POISONS)
            if confirm:
                event(use, 'alarm', 11)
                event(use, 'mp', 12)
            for seq, action in enumerate(('stats', 'alarm', 'end'), 20):
                if action == 'stats':
                    use.observe_owner_stats({10: 7}, seq)
                elif action == 'alarm':
                    use.observe_alarm(alarm(skill=24), seq)
                else:
                    use.observe_effect_end(end(), seq, target=target(id=23))
                event(use, 'end8', seq)
            self.assertEqual(use.public()['ended_effects_observed'], [])
            event(use, 'end8', 23)
            self.assertEqual(use.public()['ended_effects_observed'], POISONS[:1])

    def test_wrong_alarm_identity_never_supplies_success(self):
        for changes in (dict(caster_kind=0), dict(target_kind=0), dict(target_id=23),
                        dict(skill=17), dict(skill=24), dict(skill=31)):
            use = intent()
            use.observe_alarm(alarm(**changes), 11)
            self.assertIsNone(event(use, 'mp', 12))
            self.assertFalse(use.public()['success_observed'])
            self.assertNotIn('raw_result', use.public())

    def test_effect_end_needs_exact_projection_and_wire_target(self):
        for kind in range(4):
            t = target(kind)
            changes = [dict(id=23), dict(kind=(kind + 1) % 3, generation=9, resource=327)]
            if kind != 3:
                changes += [dict(generation=8), dict(resource=327)]
            for change in changes:
                use = intent(target=t)
                use.observe_effect_end(end(kind=kind), 11, target=t | change)
                self.assertEqual(use.public()['ended_effects_observed'], [])
            for wire in (dict(kind=(kind + 1) % 4), dict(entity=23), dict(action=0), dict(action=255)):
                use = intent(target=t)
                use.observe_effect_end(end(kind=kind) | wire, 11, target=t)
                self.assertEqual(use.public()['ended_effects_observed'], [])

    def test_constructor_strict_validation(self):
        invalid = [dict(request_id=v) for v in ('', 'x' * 81, '中', 'space id', 'line\n', 1, True, None)]
        invalid += [dict(before_mp=v) for v in (39, -1, 65536, True, 100.0, '100', None)]
        invalid += [dict(barrier=v) for v in (-1, True, 1.0, None)]
        invalid += [dict(target=v) for v in (None, [], {}, target() | {'extra': 1})]
        for key, values in dict(kind=(-1, 4, True, 3.0), id=(-1, 1024, True, 22.0),
                                generation=(-1, 1, True, 0.0), resource=(-1, 1, True, 0.0)).items():
            invalid += [dict(target=target(**{key: v})) for v in values]
        for key, values in dict(generation=(0, -1, 2 ** 53, True), resource=(0, -1, 65536, True)).items():
            invalid += [dict(target=target(0, **{key: v})) for v in values]
        invalid += [dict(expected_effects=v) for v in (None, {}, '8', [dict(skill=23, effect=9)],
                    [dict(skill=25, effect=10)], POISONS + POISONS[:1], [POISONS[0], POISONS[0]],
                    [dict(skill=True, effect=8)], [dict(skill=256, effect=8)],
                    [dict(skill=23, effect=8, extra=0)], [(23, 8)])]
        invalid += [dict(effects_complete=v) for v in (0, 1, None, 'true')]
        invalid += [dict(target=target(k), effects_complete=True) for k in range(3)]
        for changes in invalid:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                intent(**changes)

    def test_profile_is_explicit_exact_and_never_authorizes_deployment(self):
        with self.assertRaises(TypeError):
            OwnerCleanse('id', target(), 100, 0)
        for key in profile(1):
            p = profile(1)
            del p[key]
            with self.assertRaises(ValueError):
                intent(profile=p)
        for p in (None, {}, profile(1) | {'extra': 0}, profile(1) | {'skill': 17},
                  profile(1) | {'level': True}, profile(1) | {'mp_cost': 40.0},
                  profile(1) | {'target': 'self'}, profile(1) | {'duration_ms': 1}):
            with self.assertRaises(ValueError):
                intent(profile=p)

    def test_fresh_invalid_inputs_fail_atomically_and_do_not_consume_sequence(self):
        invalid_calls = [lambda u, s, v=v: u.observe_owner_stats(v, s)
                         for v in (None, [], {14: 1}, {True: 1}, {11: True}, {11: 65536}, {11: -1})]
        invalid_calls += [lambda u, s, v=v: u.observe_alarm(v, s)
                          for v in (None, [], {}, alarm(raw_result=True), alarm(target_id=1024),
                                    alarm(caster_kind=4), alarm(skill=0))]
        invalid_events = [None, {}, end(action=True), end(entity=65536), end(effects=()),
                          end(effects=[dict(skill=23, effect=8), dict(skill=31, effect=True)]),
                          end(effects=[dict(skill=0, effect=0)] * 256), end(extra='source')]
        invalid_calls += [lambda u, s, v=v: u.observe_effect_end(v, s, target=target())
                          for v in invalid_events]
        invalid_calls += [lambda u, s: u.observe_effect_end(end(), s, target=target(generation=1))]
        for confirm, call in itertools.product((False, True), invalid_calls):
            use = intent(expected_effects=POISONS)
            if confirm:
                event(use, 'alarm', 11)
                event(use, 'mp', 12)
            saved = copy.deepcopy(use.__dict__)
            with self.assertRaises(ValueError):
                call(use, 20)
            self.assertEqual(use.__dict__, saved)
            event(use, 'end8', 20)
            self.assertEqual(use.public()['ended_effects_observed'], POISONS[:1])

    def test_sequence_validation_and_finish_validation_are_atomic(self):
        for name, seq in itertools.product(('mp', 'alarm', 'end8'), (True, -1, 1.0, None, '11')):
            use = intent()
            saved = copy.deepcopy(use.__dict__)
            with self.assertRaises(ValueError):
                event(use, name, seq)
            self.assertEqual(use.__dict__, saved)
        use = intent()
        saved = copy.deepcopy(use.__dict__)
        for status in ('confirmed', 'rejected', 'pending', None, True):
            with self.assertRaises(ValueError):
                use.finish(status)
            self.assertEqual(use.__dict__, saved)

    def test_input_and_public_mutation_isolation(self):
        t, p, rows = target(), profile(1), copy.deepcopy(POISONS)
        use = intent(target=t, profile=p, expected_effects=rows)
        t['id'] = 23
        p['mp_cost'] = 1
        rows[0]['skill'] = 25
        event(use, 'end8', 11)
        saved = use.public()
        public = use.public()
        public['target']['id'] = 999
        public['expected']['effects'].clear()
        public['ended_effects_observed'].clear()
        public['expected_effects_ended_observed'][0]['skill'] = 0
        self.assertEqual(use.public(), saved)
        event(use, 'mp', 12)
        self.assertEqual(event(use, 'alarm', 13), 'confirmed')

    def test_identity_and_cost_boundary_values(self):
        for kind, identity, level in itertools.product(range(4), (0, 1023), range(1, 4)):
            p = profile(level)
            t = target(kind, id=identity)
            if kind != 3:
                t.update(generation=2 ** 53 - 1, resource=65535)
            use = intent(target=t, before_mp=p['mp_cost'], profile=p, barrier=0)
            use.observe_owner_stats({11: 0}, 1)
            self.assertEqual(use.observe_alarm(alarm(target_kind=kind, target_id=identity), 2), 'confirmed')


if __name__ == '__main__':
    unittest.main()
