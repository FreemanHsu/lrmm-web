"""Opt-in REAL SERVER probe; main-agent exclusive lease required.

Hunt only a fresh natural core, send one pickup, apply its actual 67, then
abort this probe's socket before reading 87. No HTTP listener or tunnel setup.
Importing this module creates no output and starts no session. Do not run it
alongside any other character client. Existing var/core-recovery is preserved.
"""
import argparse
import asyncio
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'gateway'))
from standalone import StandaloneBridge, now
from entry import pet_entry
from movement_guard import reported_near

OUT = ROOT / 'var/core-recovery'
DROP_FIELDS = ('id', 'kind', 'resource', 'variant', 'cell', 'generation')
IDENTITY_FIELDS = ('storage', 'slot', 'resource', 'name', 'variant')


class Partial(Exception):
    """A bounded/safety stop without claiming recovery verification."""


def save_report(report):
    # Atomic replacement leaves the previous complete report readable if this
    # exclusive probe is interrupted while serializing a progress checkpoint.
    temporary = OUT / 'report.json.tmp'
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(OUT / 'report.json')


def inventory_identity(inventory):
    # Duration may count down normally; no item/count/option mutation is allowed.
    return {kind: {slot: {k: v for k, v in item.items() if k != 'duration'}
                   for slot, item in rows.items()} for kind, rows in inventory.items()}


def distance(a, b):
    return max(abs(a[i] - b[i]) for i in (0, 1))


class Probe(StandaloneBridge):
    def __init__(self):
        super().__init__(capture_packets=False)
        self.log = OUT / 'events.ndjson'
        self.armed = False
        self.cut = None
        self.pickup_sends = 0  # Lifetime count: StandaloneBridge resets its counters per epoch.
        self.send_epochs = []
        self.intent = None
        self.before_pickup_keys = set()
        self.own_ack_applied = False
        self.core_packets = []

    def trace(self, direction, role, opcode, size):
        if (direction, role, opcode) == ('send', 'zone', 0x81):
            self.pickup_sends += 1
            self.send_epochs.append(self.epoch)
        super().trace(direction, role, opcode, size)

    async def on_packet(self, body, received):
        # This await must precede the cut: we test an already-applied real 67.
        await super().on_packet(body, received)
        if body[:1] == b'\x70' and len(body) == 11 and int.from_bytes(body[1:3], 'little') >> 13 == 1:
            drop_id = int.from_bytes(body[1:3], 'little') & 8191
            self.core_packets.append({'epoch': self.epoch, 'received_ms': received,
                                      'packet': body.hex(), 'kind': 'natural_core_70',
                                      'drop': copy.deepcopy(self.world['drops'].get(str(drop_id)))})
        if not self.armed or self.cut is not None or not self.intent:
            return
        if body[:1] == b'\x87' and len(body) == 5:
            who = int.from_bytes(body[1:3], 'little')
            drop_id = int.from_bytes(body[3:5], 'little')
            if who == (3 << 13 | self.world['player']['entity_id']) and drop_id == self.intent['expected']['id']:
                self.own_ack_applied = True
        if body[:1] != b'\x67' or len(body) != 121:
            return
        pet = pet_entry(body)
        key = f"{pet['storage']}:{pet['slot']}"
        operation = self.world.get('inventory_operation') or {}
        if (self.epoch != self.intent['epoch'] or pet['storage'] != 1
                or key in self.before_pickup_keys
                or pet['resource'] != self.intent['expected']['resource']
                or operation.get('kind') != 'pickup_core'
                or operation.get('request_id') != self.intent['request_id']
                or operation.get('drop') != self.intent['expected']
                or operation.get('status') != 'pending' or self.own_ack_applied):
            return
        self.armed = False  # One lifetime cut; never rearm on reconnect.
        self.cut = {'packet': body.hex(), 'epoch': self.epoch, 'received_ms': received,
                    'operation': copy.deepcopy(operation), 'new_pet_key': key,
                    'new_pet': copy.deepcopy(self.world['pets'][key]),
                    'pets': copy.deepcopy(self.world['pets']),
                    'inventory': copy.deepcopy(self.world['inventory']),
                    'own_87_applied': self.own_ack_applied,
                    'pickup_sends': self.pickup_sends}
        # Save proof before abort; raising exits GameClient's receive loop even
        # when a subsequent 87 is already buffered on this same TCP connection.
        (OUT / 'cut.json').write_text(json.dumps(self.cut, ensure_ascii=False, indent=2) + '\n')
        self.client.zone.writer.transport.abort()
        raise ConnectionResetError('Controlled cut after new core 67 application, before own 87')


