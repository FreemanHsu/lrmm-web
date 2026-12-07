"""T452 root-only one self-evasion interruption; import/help/digest are offline.

Production applies own MP minus seven before the cut. The raised error stops
later buffered frames being parsed/applied, not their arrival on the network.
No HTTP listener, SQL, process control or raw packet capture.
"""
import argparse
import asyncio
import contextlib
from copy import deepcopy
from datetime import datetime, timezone
import importlib.util
import io
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('t452_allocation_base', ROOT / 'tests/browser/test_skill_allocation_recovery.py')
base = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(base)
require, sha, read_json, save_json = base.require, base.sha, base.read_json, base.save_json
selected, commit, source_digest = base.selected, base.commit, base.source_digest
verify_offline, persistent_epoch, cleanup_owned = base.verify_offline, base.persistent_epoch, base.cleanup_owned
IDENTITY, BoundaryError = base.IDENTITY, base.BoundaryError
OWN = ('tests/browser/test_self_evasion_recovery.py', 'tests/unit/test_self_evasion_recovery_driver.py',
       'scripts/check_self_evasion_recovery.sh', 'docs/tasks/T452-self-evasion-recovery.md')
SAVED = 'docs/evidence/t439-recovery-02/report.json'
SAVED_SHA = 'c85470eaff0971ac92d4c115bb80f7659cc181ac0d1fd206a710725d6e2fd325'


def hashes():
    result = base.hashes()
    for name in (*OWN, SAVED):
        result[name] = sha(ROOT / name)
    for path in sorted((ROOT / 'gateway').glob('*.py')):
        result[path.relative_to(ROOT).as_posix()] = sha(path)
    require(result[SAVED] == SAVED_SHA, 'Pinned T439 recovery changed')
    return result


def stable(actual, reference):
    a, b = deepcopy(actual), deepcopy(reference)
    for value in (a, b):
        stats = value['player']['stats']
        require(type(stats) is list and len(stats) == 14 and all(type(v) is int and 0 <= v <= 65535 for v in stats)
                and stats[11] <= stats[13], 'Valid authoritative MP/stats required')
        stats[11] = 0
    require(source_digest(a) == source_digest(b), 'Stable selected assets differ; only MP may naturally change')


def baseline(path, digest):
    require(path is not None and type(digest) is str and len(digest) == 64 and sha(path) == digest,
            'Pinned actual T451 prior report required')
    r = read_json(path)
    require(r.get('tool') == 'T451' and r.get('status') == 'observed'
            and r.get('actual_game_server') is True and r.get('synthetic_events') is False
            and r.get('errors') == [] and all(r.get(k) is True for k in
                ('ended_offline', 'source_hashes_stable', 'assets_stable', 'cancel_zero_post', 'refresh_zero_action')),
            'Successful actual normally closed T451 required')
    receipt, intent = r['receipt'], r['intent']
    require(receipt['kind'] == 'self_evasion' and receipt['status'] == 'confirmed'
            and receipt['request_id'] == intent['request_id'] and receipt['epoch'] == intent['epoch']
            and receipt['expected'] == dict(mp=intent['expected']['mp'], cost=7, effect=1)
            and receipt['raw_result'] == 1 and all(receipt[k] is True for k in
                ('mp_observed', 'success_observed', 'effect_observed')),
            'T451 actual three-evidence confirmation required')
    require(r['closes'] == [dict(epoch=intent['epoch'], complete=True, roles=['login', 'manager', 'zone'])]
            and r['final_packet_counts'].get('zone:send:152') == 1,
            'T451 final single98 and complete normal close required')
    require(sha(ROOT / SAVED) == SAVED_SHA, 'Pinned saved assets changed')
    rows = [row for row in read_json(ROOT / SAVED)['steps'] if row['step'] == 'before_normal_close' and row['complete'] is True]
    require(len(rows) == 1, 'Unique T439 saved projection required')
    reference = selected(r['after_public'])
    stable(reference, rows[0]['selected_public'])
    for name in ('entry_public', 'cast_public', 'after_public'):
        value = r[name]
        require(all(value[k] is True for k in ('pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete')),
                'Complete prior selected assets required')
        stable(selected(value), reference)
    protected = r['protected_full_rows']
    require(protected == read_json(ROOT / base.BASELINE)['protected_full_rows'], 'Protected old rows changed')
    return reference, deepcopy(protected)


