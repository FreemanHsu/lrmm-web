"""T101 opt-in own-session 806 partial-recovery probe; root exclusive lease only.

Import is offline. No HTTP listener. CLI requires passed T099 + T098 after-save
evidence and a currently offline gateway; sends one additional 100 GP purchase.
Cut only after applying its new-slot 85 and before any post-send BE. Never retry.
"""
import argparse
import asyncio
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'gateway'))
from standalone import StandaloneBridge, now
from shop_purchase import BuyOne806, OrdinaryPurchase
from shop_purchase_session import EXPECTED
from gameplay import inventory_delta

GOLD_BEFORE = 4172224835
GOLD_AFTER = 4172224735
SOURCES = ['gateway/client.py', 'gateway/standalone.py', 'gateway/shop.py',
           'gateway/shop_session.py', 'gateway/shop_catalog_session.py',
           'gateway/shop_purchase.py', 'gateway/shop_purchase_session.py',
           'gateway/gameplay.py', 'gateway/entry.py',
           'tests/browser/test_shop_purchase_recovery.py']


class BoundaryError(ConnectionResetError):
    """The requested partial boundary was not observed; no successful cut claim."""


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(path)


def pet_assets(world):
    return {key: {field: copy.deepcopy(pet[field]) for field in
                  ('storage', 'slot', 'resource', 'name', 'budget', 'sex', 'variant', 'record91')}
            | {'stable_stats': [v for i, v in enumerate(pet['stats']) if i not in (10, 11)]}
            for key, pet in world['pets'].items()}


def stable_inventory(inventory, original):
    result = copy.deepcopy(inventory)
    for kind, records in result.items():
        for slot, record in records.items():
            if slot in original.get(kind, {}):
                record.pop('duration', None)
    return result


def assets(world):
    return {'items': sorted([item['item'], 0 if kind == 'pocket' else 2,
                             item['slot'], item['count']]
                            for kind, rows in world['inventory'].items() for item in rows.values()),
            'pets': sorted([pet['storage'], pet['slot'], pet['resource']]
                           for pet in world['pets'].values())}


def ordinary(item):
    return (item is not None and item['item'] == 806 and item['count'] == 1
            and all(item[k] == 0 for k in
                    ('option', 'option_level', 'duration', 'synergy', 'synergy_level')))


def validate_baseline(live, saved):
    require(live.get('status') == 'passed' and live.get('actual_game_server') is True
            and live.get('synthetic_events') is False and live.get('ended_offline') is True
            and live.get('source_hashes_stable') is True
            and live.get('9d_audit', {}).get('total') == 1,
            'Passed normal one-purchase T099 report ending offline required')
    require(saved.get('status') == 'passed' and saved.get('tool') == 'T098'
            and saved.get('mode') == 'after' and saved.get('read_only') is True
            and saved.get('console_logged_out') is True
            and saved.get('source_sha256_start')
            and saved['source_sha256_start'] == saved.get('source_sha256_end'),
            'Passed T098 after-save with stable inputs and console logout required')
    step = next((s for s in reversed(live.get('steps', []))
                 if s.get('inventory') and s.get('pets') and s.get('gold') is not None), None)
    require(step is not None and step.get('phase') == 'online' and step.get('ready') is True,
            'Final normal-purchase online inventory/pet checkpoint required')
    inv, pets, sql = step['inventory'], step['pets'], saved['assets']
    require(sum(map(len, inv.values())) == 31 and len(pets) == 8
            and len(sql['items']) == 31 and len(sql['pets']) == 8
            and step['gold'] == sql['gold'] == GOLD_BEFORE, 'Expected 31 items, eight pets and fixed post-first-purchase gold')
    projected = {'pocket': {}, 'equipment': {}}
    for row in sql['items']:
        require(row['socket_type'] in (0, 2), 'Unexpected saved item location')
        section = projected['pocket' if row['socket_type'] == 0 else 'equipment']
        slot = row['socket_num']
        require(str(slot) not in section, 'Duplicate saved item slot')
        section[str(slot)] = {'slot': slot, 'item': row['item_idx'], 'count': row['count'],
                             'option': row['opt'], 'option_level': row['opt_level'],
                             'duration': row['duration'], 'synergy': row['synergy'],
                             'synergy_level': row['synergy_level']}
    require(stable_inventory(projected, inv) == stable_inventory(inv, inv),
            'Final live inventory does not match saved stable item fields')
    require(sorted([p['position'], p['hench_order'], p['monster_type']] for p in sql['pets'])
            == sorted([p['storage'], p['slot'], p['resource']] for p in pets.values()),
            'Final live pets do not match saved locations/species')
    verification = saved.get('verification', {})
    first = verification.get('new_item', {})
    require(verification.get('gold_spent') == 100 and verification.get('protected_item_serials') == 30
            and verification.get('protected_pet_serials') == 8
            and first.get('item_idx') == 806 and first.get('socket_type') == 0
            and first in sql['items'] and ordinary(inv['pocket'].get(str(first.get('socket_num')))),
            'First ordinary806 and prior protected serial verification required')
    return {'inventory': copy.deepcopy(inv), 'pets': copy.deepcopy(pets),
            'gold': GOLD_BEFORE, 'first_806_slot': first['socket_num']}