async def wait_for(predicate, timeout=40):
    async def loop():
        while not predicate():
            await asyncio.sleep(.05)
    await asyncio.wait_for(loop(), timeout)


def ensure_safe(bridge, epoch):
    if not bridge.ready or bridge.epoch != epoch or not bridge.world or bridge.world['map'] != '112':
        raise Partial('Session/epoch/map changed during bounded hunt')
    active = [p for p in bridge.world['pets'].values() if p['storage'] == 0]
    if len(active) != 3 or set(bridge.latest) != {0, *(p['slot'] + 1 for p in active)}:
        raise Partial('Expected the current three active pets and four actual movement slots')
    for actor in [bridge.world['player'], *active]:
        hp, maximum = actor.get('hp'), actor.get('max_hp')
        if (type(hp) is not int or type(maximum) is not int or maximum <= 0
                or hp <= 0 or hp < maximum * .5 or actor.get('status') == 1):
            raise Partial('Player or active pet reached the 50% health stop threshold')


def motion_settled(bridge):
    # Only request acknowledgments, NOT physical arrival. 75 carries a start tick.
    return not bridge.pending


async def settle(bridge, epoch, deadline):
    while True:
        ensure_safe(bridge, epoch)
        if motion_settled(bridge):
            return
        if time.monotonic() >= deadline:
            raise Partial('Movement confirmation/clock deadline did not settle within budget')
        await asyncio.sleep(.05)


async def stop(bridge, epoch):
    if bridge.ready and bridge.epoch == epoch:
        await bridge.api_post('/api/stop', {'epoch': epoch})


async def approach_core(bridge, core, epoch, report, hunt_deadline):
    x, y = core['cell']
    if not (0 <= x < bridge.width and 0 <= y < bridge.height) or bridge.flags[x * bridge.height + y] & 1:
        raise Partial('Natural core cell is not walkable; no movement bypass attempted')
    deadline = min(hunt_deadline, time.monotonic() + 30)
    previous = None
    stalled = 0
    for step in range(40):
        await settle(bridge, epoch, deadline)
        current = bridge.world['drops'].get(str(core['id']))
        if not current or any(current.get(k) != core[k] for k in DROP_FIELDS):
            raise Partial('Fresh natural core disappeared or changed generation')
        position = list(bridge.latest[0]['cell'])
        if bridge.motion_proof and reported_near(bridge.latest[0],core['cell'],1,bridge.flags,bridge.width,bridge.height):
            return
        if time.monotonic() >= deadline:
            raise Partial('Core approach time budget exhausted')
        stalled = stalled + 1 if position == previous else 0
        if stalled >= 6:
            raise Partial('No authoritative movement progress; core approach stopped')
        previous = position
        slots = sorted(bridge.latest)
        # A different in-range destination makes a naturally arrived hero send
        # a fresh 75 origin. A same-target no-op is not a position query.
        candidates = [core['cell']] + [[x+dx,y+dy] for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]]
        destination = next((p for p in candidates if p != bridge.latest[0]['target']
                            and (bridge.motion_proof or tuple(p) not in bridge.motion_seen_targets)
                            and 0 <= p[0] < bridge.width and 0 <= p[1] < bridge.height
                            and not bridge.flags[p[0]*bridge.height+p[1]] & 1), None)
        if destination is None:
            raise Partial('No nearby walkable position-refresh destination')
        targets = [list(destination) for _ in slots]
        report['movement'].append({'step': step + 1, 'slots': slots, 'from': position,
                                   'targets': targets, 'epoch': epoch})
        save_report(report)
        await bridge.send_move(targets, source='core-recovery', epoch=epoch)
        await settle(bridge, epoch, deadline)
        await asyncio.sleep(.4)
    raise Partial('Core approach step budget exhausted')


