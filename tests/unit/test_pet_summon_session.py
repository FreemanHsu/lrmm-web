"""T205 offline production dispatcher/lifecycle with real Connection write lock.

Historical 66/sections plus synthetic ordinary pet/control packets. Only the
writer and map files are mocked; no network, account access, or game assets.
"""
import _paths
import asyncio
import copy
import json
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from client import Connection, GameClient
from standalone import REQUIRED
import test_standalone
from test_owner_pet_session import packet, conversion, stats, delta


class PetSummonSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await test_standalone.SessionTests.asyncSetUp(self)
        self.timers = []
        self.b.task = self.timers.append
        self.frames = []
        self.drain_hook = None

        async def drain():
            if self.drain_hook:
                await self.drain_hook()

        writer = SimpleNamespace(write=self.frames.append, drain=drain,
                                 transport=SimpleNamespace(abort=lambda: setattr(self, 'aborted', True)))
        zone = Connection(None, writer, 0, 'zone', lambda *args: None)
        self.b.client = SimpleNamespace(zone=zone, _closed=False, characters=[], character={'pets': []})
        self.b.client.send_guarded = lambda payload, guard: GameClient.send_guarded(self.b.client, payload, guard)
        self.b.world = None
        self.b.latest = {}
        self.b.loaded = False
        self.b.set_phase('entering')
        fixture = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
        bodies = [bytes.fromhex(body) for body in fixture['entry_packets']]
        from entry import map_entry
        selected = map_entry(next(body for body in bodies if body[0] == 0x66), 0)['player']
        self.b.client.character.update(slot=0, name=selected['name'], type=selected['type'])
        for body in bodies:
            if body[0] == 0x67:
                continue
            if body[0] == 0x68:
                await self.b.on_packet(packet(slot=19), 100)
            await self.b.on_packet(body, 100)
        self.assertTrue(self.b.ready)
        self.frames.clear()
        self.obj = dict(epoch=self.b.epoch, request_id='summon', pocket_slot=19, active_slot=2,
                        expected_source=copy.deepcopy(self.b.world['pets']['1:19']), expected_target=None)

    async def asyncTearDown(self):
        for timer in self.timers:
            timer.close()
        await test_standalone.SessionTests.asyncTearDown(self)

    async def summon(self, obj=None):
        return await self.b.api_post('/api/pets/summon', self.obj if obj is None else obj)

    def status(self):
        return self.b.world['pet_operation']['status']

    async def converted(self):
        await self.b.on_packet(conversion(0x8f, pocket=19), 101)

    async def confirmed(self):
        await self.converted()
        await self.b.on_packet(stats(), 102)

    async def test_real_entry_dual_evidence_and_repeat_after_source_disappears(self):
        self.assertEqual((await self.summon())['status'], 'pending')
        self.assertEqual(len(self.frames), 1)
        await self.converted()
        self.assertEqual(self.status(), 'pending')
        self.assertNotIn('1:19', self.b.world['pets'])
        self.assertEqual(self.b.latest[3]['generation'], self.b.world['pets']['0:2']['generation'])
        await self.b.on_packet(delta(), 102)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(stats(), 103)
        self.assertEqual(self.status(), 'confirmed')
        self.assertEqual((await self.summon())['status'], 'confirmed')
        changed = copy.deepcopy(self.obj)
        changed['expected_source']['generation'] = True
        with self.assertRaises(ValueError):
            await self.summon(changed)
        self.assertEqual(len(self.frames), 1)
        self.assertIsNone(self.b.inventory_intent)

    async def test_actual_synthesis_zero_hp_source_waits_for_full_server_result(self):
        fixture = json.loads((_paths.ROOT / 'tests/fixtures/synthesis-269-success.json').read_text())
        await self.b.on_packet(bytes.fromhex(fixture['result_packets'][2]), 101)
        source = copy.deepcopy(self.b.world['pets']['1:0'])
        unchanged = copy.deepcopy(self.b.world['pets']['1:19'])
        self.assertEqual((source['resource'], source['variant'], source['hp'], source['equipment_slots']), (269, 0, 0, 1))
        self.obj.update(pocket_slot=0, expected_source=source)
        self.assertEqual((await self.summon())['status'], 'pending')
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.world['pets']['1:0'], source)
        # Constructed confirmation; this test does not claim real8F/BC for269.
        await self.b.on_packet(struct.pack('<BBBI', 0x8f, 0, 2, 0), 102)
        self.assertEqual(self.status(), 'pending')
        view = self.b.world['pets']['0:2']
        await self.b.on_packet(struct.pack('<BB14HB', 0xbc, 2, *view['stats'], view['synergy']), 103)
        self.assertEqual(self.status(), 'confirmed')
        self.assertEqual(self.b.world['pets']['0:2']['hp'], 0)
        self.assertEqual(self.b.world['pets']['1:19'], unchanged)
        await self.summon()
        self.assertEqual(len(self.frames), 1)

    async def test_notice90_has_no_owner_event_but_is_attributed_after_write(self):
        await self.summon()
        start = len(self.b.events)
        await self.b.on_packet(b'\x90\x13', 101)
        events = list(self.b.events)[start:]
        self.assertEqual([e['type'] for e in events], ['pet_notice', 'pet_operation'])
        self.assertEqual(self.status(), 'rejected')
        await self.converted()
        self.assertIn('0:2', self.b.world['pets'])
        self.assertEqual(self.status(), 'rejected')
        self.assertTrue(self.aborted)

    async def test_unrelated_notice_raw67_and_remote_state_do_not_confirm(self):
        await self.summon()
        await self.b.on_packet(b'\x90\x12', 101)
        await self.b.on_packet(packet(slot=18), 102)
        await self.b.on_packet(struct.pack('<BHB7B', 0x6e, 123, 1, *([0] * 7)), 103)
        self.assertEqual(self.status(), 'pending')
        await self.confirmed()
        self.assertEqual(self.status(), 'confirmed')

    async def test_owner_state_applies_then_unconfirmed_without_pure6e(self):
        await self.summon()
        await self.converted()
        identity = (2 << 13) | self.b.world['player']['entity_id']
        await self.b.on_packet(struct.pack('<BHB7B', 0x6e, identity, 1, *([0] * 7)), 103)
        self.assertEqual(self.b.world['pets']['0:2']['hp'], 0)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_schema_full_source_strict_types_and_no_write(self):
        changes = [{'epoch': True}, {'epoch': -1}, {'epoch': 2 ** 53}, {'pocket_slot': 19.0},
                   {'active_slot': False}, {'expected_target': {}}, {'extra': 1},
                   {'expected_source': {'generation': 1}}]
        for key in ('generation', 'slot', 'projection_revision', 'hp'):
            for value in (True, float(self.obj['expected_source'][key])):
                row = copy.deepcopy(self.obj['expected_source'])
                row[key] = value
                changes.append({'expected_source': row})
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.summon({**self.obj, **change})
        for field in self.obj:
            with self.subTest(missing=field), self.assertRaises(ValueError):
                await self.summon({k: v for k, v in self.obj.items() if k != field})
        self.assertEqual(self.frames, [])
        self.assertLess(len(json.dumps(self.obj).encode()), 4096)

    async def test_barriers_and_reverse_busy_all_reject_without_write(self):
        for section in REQUIRED:
            self.b.seen.remove(section)
            with self.assertRaises(ValueError):
                await self.summon()
            self.b.seen.add(section)
        for field in ('ready', 'loaded'):
            setattr(self.b, field, False)
            with self.assertRaises(ValueError):
                await self.summon()
            setattr(self.b, field, True)
        cases = [(self.b, 'inventory_intent', object()), (self.b, 'skill_intent', object()),
                 (self.b, 'shop_purchase_intent', object()), (self.b, 'pending', {}),
                 (self.b.dialog_session, 'pending', {}), (self.b.dialog_session, 'uncertain', True),
                 (self.b.shop_session, 'pending', {}), (self.b.shop_session, 'uncertain', True)]
        for owner, name, value in cases:
            old = getattr(owner, name)
            setattr(owner, name, value)
            with self.subTest(name=name), self.assertRaises(ValueError):
                await self.summon()
            setattr(owner, name, old)
        for container, key, value in [(self.b.world, 'pickup_pending', {'1': {}}),
                                      (self.b.world['combat'], 'target', '4:1'),
                                      (self.b.world['player'], 'hp', 0),
                                      (self.b.world, 'pets_snapshot_complete', False),
                                      (self.b.world, 'skills_snapshot_complete', False)]:
            old = container[key]
            container[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                await self.summon()
            container[key] = old
        self.assertEqual(self.frames, [])

    async def test_pending_blocks_shared_action_entrypoints(self):
        # Same synthetic 6A fixture as FireballSessionTests; derive the
        # required identity through the real dispatcher before arming busy.
        await self.b.on_packet(struct.pack('<BHHBBB H5xHHB', 0x6a,
            (4 << 13) | (27 << 3), (89 << 5) | 5, 0,
            *self.b.latest[0]['cell'], 5, 100, 100, 0), 101)
        target = self.b.world['entities']['4:27']
        attack = dict(target='4:27', expected_target={k: target[k]
                      for k in ('resource', 'entry_generation')})
        await self.summon()
        item = dict(slot=1, item=3704, count=3, option=0, option_level=0,
                    duration=0, synergy=0, synergy_level=0)
        calls = [('/api/shop/open', {'request_id': 'shop', 'npc_key': '5:7', 'expected_resource': 66}), ('/api/move', {'targets': [[10, 10]]}),
                 ('/api/attack', attack), ('/api/stop', {}), ('/api/pickup', {}),
                 ('/api/core/pickup', {}), ('/api/inventory/move', {}),
                 ('/api/inventory/use-hp', {}), ('/api/npc/open', {}),
                 ('/api/npc/select', {}), ('/api/skill/self-heal', {'request_id': 'heal', 'expected': {'skill': 6, 'level': 5}}), ('/api/resync', {}),
                 ('/api/shop/buy-one', {'request_id': 'buy', 'npc_key': '5:7', 'expected_resource': 66,
                  'revision': 1, 'slot': 0, 'expected': {'kind': 2, 'resource': 806, 'base_price': 100,
                                                     'tax_ratio': 100, 'quantity': 1, 'total': 100}}),
                 ('/api/inventory/transfer', {'request_id': 'transfer', 'source_slot': 1,
                  'target_slot': 79, 'count': 1, 'expected_source': item, 'expected_target': None})]
        for path, obj in calls:
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, '召唤'):
                await self.b.api_post(path, {'epoch': self.b.epoch, **obj})
        self.b.world['map'] = '057'
        self.b.world['entities']['5:7'] = {'kind': 5, 'resource': 283, 'key': '5:7'}
        with self.assertRaisesRegex(ValueError, '召唤'):
            await self.b.api_post('/api/teleporter', {'epoch': self.b.epoch})
        self.assertEqual(len(self.frames), 1)

    async def test_queued_prewrite_notice_is_not_rejection_and_writes_nothing(self):
        zone = self.b.client.zone
        await zone.lock.acquire()
        task = asyncio.create_task(self.summon())
        while self.b.pet_summon_pending is None:
            await asyncio.sleep(0)
        await self.b.on_packet(b'\x90\x13', 101)
        zone.lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])

    async def test_drain_error_after_confirmation_never_downgrades(self):
        async def drain():
            await self.confirmed()
            raise OSError('drain failed after received result')
        self.drain_hook = drain
        self.assertEqual((await self.summon())['status'], 'confirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(self.timers, [])

    async def test_timeout_partial_and_cancel_are_unconfirmed_no_resend(self):
        await self.summon()
        await self.converted()
        with patch('pet_summon_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertEqual(len(self.frames), 1)
        self.assertTrue(self.aborted)

    async def test_cancel_during_drain_propagates_and_aborts_owned_zone(self):
        entered = asyncio.Event()
        async def drain():
            entered.set()
            await asyncio.Future()
        self.drain_hook = drain
        task = asyncio.create_task(self.summon())
        await entered.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_transition_seals_old_receipt_before_new_epoch_and_old_timer_is_inert(self):
        await self.summon()
        old_epoch = self.b.epoch
        receipt = self.b.pet_summon_requests['summon']
        self.b.begin_transition(200)
        self.assertEqual(receipt['result']['status'], 'unconfirmed')
        for event in self.b.events:
            if event['type'] == 'pet_operation':
                self.assertEqual(event['epoch'], event['operation']['epoch'])
                self.assertEqual(event['epoch'], old_epoch)
        self.aborted = False
        before = len(self.b.events)
        with patch('pet_summon_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertEqual(len(self.b.events), before)
        self.assertFalse(self.aborted)

    def replace_context(self, coordinate):
        if coordinate in ('epoch', 'entry_generation'):
            setattr(self.b, coordinate, getattr(self.b, coordinate) + 1)
        elif coordinate == 'world':
            self.b.world = copy.deepcopy(self.b.world)
        elif coordinate == 'client':
            self.b.client = copy.copy(self.b.client)
        elif coordinate == 'zone':
            self.b.client.zone = copy.copy(self.b.client.zone)
        elif coordinate == 'owner_pet_context':
            self.b.owner_pet_context = tuple(list(self.b.owner_pet_context))

    async def test_each_stale_context_drain_return_error_cancel_and_timer_never_leaks(self):
        for coordinate in ('epoch', 'entry_generation', 'world', 'client', 'zone', 'owner_pet_context'):
            for ending in ('return', 'error', 'cancel', 'timer'):
                with self.subTest(coordinate=coordinate, ending=ending):
                    h = PetSummonSessionTests()
                    await h.asyncSetUp()
                    try:
                        entered, release = asyncio.Event(), asyncio.Event()
                        async def drain():
                            entered.set()
                            await release.wait()
                            if ending == 'error':
                                raise OSError('old drain')
                        if ending != 'timer':
                            h.drain_hook = drain
                            request = asyncio.create_task(h.summon())
                            await entered.wait()
                        else:
                            await h.summon()
                        receipt = h.b.pet_summon_requests['summon']
                        h.replace_context(coordinate)
                        before, events = copy.deepcopy(h.b.world), len(h.b.events)
                        if ending == 'timer':
                            with patch('pet_summon_session.REPLY_TIMEOUT', 0):
                                await h.timers.pop(0)
                        elif ending == 'cancel':
                            request.cancel()
                            with self.assertRaises(asyncio.CancelledError):
                                await request
                        else:
                            release.set()
                            self.assertEqual((await request)['status'], 'unconfirmed')
                        self.assertEqual(receipt['result']['status'], 'unconfirmed')
                        self.assertEqual(h.b.world, before)
                        self.assertEqual(len(h.b.events), events)
                        self.assertFalse(h.aborted)
                        self.assertEqual(len(h.frames), 1)
                    finally:
                        await h.asyncTearDown()

    async def test_write_lock_rechecks_source_target_ready_and_each_context(self):
        cases = ('source', 'target', 'source_projection', 'motion_residue', 'ready', 'owner90', 'owner8f',
                 'epoch', 'entry_generation', 'world', 'client', 'zone', 'owner_pet_context')
        for change in cases:
            with self.subTest(change=change):
                h = PetSummonSessionTests()
                await h.asyncSetUp()
                zone = h.b.client.zone
                await zone.lock.acquire()
                request = asyncio.create_task(h.summon())
                try:
                    while h.b.pet_summon_pending is None:
                        await asyncio.sleep(0)
                    if change == 'source':
                        await h.b.on_packet(packet(slot=19, marker=3), 101)
                    elif change == 'target':
                        await h.b.on_packet(packet(storage=0, slot=2), 101)
                    elif change == 'source_projection':
                        # Defensively reject even a model/view divergence without a dispatched packet.
                        h.b.world['pets']['1:19']['hp'] -= 1
                    elif change == 'motion_residue':
                        h.b.latest[3] = {'generation': 42}
                    elif change == 'ready':
                        h.b.ready = False
                    elif change == 'owner90':
                        await h.b.on_packet(b'\x90\x13', 101)
                    elif change == 'owner8f':
                        await h.converted()
                    else:
                        h.replace_context(change)
                    zone.lock.release()
                    self.assertEqual((await request)['status'], 'unconfirmed')
                    self.assertEqual(h.frames, [])
                finally:
                    if zone.lock.locked():
                        zone.lock.release()
                    if not request.done():
                        request.cancel()
                        await asyncio.gather(request, return_exceptions=True)
                    await h.asyncTearDown()

    async def test_source_profile_dead_retired_occupied_zero_pets_and_cache_limit(self):
        variants = []
        ordinary = bytearray(packet(slot=19))
        for value in (1, 2):
            body = ordinary.copy()
            body[31] = value
            variants.append(bytes(body))
        variants.append(packet(slot=19, equipment_slots=4))
        for body in variants:
            await self.b.on_packet(body, 101)
            self.obj['expected_source'] = copy.deepcopy(self.b.world['pets']['1:19'])
            with self.assertRaises(ValueError):
                await self.summon()
        await self.b.on_packet(packet(slot=19), 102)
        self.obj['expected_source'] = copy.deepcopy(self.b.world['pets']['1:19'])
        await self.b.on_packet(packet(storage=0, slot=2), 103)
        with self.assertRaises(ValueError):
            await self.summon()
        await self.b.on_packet(b'\x53\x02', 104)
        with self.assertRaises(ValueError):
            await self.summon()
        await self.b.on_packet(conversion(0x8e, pocket=18), 105)
        await self.b.on_packet(b'\x91\x12', 106)
        self.b.pet_summon_requests = {str(i): {} for i in range(256)}
        with self.assertRaises(ValueError):
            await self.summon()
        self.b.pet_summon_requests.clear()
        await self.b.on_packet(b'\x91\x13', 107)
        with self.assertRaises(ValueError):
            await self.summon()
        self.assertEqual(self.frames, [])

    async def test_full_snapshot_unconfirmed_and_player_bc_not_evidence(self):
        await self.summon()
        body = struct.pack('<BB14HHB', 0xbc, 3, *range(200, 214), 0, 5)
        await self.b.on_packet(body, 101)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(b'\x68\0\0', 102)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertFalse(self.b.ready)
        self.assertFalse(self.b.world['pets_snapshot_complete'])
        self.assertTrue(self.aborted)

    async def test_send_timeout_without_evidence_is_unconfirmed(self):
        entered = asyncio.Event()
        async def drain():
            entered.set()
            await asyncio.Future()
        self.drain_hook = drain
        with patch('pet_summon_session.SEND_TIMEOUT', .001):
            self.assertEqual((await self.summon())['status'], 'unconfirmed')
        self.assertEqual(len(self.frames), 1)
        self.assertTrue(self.aborted)

    async def test_confirmed_before_cancel_preserves_terminal_and_no_recovery(self):
        entered = asyncio.Event()
        async def drain():
            await self.confirmed()
            entered.set()
            await asyncio.Future()
        self.drain_hook = drain
        request = asyncio.create_task(self.summon())
        await entered.wait()
        request.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await request
        self.assertEqual(self.status(), 'confirmed')
        self.assertFalse(self.aborted)

    async def test_source_same_bytes_new_generation_conflicts_after_write(self):
        await self.summon()
        old = self.obj['expected_source']['generation']
        await self.b.on_packet(packet(slot=19), 101)
        self.assertGreater(self.b.world['pets']['1:19']['generation'], old)
        self.assertEqual(self.status(), 'conflict')
        self.assertTrue(self.aborted)

    async def test_converted_origin_without_top_level_raw_record_is_accepted(self):
        await self.b.on_packet(packet(storage=0, slot=2), 101)
        await self.b.on_packet(b'\x53\x02', 102)
        await self.b.on_packet(conversion(0x8e, pocket=18), 103)
        row = copy.deepcopy(self.b.world['pets']['1:18'])
        self.assertNotIn('record_hex', row)
        result = await self.summon({**self.obj, 'pocket_slot': 18, 'expected_source': row})
        self.assertEqual(result['status'], 'pending')
        await self.b.on_packet(conversion(0x8f, pocket=18), 104)
        await self.b.on_packet(stats(), 105)
        self.assertEqual(self.status(), 'confirmed')

    async def test_boundary_zero_slots_send_exact_pure_payload(self):
        await self.b.on_packet(packet(slot=0), 101)
        obj = {**self.obj, 'pocket_slot': 0, 'active_slot': 0,
               'expected_source': copy.deepcopy(self.b.world['pets']['1:0'])}
        original = self.b.client.send_guarded
        sent = []
        async def send(payload, guard):
            sent.append(payload)
            await original(payload, guard)
        self.b.client.send_guarded = send
        await self.summon(obj)
        self.assertEqual(sent, [b'\x8d\0\0'])
        await self.b.on_packet(conversion(0x8f, active=0, pocket=0), 102)
        await self.b.on_packet(stats(active=0), 103)
        self.assertIn(1, self.b.latest)
        self.assertEqual(self.status(), 'confirmed')

    async def test_logout_and_new_entry_do_not_republish_old_operation(self):
        await self.summon()
        old = self.b.pet_summon_requests['summon']
        await self.b.logout()
        self.assertEqual(old['result']['status'], 'unconfirmed')
        self.assertIsNone(self.b.world)
        events = len(self.b.events)
        with patch('pet_summon_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)
        self.assertEqual(len(self.b.events), events)
        for event in self.b.events:
            if event['type'] == 'pet_operation':
                self.assertEqual(event['epoch'], event['operation']['epoch'])


if __name__ == '__main__':
    unittest.main()
