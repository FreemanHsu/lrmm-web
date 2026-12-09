"""Offline fixed18 session: real reducers and Connection lock, synthetic identity.

No socket/config/API/SQL/process/cache activity. The harness supplies the narrow
sender callback contract; production sender/HTTP integration belongs to root.
"""
import _paths
import asyncio
from copy import deepcopy
from itertools import permutations
import json
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from client import Connection, GameClient, ProtocolError
from owner_pet_session import OwnerPetSession
from pet_positive_session import PetPositiveSession
from pet_positive_skill import pet_positive_request, pet_positive_self_request, profile
from pet_snapshot import PetSnapshot
from pet_target_session import PetTargetSession
from skill_effect_session import SkillEffectSession
from test_pet_target_session import pet_packet, delta
from test_return_scroll_session import Writer


def alarm(result=1, slot=0, owner=12, skill=18, kind=3):
    return struct.pack('<BHBHH', 0x99, slot << 13 | kind << 10 | owner, result, skill, 0xfabc)


def effect(skill=18, slot=5, action=0, owner=12, kind=3):
    return struct.pack('<BBHBBBB', 0x45, kind, owner, action, 1, skill, slot)


class Client(GameClient):
    def __init__(self):
        self._closed = False
        self.zone = Connection(None, Writer(), 0, 'zone', lambda *a: None)
        self._self_heal_zone = self.zone
        self._self_heal_identity = b'ABCDE'  # synthetic, never a real account
        self.character = {'name': 'Owner', 'type': 0}
        self.attempts = []
        self.entered = asyncio.Event()
        self.guard_probe = None

    async def send_pet_positive(self, owner_entity, caster_slot, *, guard, on_write_started):
        self.attempts.append((owner_entity, caster_slot))
        self.entered.set()
        if self.guard_probe:
            self.guard_probe(guard)
        def final_guard():
            if not guard():
                return False
            on_write_started()
            return True
        await self._send_self_skill_guarded(owner_entity, final_guard,
            lambda owner, identity: pet_positive_request(caster_slot, owner, identity), 'PetPositive')

    async def send_pet_positive_self(self, owner_entity, caster_slot, *, guard, on_write_started):
        self.attempts.append((owner_entity, caster_slot))
        self.entered.set()
        if self.guard_probe:
            self.guard_probe(guard)
        def final_guard():
            if not guard():
                return False
            on_write_started()
            return True
        await self._send_self_skill_guarded(owner_entity, final_guard,
            lambda owner, identity: pet_positive_self_request(caster_slot, owner, identity), 'PetPositiveSelf')


