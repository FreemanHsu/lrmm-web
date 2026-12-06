"""T118 prepared opt-in source85-only probe. Import is offline; no HTTP listener.

Only main may connect, with BOTH CLI authorizations and an external root lease.
One ordinary3704 type0 83: 18->79 count1. Never retry, compensate or merge.
"""
import argparse
import asyncio
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'gateway'))
from standalone import StandaloneBridge, now
from inventory_transfer import InventoryTransfer
from gameplay import inventory_delta

GOLD = 4172224835
REPORT_KEY = 'var/t113-inventory-transfer-live/report.json'


def require(value, message):
    if not value:
        raise AssertionError(message)


def utc():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, data):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    temp.replace(path)


def item(slot, count, resource=3704):
    return dict(slot=slot, item=resource, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def stable_inventory(value):
    result = copy.deepcopy(value)
    for rows in result.values():
        for record in rows.values():
            record.pop('duration', None)
    return result


def pets(world):
    return {key: {field: copy.deepcopy(pet[field]) for field in
                  ('storage', 'slot', 'resource', 'name', 'budget', 'sex', 'variant', 'record91', 'stats')}
            for key, pet in world['pets'].items()}


def stable_pets(value):
    result = copy.deepcopy(value)
    for pet in result.values():
        pet['stats'] = [v for i, v in enumerate(pet['stats']) if i not in (10, 11)]
    return result


def assets(world):
    return dict(items=sorted([r['item'], 0 if kind == 'pocket' else 2, r['slot'], r['count']]
                            for kind, rows in world['inventory'].items() for r in rows.values()),
                pets=sorted([p['storage'], p['slot'], p['resource']] for p in world['pets'].values()))


def totals(inventory):
    result = {}
    for rows in inventory.values():
        for record in rows.values():
            key = str(record['item'])
            result[key] = result.get(key, 0) + record['count']
    return result


def load_baseline(report_path, save_path):
    live, saved = (json.loads(p.read_text()) for p in (report_path, save_path))
    require(live.get('status') == 'passed' and live.get('actual_game_server') is True
            and live.get('synthetic_events') is False and live.get('ended_offline') is True
            and live.get('source_hashes_stable') is True
            and live.get('source_sha256') == live.get('source_sha256_end')
            and live.get('completed_operations') == ['split', 'merge']
            and live.get('packet83_audit', {}).get('total') == 2, 'Passed normal T113 roundtrip required')
    require(saved.get('status') == 'passed' and saved.get('tool') == 'T098'
            and saved.get('mode') == 'after' and saved.get('read_only') is True
            and saved.get('console_logged_out') is True
            and saved.get('source_sha256_start') == saved.get('source_sha256_end')
            and saved.get('source_sha256_start', {}).get(REPORT_KEY) == digest(report_path),
            'Fresh final SQL must fingerprint the exact passed T113 bytes (archive copies allowed)')
    require(datetime.fromisoformat(saved['observed_start_utc']) >= datetime.fromisoformat(live['finished_utc']),
            'SQL final must follow normal T113 logout')
    for key in ('offline_before', 'offline_before_assets', 'offline_after'):
        state = saved.get(key, {})
        require(state.get('phase') == 'offline' and state.get('connected') is False
                and state.get('ready') is False, 'SQL must observe offline before and after')
    step = next(s for s in reversed(live['steps']) if s.get('inventory'))
    inv, pet = step['inventory'], step['pets']
    require(step.get('step') == 'before_logout_final' and step.get('ready') is True
            and step.get('phase') == 'online' and step['gold'] == GOLD
            and sum(map(len, inv.values())) == 31 and len(pet) == 8,
            'Final T113 complete 31 item/eight pet checkpoint required')
    require(inv['pocket'].get('18') == item(18, 986) and '79' not in inv['pocket']
            and inv['pocket'].get('17') == item(17, 1, 806), 'Fixed ordinary3704/806 baseline required')
    sql = saved['assets']
    projected = {'pocket': {}, 'equipment': {}}
    for row in sql['items']:
        require(row['socket_type'] in (0, 2), 'Unexpected SQL item location')
        section = projected['pocket' if row['socket_type'] == 0 else 'equipment']
        slot = row['socket_num']
        require(str(slot) not in section, 'Duplicate SQL slot')
        section[str(slot)] = dict(slot=slot, item=row['item_idx'], count=row['count'],
            option=row['opt'], option_level=row['opt_level'], duration=row['duration'],
            synergy=row['synergy'], synergy_level=row['synergy_level'])
    require(len(sql['items']) == 31 and len(sql['pets']) == 8 and sql['gold'] == GOLD
            and stable_inventory(projected) == stable_inventory(inv)
            and projected['pocket']['18'] == item(18, 986)
            and projected['pocket']['17'] == item(17, 1, 806), 'SQL final inventory/gold mismatch')
    require(sorted([p['position'], p['hench_order'], p['monster_type']] for p in sql['pets'])
            == sorted([p['storage'], p['slot'], p['resource']] for p in pet.values()), 'SQL pets mismatch')
    return dict(inventory=copy.deepcopy(inv), pets=copy.deepcopy(pet), gold=GOLD)


class BoundaryError(ConnectionResetError):
    """Fail closed without claiming the requested source-only cut."""


class Probe(StandaloneBridge):
    def __init__(self, output=None, checkpoint=None):
        super().__init__(capture_packets=False)
        self.output, self.checkpoint = output, checkpoint or (lambda: None)
        self.armed = self.transfer_attempted = False
        self.arm_context = self.intent = self.bound_operation = None
        self.cut = self.boundary_failure = self.prior_intent_evidence = None
        self.transfer_sends = 0
        self.send_epochs, self.zone_sends = [], {}

    def emit(self, kind, **data):
        # Whitelist only: never generic snapshots, entry/authentication or raw frames.
        self.serial += 1
        event = dict(id=self.serial, type=kind, epoch=self.epoch, bridge_ms=now())
        fields = {'phase': ('phase', 'retry', 'attempt'),
                  'inventory_delta': ('slot', 'item', 'before'),
                  'inventory_operation': ('operation',)}.get(kind)
        if fields:
            event.update({k: copy.deepcopy(data[k]) for k in fields if k in data})
            if self.output:
                with (self.output / 'events.ndjson').open('a') as stream:
                    stream.write(json.dumps(event, ensure_ascii=False) + '\n')
        if kind == 'inventory_operation' and self.cut and data['operation']['request_id'] == self.intent['request_id']:
            require(data['operation']['status'] == 'unconfirmed'
                    and self.inventory_requests.get(self.intent['request_id']) == data['operation']
                    and self.bound_operation._state == 'unconfirmed',
                    'Old partial intent must latch unconfirmed in original cache and operation')
            self.prior_intent_evidence = dict(operation=copy.deepcopy(data['operation']),
                source_observed=True, target_observed=False, original_epoch=self.cut['epoch'],
                prior_session=True, scope='Probe archive only; not a public world/UI receipt')
        return event

    def trace(self, direction, role, opcode, size):
        if direction == 'send' and role == 'zone' and opcode not in (None, 0x64):
            self.zone_sends[str(opcode)] = self.zone_sends.get(str(opcode), 0) + 1
            if opcode == 0x83:
                self.transfer_sends += 1
                self.send_epochs.append(self.epoch)
        super().trace(direction, role, opcode, size)

    def current(self):
        c = self.arm_context
        return bool(c and self.epoch == c[0] and self.client is c[1]
                    and self.world is c[2] and getattr(self.client, 'zone', None) is c[3])

    def arm(self, intent):
        require(self.intent is None and not self.transfer_attempted and self.transfer_sends == 0,
                'Only one arm/transfer allowed')
        require(intent == dict(epoch=self.epoch, request_id='t118-split-once', source_slot=18,
                target_slot=79, count=1, expected_source=item(18, 986), expected_target=None),
                'Only fixed18->79 split1 authorized')
        self.intent = copy.deepcopy(intent)
        self.arm_context = (self.epoch, self.client, self.world, self.client.zone)
        self.armed = True

    async def transfer_inventory(self, obj):
        require(self.armed and not self.transfer_attempted and self.current() and obj == self.intent,
                'Only one explicitly armed transfer invocation allowed')
        self.transfer_attempted = True
        try:
            return await super().transfer_inventory(obj)
        except BaseException:
            if self.cut is None:
                self.armed = self.desired = False
            raise

    async def submit_economic(self, operation, payload):
        require(self.armed and self.bound_operation is None and isinstance(operation, InventoryTransfer)
                and operation.request_id == self.intent['request_id']
                and payload == bytes.fromhex('8300124f0100'), 'Only one fixed type0 transfer allowed')
        self.bound_operation = operation
        return await super().submit_economic(operation, payload)

    def abort_owned(self):
        c = self.arm_context
        if self.current():
            c[3].writer.transport.abort()

    def fail_boundary(self, reason, received):
        self.armed = self.desired = False
        self.boundary_failure = dict(reason=reason, epoch=self.epoch, received_ms=received,
                                     transfer_sends=self.transfer_sends)
        try:
            self.checkpoint()
        finally:
            self.abort_owned()
        raise BoundaryError(reason)

    async def on_packet(self, body, received):
        op = self.bound_operation
        watching = self.armed
        if watching:
            receipt = self.inventory_requests.get(self.intent['request_id'], {})
            if (not self.current() or self.inventory_intent is not op or op is None
                    or receipt.get('status') != 'pending' or op.request_id != self.intent['request_id']):
                self.fail_boundary('Changed context or nonpending operation before source85 cut', received)
            before = copy.deepcopy(self.world['inventory']['pocket'])
        try:
            await super().on_packet(body, received)
        except (ValueError, IndexError):
            if watching:
                self.fail_boundary('Malformed packet before source85 cut', received)
            raise
        if not watching:
            return
        if body[0] == 0x68:
            self.fail_boundary('Full68 cannot supply a source85 cut', received)
        receipt = self.inventory_requests.get(op.request_id, {})
        if not self.current() or self.inventory_intent is not op or receipt.get('status') != 'pending':
            self.fail_boundary('Operation ended or context changed before source85 cut', received)
        if body[0] != 0x85:
            return
        slot, row = inventory_delta(body)
        # Read existing evidence only: never call observe() to manufacture a slot ACK.
        if not (slot == 18 and row == item(18, 985) and before.get('18') == item(18, 986)
                and '79' not in before and self.world['inventory']['pocket'].get('18') == row
                and '79' not in self.world['inventory']['pocket']
                and op._observed == {18} and op._changed == {'18'} and op._state is None
                and self.transfer_sends == 1 and self.send_epochs == [self.epoch]):
            self.fail_boundary('85 is not exact applied source18-only986->985', received)
        self.armed = False
        self.cut = dict(epoch=self.epoch, received_ms=received, observed_utc=utc(), opcode=0x85,
            slot=slot, before=before['18'], item=copy.deepcopy(row), source_observed=True,
            target_observed=False, operation=copy.deepcopy(receipt), transfer_sends=self.transfer_sends)
        try:
            if self.output:
                save_json(self.output / 'cut.json', self.cut)
            self.checkpoint()
        finally:
            self.abort_owned()
        # Abort alone permits GameClient's buffered target85 to run. Exit its frame loop.
        raise ConnectionResetError('Controlled cut after applied source85 before target85')


def complete(b):
    return (b.phase == 'online' and b.ready and b.world and b.world.get('pets_snapshot_complete')
            and b.world.get('skills_snapshot_complete'))


async def wait_for(b, predicate, timeout):
    async def loop():
        while not predicate():
            require(not b.boundary_failure, 'Requested boundary failed')
            require(b.phase != 'failed' and not (b.runner and b.runner.done()), 'Owned session stopped')
            await asyncio.sleep(.05)
        require(not b.boundary_failure, 'Requested boundary failed')
    await asyncio.wait_for(loop(), timeout)


def verify_assets(b, baseline, split=False):
    require(complete(b), 'Complete online snapshot required')
    w = b.world
    require(w['map'] == '111' and w['player'].get('name') == 'arlen1707'
            and w['player']['hp'] > 0 and w['player'].get('status') != 1,
            'Expected alive arlen1707 on map111')
    require(w['player']['cell'] == [176, 116] and not b.pending and not w['combat']['target']
            and not w['pickup_pending'], 'Expected stationary idle character')
    wanted = copy.deepcopy(baseline['inventory'])
    if split:
        wanted['pocket']['18'] = item(18, 985)
        wanted['pocket']['79'] = item(79, 1)
    require(stable_inventory(w['inventory']) == stable_inventory(wanted)
            and w['inventory']['pocket'].get('18') == wanted['pocket']['18']
            and w['inventory']['pocket'].get('79') == wanted['pocket'].get('79')
            and w['inventory']['pocket'].get('17') == item(17, 1, 806), 'Protected inventory changed')
    require(sum(map(len, w['inventory'].values())) == (32 if split else 31)
            and totals(w['inventory']) == totals(baseline['inventory'])
            and totals(w['inventory']).get('3704') == 986, 'Item count/total conservation failed')
    require(len(w['pets']) == 8 and stable_pets(pets(w)) == stable_pets(baseline['pets'])
            and w['player']['gold'] == GOLD, 'Protected pets/gold changed')
    require(set(b.zone_sends) <= {'105', '131'}, 'Forbidden zone send opcode')


def verify_recovered(b, baseline, old_epoch):
    verify_assets(b, baseline, split=True)
    require(b.epoch > old_epoch and b.transfer_sends == 1 and b.cut is not None,
            'Expected new epoch and one transfer without replay')
    archived = b.prior_intent_evidence
    require(archived and archived['prior_session'] is True
            and archived['operation']['request_id'] == b.intent['request_id']
            and archived['operation']['status'] == 'unconfirmed'
            and archived['source_observed'] and not archived['target_observed']
            and b.bound_operation._state == 'unconfirmed' and b.bound_operation._observed == {18},
            'Original partial intent must remain latched unconfirmed without backfill')
    require(b.inventory_intent is None and b.world.get('inventory_operation') is None
            and b.intent['request_id'] not in b.inventory_requests, 'New session must not revive old receipt')


async def cleanup_owned(b, report, record):
    b.armed = False
    try:
        record('before_final_logout_actual_state')
    except BaseException as error:
        report.update(status='failed', cleanup_snapshot_error=type(error).__name__)
    b.desired = False
    try:
        await asyncio.wait_for(b.logout(), 10)
    except BaseException as error:
        report.update(status='failed', cleanup_error=type(error).__name__)
        if b.client and b.client.zone:
            b.client.zone.writer.transport.abort()
    finally:
        tasks = list(b.tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        report['ended_offline'] = b.phase == 'offline' and b.client is None


async def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-one-real-split', action='store_true')
    parser.add_argument('--exclusive-root-lease', action='store_true')
    parser.add_argument('--verify-recovery-ui', action='store_true', help='Read-only actual Chrome after recovery; no browser game commands')
    parser.add_argument('--baseline-report', type=Path, required=True)
    parser.add_argument('--baseline-save', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--timeout', type=int, default=45)
    args = parser.parse_args(argv)
    if not args.allow_one_real_split or not args.exclusive_root_lease:
        parser.error('Both real split authorization and external root exclusive lease are required')
    if not 1 <= args.timeout <= 60:
        parser.error('Timeout must be 1..60 seconds')
    output = (ROOT / args.output).resolve()
    if not output.is_relative_to((ROOT / 'var').resolve()) or output == (ROOT / 'var').resolve():
        parser.error('Output must be a new child directory of var/')
    baseline = load_baseline(args.baseline_report.resolve(), args.baseline_save.resolve())
    paths = sorted(ROOT.glob('gateway/*.py')) + [Path(__file__).resolve(),
        args.baseline_report.resolve(), args.baseline_save.resolve()]
    if args.verify_recovery_ui:
        paths += sorted(ROOT.glob('web/*.js')) + [ROOT / 'web/index.html', ROOT / 'tests/browser/transfer_history_view.py']
    hashes = lambda: {str(p): digest(p) for p in paths}
    start = hashes()
    output.mkdir(parents=True, exist_ok=False)
    report = dict(status='running', actual_game_server=True, synthetic_events=False, real_browser=False,
        started_utc=utc(), ended_offline=False, source_sha256_start=start, steps=[],
        exclusive_root_lease_attested=True, limits=[
            'External lease is mandatory; offline18800 is not an account lock.',
            'Probe prior_session archive is not a gateway/UI receipt; public receipt is cleared on login.',
            'Wire stable fields only; root must separately inspect post-run SQL, no unique stack serial inference.',
            'Final normal logout saves split state; no automatic merge or compensation.'])
    b = None
    stage = 'preflight'

    def checkpoint():
        if b:
            report.update(transfer_sends=b.transfer_sends, send_epochs=b.send_epochs, zone_sends=b.zone_sends,
                cut=b.cut, boundary_failure=b.boundary_failure, prior_intent_evidence=b.prior_intent_evidence)
        save_json(output / 'report.json', report)

    def record(label):
        w = b.world
        row = dict(step=label, observed_utc=utc(), epoch=b.epoch, phase=b.phase, ready=b.ready,
                   connected=b.client is not None, assets_available=w is not None)
        if w:
            row.update(inventory=copy.deepcopy(w['inventory']), pets=pets(w), gold=w['player']['gold'],
                assets=assets(w),
                inventory_previous=copy.deepcopy(w.get('inventory_previous')),
                totals=totals(w['inventory']), operation=copy.deepcopy(w.get('inventory_operation')))
        report['steps'].append(row)
        checkpoint()

    checkpoint()
    try:
        report['commit'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        with urllib.request.urlopen('http://127.0.0.1:18800/api/state', timeout=5) as response:
            state = json.load(response)
        require(state.get('phase') == 'offline' and state.get('connected') is False
                and state.get('ready') is False, 'Shared gateway must already be offline/disconnected')
        report['http_gateway_offline_before'] = True
        b = Probe(output, checkpoint)
        stage = 'initial_login'
        await b.login()
        await wait_for(b, lambda: complete(b), args.timeout)
        record('before_split')
        verify_assets(b, baseline)
        epoch = b.epoch
        intent = dict(epoch=epoch, request_id='t118-split-once', source_slot=18, target_slot=79,
                      count=1, expected_source=item(18, 986), expected_target=None)
        require(hashes() == start, 'Sources/baseline changed before one transfer')
        b.arm(intent)
        stage = 'one_split_source_only_cut'
        try:
            report['transfer_response'] = await b.transfer_inventory(intent)
        except ValueError:
            if b.cut is None:
                raise
            report['transfer_response'] = {'session_changed_after_cut': True}
        await wait_for(b, lambda: b.cut and complete(b) and b.epoch > epoch, args.timeout)
        record('automatic_recovery_no_replay')
        verify_recovered(b, baseline, epoch)
        if args.verify_recovery_ui:
            stage = 'read_only_real_recovery_ui'
            from transfer_history_view import verify_history_view
            report['recovery_ui'] = await verify_history_view(b, output)
            report['real_browser'] = report['recovery_ui'].get('real_browser') is True
            require(report['recovery_ui'].get('status') == 'passed' and report['real_browser']
                    and report['recovery_ui'].get('cleanup_complete') is True,
                    'Read-only real recovery UI inspection failed')
            require(hashes() == start, 'Sources changed during read-only recovery UI inspection')
            verify_recovered(b, baseline, epoch)
            checkpoint()
        stage = 'normal_logout_relogin_split'
        await asyncio.wait_for(b.logout(), 10)
        record('normal_logout_split')
        old_epoch = b.epoch
        await b.login()
        await wait_for(b, lambda: complete(b), args.timeout)
        record('normal_relogin_split_persisted')
        verify_recovered(b, baseline, old_epoch)
        report.update(status='passed', final_layout='18x985_79x1_no_merge')
    except BaseException as error:
        report.update(status='failed', failed_stage=stage, error_type=type(error).__name__)
        if type(error) in (AssertionError, BoundaryError):
            report['error'] = str(error)
    finally:
        if b:
            await cleanup_owned(b, report, record)
        report['source_sha256_end'] = hashes()
        report['source_hashes_stable'] = report['source_sha256_end'] == start
        report['finished_utc'] = utc()
        report['packet83_audit'] = dict(total=b.transfer_sends if b else 0,
            send_epochs=b.send_epochs if b else [], type=0, source_slot=18, target_slot=79, count=1)
        if (not report['ended_offline'] or not report['source_hashes_stable']
                or b is None or b.transfer_sends != 1 or set(b.zone_sends) - {'105', '131'}):
            report['status'] = 'failed'
        if b:
            record('final_offline')
        checkpoint()
        print(json.dumps({k: report.get(k) for k in ('status', 'transfer_sends', 'ended_offline')}))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    try:
        sys.exit(asyncio.run(main()))
    except Exception:
        sys.exit(1)  # Never print raw transport/authentication exception content.
