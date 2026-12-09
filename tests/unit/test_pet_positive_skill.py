"""T1016 pure synthetic vectors, never real identity or live cast evidence."""
import _paths
from copy import deepcopy
import itertools
import struct
import unittest

from pet_positive_skill import (
    PetPositiveCast, caster_variant, pet_positive_request, profile,
)
from skill_cast import skill_alarm
from skill_effects import (
    apply_skill_effect_snapshot, reduce_skill_effects,
    reset_skill_effect_state, skill_effects,
)


SAFE = 2 ** 53 - 1
SYNTHETIC_IDENTITY = bytes.fromhex('1234567802')


def caster(**changes):
    return dict(slot=0, generation=3, resource=278, level=35) | changes


def target(**changes):
    return dict(kind=3, id=37, entry_generation=5) | changes


def intent(**changes):
    return PetPositiveCast(**(dict(request_id='pet18-1', caster=caster(),
        target=target(), before_mp=50, max_mp=100, barrier=10) | changes))


def alarm(result=1, **changes):
    return dict(caster_kind=0, target_kind=3, target_id=37,
                skill=18, raw_result=result) | changes


def effect(**changes):
    return dict(kind=3, entity=37, action=0,
                effects=[dict(skill=18, effect=5)]) | changes


def deliver(use, name, seq):
    if name == 'mp':
        return use.observe_stats(use.public()['caster']['slot'], {11: 34}, seq)
    if name == 'alarm':
        return use.observe_alarm(alarm(caster_kind=use.public()['caster']['slot']), seq)
    return use.observe_effect(effect(), seq)


class PetPositiveContractTests(unittest.TestCase):
    def test_exact_candidate_all_slots_and_copy(self):
        for slot in range(3):
            actor = caster(slot=slot, generation=SAFE)
            expected = dict(profile_id='own-pet18-level3-self-v1', skill=18,
                level=3, resource=278, pet_level=35, pet_generation=SAFE,
                mp_cost=16, max_distance=8, cooldown_ms=5000, effect=5,
                target='owner')
            self.assertEqual(profile(actor), expected)
            self.assertEqual(caster_variant(actor), 0)
            exposed = profile(actor)
            exposed['mp_cost'] = 0
            self.assertEqual(profile(actor), expected)

    def test_caster_is_exact_and_does_not_generalize(self):
        invalid = [None, [], {}, caster(extra=1), caster(variant=0)]
        for key, values in dict(slot=(-1, 3, True, 0.0),
                generation=(0, SAFE + 1, True, float('nan')),
                resource=(269, 279, 543, True, 278.0),
                level=(34, 36, 200, True, 35.0)).items():
            invalid += [caster(**{key: v}) for v in values]
            invalid.append({k: v for k, v in caster().items() if k != key})
        for actor in invalid:
            with self.subTest(actor=actor):
                self.assertIsNone(profile(actor))
                self.assertIsNone(caster_variant(actor))
                with self.assertRaises(ValueError):
                    intent(caster=actor)

    def test_fixed_codec_private_tail_and_owner_entity_boundaries(self):
        for slot, owner in itertools.product(range(3), (0, 37, 255, 256, 1023)):
            packet = pet_positive_request(slot, owner, SYNTHETIC_IDENTITY)
            self.assertEqual(packet, bytes((0x98, slot, 18, 3))
                             + owner.to_bytes(2, 'little') + SYNTHETIC_IDENTITY)
            self.assertEqual(len(packet), 11)
        self.assertEqual(pet_positive_request(0, 37, SYNTHETIC_IDENTITY).hex(),
                         '9800120325001234567802')
        for key, values in dict(slot=(-1, 3, True, 0.0, float('nan'), None),
                owner_id=(-1, 1024, True, 37.0, None),
                identity=(None, b'', b'1234', b'123456', '12345',
                          bytearray(SYNTHETIC_IDENTITY), memoryview(SYNTHETIC_IDENTITY))).items():
            for value in values:
                with self.assertRaises(ValueError) as caught:
                    pet_positive_request(**(dict(slot=0, owner_id=37,
                        identity=SYNTHETIC_IDENTITY) | {key: value}))
                self.assertNotIn(SYNTHETIC_IDENTITY.hex(), str(caught.exception))
        for key in ('skill', 'level', 'kind'):
            with self.assertRaises(TypeError):
                pet_positive_request(0, 37, SYNTHETIC_IDENTITY, **{key: 18})

    def test_target_mp_request_and_barrier_validation(self):
        targets = [None, [], {}, target(extra=1), dict(kind=3, id=37, generation=5)]
        for key, values in dict(kind=(0, 2, 4, True, 3.0),
                id=(-1, 1024, True, 37.0),
                entry_generation=(0, SAFE + 1, True, float('nan'))).items():
            targets += [target(**{key: v}) for v in values]
            targets.append({k: v for k, v in target().items() if k != key})
        for obj in targets:
            with self.assertRaises(ValueError):
                intent(target=obj)
        for key, values in dict(before_mp=(15, 101, True, 50.0, float('nan'), None),
                max_mp=(15, 49, 65536, True, 100.0, None),
                barrier=(-1, SAFE + 1, True, 10.0, float('nan'), None),
                request_id=('', 'a' * 81, 'a b', '非ASCII', {}, b'a')).items():
            for value in values:
                with self.assertRaises(ValueError):
                    intent(**{key: value})
        for mp, owner in itertools.product((16, 65535), (0, 1023)):
            self.assertEqual(intent(before_mp=mp, max_mp=mp,
                target=target(id=owner, entry_generation=SAFE), barrier=SAFE
            ).public()['expected']['mp'], mp)

    def test_exact_public_allowlist_deep_clones_and_no_identity_duration(self):
        actor, owner = caster(), target()
        use = intent(caster=actor, target=owner)
        expected = dict(kind='pet_positive', request_id='pet18-1', skill=18,
            level=3, caster=caster(), target=target(),
            expected=dict(mp=50, cost=16, effect=5), status='pending',
            mp_observed=False, result_observed=False, effect_observed=False,
            raw_result=None)
        actor['slot'] = 2
        owner['id'] = 0
        self.assertEqual(use.public(), expected)
        result = use.public()
        result['caster']['resource'] = 1
        result['target']['id'] = 1
        result['expected']['cost'] = 0
        self.assertEqual(use.public(), expected)
        self.assertNotIn(SYNTHETIC_IDENTITY.hex(), repr(use.public()))