class Owner(PetPositiveSession, PetTargetSession, OwnerPetSession, SkillEffectSession):
    def __init__(self):
        self.epoch, self.entry_generation, self.skill_rx_seq = 7, 3, 20
        self.client = Client()
        self.request_lock = asyncio.Lock()
        self.events, self.tasks = [], []
        self.inventory_intent = self.pending = self.skill_intent = None
        self.skill_requests = {}
        self.skill_cooldown_until = 10**15
        self.asset_busy = False
        self.config_allowed = True
        self.dialog_session = SimpleNamespace(pending=None, uncertain=False)
        self.init_pet_target()
        self.init_owner_pet_session()
        self.init_skill_effects()
        self.init_pet_positive()
        self.entry()
        self.complete()

    def _pet_positive_profile(self, caster):
        return profile(caster) if self.config_allowed else None

    def entry(self, name='Owner'):
        self.ready = self.loaded = False
        self.phase = 'entering'
        self.world = {'map': '114', 'player': {'name': name, 'entity_id': 12,
            'cell': [3, 4], 'hp': 40, 'max_hp': 100, 'status': 0,
            'stats': [0] * 10 + [40, 30, 100, 100], 'effects': []},
            'clock': {'server_tick': 1000}, 'combat': {'target': None, 'events': []},
            'pickup_pending': {}, 'skills_snapshot_complete': False,
            'pets_snapshot_complete': False, 'skills': [{'skill': 8, 'level': 2}], 'entities': {}}
        self.seen = set()
        self.motion_proof, self.motion_attack_tainted = True, False
        self.latest = {0: {'slot': 0, 'cell': [3, 4], 'target': [3, 4], 'position_valid': True}}
        self.pet_snapshot = PetSnapshot()
        self.reset_owner_pet_entry()
        self.reset_skill_effect_entry()
        self.pet_target_entry()
        self.pet_positive_entry()
        for slot in range(3):
            self.pet(pet_packet(slot=slot, resource=278, level=35, mp=40))

    def complete(self):
        self.pet_snapshot.finish()
        self.world['pets_snapshot_complete'] = self.world['skills_snapshot_complete'] = True
        self.seen.add(0x68)
        self.ready = self.loaded = True
        self.phase = 'online'
        self.pet_target_ready()
        self.pet_positive_ready()

    def check_skill_idle(self):
        self.check_pet_target_idle()
        self.check_pet_positive_idle()
        if self.skill_intent is not None:
            raise ValueError('owner skill busy')

    def check_shop_idle(self):
        self.check_pet_target_idle()
        self.check_pet_positive_idle()
        if self.asset_busy:
            raise ValueError('asset busy')

    def emit(self, kind, **data):
        self.events.append(dict(type=kind, epoch=self.epoch, **data))

    def task(self, coro):
        task = asyncio.create_task(coro)
        self.tasks.append(task)
        return task

    def set_phase(self, phase, **_):
        self.pet_positive_phase(phase)
        self.pet_target_phase(phase)
        self.phase = phase
        if phase != 'online':
            self.ready = False
            self.entry_generation += 1
            self.invalidate_owner_pet_context()
            self.invalidate_skill_effects()

    def pet(self, body):
        self.skill_rx_seq += 1
        before = self.owner_pets
        self.observe_owner_pet(body, 1200.5)
        after = self.owner_pets
        if after.snapshot()['last_sequence'] == self.skill_rx_seq:
            self.observe_pet_target_owner(body, before, after)
            self.observe_pet_positive_owner(body, before, after)
        self.check_pet_positive_continuity()
        return before, after

    def result(self, body=None):
        if body is not None:
            self.skill_rx_seq += 1
            self.observe_pet_positive_alarm(body)
        return self.pet_positive_operation_view()

    def effect(self, body=None):
        self.skill_rx_seq += 1
        self.observe_skill_effect_state(effect() if body is None else body)
        self.observe_pet_positive_effect(effect() if body is None else body)
        self.check_pet_positive_continuity()

    def relogin(self, name='Owner'):
        self.set_phase('reconnecting')
        self.epoch += 1
        self.client = Client()
        self.entry(name)
        self.complete()

    def intent(self, slot=0, request_id='positive-1'):
        row = self.world['pets'][f'0:{slot}']
        return {'epoch': self.epoch, 'request_id': request_id,
            'caster': {k: row[k] for k in ('slot', 'generation', 'resource', 'level')},
            'target': {'kind': 3, 'id': 12, 'entry_generation': self.entry_generation},
            'expected': {'skill': 18, 'level': 3, 'mp_cost': 16}}


class PetPositiveSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.owners = []
        self.clock = patch('pet_positive_session.now', return_value=1000.25)
        self.clock.start()
        self.fresh()

    def fresh(self):
        self.b = Owner()
        self.owners.append(self.b)
        self.obj = self.b.intent()

    async def asyncTearDown(self):
        tasks = [task for owner in self.owners for task in owner.tasks]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self.clock.stop()

    async def submit(self, **changes):
        return await self.b.cast_pet_positive(self.obj | changes)

    async def queued(self):
        client = self.b.client
        await client.zone.lock.acquire()
        task = asyncio.create_task(self.submit())
        await client.entered.wait()
        return client, client.zone.lock, task

    async def test_configuration_provider_is_independent_and_fail_closed(self):
        self.assertIsNone(PetPositiveSession._pet_positive_profile(self.b, self.obj['caster']))
        self.assertEqual(len(self.b.pet_positive_capability_view()['casters']), 3)
        for value in (None, {}, profile(self.obj['caster']) | {'mp_cost': 15},
                      profile(self.obj['caster']) | {'effect': True}):
            with patch.object(self.b, '_pet_positive_profile', return_value=value):
                self.assertEqual(self.b.pet_positive_capability_view(), {'casters': [], 'self_casters': [], 'other_pet_casters': []})
                with self.assertRaises(ValueError): await self.submit()
        self.assertEqual(self.b.client.attempts, [])

    async def test_strict_request_and_current_owner_boundaries(self):
        invalid = [None, {}, self.obj | {'identity': 'synthetic'}]
        invalid += [self.obj | {key: value} for key, values in (
            ('epoch', [True, 7.0, 6]), ('request_id', ['', 'x y', True]),
            ('caster', [self.obj['caster'] | {'slot': True}, self.obj['caster'] | {'resource': 543},
                        self.obj['caster'] | {'level': 36}, self.obj['caster'] | {'identity': 'x'}]),
            ('target', [self.obj['target'] | {'id': 1024}, self.obj['target'] | {'id': 11},
                        self.obj['target'] | {'entry_generation': True}, self.obj['target'] | {'kind': 0}]),
            ('expected', [{'skill': 18, 'level': 3, 'mp_cost': 16.0}])) for value in values]
        for obj in invalid:
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                await self.b.cast_pet_positive(obj)
        self.assertFalse(self.b.client.attempts)
        self.assertIsNone(self.b.result())

    async def test_six_orders_all_caster_slots_and_authoritative_only_world(self):
        for slot in range(3):
            for order in permutations(('mp', 'alarm', 'effect')):
                with self.subTest(slot=slot, order=order):
                    self.fresh()
                    before = deepcopy(self.b.world)
                    await self.b.cast_pet_positive(self.b.intent(slot))
                    self.assertEqual(self.b.world, before)
                    for kind in order:
                        if kind == 'mp': self.b.pet(delta(slot=slot, value=24))
                        elif kind == 'alarm': self.b.result(alarm(slot=slot))
                        else: self.b.effect()
                    receipt = self.b.result()
                    self.assertEqual(receipt['status'], 'confirmed')
                    self.assertTrue(all(receipt[k] for k in ('mp_observed', 'result_observed', 'effect_observed')))
                    self.assertEqual(self.b.world['pets'][f'0:{slot}']['stats'][11], 24)
                    self.assertEqual(self.b.world['player']['stats'], before['player']['stats'])
                    self.assertEqual(self.b.world['skill_effects']['effects'], [{'skill': 18, 'effect': 5}])
                    self.assertEqual(len(self.b.client.zone.writer.frames), 1)

    async def test_unique_write_deduplication_shared_gates_and_public_clones(self):
        first, second = await asyncio.gather(self.submit(), self.submit())
        self.assertEqual(first, second)
        self.assertEqual(len(self.b.client.zone.writer.frames), 1)
        self.assertEqual(first['write_started_ms'], 1000.25)
        with self.assertRaises(ValueError): self.b.check_shop_idle()
        with self.assertRaises(ValueError): await self.submit(request_id='different')
        with self.assertRaises(ValueError): await self.submit(caster=self.b.intent(1)['caster'])
        first['caster']['level'] = 0
        self.assertEqual(self.b.result()['caster']['level'], 35)
        public = json.dumps([self.b.result(), self.b.pet_positive_capability_view(),
                             [e for e in self.b.events if e['type'].startswith('pet_positive_')]])
        for secret in ('ABCDE', 'identity', 'record_hex', 'raw_hash', 'fabc', '98'):
            self.assertNotIn(secret, public)
        self.assertEqual(self.b.skill_cooldown_until, 10**15)
        self.assertIsNone(self.b.skill_intent)
        self.b.result(alarm(0))
        self.b.check_skill_idle()
        self.assertEqual((await self.submit())['status'], 'failed')
        self.assertEqual(len(self.b.client.zone.writer.frames), 1)

    async def test_other_skill_request_id_collision(self):
        for attribute in ('_pet_target_requests', 'skill_requests'):
            self.fresh()
            getattr(self.b, attribute)[self.obj['request_id']] = {}
            with self.assertRaises(ValueError): await self.submit()
            self.assertEqual(self.b.client.attempts, [])

    async def test_foreign_stale_and_early_observations_never_supply_evidence(self):
        client, lock, task = await self.queued()
        self.b.result(alarm())
        self.b.pet(delta(value=45))
        self.assertFalse(self.b.result()['result_observed'])
        lock.release()
        receipt = await task
        self.assertEqual(receipt['expected']['mp'], 45)
        self.b.observe_pet_positive_alarm(alarm())  # write-floor duplicate
        self.b.result(alarm(slot=1)); self.b.result(alarm(owner=13))
        self.b.result(alarm(skill=19)); self.b.result(alarm(kind=4))
        self.b.effect(effect(owner=13)); self.b.effect(effect(kind=4))
        self.b.pet(delta(slot=1, value=24))
        self.assertFalse(any(self.b.result()[key] for key in ('mp_observed', 'result_observed', 'effect_observed')))
        self.b.effect(); self.b.result(alarm()); self.b.pet(delta(value=29))
        self.assertEqual(self.b.result()['status'], 'confirmed')

    async def test_duplicate_or_older_channels_cannot_backfill_or_poison(self):
        await self.submit()
        self.b.result(alarm(owner=13))  # advances shared accepted RX watermark
        seq = self.b.skill_rx_seq
        before = self.b.result()
        for stale in (seq, seq - 1):
            self.b.skill_rx_seq = stale
            self.b.observe_pet_positive_alarm(alarm())
            self.b.observe_pet_positive_effect(effect())  # no reduction, stale
            self.b.observe_pet_positive_owner(delta(value=24), self.b.owner_pets, self.b.owner_pets)
            self.assertEqual(self.b.result(), before)
        self.b.skill_rx_seq = seq
        self.b.effect(); self.b.result(alarm()); self.b.pet(delta(value=24))
        self.assertEqual(self.b.result()['status'], 'confirmed')

    async def test_initial_occupied_effect_and_incomplete_snapshots_fail_closed(self):
        for change in (lambda b: b.effect(effect(skill=18)),
                       lambda b: b.effect(effect(skill=7)),
                       lambda b: b.invalidate_skill_effects(),
                       lambda b: b.world['player'].update(stats=[]),
                       lambda b: b.world['pets']['0:0'].update(variant=1),
                       lambda b: b.world['pets']['0:0'].update(stats_current=False)):
            self.fresh(); change(self.b)
            with self.assertRaises(ValueError): await self.submit()
            self.assertEqual(self.b.client.attempts, [])
            self.assertEqual(self.b._pet_target_cooldowns, {})

    async def test_effect_end_by_slot_and_late_mp_never_reopens(self):
        await self.submit()
        self.b.effect(); self.b.result(alarm())
        self.b.effect(effect(skill=7, action=1))
        self.assertEqual(self.b.world['skill_effects']['effects'], [])
        self.assertTrue(self.b.result()['effect_observed'])
        self.b.pet(delta(value=24))
        self.assertEqual(self.b.result()['status'], 'confirmed')
        self.assertEqual(self.b.world['skill_effects']['effects'], [])
        before = self.b.result()
        self.b.pet_positive_combat('0:12')
        self.b.effect(effect(skill=7))
        self.assertEqual(self.b.result(), before)

    async def test_result_classification_and_contradictions(self):
        for result, expected in ((0, 'failed'), (2, 'rejected'), (4, 'rejected'),
                                 (6, 'rejected'), (9, 'rejected'), (3, 'unconfirmed')):
            self.fresh(); await self.submit(); self.b.result(alarm(result))
            self.assertEqual(self.b.result()['status'], expected)
            self.assertEqual(self.b.result()['cooldown_until'], 6000.25)
        for result in (0, 2, 4, 6, 9, 14):
            self.fresh(); await self.submit(); self.b.effect(); self.b.result(alarm(result))
            self.assertEqual(self.b.result()['status'], 'unconfirmed')
        for order in ('mp', 'alarm'):
            self.fresh(); await self.submit()
            if order == 'mp': self.b.pet(delta(value=24))
            self.b.result(alarm(14))
            if order == 'alarm': self.b.pet(delta(value=24))
            self.assertEqual(self.b.result()['status'], 'resisted')
            self.assertFalse(self.b.result()['effect_observed'])

    async def test_conflicting_effect_and_mp_or_maximum_lose_attribution(self):
        for change in (lambda b: b.effect(effect(skill=7)),
                       lambda b: b.pet(delta(value=30)),
                       lambda b: b.pet(delta(index=13, value=101))):
            self.fresh(); await self.submit(); change(self.b)
            self.assertEqual(self.b.result()['status'], 'unconfirmed')
            self.assertTrue(self.b.client.zone.writer.aborted)
        self.fresh(); await self.submit()
        self.b.pet(delta(value=24)); self.b.pet(delta(value=8))
        self.assertEqual(self.b.result()['status'], 'unconfirmed')

    async def test_real_bc_and_forged_reducers(self):
        await self.submit()
        self.b.pet(struct.pack('<BB14HB', 0xbc, 0, *([0] * 10 + [40, 24, 100, 100]), 0))
        self.b.result(alarm()); self.b.effect()
        self.assertEqual(self.b.result()['status'], 'confirmed')
        self.fresh(); await self.submit()
        self.b.skill_rx_seq += 1
        self.b.observe_pet_positive_owner(delta(value=24), self.b.owner_pets, self.b.owner_pets)
        self.assertEqual(self.b.result()['status'], 'unconfirmed')
        self.fresh(); await self.submit()
        self.b.skill_rx_seq += 1
        self.b.observe_pet_positive_effect(effect())  # no authority applied
        self.assertEqual(self.b.result()['status'], 'unconfirmed')

    async def test_queued_invalidation_rechecks_all_preimages_and_zero_cd(self):
        changes = [lambda b: setattr(b, 'epoch', 8),
            lambda b: setattr(b, 'entry_generation', 4),
            lambda b: setattr(b, 'client', Client()),
            lambda b: setattr(b.client, 'zone', Client().zone),
            lambda b: setattr(b, 'world', deepcopy(b.world)),
            lambda b: setattr(b, 'owner_pet_context', tuple(list(b.owner_pet_context))),
            lambda b: b.world['player'].update(hp=0),
            lambda b: b.world['player'].update(entity_id=1024),
            lambda b: b.world['pets']['0:0'].update(level=36),
            lambda b: b.world['pets']['0:0'].update(variant=1),
            lambda b: b.world['pets']['0:0'].update(stats_current=False),
            lambda b: b.latest[1].update(cell=[20, 4], target=[20, 4]),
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
            lambda b: b.seen.clear(),
            lambda b: setattr(b, 'config_allowed', False),
            lambda b: b.effect(),
            lambda b: b.invalidate_skill_effects(),
            lambda b: b.pet(delta(value=15)),
            lambda b: b.pet(delta(index=13, value=101))]
        for change in changes:
            self.fresh(); client, lock, task = await self.queued()
            change(self.b)
            lock.release()
            receipt = await task
            self.assertEqual(receipt['status'], 'unconfirmed')
            self.assertIsNone(receipt['write_started_ms'])
            self.assertEqual(receipt['cooldown_until'], 0)
            self.assertEqual(client.zone.writer.frames, [])
            self.assertEqual(self.b._pet_target_cooldowns, {})

    async def test_guard_is_pure_and_actual_write_time_drives_cd(self):
        def probe(guard):
            self.assertTrue(guard()); self.assertTrue(guard())
            receipt = self.b.result()
            self.assertIsNone(receipt['write_started_ms'])
            self.assertEqual(receipt['cooldown_until'], 0)
        self.b.client.guard_probe = probe
        client, lock, task = await self.queued()
        self.b.pet(delta(value=47))
        with patch('pet_positive_session.now', return_value=2500.5):
            lock.release()
            receipt = await task
        self.assertEqual(receipt['started_ms'], 1000.25)
        self.assertEqual(receipt['write_started_ms'], 2500.5)
        self.assertEqual(receipt['cooldown_until'], 7500.5)
        self.assertEqual(receipt['expected']['mp'], 47)
        self.assertEqual(len(client.zone.writer.frames), 1)

    async def test_shared_cooldown_attack_history_and_generation(self):
        key = self.b._pet_target_cd_key(self.obj['caster'])
        self.b._pet_target_cooldowns[key] = 2000
        with self.assertRaises(ValueError): await self.submit()
        self.b._pet_target_cooldowns.clear()
        await self.submit(); self.b.result(alarm(0))
        self.assertEqual(self.b._pet_target_cooldowns[key], 6000.25)
        with self.assertRaises(ValueError): await self.submit(request_id='cooling')
        await self.b.cast_pet_positive(self.b.intent(1, 'other-pet'))
        self.b.result(alarm(0, slot=1))
        self.b.pet(pet_packet(resource=278, level=35, mp=40))
        self.assertNotEqual(self.b.intent()['caster']['generation'], self.obj['caster']['generation'])
        await self.b.cast_pet_positive(self.b.intent(0, 'new-pet'))
        self.b.result(alarm(0))
        self.b.pet_target_attack(2)
        with self.assertRaises(ValueError): await self.b.cast_pet_positive(self.b.intent(2, 'fighting'))

    async def test_pending_generation_change_and_combat_seal_once(self):
        for change in (lambda b: b.pet(pet_packet(resource=278, level=35, mp=40)),
                       lambda b: b.pet_positive_combat('4:37'),
                       lambda b: b.pet_target_attack(0)):
            self.fresh(); await self.submit(); change(self.b)
            self.b.check_pet_positive_continuity()
            self.assertEqual(self.b.result()['status'], 'unconfirmed')
            self.assertTrue(self.b.client.zone.writer.aborted)
            before = self.b.result()
            self.b.check_pet_positive_continuity()
            self.assertEqual(self.b.result(), before)

    async def test_reply_timeout_prior_recovery_and_no_resend(self):
        await self.submit()
        with patch('pet_positive_session.REPLY_TIMEOUT', 0):
            await self.b._pet_positive_expire(self.b._pet_positive_pending)
        self.assertEqual(self.b.result()['status'], 'unconfirmed')
        self.assertTrue(self.b.result()['prior_session'])
        old = self.b.client
        self.b.relogin()
        self.b.check_shop_idle()
        self.assertTrue(self.b.result()['prior_session'])
        self.b.effect(); self.b.result(alarm()); self.b.pet(delta(value=24))
        self.assertEqual(self.b.result()['status'], 'unconfirmed')
        with self.assertRaises(ValueError): await self.submit()
        self.assertEqual(len(old.zone.writer.frames), 1)
        self.assertEqual(self.b.client.zone.writer.frames, [])
        self.b.relogin('Other')
        self.assertIsNone(self.b.result())

    async def test_send_timeout_and_cancel_never_retry(self):
        client, lock, task = await self.queued()
        task.cancel(); lock.release()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertEqual(self.b.result()['status'], 'unconfirmed')
        self.assertEqual(client.zone.writer.frames, [])
        self.fresh()
        async def blocked_drain():
            await asyncio.Event().wait()
        self.b.client.zone.writer.drain_hook = blocked_drain
        with patch('pet_positive_session.SEND_TIMEOUT', 0.01):
            receipt = await self.submit()
        self.assertEqual(receipt['status'], 'unconfirmed')
        self.assertEqual(receipt['cooldown_until'], 6000.25)
        self.assertEqual(len(self.b.client.zone.writer.frames), 1)

    async def test_missing_callback_or_transport_failure_is_uncertain(self):
        async def missing_callback(*args, **kwargs):
            return None
        self.b.client.send_pet_positive = missing_callback
        receipt = await self.submit()
        self.assertEqual(receipt['status'], 'unconfirmed')
        self.assertIsNone(receipt['write_started_ms'])
        self.fresh()
        def fail_write(_frame):
            raise OSError('synthetic transport failure')
        self.b.client.zone.writer.write = fail_write
        receipt = await self.submit()
        self.assertEqual(receipt['status'], 'unconfirmed')
        self.assertEqual(receipt['cooldown_until'], 6000.25)


if __name__ == '__main__':
    unittest.main()
