"""Opt-in real-server T065 probe. Main-agent exclusive account lease required.

No HTTP listener. Import is offline and creates no files/session. Only CLI main
may connect. One fixed self-heal; cut after applied HP, before MP/success99.
Never run alongside another character client. Existing output is never reused.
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
from skill_intent import SelfHeal


class BoundaryError(ConnectionResetError):
    """The requested partial boundary was not observed; never claim a cut."""


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def save_json(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    temporary.replace(path)


def assets(world):
    return {
        'pets': {key: {field: pet[field] for field in
                      ('storage', 'slot', 'resource', 'variant')}
                 for key, pet in world['pets'].items()},
        'inventory': {kind: {slot: {k: v for k, v in item.items() if k != 'duration'}
                             for slot, item in rows.items()}
                      for kind, rows in world['inventory'].items()},
    }


def vitals(world):
    if not world:
        return None
    p = world['player']
    return {'hp': p.get('hp'), 'max_hp': p.get('max_hp'),
            'stats': copy.deepcopy(p.get('stats'))}


class Probe(StandaloneBridge):
    def __init__(self, output=None, checkpoint=None):
        super().__init__(capture_packets=False)
        self.output = output
        self.checkpoint = checkpoint or (lambda: None)
        self.armed = False
        self.arm_context = None
        self.intent = None
        self.cut = None
        self.boundary_failure = None
        self.heal_sends = 0  # Lifetime, independent of per-epoch packet_counts.
        self.send_epochs = []
        self.zone_sends = {}
        self.observed = []

    def emit(self, kind, **data):
        # Do not invoke Bridge.emit: its generic snapshot/entry logging contains
        # identities. Only these structured fields may reach this probe's disk.
        self.serial += 1
        event = {'id': self.serial, 'type': kind, 'epoch': self.epoch, 'bridge_ms': now()}
        fields = {
            'phase': ('phase', 'retry', 'attempt'),
            'skill_result': ('caster_kind', 'target_kind', 'skill', 'raw_result'),
            'vitals': ('actor_kind', 'index', 'value'),
            'player_stats': ('actor_kind', 'stats', 'hp', 'max_hp', 'free_points', 'budget'),
        }.get(kind)
        if fields and (kind != 'vitals' or data.get('actor_kind') == 3):
            event.update({key: copy.deepcopy(data[key]) for key in fields if key in data})
            self.observed.append(event)
            if self.output:
                with (self.output / 'events.ndjson').open('a') as stream:
                    stream.write(json.dumps(event, ensure_ascii=False) + '\n')
        return event

    def trace(self, direction, role, opcode, size):
        if direction == 'send' and role == 'zone' and opcode not in (None, 0x64):
            self.zone_sends[str(opcode)] = self.zone_sends.get(str(opcode), 0) + 1
            if opcode == 0x98:
                self.heal_sends += 1
                self.send_epochs.append(self.epoch)
        # Count only metadata; super.trace's protocol emits are filtered above.
        super().trace(direction, role, opcode, size)

    def arm(self, intent):
        require(not self.armed and self.cut is None and self.heal_sends == 0,
                'Probe can only be armed once before its first send')
        self.intent = copy.deepcopy(intent)
        self.arm_context = (self.epoch, self.client, self.world, self.client.zone)
        self.armed = True

    async def on_packet(self, body, received):
        # Capture eligibility before applying the packet. Preexisting HP, other
        # intents, and stale client/world/epoch contexts cannot create a cut.
        operation = self.skill_intent
        eligible = (self.armed and self.cut is None and self.intent is not None
                    and self.skill_is_current(self.arm_context)
                    and self.skill_is_current(self.skill_context)
                    and isinstance(operation, SelfHeal)
                    and operation.request_id == self.intent['request_id']
                    and operation.public()['status'] == 'pending')
        await super().on_packet(body, received)
        if not eligible or body[:3] != b'\xbd\x03\x0a' or len(body) != 5:
            return
        observed = operation.public()  # world.skill_operation is not updated per observation.
        valid = (self.skill_intent is operation and self.skill_is_current(self.arm_context)
                 and self.skill_is_current(self.skill_context)
                 and observed['status'] == 'pending' and observed['hp_observed']
                 and not observed['mp_observed'] and not observed['success_observed']
                 and self.heal_sends == 1)
        self.armed = False
        if not valid:
            self.boundary_failure = {'epoch': self.epoch, 'received_ms': received,
                                     'operation': observed, 'heal_sends': self.heal_sends}
            self.desired = False
            try:
                self.checkpoint()
            finally:
                self.client.zone.writer.transport.abort()
            raise BoundaryError('HP boundary already contains MP/success or invalid send/context')
        self.cut = {'epoch': self.epoch, 'received_ms': received,
                    'opcode': 0xbd, 'actor_kind': 3, 'index': 10,
                    'value': int.from_bytes(body[3:5], 'little'),
                    'operation': observed, 'vitals': vitals(self.world),
                    'heal_sends': self.heal_sends}
        try:
            if self.output:
                save_json(self.output / 'cut.json', self.cut)
            self.checkpoint()
        finally:
            self.client.zone.writer.transport.abort()
        # Raising, rather than abort alone, exits GameClient's current buffered
        # receive-frame loop before a following MP/99 can be applied.
        raise ConnectionResetError('Controlled cut after applied self-heal HP before MP/99')


def complete(bridge):
    return (bridge.ready and bridge.phase == 'online' and bridge.world
            and bridge.world.get('pets_snapshot_complete')
            and bridge.world.get('skills_snapshot_complete'))


async def wait_for(bridge, predicate, timeout):
    async def loop():
        while not predicate():
            if bridge.boundary_failure:
                raise BoundaryError('Requested HP-only boundary was not observed')
            if bridge.phase == 'failed' or (bridge.runner and bridge.runner.done()):
                raise RuntimeError('Owned session stopped before expected state')
            await asyncio.sleep(.05)
    await asyncio.wait_for(loop(), timeout)


def verify_recovered(bridge, baseline, skills, old_epoch, request_id):
    require(complete(bridge) and bridge.epoch > old_epoch, 'Expected new complete epoch')
    require(assets(bridge.world) == baseline, 'Pet or inventory identity changed')
    require(bridge.world['skills'] == skills, 'Learned skills changed')
    require(bridge.heal_sends == 1, 'Self-heal was replayed or never sent')
    for operation in (bridge.last_skill_operation, bridge.world.get('skill_operation')):
        require(operation and operation['status'] == 'unconfirmed'
                and operation['request_id'] == request_id, 'Prior operation was not unconfirmed')
        require(operation['hp_observed'] and not operation['mp_observed']
                and not operation['success_observed'], 'Prior evidence was overwritten')
    require(bridge.world['skill_operation'].get('prior_session') is True,
            'Recovered operation must be explicitly prior_session')
    require(bridge.skill_intent is None, 'Old intent remained active')


async def cleanup_owned(bridge, report, record):
    """Evidence errors cannot bypass the actual owning bridge's logout."""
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
    parser.add_argument('--output', type=Path, default=ROOT / 'var/selfheal-recovery')
    parser.add_argument('--timeout', type=int, default=45, help='Each session wait, 1..60 seconds')
    args = parser.parse_args(argv)
    if not 1 <= args.timeout <= 60:
        parser.error('Timeout must be within 1..60 seconds')
    output = (ROOT / args.output).resolve()
    if not output.is_relative_to((ROOT / 'var').resolve()) or output == (ROOT / 'var').resolve():
        parser.error('Output must be a new child directory within repository var/')
    output.mkdir(parents=True, exist_ok=False)
    report = {'status': 'running', 'actual_game_server': True, 'real_browser': False,
              'ended_offline': False, 'steps': [], 'timeout_seconds': args.timeout,
              'limits': ['One HP-applied partial boundary only; no inference of cast success from missing 99',
                         'Latest server HP/MP only; regeneration permitted, no imposed 70MP delta',
                         'Wire pet slots/resource/variant and items only; no SQL serial verification',
                         'Main agent must hold exclusive account lease; offline HTTP is not an account lock']}
    bridge = None
    stage = 'preflight'

    def checkpoint():
        if bridge:
            report.update(heal_sends=bridge.heal_sends, send_epochs=bridge.send_epochs,
                          zone_sends=bridge.zone_sends, cut=bridge.cut,
                          boundary_failure=bridge.boundary_failure)
        save_json(output / 'report.json', report)

    def record(label):
        world = bridge.world
        report['steps'].append({'step': label, 'epoch': bridge.epoch, 'phase': bridge.phase,
                                'vitals': vitals(world), 'assets': assets(world) if world else None,
                                'skills_snapshot_complete': world.get('skills_snapshot_complete') if world else None,
                                'pets_snapshot_complete': world.get('pets_snapshot_complete') if world else None,
                                'last_skill_operation': copy.deepcopy(bridge.last_skill_operation),
                                'operation': copy.deepcopy(world.get('skill_operation')) if world else None})
        checkpoint()

    checkpoint()
    try:
        report['commit'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        sources = ['gateway/client.py', 'gateway/standalone.py', 'gateway/skill_session.py',
                   'gateway/skill_intent.py', 'gateway/skill_cast.py', str(Path(__file__).relative_to(ROOT))]
        report['source_sha256'] = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in sources}
        with urllib.request.urlopen('http://127.0.0.1:18800/api/state', timeout=5) as response:
            state = json.load(response)
        require(state.get('phase') == 'offline' and state.get('connected') is False,
                'HTTP gateway must be offline and disconnected')
        report['http_gateway_offline_before'] = True
        checkpoint()
        bridge = Probe(output, checkpoint)
        stage = 'initial_login'
        await bridge.login()
        await wait_for(bridge, lambda: complete(bridge), args.timeout)
        record('before_cast')
        world = bridge.world
        baseline = assets(world)
        require(len(baseline['pets']) == 8 and sum(map(len, baseline['inventory'].values())) == 30,
                'Expected audited eight pets and thirty items')
        stats = world['player'].get('stats')
        require(isinstance(stats, list) and len(stats) == 14
                and all(type(stats[i]) is int for i in (10, 11, 12, 13))
                and 0 < stats[10] == stats[12] <= 65535 and 140 <= stats[11] <= stats[13] <= 65535,
                'Expected full HP and at least 140 MP')
        require(any(row['skill'] == 6 and row['level'] == 5 for row in world['skills']),
                'Expected learned skill6 level5')
        skills = copy.deepcopy(world['skills'])
        old_epoch = bridge.epoch
        intent = {'epoch': old_epoch, 'request_id': 'selfheal-recovery-once',
                  'expected': {'skill': 6, 'level': 5}}
        report['intent'] = intent
        stage = 'single_cast_and_recovery'
        bridge.arm(intent)
        checkpoint()
        try:
            report['cast_response'] = await bridge.api_post('/api/skill/self-heal', intent)
        except ValueError:
            if bridge.cut is None:
                raise
            report['cast_response'] = {'session_changed_after_cut': True}
        checkpoint()
        await wait_for(bridge, lambda: bridge.cut is not None and complete(bridge)
                       and bridge.epoch > old_epoch, args.timeout)
        verify_recovered(bridge, baseline, skills, old_epoch, intent['request_id'])
        record('automatic_recovery_without_replay')
        stage = 'stale_epoch_check'
        try:
            await bridge.api_post('/api/skill/self-heal', intent)
        except ValueError as error:
            require('地图或会话已变化' in str(error), 'Expected explicit stale-epoch rejection')
            report['old_epoch_rejected'] = {'request_epoch': old_epoch, 'current_epoch': bridge.epoch}
        else:
            raise AssertionError('Stale epoch request accepted')
        require(bridge.heal_sends == 1, 'Stale request sent another cast')
        stage = 'normal_logout_relogin'
        await asyncio.wait_for(bridge.logout(), 10)
        record('normal_logout')
        await bridge.login()
        await wait_for(bridge, lambda: complete(bridge), args.timeout)
        verify_recovered(bridge, baseline, skills, old_epoch, intent['request_id'])
        record('normal_relogin_assets_unchanged')
        require(set(bridge.zone_sends) <= {'105', '152'}, 'Unexpected zone action was sent')
        report['status'] = 'passed'
    except BaseException as error:
        report.update(status='failed', error_type=type(error).__name__, failed_stage=stage)
        # Known assertion/boundary messages contain only probe constants.
        if isinstance(error, (AssertionError, BoundaryError)):
            report['error'] = str(error)
        raise
    finally:
        if bridge:
            await cleanup_owned(bridge, report, record)
        checkpoint()
        print(json.dumps({k: report.get(k) for k in ('status', 'heal_sends', 'ended_offline')}), flush=True)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except Exception:
        # The incremental report contains a sanitized error and stage. Do not
        # print arbitrary transport exceptions or their chained payloads.
        sys.exit(1)
