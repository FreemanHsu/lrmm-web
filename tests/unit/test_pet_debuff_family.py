"""T913 synthetic 15/21 vectors; no live-server or current DB claim."""
import _paths
import asyncio
from copy import deepcopy
import itertools
import struct
import unittest
from unittest.mock import patch

from pet_target_skill import PetTargetCast, caster_variant, pet_target_request, profile
from pet_stun_observations import PetStunObservations
from skill_effects import skill_effects
from test_pet_target_session import Owner, Client, alarm, delta, pet_packet


def caster(resource=327, **changes):
    return dict(slot=0, generation=3, resource=resource, level=38) | changes


def growth(level):
    return struct.pack('<BBHHQQ14H', 0xb8, 0, level, 0, 100, 200, *([0] * 10 + [40, 40, 100, 100]))


def effect(skill=15, effect=4, action=1, entity=37, kind=4):
    return struct.pack('<BBHBBBB', 0x45, kind, entity, action, 1, skill, effect)


def family_pet(resource, variant=0, level=38, mp=40, slot=0):
    raw = bytearray(pet_packet(resource=resource, level=level, mp=mp, slot=slot))
    raw[31] = variant
    return bytes(raw)


def use(resource=327, mp=40):
    return PetTargetCast('family', caster(resource),
        dict(kind=4, id=37, generation=4, resource=201), mp, 10)


class PetDebuffPureTests(unittest.TestCase):
    def test_reviewed_growth_rows_only(self):
        for resource, first, skill in ((208, 16, 20), (327, 38, 15), (341, 38, 21)):
            for value in range(first, 60):
                actor = caster(resource, level=value)
                rank, mp = (2, 10) if value < 30 else (3, 16) if value < 45 else (4, 23)
                p = profile(actor)
                self.assertEqual(p, dict(profile_id=f'own-pet{skill}-level{rank}-v1',
                    skill=skill, level=rank, resource=resource, pet_level=value, pet_generation=3,
                    mp_cost=mp, cooldown_ms=5000, max_distance=8, target='monster'))
                self.assertEqual(caster_variant(actor), 0)
            for value in (first - 1, 60, 200, '45', 39.0, True):
                self.assertIsNone(profile(caster(resource, level=value)))
        for resource in (269, 278, 543, 2034, 2035):
            self.assertIsNone(profile(caster(resource, level=45)))

    def test_exact_profiles_variant_and_11_byte_codec(self):
        old_keys = set(profile(dict(slot=0, generation=1, resource=269, level=16)))
        for resource, skill in ((327, 15), (341, 21)):
            p = profile(caster(resource))
            self.assertEqual(set(p), old_keys)
            self.assertEqual(p, dict(profile_id=f'own-pet{skill}-level3-v1', skill=skill,
                level=3, resource=resource, pet_generation=3, pet_level=38,
                mp_cost=16, max_distance=8, cooldown_ms=5000, target='monster'))
            self.assertEqual(caster_variant(caster(resource)), 0)
            for slot, target in itertools.product(range(3), (0, 37, 1023)):
                self.assertEqual(pet_target_request(slot, target, skill),
                    struct.pack('<BBBBH', 0x98, slot, skill, 4, target) + b'\0' * 5)
            for level in (16, 37, 60, True, 38.0):
                self.assertIsNone(profile(caster(resource, level=level)))
        self.assertIsNone(profile(caster(278, level=35)))
        for skill in (18, 4, 8, True, 15.0, None, '21'):
            with self.assertRaises(ValueError): pet_target_request(0, 37, skill)

    def test_cost_16_and_both_orders_preserve_server_result(self):
        for resource, raw, first in itertools.product((327, 341), (1, 14), ('mp', 'alarm')):
            model = use(resource)
            p = profile(caster(resource))
            parsed = dict(caster_kind=0, target_kind=4, target_id=37,
                          skill=p['skill'], raw_result=raw)
            for seq, name in enumerate((first, 'alarm' if first == 'mp' else 'mp'), 11):
                outcome = (model.observe_stats(0, {11: 24}, seq) if name == 'mp'
                           else model.observe_alarm(parsed, seq))
                self.assertEqual(outcome, None if seq == 11 else 'confirmed' if raw == 1 else 'resisted')
            receipt = model.public()
            self.assertEqual((receipt['skill'], receipt['level'], receipt['expected']['cost']), (p['skill'], 3, 16))
            self.assertNotIn('damage', receipt)
            self.assertNotIn('value', receipt)
        for resource, mp in itertools.product((327, 341), (10, 15)):
            with self.assertRaises(ValueError): use(resource, mp)

    def test_adjacent_debit_natural_recovery_and_wrong_skill(self):
        for resource in (327, 341):
            model = use(resource)
            model.observe_stats(0, {11: 44}, 11)
            model.observe_stats(0, {11: 34}, 12)  # Old 10MP cost is not evidence.
            model.observe_stats(1, {11: 18}, 13)
            model.observe_stats(3, {11: 18}, 14)
            model.observe_alarm(dict(caster_kind=0, target_kind=4, target_id=37, skill=20, raw_result=1), 15)
            self.assertFalse(model.public()['mp_observed'])
            self.assertFalse(model.public()['result_observed'])
            model.observe_stats(0, {11: 35}, 16)
            model.observe_stats(0, {11: 19}, 17)
            self.assertEqual(model.observe_alarm(dict(caster_kind=0, target_kind=4,
                target_id=37, skill=profile(caster(resource))['skill'], raw_result=1), 18), 'confirmed')

    def test_pet_observation_exact_end_unknown_stale_and_clone(self):
        obs = PetStunObservations(7, dict(key='4:37', resource=201, entry_generation=4))
        obs.observe_success(21)
        for seq, body in enumerate((effect(skill=4), effect(skill=11), effect(effect=5),
                                    effect(kind=3), effect(entity=38)), 22):
            obs.observe_end(skill_effects(body), seq)
            self.assertEqual(obs.public()['active_skills'], [15])
        obs.observe_end(skill_effects(effect()), 27)
        self.assertEqual(obs.public()['ended_skills'], [15])
        obs.observe_success(26)
        self.assertEqual(obs.public()['active_skills'], [])
        obs.observe_success(28)
        obs.observe_end(skill_effects(effect(action=0)), 29)
        self.assertEqual((obs.public()['active_skills'], obs.public()['ended_skills']), ([], []))
        self.assertFalse(obs.public()['complete'])
        public = obs.public(); public['target']['resource'] = 0
        self.assertEqual(obs.public()['target']['resource'], 201)


class PetDebuffSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.owners = []
        self.clock = patch('pet_target_session.now', return_value=1000.25)
        self.clock.start()

    async def asyncTearDown(self):
        self.clock.stop()
        tasks = [task for owner in self.owners for task in owner.tasks]
        for task in tasks: task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    def fresh(self, resource=327, variant=0, level=38, mp=40):
        b = Owner(); self.owners.append(b)
        b.pet(family_pet(resource, variant, level, mp))
        obj = b.intent()
        p = profile(obj['caster'])
        if p is not None:
            obj['expected'] = {k: p[k] for k in ('skill', 'level', 'mp_cost')}
        return b, obj

    def observe_effect(self, b, body=None):
        b.skill_rx_seq += 1
        b.observe_pet_target_effect(effect() if body is None else body)

    def observation(self, b):
        return b.world['entities']['4:37'].get('pet_skill_observations')

    async def test_growth_updates_capability_without_reusing_old_intent(self):
        for resource, old, skill, rank, cost in ((327, 38, 15, 3, 16), (341, 38, 21, 3, 16),
                (208, 25, 20, 2, 10), (208, 29, 20, 3, 16),
                (208, 44, 20, 4, 23), (327, 44, 15, 4, 23), (341, 44, 21, 4, 23)):
            b, stale = self.fresh(resource, level=old)
            b.pet(growth(old + 1))
            row, = [r for r in b.pet_target_capability_view()['casters'] if r['caster']['slot'] == 0]
            self.assertEqual(row['caster'], stale['caster'] | {'level': old + 1})
            with self.assertRaises(ValueError):
                await b.cast_pet_target(stale)
            current = b.intent(request_id='grown') | {'expected': dict(skill=skill, level=rank, mp_cost=cost)}
            if stale['expected'] != current['expected']:
                with self.assertRaises(ValueError):
                    await b.cast_pet_target(current | {'expected': stale['expected']})
            self.assertFalse(b.client.attempts)
            await b.cast_pet_target(current)
            b.result(alarm(1, skill=skill))
            b.pet(delta(value=40 - cost))
            self.assertEqual(b.result()['status'], 'confirmed')
            self.assertEqual(b.result()['expected'], {'mp': 40, 'cost': cost})
            self.assertEqual(b.result()['cooldown_until'], 6000.25)
            await b.cast_pet_target(current)
            self.assertEqual(len(b.client.zone.writer.frames), 1)

    async def test_growth_during_write_lock_and_wrong_cost_never_confirm(self):
        for resource, old in ((327, 38), (341, 44), (208, 29)):
            b, obj = self.fresh(resource, level=old)
            async with b.client.zone.lock:
                task = asyncio.create_task(b.cast_pet_target(obj))
                await b.client.entered.wait()
                b.pet(growth(old + 1))
            await task
            self.assertFalse(b.client.zone.writer.frames)
            for changes in ({'mp': 22}, {'variant': 1}):
                b, obj = self.fresh(resource, level=45, **changes)
                with self.assertRaises(ValueError):
                    await b.cast_pet_target(obj)
                self.assertFalse(b.client.attempts)
            b, obj = self.fresh(resource, level=45)
            await b.cast_pet_target(obj)
            b.pet(delta(value=24))
            b.result(alarm(14, skill=obj['expected']['skill']))
            self.assertEqual(b.result()['status'], 'pending')
            b.pet(delta(value=1))
            self.assertEqual(b.result()['status'], 'resisted')

    async def test_strict_profile_expected_variant_and_insufficient_mp_no_write(self):
        for resource in (327, 341):
            for variant in (1, 2):
                b, obj = self.fresh(resource, variant)
                self.assertNotIn(0, [r['caster']['slot'] for r in b.pet_target_capability_view()['casters']])
                with self.assertRaises(ValueError): await b.cast_pet_target(obj)
                self.assertFalse(b.client.zone.writer.frames)
            for expected in ({'skill': 20, 'level': 2, 'mp_cost': 10},
                             {'skill': 15 if resource == 341 else 21, 'level': 3, 'mp_cost': 16},
                             {'skill': 15 if resource == 327 else 21, 'level': 3, 'mp_cost': 10}):
                b, obj = self.fresh(resource)
                with self.assertRaises(ValueError): await b.cast_pet_target(obj | {'expected': expected})
                self.assertFalse(b.client.attempts)
            b, obj = self.fresh(resource, mp=15)
            with self.assertRaises(ValueError): await b.cast_pet_target(obj)
            self.assertFalse(b.client.attempts)
        b = Owner(); self.owners.append(b)
        b.pet(family_pet(269, variant=1, level=16))
        with self.assertRaises(ValueError): await b.cast_pet_target(b.intent())

    async def test_both_orders_real_reducer_sender_and_dedupe(self):
        for resource, first, raw in itertools.product((327, 341), ('mp', 'alarm'), (1, 14)):
            b, obj = self.fresh(resource)
            before = deepcopy(b.world)
            skill = obj['expected']['skill']
            with patch.object(b.client, 'send_pet_target_guarded', wraps=b.client.send_pet_target_guarded) as send:
                await b.cast_pet_target(obj)
                self.assertEqual(send.call_args.kwargs, {'skill': skill})
            self.assertEqual(b.world, before)
            for name in (first, 'alarm' if first == 'mp' else 'mp'):
                if name == 'mp': b.pet(delta(value=24))
                else: b.result(alarm(raw, skill=skill))
            self.assertEqual(b.result()['status'], 'confirmed' if raw == 1 else 'resisted')
            self.assertEqual(b.result()['expected'], {'mp': 40, 'cost': 16})
            await b.cast_pet_target(obj)
            self.assertEqual(len(b.client.zone.writer.frames), 1)
            self.assertEqual(b.world['entities']['4:37']['hp'], 100)
            self.assertEqual(b.skill_cooldown_until, 10**15)
            if resource == 341 or raw == 14: self.assertIsNone(self.observation(b))

    async def test_15_end_before_late_mp_and_duplicate_99_never_reopen(self):
        b, obj = self.fresh()
        b.world['entities']['4:37']['skill_observations'] = {'active_skills': [4]}
        await b.cast_pet_target(obj)
        b.result(alarm(skill=15))
        self.assertEqual(b.result()['status'], 'pending')
        self.assertEqual(self.observation(b)['active_skills'], [15])
        self.observe_effect(b, effect(skill=4))
        self.observe_effect(b, effect(skill=11))
        self.assertEqual(self.observation(b)['active_skills'], [15])
        self.observe_effect(b)
        ended = deepcopy(self.observation(b))
        b.result(alarm(skill=15))
        b.pet(delta(value=24))
        self.assertEqual(b.result()['status'], 'confirmed')
        self.assertEqual(self.observation(b), ended)
        self.assertEqual(b.world['entities']['4:37']['skill_observations'], {'active_skills': [4]})

    async def test_unrelated_or_prewrite_success_and_automatic_combat_never_project(self):
        b, obj = self.fresh()
        await b.client.zone.lock.acquire()
        task = asyncio.create_task(b.cast_pet_target(obj)); await b.client.entered.wait()
        b.result(alarm(skill=15))
        self.assertIsNone(self.observation(b))
        b.pet(delta(value=44))
        b.client.zone.lock.release(); await task
        self.assertEqual(b.result()['expected']['mp'], 44)
        for body in (alarm(skill=20), alarm(skill=15, target=38), alarm(skill=15, slot=1)):
            b.result(body)
        self.assertIsNone(self.observation(b))
        b.pet_target_combat('4:37'); b.result(alarm(skill=15)); b.pet(delta(value=28))
        self.assertEqual(b.result()['status'], 'unconfirmed')
        self.assertIsNone(self.observation(b))
        self.assertEqual(len(b.client.zone.writer.frames), 1)

    async def test_queued_natural_recovery_and_adjacent_16_debit(self):
        for resource in (327, 341):
            b, obj = self.fresh(resource)
            await b.client.zone.lock.acquire()
            task = asyncio.create_task(b.cast_pet_target(obj)); await b.client.entered.wait()
            b.pet(delta(value=44)); b.client.zone.lock.release(); await task
            b.pet(delta(value=34))
            b.result(alarm(skill=obj['expected']['skill']))
            self.assertEqual(b.result()['status'], 'pending')
            self.assertFalse(b.result()['mp_observed'])
            b.pet(delta(value=35)); b.pet(delta(value=19))
            self.assertEqual(b.result()['status'], 'confirmed')

    async def test_observation_preserves_same_generation_hit_move_but_clears_boundaries(self):
        for boundary in ('phase', 'entry', 'generation', 'resource', 'remove', 'world', 'client'):
            b, obj = self.fresh()
            await b.cast_pet_target(obj); b.pet(delta(value=24)); b.result(alarm(skill=15))
            observed = deepcopy(self.observation(b))
            entity = b.world['entities']['4:37']
            entity.update(hp=50, cell=[10, 4], target=[9, 4])
            b.check_pet_target_continuity()
            self.assertEqual(self.observation(b), observed)
            if boundary == 'phase': b.pet_target_phase('reconnecting')
            elif boundary == 'entry': b.pet_target_entry()
            elif boundary == 'generation': entity['entry_generation'] += 1
            elif boundary == 'resource': entity['resource'] += 1
            elif boundary == 'remove': b.world['entities'].pop('4:37')
            elif boundary == 'world': b.world = deepcopy(b.world)
            elif boundary == 'client': b.client = Client()
            b.check_pet_target_continuity()
            self.assertFalse(b._pet_stun_observations)
            if boundary != 'remove': self.assertIsNone(self.observation(b))

    async def test_unknown_action_clears_observation_without_ack_or_late_reopen(self):
        b, obj = self.fresh()
        await b.cast_pet_target(obj); b.result(alarm(skill=15))
        self.observe_effect(b, effect(action=7))
        self.assertEqual(self.observation(b)['active_skills'], [])
        self.assertEqual(self.observation(b)['ended_skills'], [])
        self.assertEqual(b.result()['status'], 'pending')
        b.pet(delta(value=24))
        self.assertEqual(b.result()['status'], 'confirmed')
        self.assertEqual(self.observation(b)['active_skills'], [])

    async def test_relogin_missing_evidence_never_replays_or_backfills(self):
        for resource in (327, 341):
            b, obj = self.fresh(resource)
            await b.cast_pet_target(obj); b.result(alarm(skill=obj['expected']['skill']))
            old_client = b.client
            b.relogin()
            b.pet(family_pet(resource, mp=24))
            b.result(alarm(skill=obj['expected']['skill']))
            self.assertEqual(b.result()['status'], 'unconfirmed')
            self.assertTrue(b.result()['prior_session'])
            self.assertIsNone(self.observation(b))
            self.assertEqual(len(old_client.zone.writer.frames), 1)
            self.assertFalse(b.client.zone.writer.frames)

    async def test_write_guard_rechecks_new_family_mp_variant_and_context(self):
        for resource, change in itertools.product((327, 341), ('mp', 'variant', 'context')):
            b, obj = self.fresh(resource)
            client = b.client
            await client.zone.lock.acquire()
            task = asyncio.create_task(b.cast_pet_target(obj)); await client.entered.wait()
            if change == 'mp': b.pet(delta(value=15))
            elif change == 'variant': b.pet(family_pet(resource, variant=1))
            else: b.owner_pet_context = tuple(list(b.owner_pet_context))
            client.zone.lock.release(); await task
            self.assertEqual(b._pet_target_pending['pure'].public()['status'], 'unconfirmed')
            self.assertFalse(client.zone.writer.frames)
            self.assertIsNone(self.observation(b))

    async def test_45_alone_is_not_success_or_mp_evidence(self):
        b, obj = self.fresh()
        await b.cast_pet_target(obj)
        self.observe_effect(b)
        self.observe_effect(b, effect(action=0))
        b.pet(delta(value=24))
        self.assertEqual(b.result()['status'], 'pending')
        self.assertFalse(b.result()['result_observed'])
        self.assertIsNone(self.observation(b))

    async def test_per_pet_cooldown_attack_history_and_request_limit_remain(self):
        b, obj = self.fresh(341)
        b.pet(family_pet(327, slot=1))
        await b.cast_pet_target(obj); b.result(alarm(0, skill=21))
        with self.assertRaises(ValueError): await b.cast_pet_target(obj | {'request_id': 'too-early'})
        other = b.intent(1, 'other') | {'expected': {'skill': 15, 'level': 3, 'mp_cost': 16}}
        await b.cast_pet_target(other); b.result(alarm(0, skill=15, slot=1))
        self.assertEqual(len(b.client.zone.writer.frames), 2)
        b.pet_target_attack(1)
        self.assertNotIn(1, [r['caster']['slot'] for r in b.pet_target_capability_view()['casters']])
        b, obj = self.fresh()
        b._pet_target_requests = {f'old-{i}': None for i in range(256)}
        with self.assertRaises(ValueError): await b.cast_pet_target(obj)
        self.assertFalse(b.client.zone.writer.frames)


if __name__ == '__main__':
    unittest.main()