def effect_view(bridge):
    state = bridge.world.get('skill_effects')
    require(type(state) is dict and state.get('epoch') == bridge.epoch and state.get('kind') == 3
            and state.get('entity') == bridge.world['player']['entity_id'] and state.get('complete') is True
            and state.get('effects') in ([], [dict(skill=1, effect=1)])
            and bridge._skill_effect_state is not None and bridge._skill_effect_state.public() == state,
            'Current complete own authoritative effects required')
    return deepcopy(state)


def complete(bridge):
    return base.complete(bridge) and (bridge.world.get('skill_effects') or {}).get('complete') is True


def verify_assets(bridge, reference):
    require(complete(bridge) and bridge._selected_character == IDENTITY
            and all(bridge.client.character.get(k) == v for k, v in dict(**IDENTITY, type=0).items()),
            'Complete dedicated slot2 authoritative entry required')
    stable(selected(bridge.world), reference)
    p = bridge.world['player']
    require(p['name'] == IDENTITY['name'] and p['type'] == 0 and p['level'] == 6 and p['free_points'] == 24
            and p['gold'] == 9000 and bridge.world['map'] == '057' and p['cell'] == [92, 112]
            and p['hp'] == p['max_hp'] == p['stats'][10] == 22 and bridge.world['skill_points'] == 1
            and bridge.world['skills'] == [dict(skill=1, level=1, allocated_sp=4)]
            and not bridge.world['inventory']['equipment'] and len(bridge.world['inventory']['pocket']) == 12
            and len(bridge.world['pets']) == 6 and all(row['storage'] == 1 for row in bridge.world['pets'].values())
            and bridge.world['combat']['target'] is None and not bridge.world.get('pickup_pending')
            and bridge.pending is None, 'Fixed healthy stationary role and inactive assets required')
    effect_view(bridge)


class Probe(base.Probe):
    def __init__(self, *args, **kwargs):
        self.cast_sends = 0
        self.effect_observations = []
        self.last_boundary_packet = None
        self.cast_retry = None
        super().__init__(*args, **kwargs)

    def trace(self, direction, role, opcode, size):
        if direction == 'send' and role == 'zone' and opcode == 0x98:
            self.cast_sends += 1
            self.send_epochs.append(self.epoch)
        super().trace(direction, role, opcode, size)

    def emit(self, kind, **data):
        event = super().emit(kind, **data)
        if kind == 'phase' and self.output and data.get('reason') in (
                'ProtocolError', 'ConnectionResetError', 'TimeoutError', 'ConnectionError', 'OSError'):
            with (self.output / 'events.ndjson').open('a') as stream:
                stream.write(base.json.dumps(dict(event, reason_type=data['reason'])) + '\n')
        if kind == 'skill_operation' and self.output:
            with (self.output / 'events.ndjson').open('a') as stream:
                stream.write(base.json.dumps(dict(event, operation=deepcopy(data.get('operation')))) + '\n')
        return event

    def arm(self, intent):
        require(not self.armed and not self.attempted and self.intent is None and self.cut is None
                and self.cast_sends == 0, 'Single lifetime cast budget already consumed')
        require(intent == dict(epoch=self.epoch, request_id=intent.get('request_id'),
                               expected=dict(skill=1, level=1, mp=self.world['player']['stats'][11]))
                and intent['expected']['mp'] >= 7, 'Fixed current one-cast intent required')
        require(self._selected_character == IDENTITY, 'Dedicated selected character required')
        self.arm_context = (self.epoch, self.client, self.world, self.client.zone)
        require(self.skill_is_current(self.arm_context), 'Current skill context required')
        self.cast_retry = self.retry
        self.intent, self.armed = deepcopy(intent), True

    async def cast_self_evasion(self, obj):
        require(self.armed and not self.attempted and obj == self.intent,
                'Only the one explicitly armed cast invocation is permitted')
        self.attempted = True
        return await super().cast_self_evasion(obj)

    def fail_boundary(self, reason, operation=None):
        self.armed = self.desired = False
        self.boundary_failure = dict(reason=reason, epoch=self.epoch,
                                     packet=deepcopy(self.last_boundary_packet),
                                     operation=deepcopy(operation['result']) if operation else None)
        try:
            self.checkpoint()
        finally:
            self.abort_owned()
        raise BoundaryError(reason)

    async def on_packet(self, body, received):
        operation = self._evasion_active()
        watching = self.armed and self.attempted and self.cut is None
        eligible = (watching and self.skill_is_current(self.arm_context) and self._evasion_current(operation)
                    and operation['write_started'] and operation['result']['status'] == 'pending'
                    and operation['result']['request_id'] == self.intent['request_id'])
        if watching and not eligible:
            self.fail_boundary('Pending cast context lost before boundary', operation)
        if watching:
            self.last_boundary_packet = dict(opcode=body[0], received_ms=received,
                mp_before=self.world['player']['stats'][11])
        try:
            await base.StandaloneBridge.on_packet(self, body, received)
        except (ValueError, IndexError):
            if watching:
                self.fail_boundary('Invalid packet before requested boundary', operation)
            raise
        if watching:
            self.last_boundary_packet['mp_after'] = self.world['player']['stats'][11]
        if body[0] in (0x66, 0x45) and self.world and self.world.get('skill_effects'):
            self.effect_observations.append(dict(opcode=body[0], epoch=self.epoch, received_ms=received,
                state=deepcopy(self.world['skill_effects'])))
        if not eligible:
            return
        receipt = deepcopy(operation['result'])
        if (self._evasion_active() is not operation or not self._evasion_current(operation)
                or receipt['status'] != 'pending'):
            self.fail_boundary('Cast ended before partial MP boundary', operation)
        if not receipt['mp_observed']:
            return
        if not (body[0] in (0xBD, 0xBC) and self.cast_sends == 1
                and operation['pure'].mp_evidence is not None
                and operation['pure'].mp_evidence['before'] - operation['pure'].mp_evidence['after'] == 7
                and operation['pure'].mp_evidence['sequence'] == self.skill_rx_seq
                and self.world['player']['stats'][11] == operation['pure'].mp_evidence['after']
                and not (receipt['success_observed'] and receipt['effect_observed'])):
            self.fail_boundary('No exact applied partial MP boundary', operation)
        try:
            current_effects = effect_view(self)
        except AssertionError:
            self.fail_boundary('Unexpected current effects at MP boundary', operation)
        self.armed = False
        self.cut = dict(epoch=self.epoch, entry_generation=self.entry_generation, opcode=body[0],
                        received_ms=received, operation=receipt, stats=deepcopy(self.world['player']['stats']),
                        effects=current_effects, cast_sends=self.cast_sends,
                        mp_evidence=deepcopy(operation['pure'].mp_evidence),
                        boundary='post_production_apply_before_next_buffered_frame')
        try:
            if self.output:
                save_json(self.output / 'cut.json', self.cut)
            self.checkpoint()
        except BaseException:
            self.desired = False
            self.boundary_failure = dict(reason='Cut evidence checkpoint failed', epoch=self.epoch)
            raise
        finally:
            self.abort_owned()
        raise ConnectionResetError('Controlled cut after own MP, before complete cast ACKs')


