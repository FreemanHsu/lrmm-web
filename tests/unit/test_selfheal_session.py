"""Offline session integration: historical entry, synthetic vitals/99/fake I/O.

No network, SQL, actual skill request, or live consumption is exercised. The
915 -> 845 MP examples are fabricated, not evidence of a running server cost.
"""
import _paths
import asyncio
import base64
import copy
import json
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import bridge
import skill_session
import standalone


class FakeClient:
    def __init__(self):
        self.characters = []
        self.character = dict(slot=0, name='arlen1707', type=0, pets=[])
        self.sent = []
        self.heals = []
        self.aborts = 0
        self.started = asyncio.Event()
        self.gate = None
        self.error = None
        self.zone = SimpleNamespace(writer=SimpleNamespace(
            transport=SimpleNamespace(abort=self.abort)))

    def abort(self):
        self.aborts += 1

    async def send_guarded(self, body, guard):
        if not guard():raise standalone.ProtocolError('Stale synthetic send')
        await self.send(body)

    async def send_self_heal_guarded(self, entity, guard):
        if not guard():raise standalone.ProtocolError('Stale synthetic heal')
        await self.send_self_heal(entity)

    async def send(self, body):
        self.sent.append(body)

    async def send_self_heal(self, entity):
        self.heals.append(entity)
        self.started.set()
        if self.gate is not None:
            await self.gate.wait()
        if self.error is not None:
            raise self.error


class SelfHealSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        for module, name in ((bridge, 'RUNTIME'), (standalone, 'RUNTIME'),
                             (standalone, 'WEB')):
            patcher = patch.object(module, name, self.root)
            patcher.start()
            self.addCleanup(patcher.stop)
        fixture = json.loads((_paths.ROOT / 'tests/fixtures/entry-packets.json').read_text())
        self.frames = [bytes.fromhex(row['data']) for row in fixture]
        self.entry = next(frame for frame in self.frames if frame[0] == 0x66)
        self.timers = []
        self.sends = []
        await self.new_bridge()

    async def asyncTearDown(self):
        for task in self.sends:
            if not task.done():
                task.cancel()
        await asyncio.gather(*self.sends, return_exceptions=True)
        for timer in self.timers:
            timer.close()

    async def new_bridge(self):
        self.b = standalone.StandaloneBridge()
        self.b.epoch = 7
        self.b.client = FakeClient()
        selected = standalone.map_entry(self.entry, 0)['player']
        self.b.client.character.update(slot=0, name=selected['name'], type=selected['type'])
        self.b.advance_starter_reward_epoch()
        self.b.set_phase('entering')
        # Retain the actual expire coroutine, then explicitly exercise its
        # sleep boundary. Never monkeypatch the shared asyncio module's sleep.
        self.b.task = self.timers.append
        await self.enter()
        self.assertEqual(self.b.client.sent, [b'\x69'])
        self.b.client.sent.clear()

    async def enter(self):
        await self.b.on_packet(self.entry, 100)
        map_id = self.b.world['map']
        path = self.root / ('world.json' if map_id == '057'
                            else f'maps/{map_id}/world.json')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({'flags_b64': base64.b64encode(bytes(4)).decode(),
                                    'width': 2, 'height': 2}))
        for op in (0x67, 0x68, 0x44, 0xce, 0x4a, 0x46):
            for frame in self.frames:
                if frame[0] == op:
                    await self.b.on_packet(frame, 101)
        self.assertTrue(self.b.ready)
        self.assertTrue(self.b.world['skills_snapshot_complete'])
        self.assertIn({'skill': 6, 'level': 5, 'allocated_sp': 70},
                      self.b.world['skills'])
        player = self.b.world['player']
        player['stats'][10:14] = [1000, 915, 1000, 1000]
        player.update(hp=1000, max_hp=1000, status=0)

    def request(self, request_id='heal-1', **changes):
        return {'epoch': self.b.epoch, 'request_id': request_id,
                'expected': {'skill': 6, 'level': 5}, **changes}

    async def cast(self, request_id='heal-1', **changes):
        return await self.b.api_post('/api/skill/self-heal',
                                     self.request(request_id, **changes))

    async def bd(self, index, value):
        await self.b.on_packet(struct.pack('<BBBH', 0xbd, 3, index, value), 200)

    async def alarm(self, result=1, target=None, caster=3, skill=6):
        if target is None:
            target = self.b.world['player']['entity_id']
        packed = (caster << 13) | (3 << 10) | target
        # The trailing 0xbeef is intentionally meaningless synthetic padding.
        await self.b.on_packet(struct.pack('<BHBHH', 0x99, packed, result,
                                           skill, 0xbeef), 201)

    async def confirm(self):
        await self.bd(10, 1000)
        await self.bd(11, 845)
        await self.alarm()

    async def expire(self, timer=None):
        if timer is None:
            timer = self.timers[-1]
        sleeper = AsyncMock()
        with patch.object(skill_session, 'asyncio', SimpleNamespace(sleep=sleeper)):
            await timer
        sleeper.assert_awaited_once_with(3)

    def launch(self):
        task = asyncio.create_task(self.cast())
        self.sends.append(task)
        return task

    def operation(self):
        return self.b.world['skill_operation']

    async def test_unique_send_idempotence_and_public_copies(self):
        client = self.b.client
        first = await self.cast()
        second = await self.cast()
        self.assertEqual(first, second)
        self.assertEqual(client.heals, [self.b.world['player']['entity_id']])
        self.assertEqual(client.sent, [])
        first['status'] = 'forged'
        self.assertEqual(self.operation()['status'], 'pending')
        with self.assertRaisesRegex(ValueError, '治愈术结果'):
            await self.cast('another')
        await self.confirm()
        terminal = await self.cast()
        self.assertEqual(terminal['status'], 'confirmed')
        self.assertEqual(len(client.heals), 1)
        self.assertNotIn('entity_id', terminal)
        self.assertNotIn('identity', terminal)
        self.assertNotIn('value', terminal)

    async def test_concurrent_duplicate_waits_for_single_send(self):
        client = self.b.client
        client.gate = asyncio.Event()
        first = self.launch()
        await asyncio.wait_for(client.started.wait(), 1)
        second = self.launch()
        await asyncio.sleep(0)
        self.assertFalse(second.done())
        client.gate.set()
        self.assertEqual(await first, await second)
        self.assertEqual(len(client.heals), 1)

    async def test_exact_256_id_limit_preserves_existing_idempotence(self):
        for index in range(256):
            await self.cast(f'heal-{index}')
            await self.alarm(2)
        self.assertEqual(len(self.b.skill_requests), 256)
        self.assertEqual(len(self.b.client.heals), 256)
        self.assertEqual((await self.cast('heal-0'))['status'], 'rejected')
        with self.assertRaisesRegex(ValueError, '上限'):
            await self.cast('heal-overflow')
        self.assertEqual(len(self.b.client.heals), 256)

    async def test_private_identity_and_target_input_rejected(self):
        for key in ('identity', '_identity', '_self_heal_identity', 'uid',
                    'slot', 'entity_id', 'target', 'caster', 'payload'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                await self.cast(**{key: 'synthetic-private'})
        for expected in ({'skill': 6, 'level': 5, 'identity': 'synthetic'},
                         {'skill': 6, 'level': 4}, {'skill': 7, 'level': 5},
                         {'skill': 6.0, 'level': 5}, {'skill': 6, 'level': 5.0},
                         None, [], 'synthetic'):
            with self.subTest(expected=expected), self.assertRaises(ValueError):
                await self.cast(expected=expected)
        self.assertEqual(self.b.client.heals, [])
        self.assertIsNone(self.b.skill_intent)
        for body in (None, [], 'synthetic', 3):
            with self.subTest(body=body), self.assertRaises(ValueError):
                await self.b.api_post('/api/skill/self-heal', body)

    async def test_invalid_request_ids_and_stale_epoch_never_send(self):
        for value in ('', 'x' * 81, 'with space', '中文', None, True, 3):
            with self.subTest(value=value), self.assertRaises(ValueError):
                await self.cast(value)
        for epoch in (6, 8, True, 7.0, '7'):
            with self.subTest(epoch=epoch), self.assertRaises(ValueError):
                await self.cast(epoch=epoch)
        self.assertEqual(self.b.client.heals, [])

    async def test_ready_complete_snapshot_and_learned_level_required(self):
        for condition in ('unready', 'incomplete', 'missing', 'wrong-level'):
            await self.new_bridge()
            if condition == 'unready':
                self.b.ready = False
            elif condition == 'incomplete':
                self.b.world['skills_snapshot_complete'] = False
            else:
                self.b.world['skills'] = [] if condition == 'missing' else [
                    {'skill': 6, 'level': 4, 'allocated_sp': 0}]
            with self.subTest(condition=condition), self.assertRaises(ValueError):
                await self.cast()
            self.assertEqual(self.b.client.heals, [])

    async def test_invalid_vitals_death_and_mp_gate(self):
        cases = ('mp-low', 'dead-status', 'zero-hp', 'hp-over-max', 'mp-over-max',
                 'hp-mismatch', 'maxhp-mismatch', 'unknown', 'short', 'bool',
                 'negative', 'overflow')
        for condition in cases:
            await self.new_bridge()
            p = self.b.world['player']
            if condition == 'mp-low': p['stats'][11] = 69
            elif condition == 'dead-status': p['status'] = 1
            elif condition == 'zero-hp': p['stats'][10] = p['hp'] = 0
            elif condition == 'hp-over-max': p['stats'][10] = p['hp'] = 1001
            elif condition == 'mp-over-max': p['stats'][11] = 1001
            elif condition == 'hp-mismatch': p['hp'] = 999
            elif condition == 'maxhp-mismatch': p['max_hp'] = 999
            elif condition == 'unknown': p['stats'] = None
            elif condition == 'short': p['stats'] = [0] * 13
            elif condition == 'bool': p['stats'][11] = True
            elif condition == 'negative': p['stats'][11] = -1
            elif condition == 'overflow': p['stats'][13] = 65536
            with self.subTest(condition=condition), self.assertRaises(ValueError):
                await self.cast()
            self.assertEqual(self.b.client.heals, [])
        await self.new_bridge()
        self.b.world['player']['stats'][11] = 70
        self.assertEqual((await self.cast())['status'], 'pending')

    async def test_each_conflicting_operation_blocks_heal(self):
        for condition in ('movement', 'combat', 'inventory', 'pickup', 'npc', 'npc-uncertain'):
            await self.new_bridge()
            if condition == 'movement': self.b.pending = {'id': 1}
            elif condition == 'combat': self.b.world['combat']['target'] = '4:1'
            elif condition == 'inventory': self.b.inventory_intent = object()
            elif condition == 'pickup': self.b.world['pickup_pending']['1'] = 123
            elif condition == 'npc': self.b.dialog_session.pending = {'request_id': 'npc'}
            elif condition == 'npc-uncertain': self.b.dialog_session.uncertain = True
            with self.subTest(condition=condition), self.assertRaisesRegex(ValueError, '未决'):
                await self.cast()
            self.assertEqual(self.b.client.heals, [])

    async def test_pending_heal_blocks_conflicting_api_routes(self):
        # Same synthetic 6A fixture as FireballSessionTests; derive the
        # required identity through the real dispatcher before arming busy.
        await self.b.on_packet(struct.pack('<BHHBBB H5xHHB', 0x6a,
            (4 << 13) | (27 << 3), (89 << 5) | 5, 0,
            *self.b.latest[0]['cell'], 5, 100, 100, 0), 101)
        target = self.b.world['entities']['4:27']
        attack = dict(target='4:27', expected_target={k: target[k]
                      for k in ('resource', 'entry_generation')})
        await self.cast()
        for path in ('move', 'attack', 'stop', 'pickup', 'core/pickup',
                     'inventory/move', 'inventory/use-hp', 'npc/open',
                     'npc/select', 'resync'):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, '治愈术结果'):
                await self.b.api_post('/api/' + path,
                                     {'epoch': self.b.epoch, 'targets': [[0, 0]],
                                      **(attack if path == 'attack' else {})})
        self.assertEqual(self.b.client.sent, [])
        self.assertEqual(self.b.client.aborts, 0)

    async def test_real_dispatch_hp_mp_then_99_same_hp_without_9a(self):
        await self.cast()
        await self.bd(10, 1000)
        self.assertTrue(self.b.skill_intent.public()['hp_observed'])
        self.assertEqual(self.operation()['status'], 'pending')
        await self.bd(11, 845)
        self.assertEqual(self.b.world['player']['stats'][11], 845)
        self.assertEqual(self.operation()['status'], 'pending')
        await self.alarm()
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertTrue(all(self.operation()[key] for key in
                            ('hp_observed', 'mp_observed', 'success_observed')))
        self.assertNotIn(0x9a, self.b.seen)
        self.assertEqual(self.b.client.aborts, 0)

    async def test_99_before_vitals_and_bc_full_stats_are_supported(self):
        await self.cast()
        await self.alarm()
        self.assertEqual(self.operation()['status'], 'pending')
        stats = list(self.b.world['player']['stats'])
        stats[11] = 845
        await self.b.on_packet(b'\xbc\x03' + struct.pack('<14HHB', *stats, 12, 5), 202)
        self.assertEqual(self.operation()['status'], 'confirmed')
        self.assertEqual(self.b.world['player']['stats'], stats)

    async def test_prior_vitals_and_unmatched_alarm_do_not_confirm(self):
        await self.bd(10, 1000)
        await self.bd(11, 915)
        await self.cast()
        for changes in ({'caster': 0}, {'target': 1023}, {'skill': 7}):
            await self.alarm(**changes)
        self.assertFalse(self.b.skill_intent.public()['success_observed'])
        await self.alarm()
        self.assertFalse(self.b.skill_intent.public()['hp_observed'])
        self.assertFalse(self.b.skill_intent.public()['mp_observed'])
        self.assertEqual(self.operation()['status'], 'pending')

    async def test_rejections_2_4_6_need_no_bd_and_do_not_abort(self):
        for result in (2, 4, 6):
            await self.new_bridge()
            before = copy.deepcopy(self.b.world['player'])
            await self.cast()
            await self.alarm(result)
            self.assertEqual(self.operation()['status'], 'rejected')
            self.assertEqual(self.operation()['raw_result'], result)
            self.assertFalse(self.operation()['hp_observed'])
            self.assertFalse(self.operation()['mp_observed'])
            self.assertEqual(self.b.world['player'], before)
            self.assertTrue(self.b.ready)
            self.assertEqual(self.b.client.aborts, 0)
            await self.expire()
            self.assertEqual(self.operation()['status'], 'rejected')

    async def test_unknown_results_resync_without_refund_or_resend(self):
        for result in (0, 3, 5, 9, 14, 255):
            await self.new_bridge()
            await self.cast()
            await self.bd(11, 845)
            await self.alarm(result)
            self.assertEqual(self.operation()['status'], 'unconfirmed')
            self.assertEqual(self.operation()['raw_result'], result)
            self.assertEqual(self.b.world['player']['stats'][11], 845)
            self.assertEqual(self.b.phase, 'reconnecting')
            self.assertEqual(self.b.client.aborts, 1)
            await self.expire()
            self.assertEqual(self.b.client.aborts, 1)
            self.assertEqual(len(self.b.client.heals), 1)

    async def test_rejection_after_success_alarm_conflicts_but_natural_stats_do_not(self):
        await self.cast()
        await self.alarm()
        await self.alarm(2)
        self.assertEqual(self.operation()['status'], 'conflict')
        self.assertEqual(self.b.client.aborts, 1)
        self.assertEqual(len(self.b.client.heals), 1)
        await self.new_bridge()
        await self.cast()
        await self.bd(10, 990)
        await self.bd(11, 916)
        await self.alarm(2)
        self.assertEqual(self.operation()['status'], 'rejected')
        self.assertEqual(self.b.world['player']['stats'][10:12], [990, 916])
        self.assertEqual(self.b.client.aborts, 0)

    async def test_partial_timeout_recovers_once_without_resend(self):
        for observations in ((), ('hp',), ('mp',), ('alarm',), ('hp', 'mp'), ('hp', 'alarm')):
            await self.new_bridge()
            await self.cast()
            if 'hp' in observations: await self.bd(10, 1000)
            if 'mp' in observations: await self.bd(11, 845)
            if 'alarm' in observations: await self.alarm()
            await self.expire()
            with self.subTest(observations=observations):
                self.assertEqual(self.operation()['status'], 'unconfirmed')
                self.assertEqual(self.b.client.aborts, 1)
                self.assertEqual(len(self.b.client.heals), 1)
                self.assertEqual(self.b.phase, 'reconnecting')
                with self.assertRaises(ValueError): await self.cast()

    async def test_send_exceptions_recover_once_without_retry(self):
        for error in (OSError('synthetic'), standalone.ProtocolError('synthetic'), TimeoutError()):
            await self.new_bridge()
            self.b.client.error = error
            result = await self.cast()
            self.assertEqual(result['status'], 'unconfirmed')
            self.assertEqual(self.b.client.aborts, 1)
            self.assertEqual(len(self.b.client.heals), 1)
            self.assertIsNone(self.b.skill_intent)

    async def test_actual_bounded_send_timeout_and_cancel_recover(self):
        real_wait_for = asyncio.wait_for
        async def short_wait_for(awaitable, timeout):
            self.assertEqual(timeout, 3)
            return await real_wait_for(awaitable, .01)
        self.b.client.gate = asyncio.Event()
        proxy = SimpleNamespace(wait_for=short_wait_for,
                                CancelledError=asyncio.CancelledError)
        with patch.object(skill_session, 'asyncio', proxy):
            self.assertEqual((await self.cast())['status'], 'unconfirmed')
        self.assertEqual(self.b.client.aborts, 1)
        self.assertEqual(len(self.b.client.heals), 1)
        await self.new_bridge()
        self.b.client.gate = asyncio.Event()
        sending = self.launch()
        await asyncio.wait_for(self.b.client.started.wait(), 1)
        sending.cancel()
        with self.assertRaises(asyncio.CancelledError): await sending
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertEqual(self.b.client.aborts, 1)

    async def test_old_timer_cannot_write_or_abort_replacement_context(self):
        for dimension in ('client', 'world', 'epoch'):
            await self.new_bridge()
            old_client = self.b.client
            await self.cast()
            if dimension == 'client': self.b.client = FakeClient()
            elif dimension == 'world': self.b.world = copy.deepcopy(self.b.world)
            else: self.b.epoch += 1
            before = copy.deepcopy(self.b.world)
            events = len(self.b.events)
            await self.expire()
            with self.subTest(dimension=dimension):
                self.assertEqual(self.b.world, before)
                self.assertEqual(len(self.b.events), events)
                self.assertEqual(old_client.aborts, 0)
                self.assertEqual(self.b.client.aborts, 0)

    async def test_late_send_success_or_error_cannot_touch_replacement_context(self):
        for dimension in ('client', 'world', 'epoch'):
            for error in (None, OSError('synthetic delayed send')):
                await self.new_bridge()
                old_client = self.b.client
                old_client.gate = asyncio.Event()
                old_client.error = error
                sending = self.launch()
                await asyncio.wait_for(old_client.started.wait(), 1)
                if dimension == 'client': self.b.client = FakeClient()
                elif dimension == 'world': self.b.world = copy.deepcopy(self.b.world)
                else: self.b.epoch += 1
                before = copy.deepcopy(self.b.world)
                events = len(self.b.events)
                old_client.gate.set()
                with self.subTest(dimension=dimension, error=error), self.assertRaises(ValueError):
                    await sending
                self.assertEqual(self.b.world, before)
                self.assertEqual(len(self.b.events), events)
                self.assertEqual(old_client.aborts, 0)
                self.assertEqual(self.b.client.aborts, 0)
                self.assertEqual(len(old_client.heals), 1)

    async def test_old_timer_cannot_finish_new_connection_pending_operation(self):
        old_client = self.b.client
        await self.cast('old')
        old_timer = self.timers[-1]
        self.b.set_phase('reconnecting')
        self.b.client = FakeClient()
        await self.enter()
        await self.cast('new')
        context = self.b.skill_context
        operation = self.b.skill_intent
        before = copy.deepcopy(self.operation())
        events = len(self.b.events)
        await self.expire(old_timer)
        self.assertEqual(self.operation(), before)
        self.assertEqual(len(self.b.events), events)
        self.assertIs(self.b.skill_context, context)
        self.assertIs(self.b.skill_intent, operation)
        self.assertEqual(old_client.aborts, 0)
        self.assertEqual(self.b.client.aborts, 0)
        await self.confirm()
        self.assertEqual(self.operation()['request_id'], 'new')
        self.assertEqual(self.operation()['status'], 'confirmed')

    async def test_malformed_bd03_never_applies_prefix_or_counts_observation(self):
        await self.cast()
        for packet in (b'\xbd\x03', b'\xbd\x03\x0a\x01',
                       b'\xbd\x03\x0a\x01\x00\x00',
                       b'\xbd\x03\x0b\x01\x00\x00\x00',
                       b'\xbd\x03\x0e\x01\x00'):
            before = copy.deepcopy(self.b.world)
            observed = self.b.skill_intent.public()
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                await self.b.on_packet(packet, 300)
            self.assertEqual(self.b.world, before)
            self.assertEqual(self.b.skill_intent.public(), observed)

    async def test_non_online_then_new_entry_retains_unconfirmed_without_backfill(self):
        for phase in ('reconnecting', 'offline', 'failed', 'transitioning'):
            await self.new_bridge()
            await self.cast()
            await self.bd(10, 1000)
            original_epoch = self.b.epoch
            self.b.set_phase(phase)
            prior = copy.deepcopy(self.b.last_skill_operation)
            self.assertEqual(prior['status'], 'unconfirmed')
            self.assertEqual(prior['epoch'], original_epoch)
            await self.bd(11, 845)
            await self.alarm()
            self.assertEqual(self.b.last_skill_operation, prior)
            await self.enter()
            self.assertGreater(self.b.epoch, original_epoch)
            displayed = {**prior, 'prior_session': True}
            self.assertEqual(self.operation(), displayed)
            self.assertEqual(self.b.skill_requests, {})
            await self.confirm()
            self.assertEqual(self.operation(), displayed)
            self.assertEqual(self.b.last_skill_operation, prior)
            self.assertEqual(len(self.b.client.heals), 1)

    async def test_skill_change_during_pending_invalidates_and_resyncs(self):
        for opcode in (0x47, 0x49):
            await self.new_bridge()
            await self.cast()
            await self.b.on_packet(bytes([opcode]), 202)
            self.assertEqual(self.operation()['status'], 'unconfirmed')
            self.assertFalse(self.b.world['skills_snapshot_complete'])
            self.assertEqual(self.b.client.aborts, 1)
            await self.expire()
            self.assertEqual(self.b.client.aborts, 1)

    async def test_terminal_packet_result_wins_over_late_send_http_return(self):
        for terminal in ('confirmed', 'rejected'):
            for error in (None, OSError('synthetic late send error')):
                await self.new_bridge()
                client = self.b.client
                client.gate = asyncio.Event()
                client.error = error
                sending = self.launch()
                await asyncio.wait_for(client.started.wait(), 1)
                if terminal == 'confirmed': await self.confirm()
                else: await self.alarm(2)
                expected = copy.deepcopy(self.operation())
                client.gate.set()
                result = await sending
                self.assertEqual(result, expected)
                self.assertEqual(result['status'], terminal)
                self.assertEqual(self.operation(), expected)
                self.assertEqual(client.aborts, 0)
                self.assertEqual(len(client.heals), 1)

    async def test_confirmed_terminal_survives_late_alarm_stats_and_timer(self):
        await self.cast()
        await self.confirm()
        expected = copy.deepcopy(self.operation())
        await self.alarm(2)
        await self.bd(11, 846)
        await self.expire()
        self.assertEqual(self.operation(), expected)
        self.assertEqual(self.b.last_skill_operation, expected)
        self.assertEqual(self.b.world['player']['stats'][11], 846)
        self.assertEqual(self.b.client.aborts, 0)

    async def test_shared_cooldown_starts_from_send_not_reply_tail(self):
        with patch.object(bridge, 'now', return_value=10000):
            await self.cast()
            await self.confirm()
        self.assertEqual(self.b.skill_cooldown_until, 14000)
        with patch.object(bridge, 'now', return_value=13999):
            with self.assertRaisesRegex(ValueError, '冷却'): await self.cast('next')
        with patch.object(bridge, 'now', return_value=14000):
            self.assertEqual((await self.cast('next'))['status'], 'pending')


if __name__ == '__main__':
    unittest.main()
