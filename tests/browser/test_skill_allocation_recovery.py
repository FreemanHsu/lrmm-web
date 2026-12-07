"""T439 root-only one-SP recovery probe. Import/help/digest are strictly offline.

No HTTP listener or process control. Root stops its gateway after saving a fresh
pinned offline state. Production owns login, selected slot2 recovery and close.
Only one 48; cut after the first applied complete 46 OR 47, before its peer.
"""
import argparse
import asyncio
import contextlib
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'gateway'), str(ROOT / 'tools')]
import check_first_skill_live as first
from standalone import StandaloneBridge, now
from starter_reward_registry import _validate_registry

BASELINE = 'docs/evidence/t436-reentry-01/report.json'
BASELINE_SHA = 'aebe9fac5da091999be2efc606ce5831af5b3c40c56dd9a821d50e2c8a55d6b4'
VERIFICATION = 'docs/evidence/t436-root-verification.json'
IDENTITY = dict(slot=2, name='1707120702')
BEFORE = dict(skill=1, level=1, allocated_sp=3)
AFTER = dict(skill=1, level=1, allocated_sp=4)
EXPECTED = dict(level=1, allocated_sp=3, skill_points=2)
OWN = ('tests/browser/test_skill_allocation_recovery.py',
       'tests/unit/test_skill_allocation_recovery_driver.py',
       'docs/tasks/T439-skill-allocation-recovery.md')
require = first.require


class BoundaryError(ConnectionResetError):
    """Requested partial boundary was not safely observed."""


def sha(path):
    return hashlib.sha256(first.base.read_regular(path)).hexdigest()


def hashes():
    result = first.hashes()
    for name in (*OWN, BASELINE, VERIFICATION, 'scripts/check_skill_allocation_recovery.sh'):
        result[name] = sha(ROOT / name)
    require(result[BASELINE] == BASELINE_SHA, 'Pinned T436 reentry changed')
    return result


def source_digest(value):
    return first.digest(value)


def commit():
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()


def save_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(path)


def read_json(path):
    return json.loads(first.base.read_regular(path), object_pairs_hook=first.entry.creation.unique_pairs)


def selected(world):
    """Same T436 selected durable fields; no raw pet records or session identity."""
    player_fields = (*first.growth.SAVED_PLAYER, 'nickname')
    omit = {'generation', 'projection_revision', 'provenance', 'origin', 'record_hex', 'raw_hash'}
    return dict(map=world['map'], player={k: deepcopy(world['player'][k]) for k in player_fields},
                inventory=deepcopy(world['inventory']), skills=deepcopy(world['skills']),
                skill_points=world['skill_points'], quests=deepcopy(world['quests']),
                pets={k: {f: deepcopy(v) for f, v in p.items() if f not in omit}
                      for k, p in world['pets'].items()})


def baseline():
    require(sha(ROOT / BASELINE) == BASELINE_SHA, 'Pinned T436 reentry changed')
    report, verified = read_json(ROOT / BASELINE), read_json(ROOT / VERIFICATION)
    require(report['tool'] == 'T436' and report['mode'] == 'reentry' and report['status'] == 'observed'
            and report['actual_game_server'] is True and report['synthetic_events'] is False
            and report['errors'] == [] and report['ended_offline'] is True
            and report['source_hashes_stable'] is True and report['selected_assets_saved'] is True,
            'Successful actual T436 reentry required')
    require(verified['selected_assets_saved'] is True and verified['protected_old_characters_unchanged'] is True
            and verified['reports']['t436-reentry-01']['sha256'] == BASELINE_SHA,
            'Independent T436 verification required')
    value = selected(report['after_public'])
    require(value['skills'] == [BEFORE] and value['skill_points'] == 2
            and value['player']['gold'] == 9000 and value['player']['name'] == IDENTITY['name'],
            'Fixed before allocation state required')
    return value, deepcopy(report['protected_full_rows'])