async def wait_for(bridge, predicate, timeout):
    await base.wait_for(bridge, predicate, timeout)


def verify_recovered(bridge, reference, old_epoch):
    require(bridge.cut is not None and bridge.epoch == old_epoch + 1 and bridge.retry == bridge.cast_retry + 1
            and bridge.entry_generation > bridge.cut['entry_generation'] and bridge.cast_sends == 1
            and bridge.send_epochs == [old_epoch], 'One actual cast and new automatic epoch required')
    verify_assets(bridge, reference)
    require(bridge.last_connection_close == dict(epoch=old_epoch, complete=True, roles=['login', 'manager', 'zone']),
            'Original owned connections must close before recovery')
    expected = dict(deepcopy(bridge.cut['operation']), status='unconfirmed')
    require(bridge.last_skill_operation == expected and bridge.world['skill_operation'] == dict(expected, prior_session=True)
            and bridge.skill_intent is None and bridge.skill_requests == {} and bridge._evasion_active() is None,
            'Old receipt changed, activated or backfilled by new snapshot')
    require(len(bridge.selections) == 2 and bridge.selections[-1]['automatic'] is True
            and bridge.zone_sends == {'105': 2, '152': 1}, 'Unexpected action, retry or selection')
    entries = [r for r in bridge.effect_observations if r['epoch'] == bridge.epoch and r['opcode'] == 0x66]
    require(len(entries) == 1 and entries[0]['state']['complete'] is True,
            'Actual complete recovery66 effect observation required')