def load_baseline(report_path, save_path):
    live = json.loads(report_path.read_text())
    saved = json.loads(save_path.read_text())
    result = validate_baseline(live, saved)
    require(any(Path(key).resolve() == report_path.resolve() and value == digest(report_path)
                for key, value in saved['source_sha256_start'].items()),
            'After-save must fingerprint this exact passed normal-purchase report')
    return result


class Probe(StandaloneBridge):
    def __init__(self, output=None, checkpoint=None):
        super().__init__(capture_packets=False)
        self.output, self.checkpoint = output, checkpoint or (lambda: None)
        self.armed = False
        self.arm_context = self.intent = self.cut = self.boundary_failure = None
        self.purchase_attempted = False
        self.purchase_sends = 0  # Lifetime count, never reset with per-epoch counters.
        self.send_epochs, self.zone_sends = [], {}

    def emit(self, kind, **data):
        # Never serialize generic entry, snapshot, protocol identity or error payloads.
        self.serial += 1
        event = {'id': self.serial, 'type': kind, 'epoch': self.epoch, 'bridge_ms': now()}
        fields = {'phase': ('phase', 'retry', 'attempt'), 'gold': ('gold',),
                  'inventory_delta': ('slot', 'item', 'before'),
                  'shop_operation': ('operation',)}.get(kind)
        if fields:
            event.update({key: copy.deepcopy(data[key]) for key in fields if key in data})
            if self.output:
                with (self.output / 'events.ndjson').open('a') as stream:
                    stream.write(json.dumps(event, ensure_ascii=False) + '\n')
        return event

    def trace(self, direction, role, opcode, size):
        if direction == 'send' and role == 'zone' and opcode not in (None, 0x64):
            key = str(opcode)
            self.zone_sends[key] = self.zone_sends.get(key, 0) + 1
            if opcode == 0x9d:
                self.purchase_sends += 1
                self.send_epochs.append(self.epoch)
        super().trace(direction, role, opcode, size)

    async def buy_shop_item(self, obj):
        require(not self.purchase_attempted and self.armed and obj == self.intent,
                'Probe permits only its one explicitly armed purchase invocation')
        self.purchase_attempted = True  # Consumed even if validation/send fails.
        return await super().buy_shop_item(obj)

    def arm(self, intent):
        require(not self.armed and self.intent is None and not self.purchase_attempted
                and self.cut is None and self.purchase_sends == 0,
                'Probe can only arm once before its one purchase')
        self.intent = copy.deepcopy(intent)
        self.arm_context = (self.epoch, self.client, self.world, self.client.zone, self.shop_session)
        self.armed = True

    def abort_owned(self):
        c = self.arm_context
        if c and self.client is c[1] and getattr(self.client, 'zone', None) is c[3]:
            c[3].writer.transport.abort()

    def fail_boundary(self, reason, operation, received):
        self.armed = False
        self.desired = False
        self.boundary_failure = {'reason': reason, 'epoch': self.epoch, 'received_ms': received,
                                 'operation': operation.public(), 'purchase_sends': self.purchase_sends}
        try:
            self.checkpoint()
        finally:
            self.abort_owned()
        raise BoundaryError(reason)

    async def on_packet(self, body, received):
        op = self.shop_purchase_intent
        eligible = (self.armed and self.cut is None and self.intent is not None
                    and self.shop_purchase_current(self.arm_context)
                    and self.shop_purchase_current(self.shop_purchase_context)
                    and isinstance(op, (BuyOne806, OrdinaryPurchase)) and op.public()['status'] == 'pending'
                    and op.public()['request_id'] == self.intent['request_id'])
        before = copy.deepcopy(self.world['inventory']['pocket']) if eligible else None
        try:
            await super().on_packet(body, received)
        except (ValueError, IndexError):
            if eligible:
                self.fail_boundary('Invalid packet before requested purchase boundary', op, received)
            raise
        if not eligible:
            return
        if body[0] in (0xbe, 0x68):
            self.fail_boundary('BE/full68 arrived before requested new806-only cut', op, received)
        if body[0] != 0x85:
            if (op.public()['status'] != 'pending'
                    or not self.shop_purchase_current(self.arm_context)
                    or not self.shop_purchase_current(self.shop_purchase_context)):
                self.fail_boundary('Purchase context ended before requested new806-only cut', op, received)
            return
        slot, item = inventory_delta(body)
        observed = op.public()
        valid = (self.shop_purchase_intent is op and self.shop_purchase_current(self.arm_context)
                 and self.shop_purchase_current(self.shop_purchase_context)
                 and str(slot) not in before and ordinary(item)
                 and self.world['inventory']['pocket'].get(str(slot)) == item
                 and observed['status'] == 'pending' and observed['inventory_observed']
                 and observed['slot'] == slot and not observed['gold_observed']
                 and not observed['gold_received'] and self.purchase_sends == 1
                 and self.world['player']['gold'] == observed['gold_before'])
        if not valid:
            self.fail_boundary('85 is not the isolated applied new806-only boundary', op, received)
        self.armed = False
        self.cut = {'epoch': self.epoch, 'received_ms': received, 'opcode': 0x85,
                    'slot': slot, 'item': copy.deepcopy(item), 'operation': observed,
                    'gold': self.world['player']['gold'], 'purchase_sends': self.purchase_sends}
        try:
            if self.output:
                save_json(self.output / 'cut.json', self.cut)
            self.checkpoint()
        finally:
            self.abort_owned()
        # Abort alone is insufficient: leave GameClient's buffered receive loop
        # before the subsequent BE frame can enter StandaloneBridge.on_packet.
        raise ConnectionResetError('Controlled cut after applied new80685 before BE')