def verify_offline(state, epoch, close_epoch, *, fresh=False):
    require(type(fresh) is bool and type(epoch) is int and epoch > 0,
            'Explicit offline preflight mode and positive epoch required')
    if fresh:
        require(close_epoch is None, 'Fresh start must omit expected close epoch')
        expected_close = None
    else:
        require(type(close_epoch) is int and close_epoch == epoch - 1,
                'Exact prior offline/close epochs required')
        expected_close = dict(epoch=close_epoch, complete=True, roles=['login', 'manager', 'zone'])
    transport = state.get('transport')
    require(state.get('mode') == 'standalone' and state.get('phase') == 'offline'
            and state.get('epoch') == epoch and state.get('connected') is False
            and state.get('ready') is False and state.get('world', object()) is None and state.get('retry') == 0
            and type(transport) is dict and 'last_close' in transport
            and transport['last_close'] == expected_close,
            'Pinned root offline state differs')


def persistent_epoch(epoch):
    """Live-only read, before any bridge constructor can advance the registry."""
    path = ROOT / 'var/starter-reward-characters/registry.json'
    value = _validate_registry(read_json(path))
    require(value['epoch_state'] == 'ready' and value['epoch_high_water'] == epoch,
            'Local persistent epoch differs from fresh pinned offline state')
    return dict(epoch_high_water=epoch, epoch_state='ready', sha256=sha(path))


def complete(bridge):
    return (bridge.phase == 'online' and bridge.ready is True and bridge.loaded is True
            and bridge.world and all(bridge.world.get(k) is True
                                    for k in ('pets_snapshot_complete', 'skills_snapshot_complete',
                                              'quests_snapshot_complete')))


def verify_assets(bridge, reference, after=False):
    require(complete(bridge), 'Complete authoritative entry required')
    require(bridge._selected_character == IDENTITY
            and all(bridge.client.character.get(k) == v for k, v in IDENTITY.items()),
            'Production selection must remain bound to dedicated slot2')
    expected = deepcopy(reference)
    if after:
        expected.update(skills=[deepcopy(AFTER)], skill_points=1)
    require(selected(bridge.world) == expected, 'Selected T436 assets differ from exact expected endpoint')
    require(bridge.world['player']['hp'] == bridge.world['player']['max_hp'] == 22
            and bridge.world['combat']['target'] is None and not bridge.world.get('pickup_pending')
            and bridge.pending is None, 'Healthy stationary role required')


