"""T1501 two fixed profiles through real Standalone MRO and Connection.

Only the absent public sender keyword wiring is adapted to the actual private
GameClient sender and real pure codec; no receipt/world/reducer replacement.
"""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch
import test_owner_pet_positive_session as old
from owner_pet_positive_intent import PROFILE, SHIELD_PROFILE, owner_pet_positive_request
from owner_pet_positive_session import OwnerPetPositiveSession
from client import GameClient


class OwnerPetShieldSessionTests(unittest.IsolatedAsyncioTestCase):
    asyncTearDown = old.OwnerPetPositiveSessionTests.asyncTearDown
    receive = old.OwnerPetPositiveSessionTests.receive
    intent = old.OwnerPetPositiveSessionTests.intent
    submit = old.OwnerPetPositiveSessionTests.submit
    result = old.OwnerPetPositiveSessionTests.result
    mp = old.OwnerPetPositiveSessionTests.mp
    alarm = old.OwnerPetPositiveSessionTests.alarm
    queued = old.OwnerPetPositiveSessionTests.queued

    async def asyncSetUp(self):
        await old.OwnerPetPositiveSessionTests.asyncSetUp(self)
        self.assertTrue(old.WIRED, 'Exercise the actual production MRO')
        self.b._owner_pet_positive_profiles = lambda: deepcopy([PROFILE, SHIELD_PROFILE])
        await self.skills(5)
        self.obj = self.shield()
        self.sender_options = []

        async def send(entity, slot, guard, on_write_started=None, **options):
            self.sender_options.append(deepcopy(options))
            await GameClient._send_self_skill_guarded(self.b.client, entity, guard,
                lambda value, identity: owner_pet_positive_request(value, slot, identity, **options),
                'Synthetic two-profile sender', on_write_started=on_write_started)
        self.b.client.send_owner_pet_positive_guarded = send

    async def skills(self, level):
        rows = ((1, 1, 4), (2, 7, 60), (6, 5, 70), (7, level, 50))
        await self.receive(b'\x4a\x04' + b''.join(struct.pack('<BBH4x', *row) for row in rows))

    def shield(self, rid='shield', slot=0):
        obj = self.intent(slot, rid)
        obj['expected'].update(skill=7, level=5)
        return obj

    async def test_provider_closed_order_unique_values_and_legacy_single(self):
        self.assertEqual(self.b.owner_pet_positive_capability_view(), PROFILE)
        self.assertEqual(OwnerPetPositiveSession._owner_pet_positive_profiles(self.b), [PROFILE])
        for values in (None, {}, (), [PROFILE]*2, [SHIELD_PROFILE, PROFILE],
                       [dict(SHIELD_PROFILE, skill=True)], [dict(SHIELD_PROFILE, mp_cost=50.0)],
                       [dict(SHIELD_PROFILE, extra=0)], [PROFILE, SHIELD_PROFILE, PROFILE]):
            with patch.object(self.b, '_owner_pet_positive_profiles', return_value=values):
                self.assertEqual(self.b.owner_pet_positive_capabilities_view(), [])
                with self.assertRaises(ValueError):
                    await self.submit()
        for values in ([], [PROFILE], [SHIELD_PROFILE], [PROFILE, SHIELD_PROFILE]):
            with patch.object(self.b, '_owner_pet_positive_profiles', return_value=values):
                self.assertEqual(self.b.owner_pet_positive_capabilities_view(), values)
        public = self.b.owner_pet_positive_capabilities_view()
        public[1]['mp_cost'] = 1
        self.assertEqual(self.b.owner_pet_positive_capabilities_view()[1]['mp_cost'], 50)
        self.assertFalse(self.frames)

    async def test_shield_both_orders_exact_cost_cd_and_sender_keywords(self):
        for reverse in (False, True):
            self.b.skill_cooldown_until = 0
            await self.mp(90)
            self.obj = self.shield(f'shield-{reverse}')
            before = deepcopy(self.b.world['pets']), deepcopy(self.b.world['player'])
            async def drain():
                op = self.b._opp_active()
                self.assertEqual(op['frozen']['profile'], SHIELD_PROFILE)
                self.assertEqual(self.b.skill_cooldown_until, op['started_ms'] + 7000)
                self.assertEqual((self.b.world['pets'], self.b.world['player']), before)
                for fn in ((lambda:self.alarm(skill=7),lambda:self.mp(40)) if reverse else
                           (lambda:self.mp(40),lambda:self.alarm(skill=7))):
                    await fn()
            self.drain_hook = drain
            result = await self.submit()
            self.assertEqual((result['skill'],result['level'],result['expected']['cost'],result['status']),
                             (7,5,50,'result_observed'))
            self.assertFalse(result['effect_observed'])
        self.assertEqual(self.sender_options, [dict(skill=7,level=5)]*2)
        self.assertEqual(len(self.frames), 2)
        self.assertFalse(self.aborted)

    async def test_other_skill99_cannot_supply_shield_reply(self):
        await self.submit()
        await self.alarm(skill=2)
        await self.mp(40)
        self.assertEqual(self.result()['status'], 'pending')
        self.assertFalse(self.result()['result_observed'])
        await self.alarm(skill=7)
        self.assertEqual(self.result()['status'], 'result_observed')

    async def test_old_cost_is_conflict_for_shield_without_success(self):
        await self.submit()
        await self.mp(30)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertFalse(self.result()['mp_observed'])
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_shared_cd_both_directions_and_legacy_sender_shape(self):
        for shield_first in (False, True):
            self.b.skill_cooldown_until = 0
            await self.mp(90)
            rid = 'pair-' + str(shield_first)
            self.obj = self.shield(rid) if shield_first else self.intent(0, rid)
            await self.submit()
            await self.mp(40 if shield_first else 30)
            await self.alarm(skill=7 if shield_first else 2)
            await self.mp(95)  # Real owner reducer natural rise, no local MP debit.
            self.obj = self.intent(0, rid+'-other') if shield_first else self.shield(rid+'-other')
            before = len(self.frames)
            with self.assertRaisesRegex(ValueError, '冷却'):
                await self.submit()
            self.assertEqual(len(self.frames), before)
        self.assertEqual(self.sender_options, [{}, dict(skill=7,level=5)])

    async def test_same_id_cross_skill_pending_completed_and_history_rejected(self):
        await self.submit()
        original = deepcopy(self.obj)
        self.obj['expected'].update(skill=2, level=7)
        with self.assertRaises(ValueError):
            await self.submit()
        self.obj = original
        await self.mp(40); await self.alarm(skill=7)
        self.assertEqual(await self.submit(), self.result())
        await self.mp(90)
        self.b.entry_generation += 1
        self.b.reset_skill_entry()
        self.b.last_skill_operation = {'kind':'other','request_id':'other'}
        self.obj = self.intent(0, original['request_id'])
        # History check is under the real request lock even after entry cache reset.
        await self.b.request_lock.acquire()
        task = asyncio.create_task(self.submit()); await asyncio.sleep(0)
        self.assertFalse(task.done()); self.b.request_lock.release()
        with self.assertRaisesRegex(ValueError, '历史'):
            await task
        self.assertEqual(len(self.frames), 1)

    async def test_queued_provider_revocation_zero_write_no_cd(self):
        lock, task = await self.queued()
        with patch.object(self.b, '_owner_pet_positive_profiles', return_value=[PROFILE]):
            lock.release()
            result = await task
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(self.b.skill_cooldown_until, 0)
        self.assertFalse(self.frames)

    async def test_wrong_and_queued_changed_learned_level_zero_write(self):
        await self.skills(4)
        with self.assertRaises(ValueError):
            await self.submit()
        await self.skills(5)
        lock, task = await self.queued()
        await self.skills(4)
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertFalse(self.frames)
        self.assertEqual(self.b.skill_cooldown_until, 0)

    async def test_profile_mutation_after_write_conflicts_no_reinterpretation(self):
        await self.submit()
        with patch.object(self.b, '_owner_pet_positive_profiles', return_value=[PROFILE,dict(SHIELD_PROFILE,mp_cost=60)]):
            await self.alarm(skill=7)
        result = self.result()
        self.assertEqual(result['status'], 'conflict')
        self.assertEqual(result['expected']['cost'], 50)
        self.assertEqual(self.b.skill_cooldown_until, result['started_ms']+7000)
        self.assertTrue(self.aborted)


if __name__ == '__main__':
    unittest.main()
