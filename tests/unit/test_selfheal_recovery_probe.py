"""Offline synthetic world; actual Probe -> StandaloneBridge packet application.

No probe main, HTTP, account configuration, SQL, game connection or cache writes.
"""
import _paths
import asyncio
import copy
import importlib.util
import json
from pathlib import Path
import socket
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import bridge
import standalone
from skill_intent import SelfHeal

SPEC = importlib.util.spec_from_file_location(
    'selfheal_recovery_probe', _paths.ROOT / 'tests/browser/test_selfheal_recovery.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class FakeClient:
    def __init__(self, owner):
        self.owner = owner
        self.aborts = 0
        self.heals = 0
        self.closes = 0
        self.zone = SimpleNamespace(writer=SimpleNamespace(
            transport=SimpleNamespace(abort=self.abort)))

    def abort(self):
        self.aborts += 1

    async def send_self_heal_guarded(self, payload, guard):
        from client import ProtocolError
        if not guard():raise ProtocolError('Stale synthetic send')
        await self.send_self_heal(payload)

    async def send_self_heal(self, entity):
        self.heals += 1
        self.owner.trace('send', 'zone', 0x98, 11)

    async def close(self):
        self.closes += 1


def world():
    return {'map': '112', 'player': {'entity_id': 17, 'status': 0, 'hp': 1000,
                                   'max_hp': 1000, 'stats': [0] * 10 + [1000, 915, 1000, 1000]},
            'pets': {f'1:{i}': {'storage': 1, 'slot': i, 'resource': 400 + i, 'variant': 0}
                     for i in range(8)},
            'inventory': {'pocket': {str(i): {'item': 100 + i, 'count': 1, 'duration': 0}
                                     for i in range(19)},
                          'equipment': {str(i): {'item': 200 + i, 'count': 1, 'duration': 0}
                                        for i in range(11)}},
            'skills': [{'skill': 6, 'level': 5, 'allocated_sp': 70}],
            'skills_snapshot_complete': True, 'pets_snapshot_complete': True,
            'combat': {'target': None}, 'pickup_pending': {}, 'skill_operation': None}


class RecoveryProbeTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name).resolve()
        for module in (bridge, standalone):
            runtime = patch.object(module, 'RUNTIME', self.output)
            runtime.start()
            self.addCleanup(runtime.stop)
        no_network = patch.object(socket, 'socket', side_effect=AssertionError('Network forbidden'))
        no_network.start()
        self.addCleanup(no_network.stop)
        self.b = probe.Probe(self.output)
        self.b.epoch = 7
        self.b.client = FakeClient(self.b)
        self.b.world = world()
        self.b.ready = self.b.loaded = True
        self.b.phase = 'online'
        self.b.desired = True
        self.timers = []
        self.b.task = self.timers.append
        self.intent = {'epoch': 7, 'request_id': 'synthetic-once', 'expected': {'skill': 6, 'level': 5}}

    async def asyncTearDown(self):
        for timer in self.timers:
            timer.close()

    async def cast(self):
        self.b.arm(self.intent)
        await self.b.api_post('/api/skill/self-heal', self.intent)

    async def bd(self, index, value, kind=3):
        await self.b.on_packet(struct.pack('<BBBH', 0xbd, kind, index, value), 200)

    async def alarm(self):
        await self.b.on_packet(struct.pack('<BHBHH', 0x99, (3 << 13) | (3 << 10) | 17,
                                           1, 6, 0xbeef), 201)

    async def test_applied_hp_cut_discards_remaining_buffer(self):
        await self.cast()
        client = self.b.client
        ran = []

        async def buffered_frames():
            await self.bd(10, 1000)
            ran.append('mp')
            await self.bd(11, 845)
            ran.append('99')
            await self.alarm()

        with self.assertRaisesRegex(ConnectionResetError, 'Controlled cut'):
            await buffered_frames()
        self.assertEqual(ran, [])
        self.assertEqual(client.aborts, 1)
        cut = self.b.cut
        self.assertEqual(cut['operation']['status'], 'pending')
        self.assertTrue(cut['operation']['hp_observed'])
        self.assertFalse(cut['operation']['mp_observed'])
        self.assertFalse(cut['operation']['success_observed'])
        self.assertEqual(self.b.world['player']['stats'][10:12], [1000, 915])
        self.assertEqual(json.loads((self.output / 'cut.json').read_text()), cut)
        self.assertEqual(self.b.heal_sends, 1)
        self.assertFalse(self.b.armed)

    async def test_only_current_active_hp_is_cut(self):
        # HP before arming and HP while armed but before pending are not cuts.
        await self.bd(10, 999)
        self.b.arm(self.intent)
        await self.bd(10, 1000)
        self.assertIsNone(self.b.cut)
        await self.b.api_post('/api/skill/self-heal', self.intent)
        await self.bd(12, 1000)
        await self.bd(10, 200, kind=0)  # Pet update is not player HP.
        self.assertEqual(self.b.client.aborts, 0)
        with self.assertRaises(ConnectionResetError):
            await self.bd(10, 1000)
        self.assertTrue(self.b.cut['operation']['hp_observed'])

    async def test_mp_first_is_not_cut_and_later_hp_fails_boundary(self):
        await self.cast()
        await self.bd(11, 845)
        self.assertIsNone(self.b.cut)
        self.assertEqual(self.b.client.aborts, 0)
        with self.assertRaises(probe.BoundaryError):
            await self.bd(10, 1000)
        self.assertIsNone(self.b.cut)
        self.assertTrue(self.b.boundary_failure['operation']['mp_observed'])
        self.assertFalse(self.b.desired)
        self.assertEqual(self.b.client.aborts, 1)

    async def test_success99_before_hp_fails_boundary(self):
        await self.cast()
        await self.alarm()
        with self.assertRaises(probe.BoundaryError):
            await self.bd(10, 1000)
        self.assertIsNone(self.b.cut)
        self.assertTrue(self.b.boundary_failure['operation']['success_observed'])

    async def test_bc_is_applied_but_cannot_fake_hp_only_cut(self):
        await self.cast()
        values = [0] * 10 + [1000, 845, 1000, 1000]
        await self.b.on_packet(struct.pack('<BB14HHB', 0xbc, 3, *values, 0, 5), 200)
        self.assertIsNone(self.b.cut)
        self.assertEqual(self.b.world['player']['stats'], values)
        with self.assertRaises(probe.BoundaryError):
            await self.bd(10, 1000)
        self.assertIsNone(self.b.cut)

    async def test_stale_epoch_client_world_or_other_request_does_not_cut(self):
        await self.cast()
        saved = (self.b.epoch, self.b.client, self.b.world, self.b.skill_intent)
        saved_zone = self.b.client.zone
        for field in ('epoch', 'client', 'world', 'zone', 'request'):
            self.b.epoch, self.b.client, self.b.world, self.b.skill_intent = saved
            self.b.client.zone = saved_zone
            if field == 'epoch':
                self.b.epoch += 1
            elif field == 'client':
                self.b.client = FakeClient(self.b)
            elif field == 'world':
                self.b.world = world()
            elif field == 'zone':
                self.b.client.zone = FakeClient(self.b).zone
            else:
                self.b.skill_intent = SelfHeal('different', 17, self.b.skill_rx_seq)
            await self.bd(10, 1000)
            self.assertIsNone(self.b.cut, field)
            self.assertEqual(self.b.client.aborts, 0, field)
        self.assertEqual(saved[1].aborts, 0)

    async def test_real_session_invalidation_preserves_unconfirmed_new_epoch(self):
        await self.cast()
        baseline = probe.assets(self.b.world)
        skills = copy.deepcopy(self.b.world['skills'])
        with self.assertRaises(ConnectionResetError):
            await self.bd(10, 1000)
        self.b.set_phase('reconnecting')
        self.assertEqual(self.b.last_skill_operation['status'], 'unconfirmed')
        self.b.epoch += 1
        self.b.client = FakeClient(self.b)
        self.b.world = world()
        self.b.packet_counts = {}  # Production run_session resets per epoch.
        self.b.reset_skill_entry()
        self.b.ready = True
        self.b.phase = 'online'
        await self.bd(11, 850)  # Latest authoritative MP, arbitrary regeneration.
        await self.alarm()     # Late 99 cannot relabel the prior operation.
        probe.verify_recovered(self.b, baseline, skills, 7, self.intent['request_id'])
        self.assertEqual(self.b.world['player']['stats'][11], 850)
        with self.assertRaisesRegex(ValueError, '地图或会话已变化'):
            await self.b.api_post('/api/skill/self-heal', self.intent)
        self.assertEqual(self.b.heal_sends, 1)
        self.assertEqual(self.b.send_epochs, [7])
        self.assertEqual(self.b.client.heals, 0)
        await self.bd(10, 1000)
        self.assertEqual(self.b.client.aborts, 0)

    async def test_strict_hp_length_fails_in_actual_super_without_cut(self):
        await self.cast()
        with self.assertRaisesRegex(ValueError, 'Invalid player stats delta'):
            await self.b.on_packet(b'\xbd\x03\x0a\xe8\x03\x00', 200)
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.b.skill_intent.public()['hp_observed'])

    async def test_logging_whitelist_never_serializes_identity_or_packet(self):
        self.b.emit('entry', entity_id='SECRET', identity='SECRET')
        self.b.emit('snapshot', state={'token': 'SECRET'})
        self.b.emit('protocol', role='login', identity='SECRET')
        self.b.emit('skill_result', target_id='SECRET', identity='SECRET',
                    packet='SECRET', raw_result=1, skill=6, target_kind=3, caster_kind=3)
        self.b.emit('vitals', actor_kind=3, entity_id='SECRET', index=10, value=1000)
        self.b.emit('phase', phase='online', reason='SECRET', retry=0)
        log = (self.output / 'events.ndjson').read_text()
        self.assertNotIn('SECRET', log)
        self.assertNotIn('target_id', log)
        self.assertNotIn('entity_id', log)
        self.assertEqual([r['type'] for r in map(json.loads, log.splitlines())],
                         ['skill_result', 'vitals', 'phase'])

    async def test_failed_checkpoint_still_aborts_owned_connection(self):
        await self.cast()
        def fail():
            raise OSError('synthetic write failure')
        self.b.checkpoint = fail
        with self.assertRaises(OSError):
            await self.bd(10, 1000)
        self.assertEqual(self.b.client.aborts, 1)

    async def test_import_has_no_files_or_network_side_effects(self):
        other = importlib.util.module_from_spec(SPEC)
        with patch.object(Path, 'mkdir', side_effect=AssertionError('Import wrote directory')), \
                patch.object(probe.urllib.request, 'urlopen', side_effect=AssertionError('HTTP forbidden')), \
                patch.object(asyncio, 'open_connection', side_effect=AssertionError('Game login forbidden')):
            SPEC.loader.exec_module(other)
        self.assertTrue(callable(other.main))

    async def test_lifetime_count_ignores_auth_and_survives_epoch_reset(self):
        self.b.trace('send', 'zone', 0x64, 50)
        self.b.trace('send', 'zone', None, 0)
        self.b.trace('send', 'login', 0x98, 11)
        self.assertEqual(self.b.zone_sends, {})
        self.b.trace('send', 'zone', 0x98, 11)
        self.b.epoch += 1
        self.b.packet_counts = {}
        self.assertEqual(self.b.heal_sends, 1)
        self.b.trace('send', 'zone', 0x98, 11)
        self.assertEqual(self.b.heal_sends, 2)
        self.assertEqual(self.b.send_epochs, [7, 8])

    async def test_wait_reports_boundary_failure_and_timeout(self):
        with self.assertRaises(TimeoutError):
            await probe.wait_for(self.b, lambda: False, .001)
        self.b.boundary_failure = {'synthetic': True}
        with self.assertRaises(probe.BoundaryError):
            await probe.wait_for(self.b, lambda: False, 1)

    async def assert_cleanup_closes_owned_runner(self, recorder):
        client = self.b.client
        started = asyncio.Event()

        async def owned_session():
            try:
                started.set()
                await asyncio.Event().wait()
            finally:
                await client.close()

        self.b.runner = asyncio.create_task(owned_session())
        await started.wait()
        report = {'status': 'running'}
        # Use real StandaloneBridge.logout, including runner cancellation,
        # gather, state clearing and offline phase. No mock logout/main call.
        await probe.cleanup_owned(self.b, report, recorder)
        self.assertEqual(client.closes, 1)
        self.assertIsNone(self.b.runner)
        self.assertIsNone(self.b.client)
        self.assertFalse(self.b.desired)
        self.assertEqual(self.b.phase, 'offline')
        self.assertTrue(report['ended_offline'])
        self.assertEqual(report['status'], 'failed')
        self.assertEqual(report['cleanup_checkpoint_error_type'], 'OSError')
        self.assertEqual(report['final_checkpoint_error_type'], 'OSError')

    async def test_checkpoint_exception_cannot_bypass_real_logout(self):
        def recorder(label):
            raise OSError('synthetic checkpoint failure')
        await self.assert_cleanup_closes_owned_runner(recorder)

    async def test_disk_failure_even_during_offline_emit_still_closes_runner(self):
        def recorder(label):
            probe.save_json(self.output / 'report.json', {'step': label})
        # Path.open is also used by phase logging during real logout. Closing
        # the owned runner must precede and survive this additional failure.
        with patch.object(Path, 'open', side_effect=OSError('synthetic disk failure')):
            await self.assert_cleanup_closes_owned_runner(recorder)


if __name__ == '__main__':
    unittest.main()
