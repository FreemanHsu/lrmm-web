"""T1470 production reducer + real Connection, synthetic writer/identity only.

The host adapter wires only the contract's not-yet-integrated hooks and sender.
No live account, HTTP server, game socket or fabricated skill receipt.
"""
import _paths
import asyncio
from copy import copy, deepcopy
import struct
import unittest
from unittest.mock import patch

from client import GameClient
import standalone
import test_standalone
import test_pet_summon_session as fixture
from test_owner_pet_session import packet as raw_packet, delta
from owner_pet_positive_intent import PROFILE, owner_pet_positive_request
from owner_pet_positive_session import OwnerPetPositiveSession


def packet(**kwargs):
    # Original generic codec fixture leaves level0; this feature requires
    # an explicitly synthetic living level200 target, not relaxed validation.
    body = bytearray(raw_packet(**kwargs))
    struct.pack_into('<H', body, 1 + 35, 200)
    return bytes(body)

WIRED = issubclass(standalone.StandaloneBridge, OwnerPetPositiveSession)
Base = (standalone.StandaloneBridge if WIRED else
        type('OwnerPositiveTestBase', (OwnerPetPositiveSession, standalone.StandaloneBridge), {}))


class PositiveBridge(Base):
    def _owner_pet_positive_profile(self):
        return deepcopy(PROFILE)

    def _owner_pet_positive_profiles(self):
        # This fixture represents the legacy host that supplies one provider.
        # The real Standalone plural provider is verified in integration tests.
        return OwnerPetPositiveSession._owner_pet_positive_profiles(self)

    def observe_owner_pet(self, body, timestamp):
        before, context = self.owner_pets, self.owner_pet_context
        result = super().observe_owner_pet(body, timestamp)
        after = self.owner_pets
        if (not WIRED and after is not before and context is self.owner_pet_context
                and self._owner_pet_current() and after.snapshot()['last_sequence'] == self.skill_rx_seq):
            self.observe_owner_pet_positive_owner(body, before, after)
        return result

    async def on_packet(self, body, timestamp):
        await super().on_packet(body, timestamp)
        if not WIRED and self.world:
            self.check_owner_pet_positive_continuity()


class OwnerPetPositiveSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(test_standalone, 'StandaloneBridge', PositiveBridge):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        rows = b''.join(struct.pack('<BBH4x', *row) for row in ((1, 1, 4), (2, 7, 60), (6, 5, 70)))
        await self.receive(b'\x4a\x03' + rows)
        player = self.b.world['player']
        player['stats'][10:14] = [90, 90, 100, 100]
        player.update(hp=90, max_hp=100, status=0)
        for slot in range(3):
            await self.receive(packet(storage=0, slot=slot))
        self.obj = self.intent(2)
        self.frames.clear()
        self.aborted = False
        self.b.client._self_heal_identity = b'FAKE!'
        self.b.client._self_heal_zone = self.b.client.zone

        async def send(entity, slot, guard, on_write_started=None):
            await GameClient._send_self_skill_guarded(self.b.client, entity, guard,
                lambda value, identity: owner_pet_positive_request(value, slot, identity),
                'Synthetic owner positive', on_write_started=on_write_started)
        self.b.client.send_owner_pet_positive_guarded = send

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def receive(self, body):
        await self.b.on_packet(body, 200 + self.b.skill_rx_seq)

    def intent(self, slot, rid='owner-positive'):
        pet = self.b.world['pets'][f'0:{slot}']
        return dict(epoch=self.b.epoch, request_id=rid,
            expected=dict(skill=2, level=7, mp=self.b.world['player']['stats'][11]),
            target=dict(kind=slot, id=self.b.world['player']['entity_id'],
                entry_generation=self.b.entry_generation, generation=pet['generation'],
                resource=pet['resource'], level=pet['level']))

    async def submit(self):
        return await self.b.cast_owner_pet_positive(self.obj)

    def result(self):
        return deepcopy(self.b.world['skill_operation'])

    async def mp(self, value):
        await self.receive(delta(active=3, index=11, value=value))

    async def alarm(self, result=1, slot=None, skill=2, caster=3):
        slot = self.obj['target']['kind'] if slot is None else slot
        entity = self.obj['target']['id']
        await self.receive(struct.pack('<BHBHH', 0x99, (caster << 13) | (slot << 10) | entity,
                                       result, skill, 0xbeef))

    async def queued(self):
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.submit())
        for _ in range(40):
            if self.b.skill_intent is not None:
                break
            await asyncio.sleep(0)
        self.assertIsNotNone(self.b.skill_intent)
        return lock, task

    async def test_both_orders_all_slots_no_pet_ack_or_local_debit(self):
        for slot in range(3):
            for reverse in (False, True):
                self.b.world['player']['stats'][11] = 90
                self.b.skill_cooldown_until = 0
                self.obj = self.intent(slot, f'slot-{slot}-{reverse}')
                before = deepcopy(self.b.world['pets']), deepcopy(self.b.world['player'])
                self.assertEqual((await self.submit())['status'], 'pending')
                self.assertEqual((self.b.world['pets'], self.b.world['player']), before)
                for fn in ((self.alarm, lambda: self.mp(30)) if reverse else (lambda: self.mp(30), self.alarm)):
                    await fn()
                result = self.result()
                self.assertEqual(result['status'], 'result_observed')
                self.assertTrue(result['mp_observed'] and result['result_observed'])
                self.assertFalse(result['effect_observed'])
                self.assertEqual(await self.submit(), result)
                self.b.check_skill_idle()
        self.assertEqual(len(self.frames), 6)
        self.assertFalse(self.aborted)

    async def test_owner_and_other_pet_natural_updates_are_not_acks(self):
        await self.submit()
        await self.receive(delta(active=3, index=10, value=91))
        await self.mp(95)
        for slot in range(3):
            await self.receive(delta(active=slot, index=10, value=111))
            await self.receive(delta(active=slot, index=11, value=112))
        self.assertEqual(self.result()['status'], 'pending')
        self.assertFalse(self.result()['mp_observed'])
        await self.mp(35)
        await self.alarm()
        self.assertEqual(self.result()['status'], 'result_observed')

    async def test_wrong_reply_and_empty45_cannot_complete(self):
        await self.submit()
        await self.alarm(slot=0)
        await self.alarm(skill=1)
        await self.alarm(caster=0)
        entity = self.obj['target']['id']
        await self.receive(struct.pack('<BBHBB', 0x45, 3, entity, 0, 0))
        await self.mp(30)
        self.assertEqual(self.result()['status'], 'pending')
        self.assertFalse(self.result()['result_observed'])
        await self.alarm()
        self.assertEqual(self.result()['status'], 'result_observed')

    async def test_queued_replacement_zero_write_and_no_cooldown(self):
        lock, task = await self.queued()
        self.assertEqual(self.b.skill_cooldown_until, 0)
        await self.receive(packet(storage=0, slot=2))
        lock.release()
        result = await task
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(len(self.frames), 0)
        self.assertEqual(self.b.skill_cooldown_until, 0)

    async def test_queued_mp_change_zero_write(self):
        lock, task = await self.queued()
        await self.mp(91)
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertFalse(self.frames)
        self.assertEqual(self.b.skill_cooldown_until, 0)

    async def test_private_socket_replacement_before_write_never_aborts_new_zone(self):
        lock, task = await self.queued()
        original = self.b.client.zone
        self.b.client.zone = object()
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertFalse(self.frames)
        self.assertFalse(self.aborted)
        self.b.client.zone = original

    async def test_actual_write_cd_and_reply_during_drain(self):
        async def drain():
            operation = self.b._opp_active()
            self.assertTrue(operation['write_started'])
            self.assertEqual(self.b.skill_cooldown_until, operation['started_ms'] + 4500)
            await self.mp(30)
            await self.alarm()
        self.drain_hook = drain
        self.assertEqual((await self.submit())['status'], 'result_observed')
        self.assertEqual(len(self.frames), 1)
        self.assertFalse(self.aborted)

    async def test_target_mp_decrease_conflicts_not_consumption(self):
        await self.submit()
        await self.receive(delta(active=2, index=11, value=100))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertFalse(self.result()['mp_observed'])
        self.assertTrue(self.aborted)
        with self.assertRaises(ValueError):
            self.b.check_skill_idle()

    async def test_owner_hp_decrease_and_nonvital_changes_stop(self):
        await self.submit()
        await self.receive(delta(active=3, index=10, value=89))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_full_bc_replay_preserves_nonvitals_and_synergy(self):
        await self.submit()
        pet = self.b.world['pets']['0:1']
        stats = pet['stats'][:]
        stats[10] += 1
        await self.receive(struct.pack('<BB14HB', 0xbc, 1, *stats, pet['synergy']))
        self.assertEqual(self.result()['status'], 'pending')
        await self.receive(struct.pack('<BB14HB', 0xbc, 1, *stats, pet['synergy'] - 1))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_cross_caches_and_capacity_checked_after_request_lock(self):
        for cache in (self.b.skill_requests, self.b._pet_target_requests, self.b._pet_positive_requests):
            await self.b.request_lock.acquire()
            task = asyncio.create_task(self.submit())
            await asyncio.sleep(0)
            cache[self.obj['request_id']] = {'kind': 'other'}
            self.b.request_lock.release()
            with self.assertRaises(ValueError):
                await task
            cache.clear()
        await self.b.request_lock.acquire()
        task = asyncio.create_task(self.submit())
        await asyncio.sleep(0)
        self.b.skill_requests.update({str(i): {} for i in range(256)})
        self.b.request_lock.release()
        with self.assertRaises(ValueError):
            await task
        self.assertFalse(self.frames)

    async def test_wrong_target_profile_position_rejected_without_reservation(self):
        original = deepcopy(self.obj)
        for key in ('id', 'entry_generation', 'generation', 'resource', 'level'):
            self.obj = deepcopy(original)
            self.obj['target'][key] += 1
            with self.assertRaises(ValueError):
                await self.submit()
        self.obj = original
        with patch.object(self.b, '_owner_pet_positive_profile', return_value=None):
            with self.assertRaises(ValueError):
                await self.submit()
        self.b.latest[3]['position_requires_resync'] = True
        with self.assertRaises(ValueError):
            await self.submit()
        self.assertFalse(self.frames)
        self.assertIsNone(self.b.skill_intent)

    async def test_unconfirmed_timeout_and_new_entry_history_never_upgrade_or_abort(self):
        await self.submit()
        await self.mp(30)
        timer = self.timers.pop()
        self.b.entry_generation += 1
        self.b.reset_skill_entry()
        frozen = self.result()
        self.assertEqual(frozen['status'], 'unconfirmed')
        self.assertTrue(frozen['prior_session'])
        with patch('owner_pet_positive_session.REPLY_TIMEOUT', 0):
            await timer
        await self.alarm()
        self.assertEqual(self.result(), frozen)
        self.assertFalse(self.aborted)

    async def test_old_owner_shared_lock_and_cached_kind_rejects(self):
        await self.submit()
        with self.assertRaises(ValueError):
            self.b.check_skill_idle()
        old = dict(epoch=self.b.epoch, request_id=self.obj['request_id'], expected={'skill': 6, 'level': 5})
        with self.assertRaises(ValueError):
            await self.b.cast_self_heal(old)
        with self.assertRaises(ValueError):
            await self.b.cast_self_effect(dict(epoch=self.b.epoch, request_id=self.obj['request_id'],
                                               expected={'skill':2,'level':7,'mp':90}))
        self.assertEqual(len(self.frames), 1)

    async def test_full_before_after_mismatch_rejected(self):
        await self.submit()
        before = self.b.owner_pets
        body = delta(active=1, index=10, value=111)
        after = copy(before)
        self.b.skill_rx_seq += 1
        after.apply(body, self.b.epoch, self.b.skill_rx_seq)
        # Call with an unapplied/foreign after image: may not become evidence.
        self.b.observe_owner_pet_positive_owner(body, before, after)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_send_error_after_write_retains_cd_and_only_own_recovery(self):
        async def drain():
            raise OSError('synthetic transport failure')
        self.drain_hook = drain
        result = await self.submit()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.skill_cooldown_until, result['started_ms'] + 4500)
        self.assertTrue(self.aborted)

    async def test_late_drain_failure_does_not_downgrade_result(self):
        async def drain():
            await self.mp(30)
            await self.alarm()
            raise OSError('synthetic late failure')
        self.drain_hook = drain
        self.assertEqual((await self.submit())['status'], 'result_observed')
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_missing_reply_expires_once_and_retains_uncertain_history(self):
        await self.submit()
        await self.mp(30)
        timer = self.timers.pop()
        with patch('owner_pet_positive_session.REPLY_TIMEOUT', 0):
            await timer
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b._owner_pet_positive_history['status'], 'unconfirmed')
        with self.assertRaises(ValueError):
            self.b.check_skill_idle()
