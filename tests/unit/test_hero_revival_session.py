"""Offline dead-return lifecycle; real Connection write guard, no login/socket."""
import _paths
import asyncio
from copy import deepcopy
import json
import struct
import unittest
from unittest.mock import patch

from client import Connection, GameClient
from hero_revival_session import HeroRevivalSession


class Writer:
    def __init__(self):
        self.frames = []
        self.aborted = False
        self.transport = self
        self.drain_hook = None

    def write(self, frame):
        self.frames.append(frame)

    async def drain(self):
        if self.drain_hook:
            await self.drain_hook()

    def abort(self):
        self.aborted = True


class Client(GameClient):
    def __init__(self):
        self._closed = False
        self.zone = Connection(None, Writer(), 0, 'zone', lambda *a: None)
        self.attempts = []
        self.entered = asyncio.Event()

    async def send_guarded(self, payload, guard):
        self.attempts.append(payload)
        self.entered.set()
        await super().send_guarded(payload, guard)


def world(name='Owner', map_id='057', full=False):
    stats = [0]*14
    stats[10:14] = [100 if full else 0, 20 if full else 0, 100, 20]
    return {'map': map_id, 'player': {'name': name, 'entity_id': 12, 'cell': [3, 4],
            'stats': stats, 'hp': stats[10], 'max_hp': 100},
            'combat': {'target': '4:5'}, 'pets_snapshot_complete': True,
            'skills_snapshot_complete': True}


def state_packet(status=1, entity=12, kind=3):
    return bytes([0x6e])+struct.pack('<H', kind << 13 | entity)+bytes([status, 8, 9])+bytes(5)


class Owner(HeroRevivalSession):
    def __init__(self):
        self.epoch = 7
        self.entry_generation = 3
        self.client = Client()
        self.world = world()
        self.ready = self.loaded = True
        self.phase = 'online'
        self.pending = object()
        self.asset_busy = False
        self.request_lock = asyncio.Lock()
        self.events, self.tasks = [], []
        self.init_hero_revival()
        self.hero_revival_entry()

    def emit(self, kind, **data):
        self.events.append({'type': kind, 'epoch': self.epoch, **deepcopy(data)})

    def task(self, coro):
        task = asyncio.create_task(coro)
        self.tasks.append(task)
        return task

    def _hero_revival_other_idle(self):
        if self.asset_busy:
            raise ValueError('Asset result pending')

    def set_phase(self, phase, **data):
        self.hero_revival_phase(phase)
        self.phase = phase
        if phase != 'online':
            self.ready = False
            self.entry_generation += 1
        self.publish_hero_revival()

    def death(self, status=1, entity=12, kind=3):
        if entity == 12 and kind == 3:
            self.world['player']['status'] = status
        return self.observe_hero_death(state_packet(status, entity, kind))

    def transition(self, opcode=0xb0):
        self.hero_revival_transition(opcode)
        if self.phase != 'transitioning':
            self.epoch += 1
            self.world = None
            self.loaded = False
            self.set_phase('transitioning')

    def entry(self, name='Owner', map_id='057', full=True):
        self.world = world(name, map_id, full)
        self.hero_revival_entry()

    def complete(self):
        self.ready = self.loaded = True
        self.phase = 'online'
        self.hero_revival_ready()

    def relogin(self, name='Owner'):
        self.set_phase('reconnecting')
        self.epoch += 1
        self.client = Client()
        self.entry(name=name)
        self.complete()


class HeroRevivalTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.b = Owner()
        self.b.death()
        self.obj = {'epoch': 7, 'request_id': 'revival-1', 'death_revision': 1}

    async def asyncTearDown(self):
        for task in self.b.tasks:
            task.cancel()
        await asyncio.gather(*self.b.tasks, return_exceptions=True)

    async def submit(self, **changes):
        return await self.b.revive_hero(self.obj | changes)

    async def queued(self):
        client = self.b.client
        await client.zone.lock.acquire()
        task = asyncio.create_task(self.submit())
        await client.entered.wait()
        return client, client.zone.lock, task

    def result(self):
        return self.b.hero_revival_snapshot()['operation']

    def test_only_own_online_death_edge_not_hp_zero(self):
        b = Owner()
        self.assertFalse(b.hero_revival_snapshot()['eligible'])
        for entity, kind in ((13, 3), (12, 0), (12, 4)):
            self.assertFalse(b.death(entity=entity, kind=kind))
        self.assertEqual(b._hero_death_revision, 0)
        b.set_phase('reconnecting')
        self.assertFalse(b.death())
        b.hero_revival_entry(); b.complete(); b.death()
        self.assertEqual(b._hero_death_revision, 1)
        b.death(); b.death()
        self.assertEqual(b._hero_death_revision, 1)
        b.death(0); b.death()
        self.assertEqual(b._hero_death_revision, 2)
        self.assertIsNone(b.pending)
        self.assertIsNone(b.world['combat']['target'])

    def test_bad_packet_cannot_create_revision(self):
        for body in (b'', state_packet()[:-1], state_packet()+b'\0', bytearray(state_packet())):
            self.assertFalse(self.b.observe_hero_death(body))
        self.assertEqual(self.b._hero_death_revision, 1)

    async def test_schema_epoch_revision_and_types_reject_without_write(self):
        invalid = [None, [], {}, self.obj | {'target': '057'}]
        invalid += [self.obj | {field: value} for field, values in (
            ('epoch', [True, 7.0, 6, -1, 2**53]),
            ('death_revision', [True, 1.0, 0, 2, -1, 2**53]),
            ('request_id', ['', None, True, 'x y', 'x'*81, 'a!', '复活'])) for value in values]
        for obj in invalid:
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                await self.b.revive_hero(obj)
        self.assertFalse(self.b.client.attempts)

    async def test_incomplete_dead_state_waits_for_real_mp_zero(self):
        player = self.b.world['player']
        player['stats'][11] = 5
        self.b.death()
        self.assertEqual(player['stats'][11], 5)
        with self.assertRaises(ValueError): await self.submit()
        player['stats'][11] = 0
        self.b.publish_hero_revival()
        self.assertTrue(self.b.hero_revival_snapshot()['eligible'])
        await self.submit()
        self.assertEqual(self.b.client.attempts, [b'\xc0'])

    async def test_alive_incomplete_or_special_map_rejected(self):
        original = deepcopy(self.b.world)
        mutations = [lambda: self.b.world['player'].update(status=0),
            lambda: self.b.world['player'].update(hp=1),
            lambda: self.b.world.update(pets_snapshot_complete=False),
            lambda: self.b.world.update(skills_snapshot_complete=False),
            lambda: self.b.world['player']['stats'].__setitem__(10, 1),
            lambda: self.b.world['player']['stats'].__setitem__(11, True),
            lambda: self.b.world.update(map='101'), lambda: self.b.world.update(map='102')]
        for mutate in mutations:
            mutate()
            with self.assertRaises(ValueError): await self.submit()
            self.b.world.clear(); self.b.world.update(deepcopy(original))
        self.assertFalse(self.b.client.attempts)

    async def test_snapshot_and_cancel_zero_send_then_immediate_manual_request(self):
        for _ in range(5):
            snapshot = self.b.hero_revival_snapshot()
            self.b.publish_hero_revival()
        self.assertTrue(snapshot['eligible'])
        self.assertFalse(self.b.client.attempts)
        result = await self.submit()  # No 30-second local gate.
        self.assertEqual(result, {'kind': 'hero_revive', 'request_id': 'revival-1',
            'epoch': 7, 'character': 'Owner', 'status': 'pending',
            'from': {'map': '057', 'entity': 12, 'cell': [8, 9]}, 'to': None})
        result['from']['cell'][0] = 255
        self.assertEqual(self.result()['from']['cell'], [8, 9])
        self.assertEqual(self.b.events[-1]['state'], self.b.hero_revival_snapshot())

    async def test_same_and_different_id_concurrency_single_write(self):
        first, second = await asyncio.gather(self.submit(), self.submit())
        self.assertEqual(first, second)
        self.assertEqual(len(self.b.client.zone.writer.frames), 1)
        with self.assertRaises(ValueError): await self.submit(request_id='other')
        self.b.death(0); self.b.death()
        with self.assertRaises(ValueError): await self.submit(death_revision=2)
        with self.assertRaises(ValueError): await self.submit(request_id='new-but-old-revision')
        await self.submit(request_id='next-death', death_revision=2)
        self.assertEqual(self.b.client.attempts, [b'\xc0', b'\xc0'])

    async def test_queued_shared_lock_revalidates_epoch(self):
        await self.b.request_lock.acquire()
        task = asyncio.create_task(self.submit())
        await asyncio.sleep(0)
        self.b.epoch += 1
        self.b.request_lock.release()
        with self.assertRaises(ValueError): await task
        self.assertFalse(self.b.client.attempts)

    async def test_real_socket_lock_rechecks_every_context_coordinate(self):
        changes = [lambda b: setattr(b, 'epoch', 8),
            lambda b: setattr(b, 'world', deepcopy(b.world)),
            lambda b: setattr(b, 'entry_generation', 4),
            lambda b: setattr(b, 'client', Client()),
            lambda b: setattr(b.client, 'zone', Client().zone),
            lambda b: setattr(b, '_hero_death_revision', 2),
            lambda b: b.death(0), lambda b: setattr(b, 'asset_busy', True)]
        for change in changes:
            with self.subTest(change=change):
                self.b = Owner(); self.b.death()
                client, lock, task = await self.queued()
                writer = client.zone.writer
                change(self.b)
                lock.release()
                result = await task
                self.assertEqual(result['status'], 'unconfirmed')
                self.assertFalse(writer.frames)
                if self.b.client is not client:
                    self.assertFalse(self.b.client.zone.writer.aborted)

    async def test_asset_pending_blocks_but_dead_movement_is_not_alive_gate(self):
        self.b.asset_busy = True
        with self.assertRaises(ValueError): await self.submit()
        self.b.asset_busy = False
        self.b.pending = object()  # A local plan must not stand in for an asset intent.
        self.b.world['combat']['target'] = '4:1'
        await self.submit()
        self.assertEqual(len(self.b.client.zone.writer.frames), 1)

    async def test_b0_same_map_and_cross_zone_require_complete_new_entry(self):
        for change_zone in (False, True):
            with self.subTest(change_zone=change_zone):
                await self.submit()
                self.b.transition()
                self.assertEqual(self.result()['status'], 'transitioning')
                self.assertEqual(self.b.events[-1]['state']['death_revision'], 1)
                if change_zone:
                    self.b.transition(0xb1)
                    self.b.client.zone = Client().zone
                self.b.entry()
                self.assertEqual(self.result()['status'], 'transitioning')
                self.b.hero_revival_ready()  # Parsed 66 alone is insufficient.
                self.assertEqual(self.result()['status'], 'transitioning')
                self.b.complete()
                self.assertEqual(self.result()['status'], 'confirmed')
                self.assertEqual(self.result()['to'], {'epoch': 8, 'map': '057',
                    'cell': [3, 4], 'hp': 100, 'max_hp': 100, 'mp': 20, 'max_mp': 20})
                await self.asyncTearDown()
                self.b = Owner(); self.b.death()

    async def test_b1_alone_or_unsolicited66_never_confirms(self):
        for opcode in (0xb1, None):
            await self.submit()
            if opcode is not None: self.b.transition(opcode)
            else:
                self.b.epoch += 1; self.b.set_phase('transitioning')
            self.b.entry(); self.b.complete()
            self.assertEqual(self.result()['status'], 'unconfirmed')
            await self.asyncTearDown()
            self.b = Owner(); self.b.death()

    async def test_b0_before_locked_write_is_not_request_evidence(self):
        client, lock, task = await self.queued()
        self.b.transition(); self.b.entry(); self.b.complete()
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertFalse(client.zone.writer.frames)

    async def test_hp_mp_or_6e_zero_updates_do_not_acknowledge(self):
        await self.submit()
        self.b.world['player'].update(hp=100)
        self.b.world['player']['stats'][10:14] = [100, 20, 100, 20]
        self.b.hero_revival_ready()
        self.assertEqual(self.result()['status'], 'pending')
        self.b.death(0)
        self.assertEqual(self.result()['status'], 'unconfirmed')

    async def test_new_entry_not_full_hp_mp_or_different_name_never_confirms(self):
        for field in ('hp', 'mp', 'name'):
            await self.submit(); self.b.transition(); self.b.entry()
            if field == 'hp': self.b.world['player']['stats'][10] = 99
            elif field == 'mp': self.b.world['player']['stats'][11] = 19
            else: self.b.world['player']['name'] = 'Other'
            self.b.complete()
            self.assertEqual(self.b._hero_revival['result']['status'], 'unconfirmed')
            if field == 'name': self.assertIsNone(self.result())
            await self.asyncTearDown()
            self.b = Owner(); self.b.death()

    async def test_relogin_self_revives_but_old_request_stays_unconfirmed(self):
        await self.submit()
        old = self.b.client
        self.b.relogin()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.result()['prior_session'])
        self.assertIsNone(self.result()['to'])
        self.assertFalse(self.b.client.attempts)
        self.assertEqual(old.attempts, [b'\xc0'])
        self.b.relogin('Other')
        self.assertIsNone(self.result())

    async def test_timeout_resyncs_once_and_timer_cannot_touch_new_operation(self):
        with patch('hero_revival_session.REPLY_TIMEOUT', 0):
            await self.submit()
            operation = self.b._hero_revival
            await asyncio.gather(*self.b.tasks)
            self.assertEqual(self.result()['status'], 'unconfirmed')
            self.assertTrue(self.b.client.zone.writer.aborted)
            self.b.relogin(); self.b.world['player']['stats'][10:12] = [0, 0]
            self.b.death()
            with patch('hero_revival_session.REPLY_TIMEOUT', 15):
                await self.submit(epoch=self.b.epoch, death_revision=2, request_id='new')
                await asyncio.sleep(0)
            new = self.b._hero_revival
            await self.b._hero_expire(operation)
            self.assertIs(self.b._hero_revival, new)
            self.assertEqual(new['result']['status'], 'pending')
            self.assertFalse(self.b.client.zone.writer.aborted)

    async def test_timeout_during_b0_handoff_recovers_current_zone_only(self):
        await self.submit(); self.b.transition()
        old_writer = self.b.client.zone.writer
        self.b.client.zone = Client().zone
        with patch('hero_revival_session.REPLY_TIMEOUT', 0):
            await self.b._hero_expire(self.b._hero_revival)
        self.assertEqual(self.b._hero_revival['result']['status'], 'unconfirmed')
        self.assertFalse(old_writer.aborted)
        self.assertTrue(self.b.client.zone.writer.aborted)
        self.b.relogin()
        self.assertEqual(self.result()['status'], 'unconfirmed')

    async def test_cancellation_of_queued_send_records_uncertainty_without_write(self):
        client, lock, task = await self.queued()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        lock.release()
        self.assertFalse(client.zone.writer.frames)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(client.zone.writer.aborted)

    async def test_late_send_failure_and_success_cannot_mutate_new_client(self):
        for failure in (False, True):
            old = self.b.client
            async def drain():
                self.b.relogin()
                if failure: raise OSError('old drain failure')
            old.zone.writer.drain_hook = drain
            result = await self.submit()
            self.assertEqual(result['epoch'], 7)
            self.assertEqual(result['status'], 'unconfirmed')
            self.assertFalse(self.b.client.zone.writer.aborted)
            self.assertTrue(self.b.ready)
            self.assertFalse(self.b.client.attempts)
            self.b = Owner(); self.b.death()

    async def test_late_send_return_cannot_downgrade_confirmed_new_entry(self):
        async def drain():
            self.b.transition(); self.b.entry(); self.b.complete()
        self.b.client.zone.writer.drain_hook = drain
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertFalse(self.b.tasks)


class ProductionHeroRevivalTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        import test_standalone
        await test_standalone.SessionTests.asyncSetUp(self)
        self.b.world = None; self.b.ready = self.b.loaded = False
        self.b.client.characters = []
        fixture = json.loads((_paths.ROOT/'tests/fixtures/transition-entry-fixture.json').read_text())
        self.packets = [bytes.fromhex(p) for p in fixture['entry_packets']]
        self.b.set_phase('entering')
        for packet in self.packets:
            await self.b.on_packet(packet, 1)
        self.sent.clear()

    async def asyncTearDown(self):
        import test_standalone
        await test_standalone.SessionTests.asyncTearDown(self)

    async def dead(self):
        player = self.b.world['player']
        self.b.pending = {'slots': [0]}
        self.b.world['combat']['target'] = '4:1'
        await self.b.on_packet(state_packet(entity=player['entity_id']), 2)
        await self.b.on_packet(b'\xbd\x03\x0b\0\0', 3)
        return {'epoch': self.b.epoch, 'request_id': 'production-revive',
                'death_revision': self.b.hero_revival_snapshot()['death_revision']}

    async def test_real_api_reducer_and_full_barrier_same_map(self):
        obj = await self.dead()
        self.assertTrue(self.b.state()['hero_revival']['eligible'])
        self.assertIsNone(self.b.pending)
        self.assertIsNone(self.b.world['combat']['target'])
        self.assertEqual(self.b.world['player']['cell'], [8, 9])
        self.assertEqual(self.b.world['player']['stats'][10], 0)
        result = await self.b.api_post('/api/player/revive', obj)
        self.assertEqual(result['status'], 'pending')
        self.assertEqual(self.sent, [b'\xc0'])
        with self.assertRaises(ValueError): self.b.check_shop_idle()
        await self.b.on_packet(b'\xb0', 4)
        for packet in self.packets[:-1]:
            await self.b.on_packet(packet, 5)
            self.assertEqual(self.b._hero_revival['result']['status'], 'transitioning')
        # Archived fixture already carries full authoritative 66 vitals.
        await self.b.on_packet(self.packets[-1], 5)
        result = self.b.state()['hero_revival']['operation']
        self.assertEqual(result['status'], 'confirmed')
        self.assertEqual(result['from']['map'], result['to']['map'])
        self.assertEqual(self.sent, [b'\xc0', b'\x69'])

    async def test_other_entity_or_early_mp_not_eligible_and_no_auto_c0(self):
        player = self.b.world['player']
        await self.b.on_packet(state_packet(entity=(player['entity_id']+1) % 8192), 2)
        self.assertFalse(self.b.hero_revival_snapshot()['eligible'])
        player['stats'][11] = 5
        await self.b.on_packet(state_packet(entity=player['entity_id']), 3)
        self.assertFalse(self.b.hero_revival_snapshot()['eligible'])
        await self.b.on_packet(b'\xbd\x03\x0b\0\0', 4)
        self.assertTrue(self.b.events[-1]['state']['eligible'])
        self.assertFalse(self.sent)


if __name__ == '__main__':
    unittest.main()