def complete(bridge):
    return (bridge.ready and bridge.phase == 'online' and bridge.world
            and bridge.world.get('pets_snapshot_complete') and bridge.world.get('skills_snapshot_complete'))


async def wait_for(bridge, predicate, timeout):
    async def loop():
        while not predicate():
            if bridge.boundary_failure:
                raise BoundaryError('Requested new806-only boundary was not observed')
            if bridge.phase == 'failed' or (bridge.runner and bridge.runner.done()):
                raise RuntimeError('Owned session stopped before expected state')
            await asyncio.sleep(.05)
        require(not bridge.boundary_failure, 'Boundary failure cannot pass a wait')
    await asyncio.wait_for(loop(), timeout)


def verify_assets(bridge, baseline, added=None):
    require(complete(bridge), 'Complete online snapshot required')
    w = bridge.world
    require(w['map'] == '111' and w['player']['hp'] > 0, 'Expected living character on map111')
    require(pet_assets(w) == baseline['pets'], 'Protected eight pets changed')
    wanted = copy.deepcopy(baseline['inventory'])
    if added:
        require(str(added['slot']) not in wanted['pocket'] and ordinary(added), 'Invalid new ordinary806 slot')
        wanted['pocket'][str(added['slot'])] = added
    require(stable_inventory(w['inventory'], baseline['inventory'])
            == stable_inventory(wanted, baseline['inventory']), 'Protected31 items changed or unexpected new asset')
    require(w['player']['gold'] == (GOLD_AFTER if added else GOLD_BEFORE), 'Unexpected exact purchase balance')


