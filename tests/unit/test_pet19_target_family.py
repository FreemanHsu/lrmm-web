"""T926 synthetic19 vectors using existing real reducer/Connection fixtures only."""
import _paths
import asyncio
from copy import deepcopy
import itertools
import struct
import unittest

from protocol import crypt
from pet_target_skill import PetTargetCast, caster_variant, pet_target_request, profile
import test_pet_debuff_family as family
import test_pet_target_integration as integration


class Pet19Profile(unittest.TestCase):
    def test_exact_profile_and_normalized_monster_codec(self):
        caster = family.caster(543, level=200)
        self.assertEqual(profile(caster), dict(profile_id='own-pet19-level7-v1',
            skill=19, level=7, resource=543, pet_generation=3, pet_level=200,
            mp_cost=50, max_distance=8, cooldown_ms=5000, target='monster'))
        self.assertEqual(caster_variant(caster), 0)
        for level in (16, 199, 201, True, 200.0, '200'):
            self.assertIsNone(profile(caster | {'level': level}))
        for resource in (542, 544, 278, True):
            self.assertIsNone(profile(caster | {'resource': resource}))
        for slot, target in itertools.product(range(3), (0, 37, 1023)):
            self.assertEqual(pet_target_request(slot, target, 19),
                struct.pack('<BBBBH', 0x98, slot, 19, 4, target) + b'\0'*5)
        for slot, target, skill in ((3, 37, 19), (True, 37, 19), (0, 1024, 19),
                                   (0, True, 19), (0, 37, 19.0), (0, 37, 18), (0, 37, 8)):
            with self.assertRaises(ValueError): pet_target_request(slot, target, skill)
        for kind in (0, 1, 2, 3):
            with self.assertRaises(ValueError):
                PetTargetCast('pet19', caster, dict(kind=kind, id=37, generation=4, resource=201), 80, 10)


