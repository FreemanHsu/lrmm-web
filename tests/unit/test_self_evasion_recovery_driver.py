"""T452 synthetic production-dispatch tests. No socket, credentials or real var."""
import _paths
import asyncio
import contextlib
from copy import deepcopy
import importlib.util
import io
import json
import os
import subprocess
import sys
from pathlib import Path
import socket
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import test_self_evasion_session as fixture
from self_evasion_session import PROFILE

SPEC = importlib.util.spec_from_file_location('self_evasion_recovery_probe',
    _paths.ROOT / 'tests/browser/test_self_evasion_recovery.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class SyntheticProbe(probe.Probe):
    def _evasion_profile(self):
        return deepcopy(PROFILE)


class BoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(fixture, 'EvasionBridge', SyntheticProbe):
            await fixture.SelfEvasionSessionTests.asyncSetUp(self)
        guard = patch.object(socket, 'socket', side_effect=AssertionError('Network forbidden'))
        guard.start()
        self.addCleanup(guard.stop)
        self.b._selected_character = deepcopy(probe.IDENTITY)
        self.b.client.character.update(probe.IDENTITY)
        self.b.world['player'].update(name=probe.IDENTITY['name'], gold=9000)
        self.b.reset_starter_reward_entry()
        self.b.client.zone.trace = self.b.trace
        self.b.zone_sends.clear()
        self.frames.clear()

    async def asyncTearDown(self):
        await fixture.SelfEvasionSessionTests.asyncTearDown(self)

    receive = fixture.SelfEvasionSessionTests.receive
    mp = fixture.SelfEvasionSessionTests.mp
    alarm = fixture.SelfEvasionSessionTests.alarm
    effect = fixture.SelfEvasionSessionTests.effect

    async def send(self):
        self.b.arm(self.obj)
        response = await self.b.api_post('/api/skill/self-evasion', self.obj)
        self.assertEqual(response['status'], 'pending')
        self.assertEqual(self.b.cast_sends, 1)
        return response

    async def test_applied_mp_raises_before_buffered_ack_frames(self):
        await self.send()
        consumed = []
        async def buffered():
            for name, action in (('mp', self.mp), ('99', self.alarm), ('45', self.effect)):
                consumed.append(name)
                await action()
        with self.assertRaises(ConnectionResetError):
            await buffered()
        self.assertEqual(consumed, ['mp'])
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['player']['stats'][11], 93)
        self.assertEqual(self.b.cut['operation']['status'], 'pending')
        self.assertTrue(self.b.cut['operation']['mp_observed'])
        self.assertFalse(self.b.cut['operation']['success_observed'])
        self.assertFalse(self.b.cut['operation']['effect_observed'])
        self.assertEqual(len(self.frames), 1)
        self.assertNotIn('FAKE', json.dumps(self.b.cut))

    async def test_growth_waits_then_exact_adjacent_debit_cuts(self):
        self.b.world['player']['stats'][11]=90;self.obj['expected']['mp']=90
        await self.send();await self.mp(91)
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.aborted)
        with self.assertRaises(ConnectionResetError):await self.mp(84)
        self.assertEqual(self.b.cut['mp_evidence']['before'],91)
        self.assertEqual(self.b.cut['mp_evidence']['after'],84)
        self.assertEqual(self.b.cut['stats'][11],84)
        self.assertTrue(self.b.cut['operation']['mp_observed'])
        self.assertEqual(self.b.cut['operation']['expected']['mp'],90)

    async def test_full_bc_can_supply_actual_mp_boundary(self):
        await self.send()
        stats = deepcopy(self.b.world['player']['stats'])
        stats[11] = 93
        with self.assertRaises(ConnectionResetError):
            await self.receive(struct.pack('<BB14HHB', 0xbc, 3, *stats, self.b.world['player']['free_points'], self.b.world['player']['budget']))
        self.assertEqual(self.b.cut['opcode'], 0xbc)
        self.assertEqual(self.b.cut['stats'][11], 93)

    async def test_one_ack_before_mp_is_still_partial(self):
        await self.send()
        await self.alarm()
        with self.assertRaises(ConnectionResetError):
            await self.mp()
        self.assertTrue(self.b.cut['operation']['success_observed'])
        self.assertFalse(self.b.cut['operation']['effect_observed'])

    async def test_effect_before_mp_is_still_partial(self):
        await self.send()
        await self.effect()
        with self.assertRaises(ConnectionResetError):
            await self.mp()
        self.assertTrue(self.b.cut['operation']['effect_observed'])
        self.assertFalse(self.b.cut['operation']['success_observed'])
        self.assertEqual(self.b.cut['effects']['effects'], [dict(skill=1, effect=1)])

    async def test_acks_without_mp_never_cut_or_claim_success(self):
        await self.send()
        await self.alarm()
        await self.effect()
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.aborted)
        with patch('self_evasion_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()
        self.assertEqual(self.b.last_skill_operation['status'], 'unconfirmed')
        self.assertEqual(len(self.frames), 1)

    async def test_complete_confirmation_before_cut_is_failed_experiment(self):
        await self.send()
        await self.alarm()
        await self.effect()
        with self.assertRaises(probe.BoundaryError):
            await self.mp()
        self.assertIsNone(self.b.cut)
        self.assertEqual(self.b.last_skill_operation['status'], 'confirmed')
        self.assertFalse(self.b.desired)
        self.assertEqual(len(self.frames), 1)

    async def test_unchanged_mp_and_other_stats_do_not_cut(self):
        await self.send()
        await self.mp(100)
        await self.receive(struct.pack('<BBBH', 0xbd, 3, 10, 100))
        self.assertIsNone(self.b.cut)
        self.assertFalse(self.aborted)
        self.assertFalse(self.b.world['skill_operation']['mp_observed'])

    async def test_wrong_deduction_conflicts_instead_of_cut(self):
        await self.send()
        with self.assertRaises(probe.BoundaryError):
            await self.mp(92)
        self.assertIsNone(self.b.cut)
        self.assertEqual(self.b.last_skill_operation['status'], 'conflict')
        self.assertFalse(self.b.desired)

    async def test_stale_owner_does_not_abort_replacement(self):
        await self.send()
        old = self.b.client.zone
        self.b.client.zone = SimpleNamespace(writer=SimpleNamespace(transport=SimpleNamespace(
            abort=lambda: self.fail('replacement aborted'))))
        with self.assertRaises(probe.BoundaryError):
            await self.mp()
        self.assertFalse(self.aborted)
        self.b.client.zone = old

    async def test_attempt_consumed_before_validation_and_never_retried(self):
        self.b.arm(self.obj)
        self.b.world['player']['stats'][11] = 0
        with self.assertRaises(ValueError):
            await self.b.cast_self_evasion(self.obj)
        self.b.world['player']['stats'][11] = 100
        with self.assertRaises(AssertionError):
            await self.b.cast_self_evasion(self.obj)
        with self.assertRaises(AssertionError):
            self.b.arm(self.obj)
        self.assertEqual(self.frames, [])

    async def test_cancelled_drain_never_allows_second_cast(self):
        entered = asyncio.Event()
        async def block():
            entered.set()
            await asyncio.Event().wait()
        self.drain_hook = block
        self.b.arm(self.obj)
        task = asyncio.create_task(self.b.cast_self_evasion(self.obj))
        await asyncio.wait_for(entered.wait(), 1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        with self.assertRaises(AssertionError):
            await self.b.cast_self_evasion(self.obj)
        self.assertEqual(len(self.frames), 1)
        self.assertEqual(self.b.last_skill_operation['status'], 'unconfirmed')

    async def test_reentry_full_effects_and_late_timer_cannot_backfill(self):
        await self.send()
        with self.assertRaises(ConnectionResetError):
            await self.mp()
        operation = self.b._evasion_active()
        expected = dict(deepcopy(self.b.cut['operation']), status='unconfirmed')
        self.b.set_phase('reconnecting')
        self.assertEqual(self.b.last_skill_operation, expected)
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.world['player']['effects'] = [dict(kind=1, slot=1)]
        self.b.reset_skill_entry()
        self.b.reset_skill_effect_entry()
        self.assertEqual(self.b.world['skill_operation'], dict(expected, prior_session=True))
        self.assertEqual(probe.effect_view(self.b)['effects'], [dict(skill=1, effect=1)])
        self.aborted = False
        with patch('self_evasion_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()
        self.b._recover_evasion(operation)
        self.assertFalse(self.aborted)
        self.assertEqual(self.b.world['skill_operation'], dict(expected, prior_session=True))
        self.assertEqual(self.b.skill_requests, {})
        self.assertEqual(len(self.frames), 1)
        with self.assertRaises(AssertionError):
            await self.b.cast_self_evasion(self.obj)

    async def test_checkpoint_failure_still_aborts_owned(self):
        await self.send()
        self.b.checkpoint = lambda: (_ for _ in ()).throw(OSError('synthetic disk'))
        with self.assertRaises(OSError):
            await self.mp()
        self.assertIsNotNone(self.b.cut)
        self.assertTrue(self.aborted)
        self.assertFalse(self.b.desired)

    async def test_cleanup_record_failure_still_normally_closes(self):
        report = dict(status='passed')
        self.b.last_connection_close = dict(epoch=self.b.epoch, complete=True, roles=['login', 'manager', 'zone'])
        self.b.client.connections = []
        await probe.cleanup_owned(self.b, report, lambda _: (_ for _ in ()).throw(OSError('synthetic disk')))
        self.assertEqual(report['status'], 'failed')
        self.assertTrue(report['ended_offline'])
        self.assertTrue(report['normal_close_verified'])


def prior_fixture():
    saved = probe.read_json(probe.ROOT / probe.SAVED)
    value = deepcopy(next(r['selected_public'] for r in saved['steps'] if r['step'] == 'before_normal_close'))
    value.update(pets_snapshot_complete=True, skills_snapshot_complete=True, quests_snapshot_complete=True)
    value['player']['stats'][11] = 9
    intent = dict(epoch=90, request_id='synthetic-prior', expected=dict(skill=1, level=1, mp=15))
    receipt = dict(kind='self_evasion', status='confirmed', request_id=intent['request_id'], epoch=90,
                   expected=dict(mp=15, cost=7, effect=1), raw_result=1,
                   mp_observed=True, success_observed=True, effect_observed=True)
    return dict(tool='T451', status='observed', actual_game_server=True, synthetic_events=False, errors=[],
                ended_offline=True, source_hashes_stable=True, assets_stable=True, cancel_zero_post=True,
                refresh_zero_action=True, receipt=receipt, intent=intent,
                closes=[dict(epoch=90, complete=True, roles=['login', 'manager', 'zone'])],
                final_packet_counts={'zone:send:152': 1}, entry_public=deepcopy(value), cast_public=deepcopy(value), after_public=value,
                protected_full_rows=probe.read_json(probe.ROOT / probe.base.BASELINE)['protected_full_rows'])


class PreflightTests(unittest.IsolatedAsyncioTestCase):
    async def test_import_help_digest_bad_arguments_no_network_or_journal(self):
        with patch.object(probe, 'Probe', side_effect=AssertionError('constructor forbidden')), \
                patch.object(probe, 'persistent_epoch', side_effect=AssertionError('journal forbidden')), \
                patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
                probe.parser().parse_args(['--help'])
            with contextlib.redirect_stdout(io.StringIO()) as output:
                await probe.main(['--print-source-digest'])
            self.assertIn('source_digest', json.loads(output.getvalue()))
            with self.assertRaisesRegex(AssertionError, 'Explicit root lease'):
                await probe.main([])
            with self.assertRaisesRegex(AssertionError, 'Pinned source digest'):
                await probe.main(['--exclusive-root-lease', '--allow-one-real-cast', '--gateway-stopped',
                                  '--source-digest', 'wrong', '--source-commit', 'wrong'])
            with self.assertRaisesRegex(AssertionError, 'Duplicate'):
                await probe.main(['--print-source-digest', '--print-source-digest'])
            with self.assertRaisesRegex(AssertionError, 'Digest cannot execute'):
                await probe.main(['--print-source-digest', '--allow-one-real-cast'])

    def test_prior_sha_and_actual_normal_close_full_assets_required(self):
        good = prior_fixture()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory).resolve() / 'prior.json'
            probe.save_json(path, good)
            reference, protected = probe.baseline(path, probe.sha(path))
            self.assertEqual(reference['player']['stats'][11], 9)
            self.assertEqual(reference['skill_points'], 1)
            self.assertEqual(len(protected), 2)
            with self.assertRaises(AssertionError):
                probe.baseline(path, '0' * 64)
            cases = [dict(status='passed'), dict(ended_offline=False), dict(closes=[]), dict(synthetic_events=True),
                     dict(final_packet_counts={'zone:send:152': 2}), dict(source_hashes_stable=False)]
            for change in cases:
                probe.save_json(path, good | change)
                with self.subTest(change=change), self.assertRaises(AssertionError):
                    probe.baseline(path, probe.sha(path))
            bad = deepcopy(good)
            bad['after_public']['skills'][0]['allocated_sp'] += 1
            probe.save_json(path, bad)
            with self.assertRaises(AssertionError):
                probe.baseline(path, probe.sha(path))
            bad = deepcopy(good)
            bad['entry_public']['pets_snapshot_complete'] = False
            probe.save_json(path, bad)
            with self.assertRaises(AssertionError):
                probe.baseline(path, probe.sha(path))

    def test_mp_can_regenerate_but_no_other_stats_or_assets_can_change(self):
        a = probe.selected(prior_fixture()['after_public'])
        b = deepcopy(a)
        b['player']['stats'][11] = 15
        probe.stable(a, b)
        for field in ('gold', 'free_points', 'level'):
            bad = deepcopy(b)
            bad['player'][field] += 1
            with self.subTest(field=field), self.assertRaises(AssertionError):
                probe.stable(a, bad)
        for index in (1, 10, 13):
            bad = deepcopy(b)
            bad['player']['stats'][index] += 1
            with self.subTest(index=index), self.assertRaises(AssertionError):
                probe.stable(a, bad)

    def test_fresh_offline_requires_null_close_exact_epoch(self):
        state = dict(mode='standalone', phase='offline', epoch=91, connected=False, ready=False,
                     world=None, retry=0, transport={'last_close': None})
        probe.verify_offline(state, 91, None, fresh=True)
        for changes in ({'epoch': 90}, {'retry': 1}, {'world': {}}, {'transport': {}}, {'connected': True}):
            with self.assertRaises(AssertionError):
                probe.verify_offline(state | changes, 91, None, fresh=True)
        with self.assertRaises(AssertionError):
            probe.verify_offline(state, 91, 90, fresh=True)

    def test_source_hash_covers_production_effect_and_all_four_driver_files(self):
        hashes = probe.hashes()
        self.assertTrue(set(probe.OWN) <= hashes.keys())
        self.assertTrue({'gateway/self_evasion_session.py', 'gateway/evasion_profile.py',
                         'gateway/skill_effect_session.py', 'gateway/client.py'} <= hashes.keys())

    def test_final_budget_includes_extra_cast_or_other_action_during_cleanup(self):
        good = dict(attempted=True, cut={'epoch': 92}, cast_sends=1, send_epochs=[92], zone_sends={'105': 2, '152': 1})
        probe.verify_final_budget(SimpleNamespace(**good))
        for change in (dict(cast_sends=2), dict(send_epochs=[92, 93]), dict(zone_sends={'105': 2, '152': 2}),
                       dict(zone_sends={'105': 2, '152': 1, '72': 1}), dict(attempted=False)):
            with self.subTest(change=change), self.assertRaises(AssertionError):
                probe.verify_final_budget(SimpleNamespace(**(good | change)))


    def test_source_freeze_rejects_changed_source_head_prior_or_offline(self):
        args = SimpleNamespace(prior_report=Path('prior'), prior_report_sha256='prior-sha',
                               offline_state=Path('offline'), offline_state_sha256='offline-sha')
        def digest(path):
            return {'prior': 'prior-sha', 'offline': 'offline-sha'}[str(path)]
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')), \
                patch.object(probe, 'hashes', return_value={'a': 'one'}) as hashes, \
                patch.object(probe, 'commit', return_value='head') as head, \
                patch.object(probe, 'sha', side_effect=digest) as sha:
            probe.frozen_inputs(args, {'a': 'one'}, 'head')
            hashes.return_value = {'a': 'two'}
            with self.assertRaisesRegex(AssertionError, 'Frozen'):
                probe.frozen_inputs(args, {'a': 'one'}, 'head')
            hashes.return_value = {'a': 'one'}
            head.return_value = 'different'
            with self.assertRaisesRegex(AssertionError, 'Frozen'):
                probe.frozen_inputs(args, {'a': 'one'}, 'head')
            head.return_value = 'head'
            for key in ('prior', 'offline'):
                sha.side_effect = lambda path, key=key: 'changed' if str(path) == key else digest(path)
                with self.assertRaisesRegex(AssertionError, 'Frozen'):
                    probe.frozen_inputs(args, {'a': 'one'}, 'head')

    def test_shell_help_digest_or_bad_optin_never_start_ssh(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            marker = root / 'ssh-called'
            fake = root / 'ssh'
            fake.write_text('#!/bin/sh\ntouch "' + str(marker) + '"\nexit 99\n')
            fake.chmod(0o755)
            env = dict(os.environ, PATH=str(root) + ':' + os.environ['PATH'], LRMM_PYTHON=sys.executable,
                       PYTHONDONTWRITEBYTECODE='1')
            for args, code in ((['--help', '--gateway-stopped'], 0), (['--print-source-digest'], 0), ([], 1),
                               (['--print-source-digest', '--allow-one-real-cast'], 1)):
                result = subprocess.run(['sh', str(probe.ROOT / probe.OWN[2]), *args], env=env,
                                        capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, code)
                self.assertFalse(marker.exists())

    def endpoint_bridge(self):
        reference = probe.selected(prior_fixture()['after_public'])
        world = deepcopy(reference)
        world.update(pets_snapshot_complete=True, skills_snapshot_complete=True, quests_snapshot_complete=True,
                     combat={'target': None}, pickup_pending={})
        world['player'].update(entity_id=7, cell=[92, 112], hp=22, max_hp=22)
        state = dict(epoch=93, kind=3, entity=7, complete=True, effects=[], known_absent=[])
        world['skill_effects'] = state
        receipt = dict(kind='self_evasion', request_id='cut', epoch=92, expected=dict(mp=15,cost=7,effect=1),
                       status='pending', mp_observed=True, success_observed=False, effect_observed=False)
        history = dict(deepcopy(receipt), status='unconfirmed')
        world['skill_operation'] = dict(deepcopy(history), prior_session=True)
        bridge = SimpleNamespace(world=world, phase='online', ready=True, loaded=True, pending=None,
            _selected_character=deepcopy(probe.IDENTITY), client=SimpleNamespace(character=dict(**probe.IDENTITY, type=0)),
            _skill_effect_state=SimpleNamespace(public=lambda: deepcopy(state)),
            cut=dict(operation=receipt, epoch=92, entry_generation=2), epoch=93, retry=1, cast_retry=0, entry_generation=5,
            cast_sends=1, send_epochs=[92], last_connection_close=dict(epoch=92, complete=True, roles=['login','manager','zone']),
            last_skill_operation=history, skill_intent=None, skill_requests={}, _evasion_active=lambda: None,
            selections=[dict(automatic=False),dict(automatic=True)], zone_sends={'105':2,'152':1},
            effect_observations=[dict(opcode=0x66,epoch=93,state=deepcopy(state))])
        return bridge, reference

    def test_recovered_current_effects_allow_natural_expiry_but_reject_old_receipt_backfill(self):
        bridge, reference = self.endpoint_bridge()
        probe.verify_recovered(bridge, reference, 92)
        bridge.world['player']['stats'][11] = 15
        probe.verify_recovered(bridge, reference, 92)
        bridge.world['skill_operation']['effect_observed'] = True
        with self.assertRaisesRegex(AssertionError, 'backfilled'):
            probe.verify_recovered(bridge, reference, 92)
        bridge.world['skill_operation']['effect_observed'] = False
        bridge.world['skill_effects']['complete'] = False
        with self.assertRaises(AssertionError):
            probe.verify_recovered(bridge, reference, 92)

    def test_recovered_retry_is_relative_to_precast_baseline(self):
        bridge,reference=self.endpoint_bridge()
        bridge.cast_retry=1;bridge.retry=2
        probe.verify_recovered(bridge,reference,92)
        bridge.retry=1
        with self.assertRaises(AssertionError):probe.verify_recovered(bridge,reference,92)

    def test_recovered_rejects_missing_complete66_or_changed_stable_assets(self):
        bridge, reference = self.endpoint_bridge()
        bridge.effect_observations = []
        with self.assertRaisesRegex(AssertionError, 'recovery66'):
            probe.verify_recovered(bridge, reference, 92)
        bridge, reference = self.endpoint_bridge()
        bridge.world['player']['gold'] += 1
        with self.assertRaises(AssertionError):
            probe.verify_recovered(bridge, reference, 92)
        bridge, reference = self.endpoint_bridge()
        bridge.last_connection_close['complete'] = False
        with self.assertRaises(AssertionError):
            probe.verify_recovered(bridge, reference, 92)


if __name__ == '__main__':
    unittest.main()