async def hunt(bridge, report, max_kills, max_seconds):
    epoch = bridge.epoch
    started = time.monotonic()
    deadline = started + max_seconds
    failed_keys = set()  # Do not retry a stalled ID just because motion changed received_ms.
    while len(report['kills']) < max_kills and time.monotonic() < deadline:
        ensure_safe(bridge, epoch)
        await settle(bridge, epoch, min(deadline, time.monotonic() + 10))
        position = bridge.latest[0]['target']
        targets = [copy.deepcopy(e) for e in bridge.world['entities'].values()
                   if e['kind'] == 4 and e['resource'] in (419, 420)
                   and e.get('hp', 0) > 0 and e.get('status') != 1 and e['key'] not in failed_keys]
        if not targets:
            await asyncio.sleep(.25)
            continue
        target = min(targets, key=lambda e: distance(e['cell'], position))
        generation_before = bridge.world['drop_generation']
        actors = [3, *sorted(p['slot'] for p in bridge.world['pets'].values() if p['storage'] == 0)]
        attempt = {'target': target, 'epoch': epoch, 'generation_before': generation_before,
                   'actors': actors, 'started_seconds': round(time.monotonic() - started, 3)}
        report['attempts'].append(attempt)
        save_report(report)
        death = None
        try:
            for actor in actors:
                ensure_safe(bridge, epoch)
                entity = bridge.world['entities'].get(target['key'])
                if not entity or entity.get('status') == 1 or entity.get('hp') == 0:
                    break
                await bridge.api_post('/api/attack', {'epoch': epoch, 'target': target['key'], 'expected_target': {k: target[k] for k in ('resource', 'entry_generation')}, 'actor': actor})
            target_deadline = min(deadline, time.monotonic() + 30)
            while time.monotonic() < target_deadline:
                ensure_safe(bridge, epoch)
                entity = bridge.world['entities'].get(target['key'])
                if not entity or entity['resource'] != target['resource']:
                    attempt['result'] = 'left_visibility_or_identity_changed'
                    break
                if entity.get('status') == 1 or entity.get('hp') == 0:
                    death = copy.deepcopy(entity)
                    break
                await asyncio.sleep(.05)
        finally:
            await stop(bridge, epoch)
        if death is None:
            failed_keys.add(target['key'])
            attempt.setdefault('result', 'stalled_30s_or_hunt_budget')
            save_report(report)
            continue
        attempt['result'] = 'observed_death'
        kill = {'key': target['key'], 'resource': target['resource'], 'cell': death['cell'],
                'generation_before': generation_before, 'epoch': epoch,
                'elapsed_seconds': round(time.monotonic() - started, 3)}
        report['kills'].append(kill)
        save_report(report)
        # A short bounded drain permits 70 to follow the death notification.
        await asyncio.sleep(.25)
        ensure_safe(bridge, epoch)
        cores = [copy.deepcopy(d) for d in bridge.world['drops'].values()
                 if d['kind'] == 1 and d['resource'] == target['resource']
                 and d['generation'] > generation_before and distance(d['cell'], death['cell']) <= 3]
        if cores:
            core = min(cores, key=lambda d: d['generation'])
            report['natural_core'] = core
            report['natural_core_kill'] = kill
            save_report(report)
            if bridge.motion_attack_tainted:
                report['position_resync_before_pickup']={'epoch':epoch,'natural_core':copy.deepcopy(core),'reason':'Attack movement has no unambiguous terminal 75'}
                await bridge.api_post('/api/resync',{'epoch':epoch})
                await wait_for(lambda: bridge.ready and bridge.epoch>epoch and bridge.world['pets_snapshot_complete'])
                epoch=bridge.epoch
                ensure_safe(bridge,epoch)
                await wait_for(lambda: str(core['id']) in bridge.world['drops'],timeout=5)
                selected=bridge.world['drops'][str(core['id'])]
                if any(selected.get(k)!=core[k] for k in ('id','kind','resource','variant','cell')):
                    raise Partial('Natural candidate changed after position resync; no pickup sent')
                # Explicit fresh selection in a new epoch, never replay an old intent.
                core=copy.deepcopy(selected);report['reselected_core']=core
                save_report(report)
            await approach_core(bridge, core, epoch, report, deadline)
            return core
        if len(report['kills']) % 10 == 0:
            print(json.dumps({'kills': len(report['kills']), 'elapsed_seconds': round(time.monotonic() - started, 1)}), flush=True)
    raise Partial('No new natural core within bounded ordinary-combat budget')