class Pet19Session(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = family.PetDebuffSessionTests.asyncSetUp
    asyncTearDown = family.PetDebuffSessionTests.asyncTearDown

    def fresh(self, **changes):
        return family.PetDebuffSessionTests.fresh(self, **(dict(resource=543, level=200, mp=80) | changes))

    async def test_both_orders_single_evidence_dedupe_no_hp_effect_or_owner_cost(self):
        for raw, first in itertools.product((1, 14), ('mp', 'alarm')):
            b, obj = self.fresh()
            before = deepcopy(b.world)
            # Synthetic private identity must not enter the monster request.
            b.client._self_heal_identity = b'\x91\x82\x73\x64\x02'
            await b.cast_pet_target(obj)
            self.assertEqual(b.world, before)
            frame = b.client.zone.writer.frames[0]
            self.assertEqual(crypt(frame[3:], frame[2], b.client.zone.mix)[4:], pet_target_request(0, 37, 19))
            for index, event in enumerate((first, 'alarm' if first == 'mp' else 'mp')):
                if event == 'mp': b.pet(family.delta(value=30))
                else: b.result(family.alarm(raw, skill=19))
                self.assertEqual(b.result()['status'], 'pending' if index == 0 else 'confirmed' if raw == 1 else 'resisted')
            op = b.result()
            self.assertEqual((op['skill'], op['level'], op['expected']), (19, 7, {'mp': 80, 'cost': 50}))
            self.assertEqual(op['cooldown_until'], 6000.25)
            await b.cast_pet_target(obj)
            self.assertEqual(len(b.client.zone.writer.frames), 1)
            self.assertEqual(b.world['entities'], before['entities'])
            self.assertEqual(b.world['player'], before['player'])
            self.assertEqual(b.skill_cooldown_until, 10**15)
            self.assertFalse(b._pet_stun_observations)
            self.assertNotIn('damage', op)
            self.assertNotIn('value', op)

    async def test_state_expected_and_mp_refused_before_write(self):
        for changes in ({'variant': 1}, {'variant': 2}, {'level': 199}, {'mp': 49}):
            b, obj = self.fresh(**changes)
            with self.assertRaises(ValueError): await b.cast_pet_target(obj)
            self.assertFalse(b.client.attempts)
        for expected in ({'skill': 18, 'level': 7, 'mp_cost': 50},
                         {'skill': 8, 'level': 7, 'mp_cost': 50},
                         {'skill': 19, 'level': 3, 'mp_cost': 16},
                         {'skill': 19, 'level': 7, 'mp_cost': 49}):
            b, obj = self.fresh()
            with self.assertRaises(ValueError): await b.cast_pet_target(obj | {'expected': expected})
            self.assertFalse(b.client.attempts)

    async def test_write_baseline_adjacent_debit_wrong_identity_and_prewrite_result(self):
        b, obj = self.fresh()
        await b.client.zone.lock.acquire()
        pending = asyncio.create_task(b.cast_pet_target(obj)); await b.client.entered.wait()
        b.result(family.alarm(skill=19)); b.pet(family.delta(value=90))
        b.client.zone.lock.release(); await pending
        self.assertEqual(b.result()['expected']['mp'], 90)
        self.assertFalse(b.result()['result_observed'])
        for body in (family.alarm(skill=8), family.alarm(skill=18), family.alarm(skill=20),
                     family.alarm(skill=19, slot=1), family.alarm(skill=19, target=38)):
            b.result(body)
        b.pet(family.delta(slot=1, value=0))
        b.pet(family.delta(value=74)); b.result(family.alarm(skill=19))
        self.assertEqual(b.result()['status'], 'pending')
        self.assertFalse(b.result()['mp_observed'])
        b.pet(family.delta(value=75)); b.pet(family.delta(value=25))
        self.assertEqual(b.result()['status'], 'confirmed')

    async def test_random_failure_rejection_unknown_and_conflicting_evidence(self):
        for raw, status in ((0, 'failed'), (2, 'rejected'), (4, 'rejected'), (6, 'rejected'),
                            (9, 'rejected'), (3, 'unconfirmed'), (5, 'unconfirmed')):
            b, obj = self.fresh(); await b.cast_pet_target(obj)
            b.result(family.alarm(raw, skill=19))
            self.assertEqual(b.result()['status'], status)
            self.assertEqual(b.world['pets']['0:0']['stats'][11], 80)
            self.assertEqual(b.result()['cooldown_until'], 6000.25)
            if status == 'unconfirmed':
                with self.assertRaises(ValueError): await b.cast_pet_target(obj)
            else:
                await b.cast_pet_target(obj)
            with self.assertRaises(ValueError): await b.cast_pet_target(obj | {'request_id': 'no-retry'})
            self.assertEqual(len(b.client.zone.writer.frames), 1)
        for raw in (0, 2, 4, 6, 9):
            b, obj = self.fresh(); await b.cast_pet_target(obj)
            b.pet(family.delta(value=30)); b.result(family.alarm(raw, skill=19))
            self.assertEqual(b.result()['status'], 'unconfirmed')

    async def test_write_guard_rechecks_economic_lock_epoch_pet_and_target_identity(self):
        mutations = (
            lambda b: setattr(b, 'asset_busy', True),
            lambda b: setattr(b, 'epoch', b.epoch + 1),
            lambda b: b.pet(family.family_pet(543, level=200, variant=1, mp=80)),
            lambda b: b.pet(family.delta(value=49)),
            lambda b: b.world['entities']['4:37'].update(entry_generation=99),
            lambda b: b.latest[1].update(generation=99),
        )
        for change in mutations:
            b, obj = self.fresh(); client = b.client
            await client.zone.lock.acquire()
            pending = asyncio.create_task(b.cast_pet_target(obj)); await client.entered.wait()
            change(b); client.zone.lock.release(); await pending
            self.assertEqual(b.result()['status'], 'unconfirmed')
            self.assertFalse(client.zone.writer.frames)

    async def test_pending_blocks_economy_and_other_pet_but_cooldown_is_per_pet(self):
        b, obj = self.fresh(); await b.cast_pet_target(obj)
        for gate in (b.check_shop_idle, b.check_skill_idle):
            with self.assertRaises(ValueError): gate()
        with self.assertRaises(ValueError): await b.cast_pet_target(b.intent(1, 'other'))
        b.result(family.alarm(0, skill=19))
        await b.cast_pet_target(b.intent(1, 'other')); b.result(family.alarm(0, slot=1))
        with self.assertRaises(ValueError): await b.cast_pet_target(obj | {'request_id': 'too-soon'})
        self.assertEqual(len(b.client.zone.writer.frames), 2)

    async def test_missing_evidence_relogin_never_backfills_or_resends(self):
        for first in ('mp', 'alarm'):
            b, obj = self.fresh(); await b.cast_pet_target(obj)
            if first == 'mp': b.pet(family.delta(value=30))
            else: b.result(family.alarm(skill=19))
            client = b.client; b.relogin()
            b.pet(family.family_pet(543, level=200, mp=30)); b.result(family.alarm(skill=19))
            self.assertEqual(b.result()['status'], 'unconfirmed')
            self.assertTrue(b.result()['prior_session'])
            with self.assertRaises(ValueError): await b.cast_pet_target(obj)
            self.assertEqual(len(client.zone.writer.frames), 1)
            self.assertFalse(b.client.zone.writer.frames)

    async def test_pending_combat_and_target_replacement_cannot_supply_late_proofs(self):
        for change in (lambda b: b.pet_target_combat('4:37'), lambda b: b.pet_target_attack(0),
                       lambda b: b.world['entities']['4:37'].update(entry_generation=99)):
            b, obj = self.fresh(); await b.cast_pet_target(obj); change(b)
            b.check_pet_target_continuity(); b.result(family.alarm(skill=19)); b.pet(family.delta(value=30))
            self.assertEqual(b.result()['status'], 'unconfirmed')
            self.assertEqual(len(b.client.zone.writer.frames), 1)
        b, obj = self.fresh(); b.pet_target_attack(0)
        with self.assertRaises(ValueError): await b.cast_pet_target(obj)
        self.assertFalse(b.client.attempts)


class Pet19Integration(unittest.IsolatedAsyncioTestCase):
    asyncTearDown = integration.PetTargetIntegrationTests.asyncTearDown

    async def asyncSetUp(self):
        await integration.PetTargetIntegrationTests.asyncSetUp(self)
        await self.b.on_packet(family.family_pet(543, level=200, mp=80), 111)
        pet = self.b.world['pets']['0:0']
        self.obj.update(request_id='production-pet19', caster={k: pet[k] for k in ('slot', 'generation', 'resource', 'level')},
                        expected={'skill': 19, 'level': 7, 'mp_cost': 50})
        self.frames.clear()

    async def test_public_api_dispatch_uses_19_without_effect_or_inferred_damage(self):
        owner = deepcopy(self.b.world['player']['stats'])
        result = await self.b.api_post('/api/skill/pet-target', deepcopy(self.obj))
        self.assertEqual(result['status'], 'pending')
        for gate in (self.b.check_skill_idle, self.b.check_shop_idle, self.b.check_storage_shared_idle,
                     self.b._starter_reward_other_idle):
            with self.assertRaises(ValueError): gate()
        await self.b.on_packet(struct.pack('<BHBHH', 0x99, (4<<10)|23, 1, 19, 0xbeef), 120)
        self.assertEqual(self.b.state()['pet_target_operation']['status'], 'pending')
        owner_mp = self.b.world['player']['stats'][11]
        await self.b.on_packet(family.delta(slot=3, value=max(0, owner_mp-50)), 120.5)
        self.assertEqual(self.b.state()['pet_target_operation']['status'], 'pending')
        await self.b.on_packet(family.delta(slot=3, value=owner_mp), 120.75)
        await self.b.on_packet(family.delta(value=30), 121)
        op = self.b.state()['pet_target_operation']
        self.assertEqual((op['status'], op['skill'], op['level']), ('confirmed', 19, 7))
        monster = self.b.world['entities']['4:23']
        self.assertEqual(monster['hp'], 100)
        self.assertNotIn('pet_skill_observations', monster)
        self.assertEqual(self.b.world['player']['stats'], owner)
        await self.b.on_packet(struct.pack('<BBBHH', 0xbd, 4, 10, 0, 23), 122)
        self.assertEqual(monster['hp'], 0)
        await self.b.api_post('/api/skill/pet-target', deepcopy(self.obj))
        self.assertEqual(len(self.frames), 1)


if __name__ == '__main__': unittest.main()