def verify_recovered(bridge, baseline, old_epoch, request_id):
    require(bridge.cut and bridge.epoch > old_epoch and bridge.purchase_sends == 1,
            'Expected one cut/send and a new complete epoch without replay')
    verify_assets(bridge, baseline, bridge.cut['item'])
    for op in (bridge.last_shop_operation, bridge.world.get('shop_operation')):
        require(op and op['request_id'] == request_id and op['status'] == 'unconfirmed'
                and op['inventory_observed'] and not op['gold_observed'] and not op['gold_received'],
                'Prior partial evidence must remain unconfirmed without backfill')
    require(bridge.world['shop_operation'].get('prior_session') is True
            and bridge.shop_purchase_intent is None, 'Old purchase must be inactive prior_session')


async def cleanup_owned(bridge, report, record):
    bridge.armed = False
    try:
        record('before_cleanup_latest_state')
    except BaseException as error:
        report.update(status='failed', cleanup_checkpoint_error_type=type(error).__name__)
    bridge.desired = False
    try:
        await asyncio.wait_for(bridge.logout(), 10)
    except BaseException as error:
        report.update(status='failed', cleanup_error_type=type(error).__name__)
        if bridge.client and bridge.client.zone:
            bridge.client.zone.writer.transport.abort()
    finally:
        tasks = list(bridge.tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        report['ended_offline'] = bridge.phase == 'offline' and bridge.client is None
        try:
            record('final_cleanup')
        except BaseException as error:
            report.update(status='failed', final_checkpoint_error_type=type(error).__name__)


async def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-one-real-purchase', action='store_true')
    parser.add_argument('--exclusive-root-lease', action='store_true')
    parser.add_argument('--baseline-report', type=Path, required=True)
    parser.add_argument('--baseline-save', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--timeout', type=int, default=45)
    args = parser.parse_args(argv)
    if not args.allow_one_real_purchase or not args.exclusive_root_lease:
        parser.error('Explicit purchase opt-in and root exclusive account lease attestation required')
    if not 1 <= args.timeout <= 60:
        parser.error('Timeout must be within 1..60 seconds')
    output = (ROOT / args.output).resolve()
    if not output.is_relative_to((ROOT / 'var').resolve()) or output == (ROOT / 'var').resolve():
        parser.error('Output must be a new child of repository var/')
    baseline = load_baseline(args.baseline_report.resolve(), args.baseline_save.resolve())
    source_paths = [ROOT / p for p in SOURCES] + [args.baseline_report.resolve(), args.baseline_save.resolve()]
    fingerprints = {str(p): digest(p) for p in source_paths}
    output.mkdir(parents=True, exist_ok=False)
    report = {'status': 'running', 'actual_game_server': True, 'real_browser': False,
              'synthetic_events': False, 'ended_offline': False, 'steps': [],
              'exclusive_root_lease_attested': True, 'source_sha256_start': fingerprints,
              'timeout_seconds': args.timeout,
              'limits': ['One additional806100GP purchase, no automatic repeat; only own zone fault.',
                         '85-only cut is not success; prior operation stays unconfirmed after new snapshots.',
                         'Wire identity/stable fields only; root must independently inspect post-run SQL serials.',
                         'Root lease attestation is a prerequisite, not an automatic cross-process lock.']}
    bridge = None
    stage = 'preflight'

    def checkpoint():
        if bridge:
            report.update(purchase_sends=bridge.purchase_sends, send_epochs=bridge.send_epochs,
                          zone_sends=bridge.zone_sends, cut=bridge.cut, boundary_failure=bridge.boundary_failure)
        save_json(output / 'report.json', report)

    def record(label):
        w = bridge.world
        row = {'step': label, 'phase': bridge.phase, 'epoch': bridge.epoch, 'ready': bridge.ready,
               'operation': copy.deepcopy(w.get('shop_operation')) if w else None,
               'last_shop_operation': copy.deepcopy(bridge.last_shop_operation)}
        if w:
            row.update(gold=w['player']['gold'], assets=assets(w),
                       inventory=copy.deepcopy(w['inventory']), pets=pet_assets(w))
        report['steps'].append(row)
        checkpoint()

    checkpoint()
    try:
        report['commit'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        with urllib.request.urlopen('http://127.0.0.1:18800/api/state', timeout=5) as response:
            state = json.load(response)
        require(state.get('phase') == 'offline' and state.get('connected') is False
                and state.get('ready') is False, 'Shared HTTP gateway must already be offline/disconnected')
        report['http_gateway_offline_before'] = True
        bridge = Probe(output, checkpoint)
        stage = 'initial_login'
        await bridge.login()
        await wait_for(bridge, lambda: complete(bridge), args.timeout)
        record('before_second_purchase')
        verify_assets(bridge, baseline)
        epoch = bridge.epoch
        stage = 'read_current_catalog'
        await wait_for(bridge, lambda: any(n['kind'] == 5 and n['resource'] == 66
                                         for n in bridge.world['entities'].values()), args.timeout)
        merchants = [n for n in bridge.world['entities'].values() if n['kind'] == 5 and n['resource'] == 66]
        require(len(merchants) == 1, 'Expected exactly one current merchant66')
        merchant = merchants[0]
        await bridge.api_post('/api/shop/open', {'epoch': epoch, 'request_id': 'purchase-recovery-catalog',
                              'npc_key': merchant['key'], 'expected_resource': 66})
        await wait_for(bridge, lambda: bridge.shop_session.catalog is not None, args.timeout)
        require(bridge.epoch == epoch, 'No recovery permitted before the one purchase')
        verify_assets(bridge, baseline)
        catalog = bridge.shop_session.catalog
        rows = [r for r in catalog['items'] if r['kind'] == 2 and r['resource'] == 806 and r['base_price'] == 100]
        require(catalog['resource'] == 66 and catalog['tax_ratio'] == 100 and rows, 'Current fixed806 catalog required')
        intent = {'epoch': epoch, 'request_id': 'purchase-recovery-once', 'npc_key': merchant['key'],
                  'expected_resource': 66, 'revision': catalog['revision'], 'slot': rows[0]['slot'],
                  'expected': copy.deepcopy(EXPECTED)}
        report['intent'] = intent
        stage = 'one_purchase_and_partial_recovery'
        require({str(p): digest(p) for p in source_paths} == fingerprints, 'Sources/baselines changed before purchase')
        bridge.arm(intent)
        checkpoint()
        try:
            report['purchase_response'] = await bridge.api_post('/api/shop/buy-one', intent)
        except ValueError:
            if bridge.cut is None:
                raise
            report['purchase_response'] = {'session_changed_after_cut': True}
        checkpoint()
        await wait_for(bridge, lambda: bridge.cut is not None and complete(bridge) and bridge.epoch > epoch, args.timeout)
        record('automatic_recovery_no_replay')
        verify_recovered(bridge, baseline, epoch, intent['request_id'])
        stage = 'normal_logout_relogin'
        await asyncio.wait_for(bridge.logout(), 10)
        record('normal_logout')
        await bridge.login()
        await wait_for(bridge, lambda: complete(bridge), args.timeout)
        record('normal_relogin_no_backfill')
        verify_recovered(bridge, baseline, epoch, intent['request_id'])
        require(set(bridge.zone_sends) <= {'105', '155', '157'}
                and bridge.zone_sends.get('155') == 1, 'Unexpected zone action or catalog replay')
        report['status'] = 'passed'
    except BaseException as error:
        report.update(status='failed', failed_stage=stage, error_type=type(error).__name__)
        if isinstance(error, (AssertionError, BoundaryError)):
            report['error'] = str(error)
        raise
    finally:
        if bridge:
            await cleanup_owned(bridge, report, record)
        report['source_sha256_end'] = {str(p): digest(p) for p in source_paths}
        report['source_hashes_stable'] = report['source_sha256_end'] == fingerprints
        if not report['source_hashes_stable'] or not report['ended_offline']:
            report['status'] = 'failed'
        checkpoint()
        print(json.dumps({k: report.get(k) for k in ('status', 'purchase_sends', 'ended_offline')}), flush=True)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except Exception:
        sys.exit(1)  # Incremental sanitized report, never raw transport exceptions.