def verify_assets(bridge, before, core, new_key):
    world = bridge.world
    assert bridge.ready and world['pets_snapshot_complete'], 'Incomplete authoritative pet snapshot'
    assert world['map'] == '112', 'Unexpected map after recovery'
    assert set(world['pets']) == set(before['pets']) | {new_key}, 'Expected exactly one added pet slot'
    assert len(world['pets']) == len(before['pets']) + 1
    for key, pet in before['pets'].items():
        assert all(world['pets'][key][f] == pet[f] for f in IDENTITY_FIELDS), ('Existing pet identity changed', key)
    new_pet = world['pets'][new_key]
    assert new_key not in before['pets'] and new_pet['storage'] == 1
    assert new_pet['resource'] == core['resource'] and len(new_pet['record_hex']) == 240
    assert inventory_identity(world['inventory']) == inventory_identity(before['inventory']), 'Inventory changed'
    assert bridge.pickup_sends == 1, 'Pickup was replayed'


async def main():
    global OUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--max-kills', type=int, default=150)
    parser.add_argument('--max-seconds', type=int, default=900)
    parser.add_argument('--output', type=Path, default=OUT)
    parser.add_argument('--expected-pets', type=int, default=7)
    args = parser.parse_args()
    if not 1 <= args.max_kills <= 150 or not 1 <= args.max_seconds <= 900:
        parser.error('Budgets must be within 1..150 kills and 1..900 seconds')
    OUT = args.output.resolve()
    if not OUT.is_relative_to((ROOT/'var').resolve()):
        parser.error('Output must be an unused directory within this repository var/')
    if not 3 <= args.expected_pets <= 22:
        parser.error('Expected baseline must include active pets and a free pocket slot')
    # Refuse to overwrite evidence. Never relabel or erase prior failures.
    OUT.mkdir(parents=True, exist_ok=False)
    report = {'status': 'running', 'actual_server': True, 'real_browser': False,
              'steps': [], 'attempts': [], 'kills': [], 'movement': [],
              'attempt_budget': {**vars(args),'output':str(OUT)}, 'ended_offline': False,
              'sql_serial_verification': 'Reserved for main agent; wire identities do not prove SQL serials'}
    bridge = None

    def record(label):
        world = bridge.world if bridge else None
        report['steps'].append({'step': label, 'epoch': bridge.epoch if bridge else None,
                               'phase': bridge.phase if bridge else None,
                               'map': world['map'] if world else None,
                               'pets': copy.deepcopy(world['pets']) if world else None,
                               'inventory': copy.deepcopy(world['inventory']) if world else None,
                               'latest': copy.deepcopy(bridge.latest) if bridge else None,
                               'operation': copy.deepcopy(world['inventory_operation']) if world else None,
                               'pets_snapshot_complete': world.get('pets_snapshot_complete') if world else None,
                               'pickup_sends': bridge.pickup_sends if bridge else 0})
        save_report(report)

    try:
        report['commit'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        sources = ['gateway/standalone.py', 'gateway/core_pickup.py', 'gateway/client.py',
                   'gateway/entry.py', 'gateway/gameplay.py', 'gateway/pet_snapshot.py', 'gateway/movement_guard.py',
                   str(Path(__file__).relative_to(ROOT))]
        report['source_sha256'] = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in sources}
        with urllib.request.urlopen('http://127.0.0.1:18800/api/state', timeout=5) as response:
            state = json.load(response)
        assert state['phase'] == 'offline' and not state['connected'], 'HTTP gateway session is active'
        report['http_gateway_offline_before'] = True
        bridge = Probe()
        await bridge.login()
        await wait_for(lambda: bridge.ready and bridge.world['pets_snapshot_complete'])
        record('before_hunt')
        ensure_safe(bridge, bridge.epoch)
        assert len(bridge.world['pets']) == args.expected_pets, 'Current pet count differs from the audited baseline'
        before = copy.deepcopy(bridge.world)
        core = await hunt(bridge, report, args.max_kills, args.max_seconds)
        record('fresh_natural_core_before_pickup')
        assert set(bridge.world['pets']) == set(before['pets']), 'Pet slots changed before new pickup'
        assert inventory_identity(bridge.world['inventory']) == inventory_identity(before['inventory'])
        assert bridge.pickup_sends == 0
        old_epoch = bridge.epoch
        obj = {'epoch': old_epoch, 'request_id': 'core-recovery-once',
               'expected': {k: core[k] for k in DROP_FIELDS}}
        bridge.intent = copy.deepcopy(obj)
        bridge.before_pickup_keys = set(bridge.world['pets'])
        bridge.armed = True
        # Exactly one new-epoch pickup call. The later stale-epoch rejection must
        # fail before the economic send path, and is independently counted.
        try:
            report['pickup_response'] = await bridge.api_post('/api/core/pickup', obj)
        except ValueError as error:
            if bridge.cut is None:
                raise
            report['pickup_response_after_cut'] = str(error)
        await wait_for(lambda: bridge.cut is not None and bridge.ready
                       and bridge.epoch > old_epoch and bridge.world['pets_snapshot_complete'])
        assert bridge.cut['operation']['status'] == 'pending' and not bridge.cut['own_87_applied']
        assert bridge.cut['epoch'] == old_epoch
        new_key = bridge.cut['new_pet_key']
        assert set(bridge.cut['pets']) == set(before['pets']) | {new_key}
        assert inventory_identity(bridge.cut['inventory']) == inventory_identity(before['inventory'])
        verify_assets(bridge, before, core, new_key)
        report['new_pet_key'] = new_key
        report['new_pet_recovered'] = copy.deepcopy(bridge.world['pets'][new_key])
        record('recovered_without_replay')
        try:
            await bridge.api_post('/api/core/pickup', obj)
        except ValueError as error:
            report['old_epoch_rejected'] = {'request_epoch': old_epoch, 'current_epoch': bridge.epoch,
                                            'error': str(error), 'pickup_sends': bridge.pickup_sends}
        else:
            raise AssertionError('Stale epoch pickup was accepted')
        assert bridge.pickup_sends == 1
        await bridge.logout()
        record('normal_logout_before_relogin')
        await bridge.login()
        await wait_for(lambda: bridge.ready and bridge.world['pets_snapshot_complete'])
        verify_assets(bridge, before, core, new_key)
        record('normal_relogin_saved_assets')
        report.update(status='passed', existing_pet_identity_unchanged=len(before['pets']),
                      inventory_unchanged_except_duration=True,
                      limits=['Actual new 67 applied before own 87 only; not all disconnect boundaries',
                              'SQL serial preservation requires separate main-agent verification'])
    except Partial as error:
        report.update(status='partial_no_random_sample', partial_reason=str(error),
                      recovery_verified=False)
        record('bounded_or_safety_stop')
    except BaseException as error:
        report.update(status='failed', error=type(error).__name__ + ': ' + str(error))
        record('failure_observed_state')
        raise
    finally:
        if bridge:
            bridge.armed = False
            try:
                if bridge.ready and not bridge.inventory_intent:
                    await stop(bridge, bridge.epoch)
            except Exception as error:
                report['cleanup_stop_error'] = type(error).__name__ + ': ' + str(error)
            try:
                await bridge.logout()
            except BaseException as error:
                report.update(status='failed', cleanup_logout_error=type(error).__name__ + ': ' + str(error))
            finally:
                owned = list(bridge.tasks)
                for task in owned:
                    task.cancel()
                await asyncio.gather(*owned, return_exceptions=True)
                record('final_normal_logout')
                report.update(ended_offline=bridge.phase == 'offline' and bridge.client is None,
                              pickup_sends=bridge.pickup_sends, send_epochs=bridge.send_epochs,
                              cut=bridge.cut, natural_core_packets=bridge.core_packets)
        save_report(report)
        print(json.dumps({k: report.get(k) for k in ('status', 'pickup_sends', 'ended_offline')}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    asyncio.run(main())
