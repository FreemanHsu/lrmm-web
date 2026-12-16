"""Offline real Connection/write-lock and accepted OwnerPetSession harness.

All 67/BC/BD/99 vectors and identity bytes below are synthetic; no config,
cache, sockets, credentials, API or standalone server is required.
"""
import _paths
import asyncio
from copy import deepcopy
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from client import Connection, GameClient
from owner_pet_session import OwnerPetSession
from pet_snapshot import PetSnapshot
from pet_target_session import PetTargetSession
from pet_target_skill import pet_target_request
from test_return_scroll_session import Writer


def pet_packet(slot=0, resource=269, level=16, mp=30):
    record = bytearray(120)
    record[1] = slot
    struct.pack_into('<H', record, 2, resource)
    struct.pack_into('<H', record, 35, level)
    record[61] = 5
    struct.pack_into('<14H', record, 62, *([0] * 10 + [40, mp, 100, 100]))
    record[101] = 3
    return b'\x67' + record


def delta(slot=0, value=20, index=11):
    return struct.pack('<BBBH', 0xbd, slot, index, value)


def alarm(result=1, slot=0, target=37, skill=20):
    return struct.pack('<BHBHH', 0x99, slot << 13 | 4 << 10 | target, result, skill, 0xfabc)


class Client(GameClient):
    def __init__(self):
        self._closed = False
        self.zone = Connection(None, Writer(), 0, 'zone', lambda *a: None)
        self._self_heal_zone = self.zone
        self._self_heal_identity = b'\0' * 5
        self.character = {'name': 'Owner', 'type': 0}
        self.attempts = []
        self.entered = asyncio.Event()

    async def send_pet_target_guarded(self, slot, target, guard, skill=20):
        self.attempts.append((slot, target))
        self.entered.set()
        # Root adds this tiny bounded public wrapper in its own checkout.
        # Until then exercise the actual production private sender and lock.
        if hasattr(GameClient, 'send_pet_target_guarded'):
            return await super().send_pet_target_guarded(slot, target, guard, skill=skill)
        return await self._send_self_skill_guarded(target, guard,
            lambda monster, _identity: pet_target_request(slot, monster, skill), 'Pet-target')


class Owner(PetTargetSession, OwnerPetSession):
    def __init__(self):
        self.epoch, self.entry_generation, self.skill_rx_seq = 7, 3, 20
        self.client = Client()
        self.request_lock = asyncio.Lock()
        self.events, self.tasks = [], []
        self.inventory_intent = self.pending = self.skill_intent = None
        self.skill_cooldown_until = 10**15
        self.asset_busy = False
        self.dialog_session = SimpleNamespace(pending=None, uncertain=False)
        self.init_pet_target()
        self.init_owner_pet_session()
        self.entry()
        self.complete()

    def entry(self, name='Owner'):
        self.ready = self.loaded = False
        self.phase = 'entering'
        self.world = {'map': '114', 'player': {'name': name, 'entity_id': 12,
            'cell': [3, 4], 'hp': 40, 'max_hp': 100, 'status': 0},
            'clock': {'server_tick': 1000}, 'combat': {'target': None, 'events': []},
            'pickup_pending': {}, 'skills_snapshot_complete': False,
            'pets_snapshot_complete': False, 'skills': [{'skill': 8, 'level': 2}],
            'entities': {'4:37': {'key': '4:37', 'kind': 4, 'id': 37, 'resource': 201,
                'entry_generation': 4, 'hp': 100, 'status': 0, 'cell': [11, 4]}}}
        self.seen = set()
        self.motion_proof, self.motion_attack_tainted = True, False
        self.latest = {0: {'slot': 0, 'cell': [3, 4], 'target': [3, 4], 'position_valid': True}}
        self.pet_snapshot = PetSnapshot()
        self.reset_owner_pet_entry()
        self.pet_target_entry()
        for slot in (0, 1):
            self.pet(pet_packet(slot=slot, resource=269 if slot == 0 else 208))

    def complete(self):
        self.pet_snapshot.finish()
        self.world['pets_snapshot_complete'] = self.world['skills_snapshot_complete'] = True
        self.seen.add(0x68)
        self.ready = self.loaded = True
        self.phase = 'online'
        self.pet_target_ready()

    def check_skill_idle(self):
        self.check_pet_target_idle()
        if self.skill_intent is not None:
            raise ValueError('owner skill busy')

    def check_shop_idle(self):
        self.check_pet_target_idle()
        if self.asset_busy:
            raise ValueError('asset busy')

    def emit(self, kind, **data):
        self.events.append(dict(type=kind, epoch=self.epoch, **data))

    def task(self, coro):
        task = asyncio.create_task(coro)
        self.tasks.append(task)
        return task

    def set_phase(self, phase, **_):
        self.pet_target_phase(phase)
        self.phase = phase
        if phase != 'online':
            self.ready = False
            self.entry_generation += 1
            self.invalidate_owner_pet_context()

    def pet(self, body):
        self.skill_rx_seq += 1
        before = self.owner_pets
        self.observe_owner_pet(body, 1200.5)
        after = self.owner_pets
        if after.snapshot()['last_sequence'] == self.skill_rx_seq:
            self.observe_pet_target_owner(body, before, after)
        self.check_pet_target_continuity()
        return before, after

    def result(self, body=None):
        if body is not None:
            self.skill_rx_seq += 1
            self.observe_pet_target_alarm(body)
        return self.pet_target_operation_view()

    def relogin(self, name='Owner', replacement=True):
        self.set_phase('reconnecting')
        self.epoch += 1
        if replacement:
            self.client = Client()
        self.entry(name)
        self.complete()

    def intent(self, slot=0, request_id='pet-1'):
        row = self.world['pets'][f'0:{slot}']
        return {'epoch': self.epoch, 'request_id': request_id,
            'caster': {k: row[k] for k in ('slot', 'generation', 'resource', 'level')},
            'target': {'kind': 4, 'id': 37, 'generation': 4, 'resource': 201},
            'expected': {'skill': 20, 'level': 2, 'mp_cost': 10}}


class PetTargetSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.owners = []
        self.clock = patch('pet_target_session.now', return_value=1000.25)
        self.clock.start()
        self.fresh()

    def fresh(self):
        self.b = Owner()
        self.owners.append(self.b)
        self.obj = self.b.intent()

    async def asyncTearDown(self):
        self.clock.stop()
        tasks = [task for b in self.owners for task in b.tasks]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def submit(self, **changes):
        return await self.b.cast_pet_target(self.obj | changes)

    async def queued(self):
        client = self.b.client
        await client.zone.lock.acquire()
        task = asyncio.create_task(self.submit())
        await client.entered.wait()
        return client, client.zone.lock, task

    async def test_capabilities_strict_schema_clone_preview_cancel_zero_writes(self):
        cap = self.b.pet_target_capability_view()
        self.assertEqual([c['caster']['slot'] for c in cap['casters']], [0, 1])
        cap['casters'][0]['caster']['level'] = 0
        self.assertEqual(self.b.pet_target_capability_view()['casters'][0]['caster']['level'], 16)
        invalid = [None, {}, self.obj | {'bytes': '00'}]
        invalid += [self.obj | {k: v} for k, values in (
            ('epoch', [True, 7.0, 2**53, 6]), ('request_id', ['', 'x y', True]),
            ('caster', [self.obj['caster'] | {'slot': True}, self.obj['caster'] | {'level': 17}]),
            ('target', [self.obj['target'] | {'id': 1024}, self.obj['target'] | {'generation': True}]),
            ('expected', [{'skill': 20, 'level': 2, 'mp_cost': 10.0}])) for v in values]
        for obj in invalid:
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                await self.b.cast_pet_target(obj)
        self.assertFalse(self.b.client.attempts)
        self.assertIsNone(self.b.result())

    async def test_unique_write_dedupe_and_independent_owner_skill_state(self):
        before = deepcopy(self.b.world)
        first, second = await asyncio.gather(self.submit(), self.submit())
        self.assertEqual(first, second)
        self.assertEqual(self.b.client.attempts, [(0, 37)])
        self.assertEqual(len(self.b.client.zone.writer.frames), 1)
        self.assertEqual(first['started_ms'], 1000.25)
        self.assertEqual(first['cooldown_until'], 6000.25)
        self.assertEqual(self.b.world, before)
        self.assertIsNone(self.b.skill_intent)
        self.assertEqual(self.b.skill_cooldown_until, 10**15)
        with self.assertRaises(ValueError): self.b.check_shop_idle()
        with self.assertRaises(ValueError): await self.submit(request_id='second')
        with self.assertRaises(ValueError): await self.submit(caster=self.b.intent(1)['caster'])
        first['caster']['level'] = 1
        self.assertEqual(self.b.result()['caster']['level'], 16)

    async def test_13_bit_owner_is_not_encoded_in_monster_target(self):
        for owner in (0, 1023, 1024, 8191):
            self.fresh()
            self.b.world['player']['entity_id'] = owner
            await self.submit()
            self.assertEqual(self.b.client.attempts, [(0, 37)])
            self.assertEqual(len(self.b.client.zone.writer.frames), 1)
            self.b.pet(delta())
            self.b.result(alarm(14))
            self.assertEqual(self.b.result()['status'], 'resisted')
        for owner in (-1, 8192, True, '1024', 1024.5):
            self.fresh()
            self.b.world['player']['entity_id'] = owner
            with self.assertRaises(ValueError):
                await self.submit()
            self.assertFalse(self.b.client.zone.writer.frames)

    async def test_two_evidence_orders_and_resisted_never_project_stats(self):
        for result, expected in ((1, 'confirmed'), (14, 'resisted')):
            for first in ('mp', 'alarm'):
                self.fresh(); await self.submit()
                if first == 'mp':
                    self.b.pet(delta())
                else:
                    self.b.result(alarm(result))
                self.assertEqual(self.b.result()['status'], 'pending')
                before = deepcopy(self.b.world)
                if first == 'mp':
                    self.b.result(alarm(result))
                    self.assertEqual(self.b.world, before)
                else:
                    self.b.pet(delta())
                receipt = self.b.result()
                self.assertEqual(receipt['status'], expected)
                self.assertTrue(receipt['mp_observed'] and receipt['result_observed'])
                self.assertNotIn('value', receipt)
                self.assertEqual(self.b.world['pets']['0:0']['stats'][11], 20)
                self.b.check_shop_idle()

    async def test_failure_rejection_and_unknown_do_not_invent_mp_or_cooldown(self):
        for raw, status in ((0, 'failed'), (2, 'rejected'), (4, 'rejected'),
                            (6, 'rejected'), (9, 'rejected'), (3, 'unconfirmed')):
            self.fresh(); await self.submit(); self.b.result(alarm(raw))
            receipt = self.b._pet_target_view(self.b._pet_target_pending)
            self.assertEqual(receipt['status'], status)
            self.assertFalse(receipt['mp_observed'])
            self.assertEqual(receipt['cooldown_until'], 6000.25)
            self.assertEqual(self.b.world['pets']['0:0']['stats'][11], 30)
            self.assertEqual(self.b.client.zone.writer.aborted, status == 'unconfirmed')

    async def test_failure_after_debit_is_uncertain_not_safe_rejection(self):
        for raw in (0, 2, 4, 6, 9):
            self.fresh(); await self.submit(); self.b.pet(delta())
            self.b.result(alarm(raw))
            self.assertEqual(self.b.result()['status'], 'unconfirmed')
            self.assertTrue(self.b.result()['mp_observed'])
            self.assertTrue(self.b.client.zone.writer.aborted)

    async def test_cooldown_per_pet_and_generation_not_owner(self):
        await self.submit(); self.b.result(alarm(0))
        self.b.check_skill_idle()  # Owner cooldown is not part of this gate.
        with self.assertRaises(ValueError): await self.submit(request_id='same-pet')
        await self.b.cast_pet_target(self.b.intent(1, 'other-pet'))
        self.b.result(alarm(0, slot=1))
        self.b.pet(pet_packet())  # Same slot, a fresh actor generation.
        self.assertEqual(self.b.pet_target_capability_view()['casters'][0]['cooldown_until'], 0)
        await self.b.cast_pet_target(self.b.intent(0, 'new-generation'))
        self.assertEqual(len(self.b.client.zone.writer.frames), 3)

    async def test_cooldown_expires_at_float_deadline(self):
        await self.submit(); self.b.result(alarm(0))
        with patch('pet_target_session.now', return_value=6000.24), self.assertRaises(ValueError):
            await self.submit(request_id='early')
        with patch('pet_target_session.now', return_value=6000.25):
            await self.submit(request_id='next')
        self.assertEqual(len(self.b.client.zone.writer.frames), 2)

    async def test_queued_natural_recovery_uses_actual_write_mp_and_rx_floor(self):
        client, lock, task = await self.queued()
        self.b.pet(delta(value=35))
        self.b.result(alarm())
        self.assertFalse(self.b.result()['result_observed'])
        lock.release()
        receipt = await task
        self.assertEqual(receipt['expected']['mp'], 35)
        self.assertFalse(receipt['mp_observed'])
        self.assertEqual(len(client.zone.writer.frames), 1)
        self.b.observe_pet_target_alarm(alarm())  # Same RX as write floor.
        self.assertFalse(self.b.result()['result_observed'])
        self.b.pet(delta(value=25)); self.b.result(alarm())
        self.assertEqual(self.b.result()['status'], 'confirmed')

    async def test_natural_recovery_after_write_and_other_pet_never_supply_debit(self):
        await self.submit()
        self.b.pet(delta(value=35))
        self.b.pet(delta(slot=1, value=20))
        self.b.result(alarm(slot=1))
        self.b.result(alarm(skill=8))
        self.assertFalse(self.b.result()['mp_observed'])
        self.assertFalse(self.b.result()['result_observed'])
        self.b.pet(delta(value=25)); self.b.result(alarm())
        self.assertEqual(self.b.result()['status'], 'confirmed')

    async def test_full_bc_is_accepted_only_from_actual_reducer(self):
        await self.submit()
        stats = [0] * 10 + [40, 20, 100, 100]
        self.b.pet(struct.pack('<BB14HB', 0xbc, 0, *stats, 0))
        self.b.result(alarm())
        self.assertEqual(self.b.result()['status'], 'confirmed')
        self.fresh(); await self.submit()
        before = self.b.owner_pets
        self.b.skill_rx_seq += 1
        self.b.observe_pet_target_owner(delta(), before, before)
        self.assertEqual(self.b._pet_target_pending['pure'].public()['status'], 'unconfirmed')
        self.assertEqual(self.b.world['pets']['0:0']['stats'][11], 30)

    async def test_write_lock_rechecks_identity_position_and_shared_gates(self):
        changes = [lambda b: setattr(b, 'epoch', 8),
            lambda b: setattr(b, 'entry_generation', 4),
            lambda b: setattr(b, 'client', Client()),
            lambda b: setattr(b.client, 'zone', Client().zone),
            lambda b: setattr(b, 'world', deepcopy(b.world)),
            lambda b: setattr(b, 'owner_pet_context', tuple(list(b.owner_pet_context))),
            lambda b: b.world['player'].update(hp=0),
            lambda b: b.world['player'].update(entity_id=1036),
            lambda b: b.world['pets']['0:0'].update(level=17),
            lambda b: b.world['pets']['0:0'].update(stats_current=False),
            lambda b: b.world['entities']['4:37'].update(entry_generation=5),
            lambda b: b.world['entities']['4:37'].update(hp=0),
            lambda b: b.world['entities']['4:37'].update(cell=[12, 4]),
            lambda b: b.latest[1].update(cell=[2, 4], target=[2, 4]),
            lambda b: b.latest[0].update(target=[4, 4]),
            lambda b: b.latest[1].update(position_valid=False),
            lambda b: setattr(b, 'motion_attack_tainted', True),
            lambda b: setattr(b, 'pending', object()),
            lambda b: setattr(b, 'inventory_intent', object()),
            lambda b: setattr(b, 'skill_intent', object()),
            lambda b: setattr(b, 'asset_busy', True),
            lambda b: setattr(b.dialog_session, 'uncertain', True),
            lambda b: b.world['combat'].update(target='4:37'),
            lambda b: b.world.update(pets_snapshot_complete=False),
            lambda b: b.world.update(skills_snapshot_complete=False),
            lambda b: b.seen.clear()]
        for change in changes:
            with self.subTest(change=change):
                self.fresh(); client, lock, task = await self.queued()
                writer = client.zone.writer
                change(self.b); lock.release()
                self.assertEqual((await task)['status'], 'unconfirmed')
                self.assertFalse(writer.frames)
                if self.b.client is not client or self.b.client.zone.writer is not writer:
                    self.assertFalse(self.b.client.zone.writer.aborted)

    async def test_pet_distance_and_static_target_missing_target_are_exact(self):
        # Owner would be in range, but the actual pet is not.
        self.b.latest[1].update(cell=[2, 4], target=[2, 4])
        with self.assertRaises(ValueError): await self.submit()
        self.b.latest[1].update(cell=[3, 4], target=[3, 4])
        self.b.world['entities']['4:37']['deadline'] = 100
        with self.assertRaises(ValueError): await self.submit()
        self.b.world['entities']['4:37'].pop('deadline')
        self.b.world['player']['cell'] = [200, 200]  # Stale entry cell is irrelevant.
        await self.submit()

    async def test_lifecycle_replacement_removal_level_and_combat_invalidate(self):
        changes = [lambda b: b.pet(pet_packet()),
            lambda b: b.pet(b'\x53\0'), lambda b: b.pet(pet_packet(level=17)),
            lambda b: b.world['entities'].pop('4:37'),
            lambda b: b.world['entities']['4:37'].update(entry_generation=5),
            lambda b: b.world['combat'].update(target='4:37'),
            lambda b: b.pet_target_combat(),
            lambda b: b.pet_target_attack(0)]
        for change in changes:
            self.fresh(); await self.submit(); change(self.b)
            self.b.check_pet_target_continuity()
            receipt = self.b._pet_target_view(self.b._pet_target_pending)
            self.assertEqual(receipt['status'], 'unconfirmed')
            self.assertFalse(receipt['result_observed'])

    async def test_same_generation_target_death_can_finish_original_result(self):
        await self.submit()
        self.b.world['entities']['4:37'].update(hp=0, status=1)
        self.b.check_pet_target_continuity()
        self.b.pet(delta()); self.b.result(alarm())
        self.assertEqual(self.b.result()['status'], 'confirmed')

    async def test_attack_history_survives_stop_but_not_generation_or_fresh_entry(self):
        self.b.pet_target_attack(0)
        self.assertEqual([r['caster']['slot'] for r in self.b.pet_target_capability_view()['casters']], [1])
        self.b.world['combat']['target'] = None
        with self.assertRaises(ValueError): await self.submit()
        self.b.pet(pet_packet())
        self.assertEqual(len(self.b.pet_target_capability_view()['casters']), 2)
        self.b.pet_target_combat('1:12')
        self.assertEqual([r['caster']['slot'] for r in self.b.pet_target_capability_view()['casters']], [0])
        self.b.relogin()
        self.assertEqual(len(self.b.pet_target_capability_view()['casters']), 2)
        self.b.pet_target_combat('0:999')
        self.assertEqual(len(self.b.pet_target_capability_view()['casters']), 2)

    async def test_any_pending_combat_prevents_automatic99_and_mp_confirmation(self):
        await self.submit()
        self.b.pet_target_combat('4:37')
        old = self.b._pet_target_pending
        self.b.result(alarm())
        self.assertEqual(old['pure'].public()['status'], 'unconfirmed')
        self.assertFalse(old['pure'].public()['result_observed'])
        self.assertTrue(self.b.client.zone.writer.aborted)

    async def test_new_entry_and_relogin_never_complete_old_evidence(self):
        for replacement in (False, True):
            self.fresh(); await self.submit(); self.b.pet(delta())
            self.b.relogin(replacement=replacement)
            self.b.result(alarm()); self.b.pet(delta())
            receipt = self.b.result()
            self.assertEqual(receipt['status'], 'unconfirmed')
            self.assertTrue(receipt['prior_session'])
            self.assertFalse(receipt['result_observed'])
            self.b.check_shop_idle()
            with self.assertRaises(ValueError): await self.b.cast_pet_target(self.b.intent())
            self.b.relogin('Other')
            self.assertIsNone(self.b.result())

    async def test_timeout_missing_evidence_closes_only_owned_connection(self):
        for one in ('mp', 'alarm', 'none'):
            self.fresh(); await self.submit()
            if one == 'mp': self.b.pet(delta())
            if one == 'alarm': self.b.result(alarm())
            with patch('pet_target_session.REPLY_TIMEOUT', 0):
                await self.b._pet_target_expire(self.b._pet_target_pending)
            self.assertEqual(self.b.result()['status'], 'unconfirmed')
            self.assertTrue(self.b.client.zone.writer.aborted)
            self.assertEqual(self.b.client.attempts, [(0, 37)])
        self.fresh(); await self.submit()
        old = self.b._pet_target_pending
        self.b.client = Client()
        with patch('pet_target_session.REPLY_TIMEOUT', 0):
            await self.b._pet_target_expire(old)
        self.assertFalse(self.b.client.zone.writer.aborted)

    async def test_hung_drain_cancel_and_late_failure_preserve_once_only(self):
        async def hang(): await asyncio.Event().wait()
        self.b.client.zone.writer.drain_hook = hang
        with patch('pet_target_session.SEND_TIMEOUT', .01):
            receipt = await self.submit()
        self.assertEqual(receipt['status'], 'unconfirmed')
        self.assertEqual(len(self.b.client.zone.writer.frames), 1)
        self.fresh(); client, lock, task = await self.queued()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        lock.release()
        self.assertFalse(client.zone.writer.frames)
        self.fresh()
        async def late_error():
            self.b.pet(delta()); self.b.result(alarm())
            raise OSError('drain')
        self.b.client.zone.writer.drain_hook = late_error
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertFalse(self.b.client.zone.writer.aborted)

    async def test_old_timer_cannot_finish_new_request(self):
        await self.submit(); self.b.result(alarm(0))
        old = self.b._pet_target_pending
        await self.b.cast_pet_target(self.b.intent(1, 'second'))
        current = self.b._pet_target_pending
        with patch('pet_target_session.REPLY_TIMEOUT', 0):
            await self.b._pet_target_expire(old)
        self.assertIs(self.b._pet_target_pending, current)
        self.assertEqual(self.b.result()['status'], 'pending')


if __name__ == '__main__':
    unittest.main()