def verify_final_budget(bridge):
    require(bridge.attempted and bridge.cut is not None and bridge.cast_sends == 1
            and bridge.send_epochs == [bridge.cut['epoch']] and bridge.zone_sends == {'105': 2, '152': 1},
            'Final cleanup exceeded single98 budget')


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('print-source-digest', 'exclusive-root-lease', 'allow-one-real-cast', 'gateway-stopped', 'fresh-start', 'preflight-only'):
        p.add_argument('--' + name, action='store_true')
    for name in ('source-digest', 'source-commit', 'offline-state-sha256', 'prior-report-sha256'):
        p.add_argument('--' + name)
    for name in ('offline-state', 'output', 'prior-report'):
        p.add_argument('--' + name, type=Path)
    for name in ('expected-offline-epoch', 'expected-close-epoch'):
        p.add_argument('--' + name, type=int)
    p.add_argument('--timeout', type=int, default=45)
    return p


def preflight(args, sources, head):
    require(args.exclusive_root_lease and args.allow_one_real_cast and args.gateway_stopped,
            'Explicit root lease, one-cast opt-in and stopped gateway required')
    require(args.source_digest == source_digest(sources) and args.source_commit == head, 'Pinned source digest/commit differs')
    tracked = base.first.base.tree_sources(sources, head)
    require(set(OWN) <= tracked.keys(), 'Committed T452 driver required')
    require(1 <= args.timeout <= 60 and args.output and args.offline_state, 'Output, offline state and bounded timeout required')
    require(sha(args.offline_state) == args.offline_state_sha256, 'Pinned offline state SHA differs')
    verify_offline(read_json(args.offline_state), args.expected_offline_epoch, args.expected_close_epoch, fresh=args.fresh_start)
    reference, protected = baseline(args.prior_report, args.prior_report_sha256)
    path = ROOT / args.output
    require(not any(p.is_symlink() for p in (path, *path.parents)), 'Output symlink refused')
    output = path.resolve()
    require(output.parent == ROOT / 'var' and output.name.startswith('t452-') and not output.exists(), 'Fresh dedicated var/t452-* required')
    return reference, protected, output


def frozen_inputs(args, sources, head):
    require(hashes() == sources and commit() == head and sha(args.prior_report) == args.prior_report_sha256
            and sha(args.offline_state) == args.offline_state_sha256, 'Frozen source/prior/offline inputs changed')