class Probe(StandaloneBridge):
    def __init__(self, output=None, checkpoint=None, protected=None):
        # Initialize filter fields before production init (which can emit).
        self.output, self.checkpoint = output, checkpoint or (lambda: None)
        self.protected = deepcopy(protected)
        self.armed = self.attempted = False
        self.arm_context = self.intent = self.cut = self.boundary_failure = None
        self.allocation_sends = 0
        self.send_epochs, self.zone_sends, self.selections = [], {}, []
        super().__init__(capture_packets=False)

    def emit(self, kind, **data):
        self.serial += 1
        event = dict(id=self.serial, type=kind, epoch=self.epoch, bridge_ms=now())
        fields = {'phase': ('phase', 'retry', 'attempt'),
                  'skill_allocation_operation': ('operation',)}.get(kind)
        if fields:
            event.update({k: deepcopy(data[k]) for k in fields if k in data})
            if self.output:
                with (self.output / 'events.ndjson').open('a') as stream:
                    stream.write(json.dumps(event, ensure_ascii=False) + '\n')
        return event

    def trace(self, direction, role, opcode, size):
        if direction == 'send' and role == 'zone' and opcode not in (None, 0x64):
            key = str(opcode)
            self.zone_sends[key] = self.zone_sends.get(key, 0) + 1
            if opcode == 0x48:
                self.allocation_sends += 1
                self.send_epochs.append(self.epoch)
        super().trace(direction, role, opcode, size)

    async def choose_character(self, client, rows):
        # Inspect actual Manager02 on EVERY automatic attempt, then let production
        # bind/validate _selected_character; never default to account's slot0.
        require(self.protected is not None and len(rows) == 3 and rows[:2] == self.protected,
                'Protected full old character02 rows changed')
        row = rows[2]
        require(all(row.get(k) == v for k, v in dict(**IDENTITY, type=0, level=6).items())
                and row.get('stats') == [8569, 0, 0] and row.get('pets') == [],
                'Dedicated slot2 lobby differs')
        prior = deepcopy(self._selected_character)
        require(prior is None or prior == IDENTITY, 'Automatic selection changed owner')
        result = await super().choose_character(client, rows)
        require(result == IDENTITY and self._selected_character == IDENTITY,
                'Production selection did not bind dedicated slot2')
        self.selections.append(dict(epoch=self.epoch, automatic=prior is not None,
                                    protected_full_rows_unchanged=True, selected=deepcopy(result)))
        self.checkpoint()
        return result

    def arm(self, intent):
        require(not self.armed and not self.attempted and self.intent is None
                and self.cut is None and self.allocation_sends == 0,
                'Single lifetime allocation budget already consumed')
        require(intent == dict(epoch=self.epoch, request_id=intent.get('request_id'),
                               skill=1, points=1, expected=EXPECTED), 'Fixed one-SP intent required')
        require(self._selected_character == IDENTITY, 'Dedicated selected character required')
        self.intent = deepcopy(intent)
        self.arm_context = self._skill_allocation_context
        require(self._skill_allocation_current(self.arm_context), 'Current allocation context required')
        self.armed = True

    async def allocate_skill_points(self, obj):
        require(self.armed and not self.attempted and obj == self.intent,
                'Only the one explicitly armed allocation invocation is permitted')
        self.attempted = True  # Consume before awaiting validation, lock, or I/O.
        return await super().allocate_skill_points(obj)

    def abort_owned(self):
        c = self.arm_context
        if c and self.client is c[1] and getattr(self.client, 'zone', None) is c[3]:
            c[3].writer.transport.abort()

    def fail_boundary(self, reason, operation=None):
        self.armed = self.desired = False
        self.boundary_failure = dict(reason=reason, epoch=self.epoch,
                                     operation=deepcopy(operation['receipt']['result']) if operation else None)
        try:
            self.checkpoint()
        finally:
            self.abort_owned()
        raise BoundaryError(reason)

    async def on_packet(self, body, received):
        operation = self.skill_allocation_pending
        watching = self.armed and self.attempted and self.cut is None
        eligible = (watching and self._skill_allocation_current(self.arm_context)
                    and self._skill_allocation_operation_current(operation)
                    and operation['write_started'] and operation['receipt']['result']['status'] == 'pending'
                    and operation['receipt']['result']['request_id'] == self.intent['request_id'])
        if watching and not eligible:
            self.fail_boundary('Pending allocation context lost before boundary', operation)
        try:
            await super().on_packet(body, received)
        except (ValueError, IndexError):
            if watching:
                self.fail_boundary('Invalid packet before requested boundary', operation)
            raise
        if not eligible:
            return
        receipt = deepcopy(operation['receipt']['result'])
        if (self.skill_allocation_pending is not operation
                or not self._skill_allocation_current(self.arm_context)
                or receipt['status'] != 'pending'):
            self.fail_boundary('Allocation ended before isolated partial boundary', operation)
        if body[0] not in (0x46, 0x47):
            return
        observed = receipt.get('observed') or {}
        result = dict(status=0, success=[AFTER], failure=[])
        valid = (self.allocation_sends == 1 and self.world['player']['gold'] == 9000
                 and ((body[0] == 0x47 and observed == dict(skill_points=None, result=result)
                       and self.world['skills'] == [AFTER] and self.world['skill_points'] == 2)
                      or (body[0] == 0x46 and observed == dict(skill_points=1, result=None)
                          and self.world['skills'] == [BEFORE] and self.world['skill_points'] == 1)))
        if not valid:
            self.fail_boundary('First 46/47 is not the exact applied single-evidence boundary', operation)
        self.armed = False
        self.cut = dict(epoch=self.epoch, entry_generation=self.entry_generation,
                        opcode=body[0], received_ms=received, operation=receipt,
                        skill_points=self.world['skill_points'], skills=deepcopy(self.world['skills']),
                        gold=self.world['player']['gold'], allocation_sends=self.allocation_sends)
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
        # Abort alone leaves already-buffered frames consumable by GameClient.
        raise ConnectionResetError('Controlled cut after first applied allocation evidence')


