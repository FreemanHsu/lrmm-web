"""T278 actual Standalone dispatcher and Connection lock, synthetic pet bytes.

Only transport/map/runtime are mocked by the established entry fixture. No
network, live HTTP, credentials, processes, SQL or real pet operations.
"""
import _paths
import asyncio
import copy
import struct
import unittest
from unittest.mock import patch

import test_pet_summon_session as fixture
from test_pet_recall import packet, conversion, final_packet, stats
from standalone import REQUIRED


class PetRecallSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.summon_obj = self.obj
        await self.b.on_packet(packet(), 101)
        self.obj = dict(epoch=self.b.epoch, request_id='recall', active_slot=0,
                        expected_source=copy.deepcopy(self.b.world['pets']['0:0']))

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def recall(self, obj=None):
        return await self.b.api_post('/api/pets/recall', self.obj if obj is None else obj)

    def status(self):
        return self.b.world['pet_operation']['status']

    async def confirmed(self, pocket=0, variant=0, hp=100, count=3):
        await self.b.on_packet(b'\x53\x00', 102)
        self.assertEqual(self.status(), 'pending')
        await self.b.on_packet(conversion(pocket=pocket), 103)
        self.assertEqual(self.status(), 'pending')
        body = bytearray(final_packet(pocket, variant, hp))
        body[102] = count
        await self.b.on_packet(bytes(body), 104)

    async def expire(self):
        with patch('pet_summon_session.REPLY_TIMEOUT', 0):
            await self.timers.pop(0)

    def replace_context(self, coordinate):
        fixture.PetSummonSessionTests.replace_context(self, coordinate)

    async def test_actual_three_stage_new_record_sse_and_cached_receipt(self):
        source = copy.deepcopy(self.b.world['pets']['0:0'])
        sent = []
        original = self.b.client.send_guarded
        async def send(payload, guard):
            sent.append(payload)
            await original(payload, guard)
        self.b.client.send_guarded = send
        result = await self.recall()
        self.assertEqual(result, dict(kind='pet_recall', request_id='recall', active_slot=0,
                                     pocket_slot=0, source_generation=source['generation'],
                                     epoch=self.b.epoch, status='pending'))
        self.assertEqual(sent, [b'\x8c\x00'])
        result['status'] = 'tampered'
        self.assertEqual((await self.recall())['status'], 'pending')
        await self.confirmed()
        self.assertEqual(self.status(), 'confirmed')
        self.assertEqual((await self.recall())['status'], 'confirmed')
        target = self.b.world['pets']['1:0']
        self.assertGreater(target['generation'], source['generation'])
        self.assertEqual(target['record_hex'], final_packet()[1:].hex())
        self.assertNotIn('0:0', self.b.world['pets'])
        self.assertNotIn(1, self.b.latest)
        self.assertEqual(len(self.frames), 1)
        events = [e for e in self.b.events if e['type'] == 'pet_operation']
        self.assertEqual([e['operation']['status'] for e in events], ['pending', 'confirmed'])
        self.assertTrue(all(e['epoch'] == e['operation']['epoch'] for e in events))
        await self.expire()
        self.assertFalse(self.aborted)

    async def test_all_counts_alive_dead_and_zero_hp_allowed(self):
        for count in range(4):
            for variant, hp in ((0, 100), (0, 0), (1, 0), (1, 100)):
                with self.subTest(count=count, variant=variant, hp=hp):
                    h = PetRecallSessionTests()
                    await h.asyncSetUp()
                    try:
                        await h.b.on_packet(packet(equipment_slots=count, variant=variant, hp=hp), 102)
                        h.obj['expected_source'] = copy.deepcopy(h.b.world['pets']['0:0'])
                        await h.recall()
                        await h.confirmed(variant=variant, hp=hp, count=count)
                        self.assertEqual(h.status(), 'confirmed')
                        self.assertEqual(len(h.frames), 1)
                    finally:
                        await h.asyncTearDown()

    async def test_first_empty_all_slots_and_active_boundaries(self):
        for target in range(20):
            for active in range(3):
                with self.subTest(target=target, active=active):
                    h = PetRecallSessionTests()
                    await h.asyncSetUp()
                    try:
                        await h.b.on_packet(b'\x91\x13', 102)
                        for slot in range(target):
                            await h.b.on_packet(packet(1, slot), 103)
                        if active:
                            await h.b.on_packet(packet(0, active), 104)
                        obj = dict(h.obj, active_slot=active,
                                   expected_source=copy.deepcopy(h.b.world['pets'][f'0:{active}']))
                        result = await h.recall(obj)
                        self.assertEqual(result['pocket_slot'], target)
                        await h.b.on_packet(bytes((0x53, active)), 105)
                        await h.b.on_packet(conversion(active, target), 106)
                        await h.b.on_packet(final_packet(target), 107)
                        self.assertEqual(h.status(), 'confirmed')
                        self.assertEqual(len(h.frames), 1)
                    finally:
                        await h.asyncTearDown()

    async def test_strict_schema_complete_source_and_no_target_parameter(self):
        changes = [{'epoch': True}, {'epoch': 1.0}, {'epoch': -1}, {'epoch': 2 ** 53},
                   {'active_slot': False}, {'active_slot': 0.0}, {'active_slot': -1},
                   {'active_slot': 3}, {'pocket_slot': 0}, {'expected_target': None},
                   {'expected_source': {}}, {'request_id': ''}, {'request_id': 'a/b'},
                   {'request_id': 'x' * 81}, {'request_id': True}]
        for key in ('generation', 'slot', 'projection_revision', 'hp'):
            for value in (True, float(self.obj['expected_source'][key])):
                row = copy.deepcopy(self.obj['expected_source'])
                row[key] = value
                changes.append({'expected_source': row})
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.recall(dict(self.obj, **change))
        for field in self.obj:
            with self.subTest(missing=field), self.assertRaises(ValueError):
                await self.recall({k: v for k, v in self.obj.items() if k != field})
        self.assertEqual(self.frames, [])
        self.assertEqual(self.b.pet_summon_requests, {})

    async def test_unknown_profile_full_pocket_empty_source_and_retired_no_write(self):
        for kwargs in ({'equipment_slots': 4}, {'equipment_slots': 255}, {'variant': 2}, {'variant': 255}):
            await self.b.on_packet(packet(**kwargs), 102)
            self.obj['expected_source'] = copy.deepcopy(self.b.world['pets']['0:0'])
            with self.assertRaises(ValueError):
                await self.recall()
        await self.b.on_packet(packet(), 103)
        self.obj['expected_source'] = copy.deepcopy(self.b.world['pets']['0:0'])
        for slot in range(20):
            await self.b.on_packet(packet(1, slot), 104)
        with self.assertRaises(ValueError):
            await self.recall()
        await self.b.on_packet(b'\x91\x00', 105)
        await self.b.on_packet(packet(0, 2), 106)
        await self.b.on_packet(b'\x53\x02', 107)
        with self.assertRaises(ValueError):
            await self.recall()
        with self.assertRaises(ValueError):
            await self.recall(dict(self.obj, active_slot=1))
        self.assertEqual(self.frames, [])

    async def test_complete_barriers_hero_alive_and_all_reverse_locks(self):
        for section in REQUIRED:
            self.b.seen.remove(section)
            with self.assertRaises(ValueError):
                await self.recall()
            self.b.seen.add(section)
        cases = [(self.b, 'ready', False), (self.b, 'loaded', False),
                 (self.b, 'inventory_intent', object()), (self.b, 'skill_intent', object()),
                 (self.b, 'shop_purchase_intent', object()), (self.b, 'pending', {}),
                 (self.b.dialog_session, 'pending', {}), (self.b.dialog_session, 'uncertain', True),
                 (self.b.shop_session, 'pending', {}), (self.b.shop_session, 'uncertain', True),
                 (self.b.pet_revive_flow, 'pending', {})]
        for owner, name, value in cases:
            old = getattr(owner, name)
            setattr(owner, name, value)
            with self.subTest(name=name), self.assertRaises(ValueError):
                await self.recall()
            setattr(owner, name, old)
        for container, key, value in [(self.b.world, 'pickup_pending', {'1': {}}),
                                      (self.b.world['combat'], 'target', '4:1'),
                                      (self.b.world['player'], 'hp', 0),
                                      (self.b.world['player'], 'status', 1),
                                      (self.b.world, 'pets_snapshot_complete', False),
                                      (self.b.world, 'skills_snapshot_complete', False)]:
            old = container.get(key)
            container[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                await self.recall()
            container[key] = old
        with patch.object(self.b, 'check_starter_reward_idle', side_effect=ValueError('reward pending')):
            with self.assertRaisesRegex(ValueError, 'reward pending'):
                await self.recall()
        self.assertEqual(self.frames, [])

    async def test_shared_pending_blocks_summon_inventory_revive_reward_and_actions(self):
        # Same synthetic 6A fixture as FireballSessionTests; derive the
        # required identity through the real dispatcher before arming busy.
        await self.b.on_packet(struct.pack('<BHHBBB H5xHHB', 0x6a,
            (4 << 13) | (27 << 3), (89 << 5) | 5, 0,
            *self.b.latest[0]['cell'], 5, 100, 100, 0), 101)
        target = self.b.world['entities']['4:27']
        attack = dict(target='4:27', expected_target={k: target[k]
                      for k in ('resource', 'entry_generation')})
        await self.recall()
        item = dict(slot=1, item=3704, count=3, option=0, option_level=0,
                    duration=0, synergy=0, synergy_level=0)
        calls = [('/api/pets/summon', self.summon_obj),
                 ('/api/pets/recall', dict(self.obj, request_id='other')),
                 ('/api/pets/revive/open', {'request_id': 'revive', 'npc_key': '5:7', 'expected_resource': 28}),
                 ('/api/shop/open', {'request_id': 'shop', 'npc_key': '5:7', 'expected_resource': 66}),
                 ('/api/move', {'targets': [[10, 10]]}), ('/api/attack', attack), ('/api/stop', {}),
                 ('/api/pickup', {}), ('/api/core/pickup', {}), ('/api/inventory/move', {}),
                 ('/api/inventory/use-hp', {}), ('/api/npc/open', {}), ('/api/npc/select', {}),
                 ('/api/skill/self-heal', {'request_id': 'heal', 'expected': {'skill': 6, 'level': 5}}),
                 ('/api/resync', {}), ('/api/inventory/transfer', {'request_id': 'transfer', 'source_slot': 1,
                  'target_slot': 79, 'count': 1, 'expected_source': item, 'expected_target': None})]
        for path, obj in calls:
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, '宠物操作'):
                await self.b.api_post(path, {'epoch': self.b.epoch, **obj})
        with self.assertRaisesRegex(ValueError, '宠物操作'):
            self.b._starter_reward_other_idle()
        self.assertEqual(len(self.frames), 1)

    async def test_summon_pending_blocks_recall_and_same_id_cross_intent(self):
        await self.b.api_post('/api/pets/summon', self.summon_obj)
        with self.assertRaisesRegex(ValueError, '宠物操作'):
            await self.recall()
        with self.assertRaisesRegex(ValueError, '编号'):
            await self.recall(dict(self.obj, request_id='summon'))
        self.assertEqual(len(self.frames), 1)

    async def test_recall_same_id_cross_intent_changed_source_and_capacity(self):
        await self.recall()
        with self.assertRaisesRegex(ValueError, '编号'):
            await self.b.api_post('/api/pets/summon', dict(self.summon_obj, request_id='recall'))
        with self.assertRaisesRegex(ValueError, '编号'):
            await self.recall(dict(self.obj, active_slot=1))
        self.b.pet_summon_requests.update({f'old-{i}': {} for i in range(255)})
        self.assertEqual((await self.recall())['status'], 'pending')
        with self.assertRaisesRegex(ValueError, '上限'):
            await self.recall(dict(self.obj, request_id='new'))
        self.assertEqual(len(self.frames), 1)

    async def test_notice90_unrelated_packets_do_not_reject_or_confirm(self):
        await self.recall()
        for body in (b'\x90\x00', b'\x90\x13', packet(1, 18), stats(active=1)):
            if body == stats(active=1):
                await self.b.on_packet(packet(0, 1), 102)
            await self.b.on_packet(body, 103)
            self.assertEqual(self.status(), 'pending')
        await self.confirmed()
        self.assertEqual(self.status(), 'confirmed')

    async def test_bc_bd_updates_are_real_latest_source_evidence(self):
        await self.recall()
        await self.b.on_packet(stats(value=321, hp=12, synergy=0), 102)
        await self.b.on_packet(b'\x53\x00', 103)
        await self.b.on_packet(struct.pack('<BBBH', 0xbd, 0, 10, 42), 104)
        await self.b.on_packet(conversion(), 105)
        await self.b.on_packet(final_packet(value=321, hp=42, synergy=0), 106)
        self.assertEqual(self.status(), 'confirmed')

    async def test_each_missing_stage_full68_and_owner6e_recovers_without_resend(self):
        for stage in ('none', '53', '8e', '67_only', '53_67', 'full68', '6e'):
            with self.subTest(stage=stage):
                h = PetRecallSessionTests()
                await h.asyncSetUp()
                try:
                    await h.recall()
                    if stage in ('53', '8e', '53_67'):
                        await h.b.on_packet(b'\x53\x00', 102)
                    if stage == '8e':
                        await h.b.on_packet(conversion(), 103)
                    if stage in ('67_only', '53_67'):
                        await h.b.on_packet(final_packet(), 104)
                    elif stage == 'full68':
                        await h.b.on_packet(b'\x68\0\0', 104)
                    elif stage == '6e':
                        identity = h.b.world['player']['entity_id']
                        await h.b.on_packet(struct.pack('<BHB7B', 0x6e, identity, 1, *([0] * 7)), 104)
                        self.assertEqual(h.b.world['pets']['0:0']['hp'], 0)
                    else:
                        await h.expire()
                    self.assertIn(h.status(), ('conflict', 'unconfirmed'))
                    self.assertTrue(h.aborted)
                    self.assertEqual(len(h.frames), 1)
                    self.assertIsNone(h.b.pet_summon_pending)
                finally:
                    await h.asyncTearDown()

    async def test_source_target_prefix_change_and_wrong_destination_conflict(self):
        for change in ('source', 'target', 'prefix_replace', 'prefix_free', 'wrong_destination', 'duplicate53'):
            with self.subTest(change=change):
                h = PetRecallSessionTests()
                await h.asyncSetUp()
                try:
                    if change.startswith('prefix'):
                        await h.b.on_packet(packet(1, 0), 102)
                    await h.recall()
                    if change == 'source':
                        await h.b.on_packet(packet(), 103)
                    elif change == 'target':
                        await h.b.on_packet(packet(1, 0), 103)
                    elif change == 'prefix_replace':
                        await h.b.on_packet(packet(1, 0), 103)
                    elif change == 'prefix_free':
                        await h.b.on_packet(b'\x91\x00', 103)
                    else:
                        await h.b.on_packet(b'\x53\x00', 103)
                        await h.b.on_packet(b'\x53\x00' if change == 'duplicate53' else conversion(pocket=18), 104)
                    self.assertEqual(h.status(), 'conflict')
                    self.assertTrue(h.aborted)
                    self.assertEqual(len(h.frames), 1)
                finally:
                    await h.asyncTearDown()

    async def test_observation_gap_hidden_occupancy_cycle_unconfirmed(self):
        await self.recall()
        with patch.object(self.b, 'observe_pet_summon'):
            await self.b.on_packet(packet(1, 0), 102)
            await self.b.on_packet(b'\x91\x00', 103)
        await self.b.on_packet(b'\x53\x00', 104)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_invalid_observer_evidence_recovers_current_context(self):
        await self.recall()
        with patch.object(self.b.pet_summon_pending['pure'], 'observe', side_effect=ValueError('invalid transition')):
            await self.b.on_packet(b'\x53\x00', 102)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_guard_rechecks_first_empty_prefix_revision_source_and_context(self):
        cases = ('source', 'target', 'prefix', 'prefix_free', 'hidden_cycle', 'world_projection',
                 'ready', 'hero_dead', 'motion_generation', 'owner90', 'owner6e',
                 'inventory_pending', 'revive_pending', 'reward_unavailable',
                 'epoch', 'entry_generation', 'world', 'client', 'zone', 'owner_pet_context')
        for change in cases:
            with self.subTest(change=change):
                h = PetRecallSessionTests()
                await h.asyncSetUp()
                if change.startswith('prefix'):
                    await h.b.on_packet(packet(1, 0), 102)
                zone = h.b.client.zone
                await zone.lock.acquire()
                request = asyncio.create_task(h.recall())
                try:
                    while h.b.pet_summon_pending is None:
                        await asyncio.sleep(0)
                    if change in ('source', 'target', 'prefix', 'prefix_free', 'hidden_cycle'):
                        # Suppress intent observation only: real production reducer still
                        # applies packets. This proves the transport guard independently.
                        with patch.object(h.b, 'observe_pet_summon'):
                            if change == 'source':
                                await h.b.on_packet(packet(), 103)
                            elif change == 'prefix_free':
                                await h.b.on_packet(b'\x91\x00', 103)
                            else:
                                await h.b.on_packet(packet(1, 0), 103)
                                if change == 'hidden_cycle':
                                    await h.b.on_packet(b'\x91\x00', 104)
                    elif change == 'inventory_pending':
                        h.b.inventory_intent = object()
                    elif change == 'revive_pending':
                        h.b.pet_revive_flow.pending = {}
                    elif change == 'reward_unavailable':
                        h.b._starter_reward_fault = 'test unavailable'
                    elif change == 'world_projection':
                        h.b.world['pets']['0:0']['hp'] -= 1
                    elif change == 'ready':
                        h.b.ready = False
                    elif change == 'hero_dead':
                        h.b.world['player']['hp'] = 0
                    elif change == 'motion_generation':
                        h.b.latest[1]['generation'] += 1
                    elif change == 'owner90':
                        await h.b.on_packet(b'\x90\x00', 103)
                    elif change == 'owner6e':
                        await h.b.on_packet(struct.pack('<BHB7B', 0x6e, h.b.world['player']['entity_id'], 1, *([0] * 7)), 103)
                    else:
                        h.replace_context(change)
                    zone.lock.release()
                    self.assertEqual((await request)['status'], 'unconfirmed')
                    self.assertEqual(h.frames, [])
                    self.assertEqual(h.aborted, change not in ('epoch', 'entry_generation', 'world', 'client', 'zone', 'owner_pet_context'))
                finally:
                    if zone.lock.locked():
                        zone.lock.release()
                    if not request.done():
                        request.cancel()
                        await asyncio.gather(request, return_exceptions=True)
                    await h.asyncTearDown()

    async def test_send_failure_timeout_and_cancel_after_write(self):
        for ending in ('error', 'timeout', 'cancel'):
            with self.subTest(ending=ending):
                h = PetRecallSessionTests()
                await h.asyncSetUp()
                entered = asyncio.Event()
                async def drain():
                    entered.set()
                    if ending == 'error':
                        raise OSError('mock drain')
                    await asyncio.Future()
                h.drain_hook = drain
                try:
                    if ending == 'timeout':
                        with patch('pet_summon_session.SEND_TIMEOUT', .001):
                            result = await h.recall()
                        self.assertEqual(result['status'], 'unconfirmed')
                    elif ending == 'cancel':
                        task = asyncio.create_task(h.recall())
                        await entered.wait()
                        task.cancel()
                        with self.assertRaises(asyncio.CancelledError):
                            await task
                    else:
                        self.assertEqual((await h.recall())['status'], 'unconfirmed')
                    self.assertTrue(h.aborted)
                    self.assertEqual(h.status(), 'unconfirmed')
                    self.assertEqual(len(h.frames), 1)
                finally:
                    await h.asyncTearDown()

    async def test_confirmed_during_drain_error_or_cancel_never_downgrades(self):
        for ending in ('error', 'cancel'):
            h = PetRecallSessionTests()
            await h.asyncSetUp()
            entered = asyncio.Event()
            async def drain():
                await h.confirmed()
                entered.set()
                if ending == 'error':
                    raise OSError('after confirmed')
                await asyncio.Future()
            h.drain_hook = drain
            try:
                if ending == 'cancel':
                    task = asyncio.create_task(h.recall())
                    await entered.wait()
                    task.cancel()
                    with self.assertRaises(asyncio.CancelledError):
                        await task
                else:
                    self.assertEqual((await h.recall())['status'], 'confirmed')
                self.assertEqual(h.status(), 'confirmed')
                self.assertFalse(h.aborted)
                self.assertEqual(h.timers, [])
            finally:
                await h.asyncTearDown()

    async def test_each_stale_coordinate_drain_error_cancel_timer_cannot_leak(self):
        for coordinate in ('epoch', 'entry_generation', 'world', 'client', 'zone', 'owner_pet_context'):
            for ending in ('return', 'error', 'cancel', 'timer'):
                with self.subTest(coordinate=coordinate, ending=ending):
                    h = PetRecallSessionTests()
                    await h.asyncSetUp()
                    entered, release = asyncio.Event(), asyncio.Event()
                    async def drain():
                        entered.set()
                        await release.wait()
                        if ending == 'error':
                            raise OSError('old drain')
                    try:
                        if ending != 'timer':
                            h.drain_hook = drain
                            request = asyncio.create_task(h.recall())
                            await entered.wait()
                        else:
                            await h.recall()
                        receipt = h.b.pet_summon_requests['recall']
                        h.replace_context(coordinate)
                        before, events = copy.deepcopy(h.b.world), len(h.b.events)
                        if ending == 'timer':
                            await h.expire()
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

    async def test_disconnect_late_packets_and_timer_preserve_terminal(self):
        await self.recall()
        await self.b.on_packet(b'\x53\x00', 102)
        self.b.set_phase('reconnecting')
        receipt = self.b.pet_summon_requests['recall']
        before = copy.deepcopy(self.b.world['pets'])
        await self.b.on_packet(conversion(), 103)
        await self.b.on_packet(final_packet(), 104)
        await self.expire()
        self.assertEqual(receipt['result']['status'], 'unconfirmed')
        self.assertEqual(self.b.world['pets'], before)
        self.assertEqual(len(self.frames), 1)

    async def test_transition_reset_new_entry_and_logout_keep_old_receipt_private(self):
        await self.recall()
        old = self.b.pet_summon_requests['recall']
        old_epoch = self.b.epoch
        self.b.begin_transition(200)
        self.assertEqual(old['result']['status'], 'unconfirmed')
        events = len(self.b.events)
        await self.expire()
        self.assertEqual(len(self.b.events), events)
        self.assertFalse(self.aborted)
        # Use the same actual 66 that bootstrapped the fixture to verify reset.
        import json
        entries = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())['entry_packets']
        entry = next(bytes.fromhex(body) for body in entries if body.startswith('66'))
        await self.b.on_packet(entry, 201)
        self.assertIsNone(self.b.world['pet_operation'])
        self.assertIsNone(self.b.pet_summon_pending)
        self.assertIsNone(self.b.pet_summon_last)
        self.assertEqual(self.b.pet_summon_requests, {})
        self.assertTrue(all(e['epoch'] == old_epoch for e in self.b.events if e['type'] == 'pet_operation'))
        await self.b.logout()
        self.assertIsNone(self.b.world)
        self.assertEqual(old['result']['status'], 'unconfirmed')

    async def test_converted_source_origin_without_fabricated67_accepted(self):
        await self.b.on_packet(packet(1, 18), 102)
        await self.b.on_packet(struct.pack('<BBB3I', 0x8f, 18, 2, 80, 70, 60), 103)
        row = copy.deepcopy(self.b.world['pets']['0:2'])
        self.assertNotIn('record_hex', row)
        await self.recall(dict(self.obj, active_slot=2, expected_source=row))
        await self.b.on_packet(b'\x53\x02', 104)
        await self.b.on_packet(conversion(active=2), 105)
        await self.b.on_packet(final_packet(), 106)
        self.assertEqual(self.status(), 'confirmed')

    async def test_invalid_order_or_truncated_packet_is_atomic_then_expires(self):
        for body in (conversion(), conversion()[:-1], final_packet()[:-1]):
            h = PetRecallSessionTests()
            await h.asyncSetUp()
            try:
                await h.recall()
                before = h.b.owner_pets.snapshot()
                with self.assertRaises(ValueError):
                    await h.b.on_packet(body, 102)
                self.assertEqual(h.b.owner_pets.snapshot(), before)
                self.assertEqual(h.status(), 'pending')
                await h.expire()
                self.assertEqual(h.status(), 'unconfirmed')
                self.assertTrue(h.aborted)
                self.assertEqual(len(h.frames), 1)
            finally:
                await h.asyncTearDown()

    async def test_full67_changed_count_or_raw_identity_conflicts(self):
        for offset in (5, 102, 105):
            h = PetRecallSessionTests()
            await h.asyncSetUp()
            try:
                await h.recall()
                await h.b.on_packet(b'\x53\x00', 102)
                await h.b.on_packet(conversion(), 103)
                body = bytearray(final_packet())
                body[offset] ^= 1
                await h.b.on_packet(body, 104)
                self.assertEqual(h.status(), 'conflict')
                self.assertEqual(h.b.world['pets']['1:0']['record_hex'], body[1:].hex())
                self.assertTrue(h.aborted)
            finally:
                await h.asyncTearDown()

    async def test_confirmed_late_updates_keep_receipt_and_actual_world(self):
        await self.recall()
        await self.confirmed()
        await self.b.on_packet(packet(1, 0, hp=5), 105)
        self.assertEqual(self.b.world['pets']['1:0']['hp'], 5)
        self.assertEqual(self.status(), 'confirmed')
        self.assertEqual((await self.recall())['status'], 'confirmed')
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_timeout_late_controls_do_not_repair_or_repeat_receipt(self):
        await self.recall()
        await self.b.on_packet(b'\x53\x00', 102)
        await self.b.on_packet(conversion(), 103)
        await self.expire()
        before = copy.deepcopy(self.b.world['pets'])
        await self.b.on_packet(final_packet(), 104)
        self.assertEqual(self.status(), 'unconfirmed')
        self.assertEqual(self.b.world['pets'], before)
        with self.assertRaises(ValueError):
            await self.recall()
        self.assertEqual(len(self.frames), 1)

    async def test_prewrite_timeout_never_writes_and_reserves_id(self):
        zone = self.b.client.zone
        await zone.lock.acquire()
        try:
            with patch('pet_summon_session.SEND_TIMEOUT', .001):
                result = await self.recall()
            self.assertEqual(result['status'], 'unconfirmed')
            self.assertFalse(self.b.pet_summon_last['write_started'])
            self.assertIn('recall', self.b.pet_summon_requests)
            self.assertTrue(self.aborted)
            self.assertEqual(self.frames, [])
        finally:
            zone.lock.release()

    async def test_simultaneous_recall_summon_and_repeat_share_one_write(self):
        entered, release = asyncio.Event(), asyncio.Event()
        async def drain():
            entered.set()
            await release.wait()
        self.drain_hook = drain
        recall = asyncio.create_task(self.recall())
        await entered.wait()
        summon = asyncio.create_task(self.b.api_post('/api/pets/summon', self.summon_obj))
        repeat = asyncio.create_task(self.recall())
        release.set()
        self.assertEqual((await recall)['status'], 'pending')
        with self.assertRaisesRegex(ValueError, '宠物操作'):
            await summon
        self.assertEqual((await repeat)['status'], 'pending')
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(set(self.b.pet_summon_requests), {'recall'})


if __name__ == '__main__':
    unittest.main()
