"""T439 synthetic boundary tests: production dispatcher, no network or main var."""
import _paths
import asyncio
import contextlib
import io
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import socket
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import standalone
import test_standalone
import test_pet_summon_session as fixture
from test_skill_allocation_session import success, balance

SPEC = importlib.util.spec_from_file_location(
    'allocation_recovery_probe', _paths.ROOT / 'tests/browser/test_skill_allocation_recovery.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class BoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Existing fixture redirects BOTH bridge and standalone RUNTIME before
        # constructor; all creation/reward stores use only the temporary tree.
        with patch.object(test_standalone, 'StandaloneBridge', probe.Probe):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        guard = patch.object(socket, 'socket', side_effect=AssertionError('Network forbidden'))
        guard.start()
        self.addCleanup(guard.stop)
        self.b._selected_character = deepcopy(probe.IDENTITY)
        self.b.client.character.update(probe.IDENTITY)
        self.b.world['player'].update(name=probe.IDENTITY['name'], gold=9000)
        self.b.reset_starter_reward_entry()
        await self.b.on_packet(b'\x4a\x01' + struct.pack('<BBH4x', 1, 1, 3), 101)
        await self.b.on_packet(balance(2), 102)
        self.b.client.zone.trace = self.b.trace
        self.frames.clear()
        self.b.zone_sends.clear()
        self.obj = dict(epoch=self.b.epoch, request_id='synthetic-once', skill=1, points=1,
                        expected=deepcopy(probe.EXPECTED))

    async def asyncTearDown(self):
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def send(self):
        self.b.arm(self.obj)
        response = await self.b.api_post('/api/skills/allocate', self.obj)
        self.assertEqual(response['status'], 'pending')
        self.assertEqual(self.b.allocation_sends, 1)
        return response

    async def receive(self, body):
        await self.b.on_packet(body, 110 + self.b.skill_rx_seq)

    async def test_47_first_applies_then_raises_before_buffered46(self):
        await self.send()
        consumed = []
        async def buffered():
            for body in (success(level=1, allocated=4), balance(1)):
                consumed.append(body[0])
                await self.receive(body)
        with self.assertRaises(ConnectionResetError):
            await buffered()
        self.assertEqual(consumed, [0x47])
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['skills'], [probe.AFTER])
        self.assertEqual(self.b.world['skill_points'], 2)
        self.assertEqual(self.b.cut['operation']['status'], 'pending')
        self.assertIsNone(self.b.cut['operation']['observed']['skill_points'])
        self.assertNotIn('deadbeef', json.dumps(self.b.cut))
        self.assertEqual(len(self.frames), 1)

    async def test_46_first_applies_then_raises_before_buffered47(self):
        await self.send()
        with self.assertRaises(ConnectionResetError):
            await self.receive(balance(1))
        self.assertEqual(self.b.cut['opcode'], 0x46)
        self.assertEqual(self.b.world['skills'], [probe.BEFORE])
        self.assertEqual(self.b.world['skill_points'], 1)
        self.assertIsNone(self.b.cut['operation']['observed']['result'])
        self.assertEqual(self.b.skill_allocation_pending['receipt']['result']['status'], 'pending')

    async def test_unchanged46_is_failure_not_successful_cut(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError):
            await self.receive(balance(2))
        self.assertIsNone(self.b.cut)
        self.assertIsNotNone(self.b.boundary_failure)
        self.assertFalse(self.b.desired)
        self.assertTrue(self.aborted)

    async def test_malformed47_or_rejection_fail_closed(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError):
            await self.receive(success(level=1, allocated=4)[:-1])
        self.assertIsNone(self.b.cut)
        self.assertEqual(self.b.world['skills'], [probe.BEFORE])
        self.assertEqual(self.b.skill_allocation_operation_view()['status'], 'conflict')

    async def test_global_rejection_cannot_count_as_partial_success(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError):
            await self.receive(b'\x47\x01')
        self.assertIsNone(self.b.cut)
        self.assertEqual(self.b.skill_allocation_operation_view()['status'], 'rejected')

    async def test_old_context_does_not_abort_replacement_zone(self):
        await self.send()
        old_zone = self.b.client.zone
        replacement = SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(
            abort=lambda: self.fail('replacement aborted'))))
        self.b.client.zone = replacement
        with self.assertRaises(probe.BoundaryError):
            await self.receive(balance(1))
        self.assertFalse(self.aborted)
        self.b.client.zone = old_zone

    async def test_unarmed_entry_receipts_do_not_cut(self):
        await self.receive(balance(2))
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.aborted)
        self.assertEqual(self.frames, [])

    async def test_single_attempt_even_validation_failure(self):
        self.b.arm(self.obj)
        self.b.world['skill_points'] = 0
        with self.assertRaises(ValueError):
            await self.b.allocate_skill_points(self.obj)
        self.b.world['skill_points'] = 2
        with self.assertRaises(AssertionError):
            await self.b.allocate_skill_points(self.obj)
        with self.assertRaises(AssertionError):
            self.b.arm(self.obj)
        self.assertEqual(self.frames, [])

    async def test_cancelled_drain_and_repeat_never_send_again(self):
        entered = asyncio.Event()
        async def block():
            entered.set()
            await asyncio.Event().wait()
        self.drain_hook = block
        self.b.arm(self.obj)
        task = asyncio.create_task(self.b.allocate_skill_points(self.obj))
        await asyncio.wait_for(entered.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(len(self.frames), 1)
        with self.assertRaises(AssertionError):
            await self.b.allocate_skill_points(self.obj)
        self.assertEqual(self.b.skill_allocation_operation_view()['status'], 'unconfirmed')

    async def test_missing_boundary_timeout_is_failure_and_no_replay(self):
        await self.send()
        with self.assertRaises(TimeoutError):
            await probe.wait_for(self.b, lambda: self.b.cut is not None, .001)
        with patch('skill_allocation_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()
        self.assertIsNone(self.b.cut)
        self.assertEqual(self.b.skill_allocation_operation_view()['status'], 'unconfirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_reentry_history_and_late_timer_cannot_backfill(self):
        await self.send()
        with self.assertRaises(ConnectionResetError):
            await self.receive(success(level=1, allocated=4))
        operation = self.b.skill_allocation_pending
        self.b.set_phase('reconnecting')
        expected = deepcopy(self.b.cut['operation']) | {'status': 'unconfirmed'}
        self.assertEqual(self.b.last_skill_allocation_operation, expected)
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.world.update(skills=[deepcopy(probe.AFTER)], skill_points=1,
                            skills_snapshot_complete=True, pets_snapshot_complete=True)
        self.b.reset_shop_purchase_entry()
        self.assertEqual(self.b.skill_allocation_operation_view(), expected | {'prior_session': True})
        self.assertEqual(self.b.skill_allocation_operations_view(), [])
        self.aborted = False
        with patch('skill_allocation_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()
        self.b._recover_skill_allocation(operation)
        self.assertFalse(self.aborted)
        self.assertEqual(self.b.skill_allocation_operation_view(), expected | {'prior_session': True})
        with self.assertRaises(AssertionError):
            await self.b.allocate_skill_points(self.obj)
        self.assertEqual(len(self.frames), 1)

    async def test_manual_then_automatic_selection_uses_production_binding(self):
        _, protected = probe.baseline()
        rows = deepcopy(protected) + [dict(**probe.IDENTITY, type=0, level=6, stats=[8569, 0, 0],
                                          pets=[], status=0, status_time=604800)]
        self.b.protected = protected
        self.b._selected_character = None
        self.b.desired = True
        task = asyncio.create_task(self.b.choose_character(self.b.client, rows))
        await asyncio.sleep(0)
        selection = self.b.character_selection
        await self.b.select_character(dict(epoch=self.b.epoch, selection_id=selection['selection_id'], **probe.IDENTITY))
        self.assertEqual(await task, probe.IDENTITY)
        self.b.set_phase('reconnecting')
        self.b.epoch += 1
        self.assertEqual(await self.b.choose_character(self.b.client, rows), probe.IDENTITY)
        self.assertEqual([r['automatic'] for r in self.b.selections], [False, True])
        rows[0]['level'] -= 1
        with self.assertRaises(AssertionError):
            await self.b.choose_character(self.b.client, rows)

    async def test_failure_checkpoint_still_aborts_owned_zone(self):
        await self.send()
        self.b.checkpoint = lambda: (_ for _ in ()).throw(OSError('synthetic write failure'))
        with self.assertRaises(OSError):
            await self.receive(balance(1))
        self.assertTrue(self.aborted)
        self.assertIsNotNone(self.b.cut)
        self.assertFalse(self.b.armed)

    async def test_cleanup_checkpoint_error_still_normal_logout(self):
        report = dict(status='passed')
        # Actual logout/reset is exercised; only socket owner is synthetic.
        self.b.last_connection_close = dict(epoch=self.b.epoch, complete=True,
                                            roles=['login', 'manager', 'zone'])
        self.b.client.connections = []
        await probe.cleanup_owned(self.b, report,
                                  lambda _: (_ for _ in ()).throw(OSError('synthetic disk')))
        self.assertEqual(report['status'], 'failed')
        self.assertTrue(report['ended_offline'])
        self.assertFalse(self.b.desired)


class EntrypointTests(unittest.IsolatedAsyncioTestCase):
    async def test_digest_and_missing_live_optin_never_touch_live_constructor(self):
        with patch.object(probe, 'Probe', side_effect=AssertionError('live constructor forbidden')), \
                patch.object(probe, 'persistent_epoch', side_effect=AssertionError('journal forbidden')), \
                patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                await probe.main(['--print-source-digest'])
            self.assertIn('source_digest', json.loads(output.getvalue()))
            with self.assertRaisesRegex(AssertionError, 'Explicit root lease'):
                await probe.main([])
            with self.assertRaisesRegex(AssertionError, 'Pinned source digest'):
                await probe.main(['--exclusive-root-lease', '--allow-one-real-allocation',
                                  '--gateway-stopped', '--source-digest', 'wrong', '--source-commit', 'wrong'])


class PreflightTests(unittest.TestCase):
    def test_pinned_baseline_projection_omits_raw_pet_data(self):
        value, protected = probe.baseline()
        self.assertEqual(value['skill_points'], 2)
        self.assertEqual(len(protected), 2)
        self.assertEqual(len(value['pets']), 6)
        self.assertNotIn('record_hex', json.dumps(value))
        self.assertNotIn('raw_hash', json.dumps(value))

    def test_offline_state_requires_exact_epoch_and_normal_close(self):
        state = dict(mode='standalone', phase='offline', epoch=77, connected=False,
                     ready=False, world=None, retry=0,
                     transport={'last_close': dict(epoch=76, complete=True, roles=['login', 'manager', 'zone'])})
        probe.verify_offline(state, 77, 76)
        for changes in ({'epoch': 76}, {'connected': True}, {'ready': True}, {'world': {}}, {'retry': 1}):
            with self.assertRaises(AssertionError):
                probe.verify_offline(state | changes, 77, 76)
        with self.assertRaises(AssertionError):
            probe.verify_offline(state, 77, 75)

    def test_fresh_start_requires_explicit_mode_null_close_and_omitted_close_epoch(self):
        state = dict(mode='standalone', phase='offline', epoch=84, connected=False,
                     ready=False, world=None, retry=0, transport={'last_close': None})
        args = probe.parser().parse_args(['--fresh-start', '--expected-offline-epoch', '84'])
        self.assertTrue(args.fresh_start)
        self.assertIsNone(args.expected_close_epoch)
        probe.verify_offline(state, args.expected_offline_epoch, args.expected_close_epoch, fresh=args.fresh_start)
        with self.assertRaises(AssertionError):
            probe.verify_offline(state, 84, None)
        for close_epoch in (83, 0, False):
            with self.subTest(close_epoch=close_epoch), self.assertRaises(AssertionError):
                probe.verify_offline(state, 84, close_epoch, fresh=True)
        old_close = dict(epoch=83, complete=True, roles=['login', 'manager', 'zone'])
        for changes in ({'epoch': 83}, {'retry': 1}, {'connected': True}, {'ready': True}, {'world': {}},
                        {'transport': {}}, {'transport': {'last_close': old_close}}):
            with self.subTest(changes=changes), self.assertRaises(AssertionError):
                probe.verify_offline(state | changes, 84, None, fresh=True)
        with self.assertRaises(AssertionError):
            probe.verify_offline(state, 84, None, fresh=1)
        probe.verify_offline(state | {'transport': {'last_close': old_close}}, 84, 83)

    def test_persistent_preflight_reads_only_isolated_registry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            path = root / 'var/starter-reward-characters/registry.json'
            path.parent.mkdir(parents=True)
            record = dict(schema='lrmm-starter-reward-registry-v1', revision=1, epoch_high_water=77,
                          epoch_state='ready', legacy_digest=None, characters={})
            path.write_text(json.dumps(record))
            with patch.object(probe, 'ROOT', root):
                self.assertEqual(probe.persistent_epoch(77)['epoch_high_water'], 77)
                with self.assertRaises(AssertionError):
                    probe.persistent_epoch(76)
                record['epoch_state'] = 'advancing'
                path.write_text(json.dumps(record))
                with self.assertRaises(AssertionError):
                    probe.persistent_epoch(77)

    def test_digest_and_help_never_construct_bridge_or_read_journal(self):
        with patch.object(probe, 'Probe', side_effect=AssertionError('live constructor forbidden')), \
                patch.object(probe, 'persistent_epoch', side_effect=AssertionError('journal forbidden')), \
                patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            # CLI parsing help exits before event-loop creation in this unit call.
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as caught:
                probe.parser().parse_args(['--help'])
            self.assertEqual(caught.exception.code, 0)
            self.assertTrue(probe.hashes())

    def endpoint_bridge(self):
        value, _ = probe.baseline()
        world = deepcopy(value)
        world.update(pets_snapshot_complete=True, skills_snapshot_complete=True,
                     quests_snapshot_complete=True, combat={'target': None}, pickup_pending={})
        world['player'].update(hp=22, max_hp=22)
        bridge = SimpleNamespace(world=world, phase='online', ready=True, loaded=True, pending=None,
                                 _selected_character=deepcopy(probe.IDENTITY),
                                 client=SimpleNamespace(character=deepcopy(probe.IDENTITY)))
        return bridge, value

    def test_selected_assets_detects_protected_changes_and_wrong_owner(self):
        bridge, value = self.endpoint_bridge()
        probe.verify_assets(bridge, value)
        for field in ('inventory', 'pets', 'quests', 'map', 'skills', 'skill_points'):
            original = deepcopy(bridge.world[field])
            bridge.world[field] = None
            with self.subTest(field=field), self.assertRaises((AssertionError, AttributeError)):
                probe.verify_assets(bridge, value)
            bridge.world[field] = original
        bridge._selected_character = {'slot': 0, 'name': 'arlen1707'}
        with self.assertRaises(AssertionError):
            probe.verify_assets(bridge, value)

    def test_recovery_verifier_rejects_backfill_and_extra48(self):
        bridge, value = self.endpoint_bridge()
        bridge.world.update(skills=[deepcopy(probe.AFTER)], skill_points=1)
        receipt = dict(kind='allocate_skill_sp', request_id='test', epoch=78, skill=1, points=1,
                       expected=deepcopy(probe.EXPECTED), status='pending',
                       observed=dict(skill_points=1, result=None))
        bridge.cut = dict(operation=deepcopy(receipt), entry_generation=2)
        bridge.epoch, bridge.entry_generation, bridge.retry = 79, 5, 1
        bridge.last_connection_close = dict(epoch=78, complete=True, roles=['login', 'manager', 'zone'])
        bridge.allocation_sends, bridge.send_epochs = 1, [78]
        bridge.zone_sends = {'105': 2, '72': 1}
        bridge.selections = [dict(automatic=False), dict(automatic=True)]
        bridge.last_skill_allocation_operation = receipt | {'status': 'unconfirmed'}
        history = deepcopy(bridge.last_skill_allocation_operation) | {'prior_session': True}
        bridge.skill_allocation_operation_view = lambda: history
        bridge.skill_allocation_operations_view = lambda: []
        bridge.skill_allocation_pending = None
        probe.verify_recovered(bridge, value, 78)
        history['observed']['result'] = dict(status=0, success=[probe.AFTER], failure=[])
        with self.assertRaises(AssertionError):
            probe.verify_recovered(bridge, value, 78)
        history['observed']['result'] = None
        bridge.allocation_sends = 2
        with self.assertRaises(AssertionError):
            probe.verify_recovered(bridge, value, 78)


class FinalBudgetTests(unittest.TestCase):
    def test_business_send_during_cleanup_cannot_keep_passed(self):
        good = dict(attempted=True, cut={'epoch':85}, allocation_sends=1,
                    send_epochs=[85], zone_sends={'105':2, '72':1})
        probe.verify_final_budget(SimpleNamespace(**good))
        for changed in ({'allocation_sends':2}, {'send_epochs':[85,86]},
                        {'zone_sends':{'105':2,'72':1,'166':1}},
                        {'zone_sends':{'105':2,'72':2}}, {'attempted':False}):
            with self.subTest(changed=changed), self.assertRaises(AssertionError):
                probe.verify_final_budget(SimpleNamespace(**(good|changed)))


if __name__ == '__main__':
    unittest.main()