async def wait_for(bridge, predicate, timeout):
    async def loop():
        while True:
            if bridge.boundary_failure:
                raise BoundaryError('Requested isolated allocation boundary failed')
            if predicate():
                return
            if bridge.phase == 'failed' or bridge.runner and bridge.runner.done():
                raise RuntimeError('Owned session stopped before expected state')
            await asyncio.sleep(.05)
    await asyncio.wait_for(loop(), timeout)


def verify_recovered(bridge, reference, old_epoch):
    require(bridge.cut is not None and bridge.epoch == old_epoch + 1 and bridge.retry == 1
            and bridge.entry_generation > bridge.cut['entry_generation']
            and bridge.allocation_sends == 1 and bridge.send_epochs == [old_epoch],
            'New entry after single actual allocation and cut required')
    verify_assets(bridge, reference, after=True)
    require(bridge.last_connection_close == dict(epoch=old_epoch, complete=True,
                                                roles=['login', 'manager', 'zone']),
            'Original cut session did not completely close before recovery')
    expected = deepcopy(bridge.cut['operation'])
    expected['status'] = 'unconfirmed'
    require(bridge.last_skill_allocation_operation == expected
            and bridge.skill_allocation_operation_view() == dict(expected, prior_session=True)
            and bridge.skill_allocation_pending is None and bridge.skill_allocation_operations_view() == [],
            'Old partial receipt was activated, backfilled or changed')
    require(len(bridge.selections) == 2 and bridge.selections[-1]['automatic'] is True,
            'Exactly one production automatic recovery to same selected character required')
    require(set(bridge.zone_sends) <= {'105', '72'} and bridge.zone_sends.get('72') == 1
            and bridge.zone_sends.get('105') == 2, 'Unexpected Zone action or entry replay')


def verify_final_budget(bridge):
    """Include normal logout/cleanup in the lifetime no-replay assertion."""
    require(bridge.attempted and bridge.cut is not None and bridge.allocation_sends == 1
            and bridge.send_epochs == [bridge.cut['epoch']]
            and bridge.zone_sends == {'105': 2, '72': 1}, 'Final cleanup exceeded the one-allocation budget')


async def cleanup_owned(bridge, report, record):
    bridge.armed = bridge.desired = False
    client = bridge.client
    close_epoch = bridge.epoch
    try:
        record('before_normal_close')
    except BaseException as error:
        report.update(status='failed', checkpoint_error_type=type(error).__name__)
    try:
        await asyncio.wait_for(bridge.logout(), 10)
    except BaseException as error:
        report.update(status='failed', cleanup_error_type=type(error).__name__)
        # logout cancellation may already clear bridge.client. Retain exact owner.
        if client:
            for connection in tuple(getattr(client, 'connections', [])):
                connection.writer.transport.abort()
    finally:
        tasks = list(bridge.tasks)
        for task in tasks:
            task.cancel()
        try:
            await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), 3)
        except BaseException as error:
            report.update(status='failed', cleanup_task_error_type=type(error).__name__)
        closed = deepcopy(bridge.last_connection_close)
        report['close'] = closed
        report['ended_offline'] = (bridge.phase == 'offline' and bridge.client is None
                                   and bridge.world is None and bridge.ready is False)
        report['normal_close_verified'] = (closed == dict(epoch=close_epoch, complete=True,
                                                        roles=['login', 'manager', 'zone']))
        if not report['ended_offline'] or not report['normal_close_verified']:
            report['status'] = 'failed'
        try:
            record('final_offline')
        except BaseException as error:
            report.update(status='failed', final_checkpoint_error_type=type(error).__name__)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('print-source-digest', 'exclusive-root-lease', 'allow-one-real-allocation', 'gateway-stopped', 'fresh-start'):
        p.add_argument('--' + name, action='store_true')
    for name in ('source-digest', 'source-commit', 'offline-state-sha256'):
        p.add_argument('--' + name)
    for name in ('offline-state', 'output'):
        p.add_argument('--' + name, type=Path)
    for name in ('expected-offline-epoch', 'expected-close-epoch'):
        p.add_argument('--' + name, type=int)
    p.add_argument('--timeout', type=int, default=45)
    return p


