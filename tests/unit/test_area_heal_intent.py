"""Synthetic HP/MP/95 and lifecycle vectors; no actual-session claims."""
import _paths
import copy
import itertools
import unittest

from area_heal_profiles import profile
from area_heal_intent import AreaHeal
from area_heal_codec import area_heal_result
from test_area_heal_codec import packet


SELF = dict(kind=3, id=22, generation=0, resource=0)
PET = dict(kind=0, id=22, generation=7, resource=269)
OWNED = [SELF | {'hp': 100, 'max_hp': 100}, PET | {'hp': 5, 'max_hp': 116},
         dict(kind=1, id=22, generation=8, resource=270, hp=0, max_hp=120)]
ROWS = [dict(kind=3, id=22, raw_result=1, value=200),
        dict(kind=0, id=22, raw_result=1, value=300),
        dict(kind=0, id=23, raw_result=1, value=400)]


def intent(**changes):
    return AreaHeal(**(dict(request_id='area-heal-1', target=SELF, before_mp=200,
                            barrier=10, source_id=22, owned_targets=OWNED,
                            profile=profile(2)) | changes))


def area(**changes):
    return dict(source_kind=3, source_id=22, target_kind=3, target_id=22,
                raw_result=1, skill=12, level=2, results=copy.deepcopy(ROWS)) | changes


def alarm(raw=2, **changes):
    return dict(caster_kind=3, target_kind=3, target_id=22,
                skill=12, raw_result=raw) | changes


def event(use, name, seq, level=2):
    if name == 'mp':
        return use.observe_owner_stats({11: 200-profile(level)['mp_cost']}, seq)
    if name == 'self':
        return use.observe_owner_stats({10: 100}, seq)
    if name == 'pet':
        return use.observe_pet_stats(0, 7, {10: 116}, seq)
    return use.observe_area(area(level=level), seq)