class PetPositiveEvidenceTests(unittest.TestCase):
    def test_three_evidence_all_six_orders_all_slots_actual_parsers(self):
        for slot, order in itertools.product(range(3), itertools.permutations(('mp', 'alarm', 'effect'))):
            use = intent(caster=caster(slot=slot))
            parsed99 = skill_alarm(struct.pack('<BHBHH', 0x99,
                slot << 13 | 3 << 10 | 37, 1, 18, 65535))
            parsed45 = skill_effects(bytes.fromhex('4503250000011205'))
            for i, name in enumerate(order):
                result = (use.observe_stats(slot, {11: 34}, 11 + i) if name == 'mp'
                    else use.observe_alarm(parsed99, 11 + i) if name == 'alarm'
                    else use.observe_effect(parsed45, 11 + i))
                self.assertEqual(result, 'confirmed' if i == 2 else None)
            self.assertTrue(all(use.public()[k] for k in
                ('mp_observed', 'result_observed', 'effect_observed')))

    def test_every_incomplete_subset_stays_unconfirmed(self):
        for count in range(3):
            for names in itertools.permutations(('mp', 'alarm', 'effect'), count):
                use = intent()
                for seq, name in enumerate(names, 11):
                    self.assertIsNone(deliver(use, name, seq))
                self.assertEqual(use.finish(), 'unconfirmed')

    def test_adjacent_growth_repeated_value_and_growth_after_debit(self):
        use = intent()
        for seq, values in enumerate(({11: 51}, {10: 8}, {}, {11: 35},
                                       {11: 35}, {11: 36, 13: 100}), 11):
            self.assertIsNone(use.observe_stats(0, values, seq))
        use.observe_effect(effect(), 17)
        self.assertEqual(use.observe_alarm(alarm(), 18), 'confirmed')
        self.assertEqual(use.public()['expected']['mp'], 50)

    def test_unknown_drop_net_difference_and_second_debit_seal(self):
        for observations in ((49, 34), (60, 34), (34, 18), (34, 50, 34)):
            use = intent()
            for seq, mp in enumerate(observations, 11):
                use.observe_stats(0, {11: mp}, seq)
            self.assertEqual(use.public()['status'], 'unconfirmed')
            frozen = use.public()
            use.observe_alarm(alarm(), 99)
            use.observe_effect(effect(), 100)
            self.assertEqual(use.public(), frozen)

    def test_max_mp_change_and_out_of_range_never_supply_debit(self):
        for values in ({13: 99}, {13: 101}, {11: 34, 13: 84}, {11: 101}):
            use = intent()
            self.assertEqual(use.observe_stats(0, values, 11), 'unconfirmed')
            self.assertFalse(use.public()['mp_observed'])
        use = intent()
        use.observe_stats(0, {11: 34}, 11)
        self.assertEqual(use.observe_stats(0, {13: 101}, 12), 'unconfirmed')
        self.assertTrue(use.public()['mp_observed'])

    def test_owner_other_pet_stats_do_not_supply_debit_or_change_baseline(self):
        use = intent()
        for seq, slot in enumerate((1, 2, 3), 11):
            use.observe_stats(slot, {11: 34, 13: 16}, seq)
        use.observe_alarm(alarm(), 14)
        use.observe_effect(effect(), 15)
        self.assertFalse(use.public()['mp_observed'])
        self.assertEqual(use.observe_stats(0, {11: 34}, 16), 'confirmed')

    def test_unrelated_alarm_and_effect_never_supply_evidence(self):
        events = [('alarm', alarm(**change)) for change in (
            dict(caster_kind=1), dict(caster_kind=3), dict(skill=7),
            dict(target_kind=0), dict(target_kind=4), dict(target_id=38))]
        events += [('effect', effect(**change)) for change in (
            dict(kind=0), dict(kind=4), dict(entity=38), dict(action=1),
            dict(action=2), dict(effects=[]), dict(effects=[dict(skill=18, effect=4)]))]
        for name, obj in events:
            use = intent()
            call = use.observe_alarm if name == 'alarm' else use.observe_effect
            self.assertIsNone(call(obj, 12))
            self.assertEqual(use.public(), intent().public())
            self.assertIsNone(deliver(use, name, 12))
            self.assertEqual(use.public(), intent().public())
            for seq, channel in enumerate(('mp', 'alarm', 'effect'), 13):
                deliver(use, channel, seq)
            self.assertEqual(use.public()['status'], 'confirmed')

    def test_45_final_slot_order_controls_start_and_other_skill_conflicts(self):
        for skills, expected in (((7, 18), True), ((18, 7), False), ((18, 18), True)):
            use = intent()
            use.observe_effect(effect(effects=[dict(skill=s, effect=5) for s in skills]), 11)
            self.assertEqual(use.public()['effect_observed'], expected)
            self.assertEqual(use.public()['status'], 'pending' if expected else 'unconfirmed')
        use = intent()
        use.observe_effect(effect(), 11)
        self.assertEqual(use.observe_effect(effect(effects=[dict(skill=7, effect=5)]), 12), 'unconfirmed')
        self.assertTrue(use.public()['effect_observed'])

    def test_late_mp_confirms_historical_start_without_reopening_owner_effect(self):
        use = intent()
        owner = apply_skill_effect_snapshot(reset_skill_effect_state(9, 37),
                                            b'\0', epoch=9, entity=37)
        start, end = effect(), effect(action=1, effects=[dict(skill=7, effect=5)])
        owner = reduce_skill_effects(owner, start, epoch=9)
        use.observe_effect(start, 11)
        use.observe_alarm(alarm(), 12)
        owner = reduce_skill_effects(owner, end, epoch=9)
        self.assertIsNone(use.observe_effect(end, 13))
        before_owner = owner.public()
        self.assertEqual(use.observe_stats(0, {11: 34}, 14), 'confirmed')
        self.assertEqual(owner.public(), before_owner)
        self.assertEqual(owner.public()['effects'], [])
        self.assertEqual(owner.public()['known_absent'], [5])
        self.assertTrue(use.public()['effect_observed'])

    def test_all_result_codes_with_no_prior_mp_or_start_and_with_each(self):
        for result, prior in itertools.product(range(256), (None, 'mp', 'effect')):
            if result in (1, 14):
                continue
            use = intent()
            if prior:
                deliver(use, prior, 11)
            expected = ('unconfirmed' if prior else 'failed' if result == 0
                        else 'rejected' if result in (2, 4, 6, 9) else 'unconfirmed')
            self.assertEqual(use.observe_alarm(alarm(result), 12), expected)
            self.assertEqual(use.public()['raw_result'], result)
            self.assertTrue(use.public()['result_observed'])

    def test_resisted_both_orders_and_start_conflicts_before_terminal(self):
        for order in (('mp', 'alarm'), ('alarm', 'mp')):
            use = intent()
            for i, name in enumerate(order):
                result = (use.observe_stats(0, {11: 34}, 11 + i) if name == 'mp'
                          else use.observe_alarm(alarm(14), 11 + i))
                self.assertEqual(result, None if i == 0 else 'resisted')
            self.assertFalse(use.public()['effect_observed'])
        for order in (('effect', 'alarm'), ('alarm', 'effect')):
            use = intent()
            for i, name in enumerate(order):
                result = (use.observe_effect(effect(), 11 + i) if name == 'effect'
                          else use.observe_alarm(alarm(14), 11 + i))
            self.assertEqual(result, 'unconfirmed')
            self.assertTrue(use.public()['effect_observed'])

    def test_duplicate_alarm_and_contradiction_preserves_first_raw(self):
        for first in (1, 14):
            use = intent()
            use.observe_alarm(alarm(first), 11)
            self.assertIsNone(use.observe_alarm(alarm(first), 12))
            for second in range(256):
                if second == first:
                    continue
                use = intent()
                use.observe_alarm(alarm(first), 11)
                self.assertEqual(use.observe_alarm(alarm(second), 12), 'unconfirmed')
                self.assertEqual(use.public()['raw_result'], first)

    def test_shared_watermark_each_channel_stale_malformed_and_safe_bound(self):
        for first in ('mp', 'alarm', 'effect'):
            use = intent()
            for seq in (0, 9, 10):
                self.assertIsNone(use.observe_stats(None, None, seq))
                self.assertIsNone(use.observe_alarm(None, seq))
                self.assertIsNone(use.observe_effect(None, seq))
            deliver(use, first, 12)
            before = use.public()
            for name in ('mp', 'alarm', 'effect'):
                deliver(use, name, 11)
                deliver(use, name, 12)
            self.assertEqual(use.public(), before)
        use = intent(barrier=SAFE - 3)
        deliver(use, 'mp', SAFE - 2)
        deliver(use, 'alarm', SAFE - 1)
        self.assertEqual(deliver(use, 'effect', SAFE), 'confirmed')

    def test_invalid_sequence_is_atomic_all_channels(self):
        for seq in (-1, True, 11.0, float('nan'), '11', None, SAFE + 1):
            for name in ('mp', 'alarm', 'effect'):
                use = intent()
                with self.assertRaises(ValueError):
                    deliver(use, name, seq)
                self.assertEqual(use.public(), intent().public())

    def test_malformed_stats_atomic_including_valid_prefix(self):
        invalid = [None, [], {'11': 34}, {True: 0}, {-1: 0}, {14: 0},
            {11: True}, {11: -1}, {11: 65536}, {11: 34.0}, {11: float('nan')},
            {11: 34, 10: None}, {13: 99, 11: None}]
        calls = [(0, values) for values in invalid]
        calls += [(slot, {11: 34}) for slot in (-1, 4, True, 0.0, None)]
        for slot, values in calls:
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_stats(slot, values, 11)
            self.assertEqual(use.public(), intent().public())
            for seq, name in enumerate(('mp', 'alarm', 'effect'), 11):
                deliver(use, name, seq)
            self.assertEqual(use.public()['status'], 'confirmed')

    def test_malformed_alarm_atomic_all_exact_fields(self):
        invalid = [None, [], {}, alarm(value=0), alarm(identity=SYNTHETIC_IDENTITY)]
        for key, values in dict(caster_kind=(-1, 4, True, 0.0),
                target_kind=(-1, 5, True, 3.0), target_id=(-1, 1024, True, 37.0),
                skill=(0, 32, True, 18.0), raw_result=(-1, 256, True, float('nan'))).items():
            invalid += [alarm(**{key: value}) for value in values]
            invalid.append({k: v for k, v in alarm().items() if k != key})
        for obj in invalid:
            use = intent()
            with self.assertRaises(ValueError) as caught:
                use.observe_alarm(obj, 11)
            self.assertNotIn(SYNTHETIC_IDENTITY.hex(), str(caught.exception))
            self.assertEqual(use.public(), intent().public())
            for seq, name in enumerate(('alarm', 'mp', 'effect'), 11):
                deliver(use, name, seq)
            self.assertEqual(use.public()['status'], 'confirmed')

    def test_malformed_effect_atomic_all_rows_even_after_valid_start(self):
        invalid = [None, [], {}, effect(extra=1), effect(effects=()),
            effect(effects=None), effect(effects=[dict(skill=18, effect=5)] * 256)]
        for key, values in dict(kind=(-1, 256, True, 3.0),
                entity=(-1, 65536, True, 37.0), action=(-1, 256, True, float('nan'))).items():
            invalid += [effect(**{key: value}) for value in values]
            invalid.append({k: v for k, v in effect().items() if k != key})
        for row in (None, [], {}, dict(skill=18), dict(effect=5),
                    dict(skill=18, effect=5, extra=0), dict(skill=True, effect=5),
                    dict(skill=256, effect=5), dict(skill=18, effect=-1),
                    dict(skill=18, effect=5.0), dict(skill=float('nan'), effect=5)):
            invalid.append(effect(effects=[dict(skill=18, effect=5), row]))
        for obj in invalid:
            use = intent()
            with self.assertRaises(ValueError):
                use.observe_effect(obj, 11)
            self.assertEqual(use.public(), intent().public())
            for seq, name in enumerate(('effect', 'mp', 'alarm'), 11):
                deliver(use, name, seq)
            self.assertEqual(use.public()['status'], 'confirmed')

    def test_every_terminal_freezes_facts_even_on_malformed_later_input(self):
        for status in ('confirmed', 'resisted', 'failed', 'rejected', 'unconfirmed'):
            use = intent()
            if status == 'confirmed':
                for seq, name in enumerate(('mp', 'alarm', 'effect'), 11):
                    deliver(use, name, seq)
            elif status == 'resisted':
                use.observe_stats(0, {11: 34}, 11)
                use.observe_alarm(alarm(14), 12)
            elif status in ('failed', 'rejected'):
                use.observe_alarm(alarm(0 if status == 'failed' else 2), 11)
            else:
                use.finish()
            before = use.public()
            for call in (lambda: use.observe_stats(None, None, None),
                    lambda: use.observe_alarm(None, None),
                    lambda: use.observe_effect(None, None),
                    lambda: use.observe_stats(0, {11: 34}, 100),
                    lambda: use.observe_alarm(alarm(0), 101),
                    lambda: use.observe_effect(effect(), 102), use.finish):
                self.assertEqual(call(), status)
                self.assertEqual(use.public(), before)

    def test_input_objects_neither_mutated_nor_retained(self):
        use = intent()
        stats, parsed99, parsed45 = {11: 34}, alarm(), effect()
        before = deepcopy((stats, parsed99, parsed45))
        use.observe_stats(0, stats, 11)
        use.observe_alarm(parsed99, 12)
        use.observe_effect(parsed45, 13)
        self.assertEqual((stats, parsed99, parsed45), before)
        stats[11] = 50
        parsed99['raw_result'] = 0
        parsed45['effects'][0]['skill'] = 7
        self.assertEqual(use.public()['status'], 'confirmed')
        self.assertEqual(use.public()['raw_result'], 1)


if __name__ == '__main__':
    unittest.main()