async def main(argv=None):
    args = parser().parse_args(argv)
    sources, head = hashes(), commit()
    if args.print_source_digest:
        print(json.dumps(dict(source_digest=source_digest(sources), commit=head)))
        return
    require(args.exclusive_root_lease and args.allow_one_real_allocation and args.gateway_stopped,
            'Explicit root lease, one-SP opt-in and stopped gateway attestation required')
    require(args.source_digest == source_digest(sources) and args.source_commit == head,
            'Pinned source digest/commit differs')
    require(type(args.timeout) is int and 1 <= args.timeout <= 60 and args.output and args.offline_state,
            'New output, pinned offline state and bounded timeout required')
    require(sha(args.offline_state) == args.offline_state_sha256, 'Pinned offline state SHA differs')
    verify_offline(read_json(args.offline_state), args.expected_offline_epoch, args.expected_close_epoch,
                   fresh=args.fresh_start)
    reference, protected = baseline()
    output = (ROOT / args.output).resolve()
    require(output.is_relative_to((ROOT / 'var').resolve()) and output != (ROOT / 'var').resolve(),
            'Output must be a new child of repository var')
    output.mkdir(parents=True, exist_ok=False)
    report = dict(tool='T439', status='running', started_utc=datetime.now(timezone.utc).isoformat(),
                  actual_game_server=True, synthetic_events=False, real_browser=False,
                  root_action_required=True, ended_offline=False, normal_close_verified=False,
                  source_sha256_start=sources, source_digest=args.source_digest, commit_start=head,
                  baseline_sha256=BASELINE_SHA, offline_state_sha256=args.offline_state_sha256,
                  expected_offline_epoch=args.expected_offline_epoch, expected_close_epoch=args.expected_close_epoch,
                  fresh_start_attested=args.fresh_start,
                  exclusive_root_lease_attested=True, gateway_stopped_attested=True, lock_acquired=False,
                  timeout_seconds=args.timeout, steps=[],
                  limits=['Single 1SP/skill1; no repeat even on unknown or missed boundary.',
                          'Selected T436 durable fields only; no SQL or crash durability claim.',
                          'Root owns fresh offline state and exclusive stopped gateway; attestations are not process locks.',
                          'No raw packet capture, credentials, 47 undefined tail, HTTP listener or process control.'])
    bridge, stage = None, 'persistent_epoch_preflight'

    def checkpoint():
        if bridge:
            report.update(allocation_sends=bridge.allocation_sends, send_epochs=bridge.send_epochs,
                          zone_sends=bridge.zone_sends, cut=bridge.cut, boundary_failure=bridge.boundary_failure,
                          selections=bridge.selections, allocation_attempted=bridge.attempted,
                          send_count_is_completed_trace=True)
        save_json(output / 'report.json', report)

    def record(label):
        row = dict(step=label, epoch=bridge.epoch, phase=bridge.phase, ready=bridge.ready,
                   operation=bridge.skill_allocation_operation_view(),
                   last_operation=deepcopy(bridge.last_skill_allocation_operation),
                   last_connection_close=deepcopy(bridge.last_connection_close))
        if bridge.world:
            # Preserve partial state too; completeness is an explicit field.
            row['complete'] = bool(complete(bridge))
            try:
                row['selected_public'] = selected(bridge.world)
            except (KeyError, TypeError):
                row['partial_projection_unavailable'] = True
        report['steps'].append(row)
        checkpoint()

    checkpoint()
    try:
        report['persistent_preflight'] = persistent_epoch(args.expected_offline_epoch)
        bridge = Probe(output, checkpoint, protected)
        require(bridge.epoch == args.expected_offline_epoch
                and bridge.starter_reward_epoch_high_water == args.expected_offline_epoch
                and bridge._starter_reward_init_error is None, 'Bridge persistent epoch/init differs')
        stage = 'login_and_explicit_slot2_selection'
        await bridge.login(select_character=True)
        await wait_for(bridge, lambda: bridge.character_selection is not None, args.timeout)
        selection = bridge.character_selection
        await bridge.select_character(dict(epoch=bridge.epoch, selection_id=selection['selection_id'], **IDENTITY))
        await wait_for(bridge, lambda: complete(bridge), args.timeout)
        verify_assets(bridge, reference)
        require(bridge.retry == 0 and bridge.epoch == args.expected_offline_epoch + 1
                and len(bridge.selections) == 1 and bridge.zone_sends == {'105': 1},
                'Unexpected recovery/action before allocation')
        record('before_allocation')
        epoch = bridge.epoch
        intent = dict(epoch=epoch, request_id=str(uuid.uuid4()), skill=1, points=1, expected=deepcopy(EXPECTED))
        require(hashes() == sources and commit() == head
                and sha(args.offline_state) == args.offline_state_sha256, 'Frozen inputs changed before allocation')
        stage = 'one_allocation_and_actual_partial_boundary'
        bridge.arm(intent)
        report['intent'] = deepcopy(intent)
        checkpoint()
        report['allocation_response'] = await asyncio.wait_for(bridge.api_post('/api/skills/allocate', intent), 5)
        checkpoint()
        await wait_for(bridge, lambda: bridge.cut is not None and complete(bridge)
                       and bridge.epoch > epoch, args.timeout)
        stage = 'verify_automatic_recovery'
        verify_recovered(bridge, reference, epoch)
        record('automatic_recovery_saved_assets_no_backfill')
        # Let already-owned late timers expire, then check they neither resend nor
        # backfill the old evidence. This is one bounded hold, no new action.
        await asyncio.sleep(3.2)
        verify_recovered(bridge, reference, epoch)
        record('late_timers_remain_inert')
        report['status'] = 'passed'
    except BaseException as error:
        report.update(status='failed', failed_stage=stage, error_type=type(error).__name__)
        # Never expose arbitrary protocol, filesystem or credential exception text.
        raise
    finally:
        if bridge:
            await cleanup_owned(bridge, report, record)
            if report['status'] == 'passed':
                try:
                    verify_final_budget(bridge)
                    report['final_budget_verified'] = True
                except BaseException as error:
                    report.update(status='failed', final_budget_verified=False,
                                  final_budget_error_type=type(error).__name__)
        try:
            report['source_sha256_end'], report['commit_end'] = hashes(), commit()
            report['source_hashes_stable'] = report['source_sha256_end'] == sources and report['commit_end'] == head
        except BaseException as error:
            report.update(source_hashes_stable=False, source_check_error_type=type(error).__name__)
        if not report['source_hashes_stable'] or not report['ended_offline']:
            report['status'] = 'failed'
        report['root_action_required'] = report['status'] != 'passed'
        report['finished_utc'] = datetime.now(timezone.utc).isoformat()
        checkpoint()


if __name__ == '__main__':
    try:
        # Production unexpected-error tracebacks may include transport context.
        # Discard stderr during live work; reports retain only exception classes.
        with contextlib.redirect_stderr(io.StringIO()):
            asyncio.run(main())
    except (Exception, KeyboardInterrupt):
        sys.exit(1)