class AreaHealTests(unittest.TestCase):
    def test_foreign_monster_contradicts_both_original_masks(self):
        use = intent()
        result = use.observe_area(area(results=[dict(kind=4,id=99,raw_result=1,value=100)]),11)
        self.assertEqual(result, 'unconfirmed')
        self.assertFalse(use.public()['area_observed'])

    def test_all_hp_mp_area_orders_two_levels_and_full_hp(self):
        for level, before_hp, order in itertools.product(
                (1, 2), (5, 116), itertools.permutations(('mp', 'self', 'pet', 'area'))):
            owned = copy.deepcopy(OWNED)
            owned[1]['hp'] = before_hp
            use = intent(profile=profile(level), owned_targets=owned)
            for index, name in enumerate(order):
                self.assertEqual(event(use, name, index+11, level),
                                 'confirmed' if index == 3 else None)
            result = use.public()
            self.assertEqual(result['expected'], {'mp': 200, 'cost': profile(level)['mp_cost']})
            self.assertEqual(result['results'], [
                ROWS[0] | {'target': SELF, 'hp_observed': True},
                ROWS[1] | {'target': PET, 'hp_observed': True},
                ROWS[2] | {'target': None, 'hp_observed': None}])

    def test_same_bc_seq_atomically_observes_owner_hp_and_mp(self):
        for bc_first in (True, False):
            use = intent()
            steps = [lambda seq: use.observe_owner_stats({10: 100, 11: 100}, seq),
                     lambda seq: use.observe_area(area(results=[ROWS[0]]), seq)]
            if not bc_first:
                steps.reverse()
            self.assertIsNone(steps[0](11))
            self.assertEqual(steps[1](12), 'confirmed')

    def test_actual_list_defines_hp_obligations_not_all_frozen_objects(self):
        for rows in ([], [ROWS[2]]):
            use = intent()
            use.observe_area(area(results=rows), 11)
            self.assertEqual(event(use, 'mp', 12), 'confirmed')
        use = intent(target=PET)
        use.observe_area(area(target_kind=0, results=[ROWS[1]]), 11)
        event(use, 'mp', 12)
        self.assertEqual(event(use, 'pet', 13), 'confirmed')
        # A frozen, non-center dead pet is valid; no obligation when absent.
        self.assertEqual(len(OWNED), 3)

    def test_each_missing_evidence_stays_pending_and_finish_cannot_backfill(self):
        for missing in ('mp', 'self', 'pet', 'area'):
            use = intent()
            for seq, name in enumerate((n for n in ('mp', 'self', 'pet', 'area') if n != missing), 11):
                self.assertIsNone(event(use, name, seq))
            self.assertEqual(use.public()['status'], 'pending')
            use.finish('unconfirmed')
            saved = use.public()
            self.assertEqual(event(use, missing, 99), 'unconfirmed')
            self.assertEqual(use.public(), saved)

    def test_foreign_same_slot_never_gets_owned_target_or_hp_requirement(self):
        use = intent()
        event(use, 'pet', 11)
        use.observe_area(area(results=[ROWS[2]]), 12)
        self.assertEqual(event(use, 'mp', 13), 'confirmed')
        self.assertEqual(use.public()['results'], [ROWS[2] | {'target': None, 'hp_observed': None}])

    def test_unknown_own_row_and_frozen_generation_changes_cannot_confirm(self):
        for kind in (2, 4):
            use = intent()
            event(use, 'mp', 11)
            self.assertEqual(use.observe_area(area(results=[ROWS[1] | {'kind': kind}]), 12),
                             'unconfirmed')
            self.assertIsNone(use.public()['results'][0]['target'])
        for generation in (6, 8):
            use = intent()
            event(use, 'pet', 11)
            self.assertEqual(use.observe_pet_stats(0, generation, {10: 116}, 12), 'unconfirmed')
            for seq, name in enumerate(('self', 'mp', 'area'), 13):
                self.assertEqual(event(use, name, seq), 'unconfirmed')
        # Even an unlisted frozen secondary pet change closes conservatively.
        use = intent()
        use.observe_area(area(results=[ROWS[0]]), 11)
        self.assertEqual(use.observe_pet_stats(1, 9, {}, 12), 'unconfirmed')
        # Newly observed non-frozen slot cannot furnish a later own row.
        use = intent()
        self.assertIsNone(use.observe_pet_stats(2, 10, {10: 116}, 11))
        self.assertEqual(use.observe_area(area(results=[ROWS[1] | {'kind': 2}]), 12), 'unconfirmed')

    def test_adjacent_mp_natural_growth_and_latching(self):
        for level in (1, 2):
            use = intent(profile=profile(level))
            use.observe_owner_stats({11: 204}, 11)
            use.observe_owner_stats({11: 204-profile(level)['mp_cost']}, 12)
            use.observe_owner_stats({11: 205-profile(level)['mp_cost']}, 13)
            self.assertEqual(use.observe_area(area(level=level, results=[]), 14), 'confirmed')
        for values in ((204, 100), (199, 100), (100+1,), (0,), (99,)):
            use = intent()
            use.observe_area(area(results=[]), 11)
            for seq, mp in enumerate(values, 12):
                self.assertIsNone(use.observe_owner_stats({11: mp}, seq))
            self.assertFalse(use.public()['mp_observed'])

    def test_rejections_unknown_codes_and_prior_evidence_conflict(self):
        for raw, first in itertools.product(range(256), (None, 'mp', 'area', 'self')):
            use = intent()
            if first:
                event(use, first, 11)
            expected = ('conflict' if first in ('mp', 'area') else 'rejected') if raw in (2, 4, 6) else 'unconfirmed'
            self.assertEqual(use.observe_alarm(alarm(raw), 12), expected)
        for raw in range(256):
            if raw == 1:
                continue
            for change in ({'raw_result': raw}, {'results': [ROWS[0] | {'raw_result': raw}]}):
                use = intent()
                self.assertEqual(use.observe_area(area(**change), 11), 'unconfirmed')
                self.assertFalse(use.public()['area_observed'])

    def test_duplicates_and_changed_nominal_value_are_ambiguous(self):
        use = intent()
        self.assertEqual(use.observe_area(area(results=[ROWS[0], ROWS[0]]), 11), 'unconfirmed')
        for changed in ([], list(reversed(ROWS)), [ROWS[0] | {'value': 201}, *ROWS[1:]]):
            use = intent()
            use.observe_area(area(), 11)
            self.assertEqual(use.observe_area(area(results=changed), 12), 'unconfirmed')
        use = intent()
        for seq in range(11, 15):
            use.observe_area(area(), seq)
        for seq, name in enumerate(('self', 'pet', 'mp'), 15):
            event(use, name, seq)
        self.assertEqual(use.public()['status'], 'confirmed')

    def test_unrelated_inputs_consume_watermark_without_matching(self):
        changes = ({'source_kind': 0}, {'source_id': 8191}, {'target_kind': 0},
                   {'target_id': 65535}, {'skill': 11}, {'level': 1})
        calls = [lambda u, c=c: u.observe_area(area(**c), 12) for c in changes]
        calls += [lambda u, c=c: u.observe_alarm(alarm(**c), 12) for c in
                  ({'caster_kind': 0}, {'target_kind': 0}, {'target_id': 23}, {'skill': 6})]
        calls += [lambda u: u.observe_owner_stats({}, 12),
                  lambda u: u.observe_pet_stats(2, 1, {}, 12)]
        for call in calls:
            use = intent()
            self.assertIsNone(call(use))
            for name in ('mp', 'self', 'pet', 'area'):
                event(use, name, 12)
            self.assertEqual(use.public(), intent().public())
            use.observe_owner_stats(None, 11)
            use.observe_pet_stats(None, None, None, 11)
            use.observe_area(None, 11)
            use.observe_alarm(None, 11)

    def test_invalid_fresh_input_is_atomic_including_mp_baseline(self):
        calls = [lambda u: u.observe_owner_stats({11: 204, 10: 101}, 11),
                 lambda u: u.observe_pet_stats(0, 7, {10: 117}, 11),
                 lambda u: u.observe_pet_stats(0, 8, {10: None}, 11),
                 lambda u: u.observe_pet_stats(3, 1, {}, 11),
                 lambda u: u.observe_pet_stats(0, True, {}, 11)]
        for bad in (None, [], {'10': 1}, {True: 1}, {14: 0}, {10: True},
                    {10: -1}, {10: 65536}, {11: 204, 12: None}):
            calls.extend((lambda u, b=bad: u.observe_owner_stats(b, 11),
                          lambda u, b=bad: u.observe_pet_stats(0, 7, b, 11)))
        for key, bad in {'source_kind': (5, True), 'source_id': (-1, 8192),
                         'target_kind': (-1, 5), 'target_id': (65536, None),
                         'raw_result': (True, 256), 'skill': (0, 32),
                         'level': (-1, 256), 'results': (None, (), [None])}.items():
            calls.extend(lambda u, k=key, b=b: u.observe_area(area(**{k: b}), 11) for b in bad)
        for key, bad in {'kind': (5, True), 'id': (-1, 8192),
                         'raw_result': (-1, 256), 'value': (-1, 65536, True, None)}.items():
            calls.extend(lambda u, k=key, b=b: u.observe_area(area(results=[ROWS[0] | {k: b}]), 11) for b in bad)
        for key, bad in {'caster_kind': (4, True), 'target_kind': (5, -1),
                         'target_id': (1024, None), 'skill': (0, 32), 'raw_result': (-1, 256)}.items():
            calls.extend(lambda u, k=key, b=b: u.observe_alarm(alarm(**{k: b}), 11) for b in bad)
        for call in calls:
            use = intent()
            with self.assertRaises(ValueError):
                call(use)
            self.assertEqual(use.public(), intent().public())
            for seq, name in enumerate(('mp', 'self', 'pet', 'area'), 11):
                event(use, name, seq)
            self.assertEqual(use.public()['status'], 'confirmed')
        for seq in (None, True, -1, 11.0):
            for name in ('mp', 'self', 'pet', 'area'):
                with self.assertRaises(ValueError):
                    event(intent(), name, seq)

    def test_public_allowlist_clones_inputs_and_no_hp_or_private_leak(self):
        target, owned, config, parsed = copy.deepcopy((SELF, OWNED, profile(2), area()))
        use = intent(target=target, owned_targets=owned, profile=config)
        target['id'] = 999
        owned[1]['generation'] = 999
        config['mp_cost'] = 0
        parsed['identity'] = b'FAKE!'
        parsed['results'][0]['target'] = {'secret': True}
        use.observe_area(parsed, 11)
        parsed['results'][0]['value'] = 1
        public = use.public()
        self.assertEqual(public['results'][0], ROWS[0] | {'target': SELF, 'hp_observed': False})
        self.assertEqual(set(public), {'kind', 'request_id', 'skill', 'level', 'target',
            'expected', 'status', 'mp_observed', 'area_observed', 'results', 'raw_result'})
        public['results'][0]['target']['id'] = 999
        public['target']['id'] = 999
        public['expected']['mp'] = 0
        self.assertEqual(use.public()['target'], SELF)
        self.assertEqual(use.public()['results'][0]['target'], SELF)
        self.assertEqual(use.public()['expected'], {'mp': 200, 'cost': 100})

    def test_terminal_latch_all_channels(self):
        for status in ('confirmed', 'rejected', 'conflict', 'unconfirmed'):
            use = intent()
            if status == 'confirmed':
                for seq, name in enumerate(('mp', 'self', 'pet', 'area'), 11):
                    event(use, name, seq)
            elif status == 'rejected':
                use.observe_alarm(alarm(), 11)
            else:
                use.finish(status)
            saved = use.public()
            self.assertEqual(use.observe_owner_stats(None, None), status)
            self.assertEqual(use.observe_pet_stats(None, None, None, None), status)
            self.assertEqual(use.observe_area(None, None), status)
            self.assertEqual(use.observe_alarm(None, None), status)
            self.assertEqual(use.finish(None), status)
            self.assertEqual(use.public(), saved)

    def test_constructor_strict_shapes_types_and_hp_bounds(self):
        for key, bad in {'request_id': ('', 'x'*81, '中文', 'a b', None),
                         'before_mp': (99, 65536, True, 200.0),
                         'barrier': (-1, True, 10.0), 'source_id': (-1, 1024, True),
                         'profile': (None, {}, profile(2) | {'mp_cost': 70}),
                         'owned_targets': (None, (), [], OWNED*2, [OWNED[1]])}.items():
            for value in bad:
                with self.assertRaises(ValueError):
                    intent(**{key: value})
        for key, bad in {'kind': (-1, 4, True), 'id': (23, True),
                         'generation': (1, True), 'resource': (1, True)}.items():
            for value in bad:
                with self.assertRaises(ValueError):
                    intent(target=SELF | {key: value})
        for target in (SELF | {'extra': 1}, {k: v for k, v in SELF.items() if k != 'kind'},
                       PET | {'generation': 8}, PET | {'kind': 2}):
            with self.assertRaises(ValueError):
                intent(target=target)
        for key, bad in {'hp': (-1, 117, True), 'max_hp': (0, 65536, True),
                         'generation': (0, 2**53, True), 'resource': (0, 65536, True),
                         'id': (23, True)}.items():
            for value in bad:
                with self.assertRaises(ValueError):
                    intent(owned_targets=[OWNED[0], OWNED[1] | {key: value}])
        for status in ('confirmed', 'rejected', None, []):
            with self.assertRaises(ValueError):
                intent().finish(status)

    def test_codec_to_intent_uses_value_without_inventing_hp(self):
        use = intent()
        parsed = area_heal_result(packet([(3, 22, 1, 65535)]))
        use.observe_area(parsed, 11)
        event(use, 'mp', 12)
        self.assertEqual(use.public()['status'], 'pending')
        self.assertEqual(event(use, 'self', 13), 'confirmed')
        self.assertEqual(use.public()['results'][0]['value'], 65535)


if __name__ == '__main__':
    unittest.main()