async def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    flags = [v.split('=', 1)[0] for v in argv if v.startswith('--')]
    require(len(flags) == len(set(flags)), 'Duplicate option refused')
    args = parser().parse_args(argv)
    sources, head = hashes(), commit()
    if args.print_source_digest:
        require(argv == ['--print-source-digest'], 'Digest cannot execute')
        print(base.json.dumps(dict(source_digest=source_digest(sources), commit=head)))
        return
    reference, protected, output = preflight(args, sources, head)
    if args.preflight_only:
        return
    output.mkdir(parents=True, exist_ok=False)
    report = dict(tool='T452', status='running', started_utc=datetime.now(timezone.utc).isoformat(),
                  actual_game_server=True, synthetic_events=False, real_browser=False, ended_offline=False,
                  normal_close_verified=False, source_sha256_start=sources, source_digest=args.source_digest,
                  commit_start=head, prior_report_sha256=args.prior_report_sha256,
                  offline_state_sha256=args.offline_state_sha256, expected_offline_epoch=args.expected_offline_epoch,
                  expected_close_epoch=args.expected_close_epoch, fresh_start_attested=args.fresh_start,
                  exclusive_root_lease_attested=True, gateway_stopped_attested=True, lock_acquired=False,
                  protected_full_rows=protected, timeout_seconds=args.timeout, steps=[], root_action_required=True,
                  limits=['One fixed self_evasion/7MP; no retry if boundary is missing.',
                          'Only later parsing/applying stops; ACKs may already have reached the network.',
                          'Complete66/45 current effects may be absent after natural expiry.',
                          'MP can regenerate; actual deduction/reentry stats, no SQL MP or crash durability claim.',
                          'Root lease/stopped gateway are attestations, not process locks. No HTTP listener/raw wire.'])
    bridge, stage = None, 'persistent_epoch_preflight'

    def checkpoint():
        if bridge:
            report.update(cast_sends=bridge.cast_sends, send_epochs=bridge.send_epochs, zone_sends=bridge.zone_sends,
                          cut=bridge.cut, boundary_failure=bridge.boundary_failure, selections=bridge.selections,
                          cast_attempted=bridge.attempted, cast_retry=bridge.cast_retry, effect_observations=bridge.effect_observations,
                          send_count_is_completed_trace=True)
        save_json(output / 'report.json', report)

    def record(label):
        row = dict(step=label, epoch=bridge.epoch, phase=bridge.phase, ready=bridge.ready,
                   operation=deepcopy((bridge.world or {}).get('skill_operation')),
                   last_operation=deepcopy(bridge.last_skill_operation), last_connection_close=deepcopy(bridge.last_connection_close))
        if bridge.world:
            row['complete'] = bool(complete(bridge))
            try:
                row.update(selected_public=selected(bridge.world), effects=deepcopy(bridge.world.get('skill_effects')))
            except (KeyError, TypeError):
                row['partial_projection_unavailable'] = True
        report['steps'].append(row)
        checkpoint()

    def frozen():
        frozen_inputs(args, sources, head)

    checkpoint()
    try:
        frozen()
        report['persistent_preflight'] = persistent_epoch(args.expected_offline_epoch)
        bridge = Probe(output, checkpoint, protected)
        require(bridge.epoch == args.expected_offline_epoch and bridge.starter_reward_epoch_high_water == args.expected_offline_epoch
                and bridge._starter_reward_init_error is None, 'Bridge persistent epoch/init differs')
        frozen()
        stage = 'login_and_explicit_slot2_selection'
        await bridge.login(select_character=True)
        await wait_for(bridge, lambda: bridge.character_selection is not None, args.timeout)
        await bridge.select_character(dict(epoch=bridge.epoch, selection_id=bridge.character_selection['selection_id'], **IDENTITY))
        await wait_for(bridge, lambda: complete(bridge), args.timeout)
        verify_assets(bridge, reference)
        require(0 <= bridge.retry <= 2 and bridge.epoch == args.expected_offline_epoch + 1 + bridge.retry
                and len(bridge.selections) == 1 and bridge.zone_sends == {'105': 1}, 'Bounded fresh selected entry required')
        record('complete_entry_before_passive_preparation')
        entry_epoch, entry_retry = bridge.epoch, bridge.retry
        stage = 'passive_authoritative_effect_end_and_mp_eligibility'
        await wait_for(bridge, lambda: complete(bridge) and not effect_view(bridge)['effects']
                       and bridge.world['player']['stats'][11] >= 7, args.timeout)
        verify_assets(bridge, reference)
        require(bridge.epoch == entry_epoch and bridge.retry == entry_retry
                and bridge.zone_sends == {'105': 1}, 'Entry changed during passive preparation')
        record('before_cast')
        epoch = bridge.epoch
        intent = dict(epoch=epoch, request_id=str(uuid.uuid4()), expected=dict(skill=1, level=1, mp=bridge.world['player']['stats'][11]))
        frozen()
        stage = 'one_cast_and_actual_partial_mp_boundary'
        bridge.arm(intent)
        report['intent'] = deepcopy(intent)
        checkpoint()
        report['cast_response'] = await asyncio.wait_for(bridge.api_post('/api/skill/self-evasion', intent), 5)
        checkpoint()
        await wait_for(bridge, lambda: bridge.cut is not None and complete(bridge) and bridge.epoch > epoch, args.timeout)
        stage = 'verify_automatic_recovery'
        verify_recovered(bridge, reference, epoch)
        record('automatic_recovery_current_effects_no_backfill')
        await asyncio.sleep(3.2)
        verify_recovered(bridge, reference, epoch)
        record('late_timers_remain_inert')
        report['status'] = 'passed'
    except BaseException as error:
        report.update(status='failed', failed_stage=stage, error_type=type(error).__name__)
        raise
    finally:
        if bridge:
            await cleanup_owned(bridge, report, record)
            report['terminal_state'] = deepcopy(bridge.state())
            report['single_send_budget_verified'] = (bridge.cast_sends <= 1
                and bridge.zone_sends.get('152', 0) == bridge.cast_sends
                and set(bridge.zone_sends) <= {'105', '152'})
            if not report['single_send_budget_verified']:
                report['status'] = 'failed'
            try:
                verify_final_budget(bridge)
                report['final_budget_verified'] = True
            except BaseException as error:
                report.update(status='failed', final_budget_verified=False, final_budget_error_type=type(error).__name__)
        try:
            frozen()
            report.update(source_hashes_stable=True, source_sha256_end=hashes(), commit_end=commit())
        except BaseException as error:
            report.update(status='failed', source_hashes_stable=False, source_check_error_type=type(error).__name__)
        if not report['ended_offline']:
            report['status'] = 'failed'
        report['root_action_required'] = report['status'] != 'passed'
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        checkpoint()
    require(report['status'] == 'passed', 'Recovery or final cleanup failed')


if __name__ == '__main__':
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            asyncio.run(main())
    except (Exception, KeyboardInterrupt):
        sys.exit(1)
