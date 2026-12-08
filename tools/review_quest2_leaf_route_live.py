"""Root offline review of actual T612 route, raw entries and owned recovery."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests/browser'))
import test_quest2_leaf_route_live as driver
from entry import map_entry
from gameplay import inventory_entry
from quest_state import parse_quest_snapshot


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def review(folder, terminal_path):
    report_path = folder / 'report.json'
    r = json.loads(report_path.read_text())
    terminal = json.loads(terminal_path.read_text())
    assert r['tool'] == 'T612' and r['status'] == 'passed'
    assert all(r[k] is True for k in ('actual_game_server', 'real_browser', 'route_verified',
        'recovery_verified', 'normal_close_verified', 'ended_offline', 'protected_assets_verified',
        'source_hashes_stable'))
    assert not r['synthetic_events'] and not r['errors'] and not r['root_action_required']
    assert not r['budget']['poisoned']
    tracked = set(subprocess.check_output(['git', 'ls-files'], cwd=ROOT, text=True).splitlines())
    for path, expected in r['source_sha256'].items():
        actual = (hashlib.sha256(subprocess.check_output(['git', 'show', r['source_commit'] + ':' + path], cwd=ROOT)).hexdigest()
                  if path in tracked else sha(ROOT / path))
        assert actual == expected, path
    for path, expected in r['static_sha256'].items():
        assert sha(ROOT / 'web' / path) == expected, path
    for picture in r['screenshots']:
        assert sha(folder / picture['file']) == picture['sha256']
    steps = {x['step']: x['state'] for x in r['steps']}
    assert len(steps) == len(r['steps'])
    entries = [x['state'] for x in r['steps'] if x['step'].startswith('entry_')]
    assert len(entries) == 4 and [s['world']['map'] for s in entries] == ['017', '059', '023', '023']
    assert [s['epoch'] for s in entries] == list(range(entries[0]['epoch'], entries[0]['epoch'] + 4))
    by_epoch = {s['epoch']: s for s in entries}
    reference = driver.historical()
    for s in entries:
        driver.assets(reference, s, cross_entry=True)
        driver.collision(s)
        driver.entry_events(s, [e for e in r['events'] if e.get('id', 0) <= s['last_event_id']])
    for row in r['steps']:
        s = row['state']
        if not s.get('world'):
            continue
        ref = copy.deepcopy(reference)
        ref['pets'] = copy.deepcopy(by_epoch[s['epoch']]['world']['pets'])
        driver.assets(ref, s)
    walks = r['walks']
    assert 1 <= len(walks) <= driver.MAX_MOVES
    assert r['budget']['counts'] == {driver.LOGIN: 1, driver.SELECT: 1, driver.MOVE: len(walks), driver.RESYNC: 1, driver.LOGOUT: 1}
    assert len(r['requests']) == len(walks) + 4
    wires = [e for e in r['events'] if e['type'] == 'wire_update']
    assert len(wires) == len(walks)
    transitions = []
    for walk, event in zip(walks, wires):
        assert walk['actual_wire_update'] == event and event['position_valid'] and not event.get('position_requires_resync')
        assert event['epoch'] == walk['epoch'] and event['request_id'] == walk['response']['request_id']
        assert event['target'] == walk['plan']['target'] and event['generation'] == walk['before']['generation']
        assert event['received_ms'] > walk['before']['received_ms']
        if 'transition' in walk:
            transitions.append(walk['transition'])
    assert [(t['from_map'], t['to_map']) for t in transitions] == [('017', '059'), ('059', '023')]
    assert transitions == [driver.transition(entries[i], entries[i + 1]) for i in (0, 1)]
    prior, last = steps['before_resync'], steps['before_normal_close']
    driver.audit(prior, moves=len(walks), gates=2)
    driver.audit(last, moves=0, gates=0)
    zones = 1 + sum(t['b1'] for t in transitions)
    assert prior['transport']['zone_connections'] == zones
    close = dict(epoch=entries[0]['epoch'], complete=True, roles=['login', 'manager'] + ['zone'] * zones)
    assert last['transport']['last_close'] == close == r['recovery']['prior_connection_close']
    assert last['world']['player']['cell'] == prior['world']['player']['cell']
    driver.offline(terminal, last['epoch'] + 1, attempt=last['epoch'], zones=1, retry=1)
    assert {k:v for k,v in terminal.items() if k != 'bridge_ms'} == {k:v for k,v in r['terminal_state'].items() if k != 'bridge_ms'}
    raw_path = folder / 'transition-packets.ndjson'
    packets = [json.loads(line) for line in raw_path.read_text().splitlines()]
    seen = {epoch: {'entry': 0, 'bag': 0, 'quest': 0, 'pets': {}} for epoch in by_epoch}
    for row in packets:
        assert set(row) == {'epoch', 'received_ms', 'data'} and row['epoch'] in by_epoch
        b = bytes.fromhex(row['data']); epoch = row['epoch']; s = by_epoch[epoch]
        assert b[0] in (0x66, 0x67, 0x68, 0x6a, 0x6c, 0x6d, 0x77, 0x78, 0xb0, 0x43)
        if b[0] == 0x66:
            entry = map_entry(b, row['received_ms']); p = entry['player']
            p.update(hp=p['stats'][10], max_hp=p['stats'][12])
            assert entry['map'] == s['world']['map'] and p == s['world']['player']
            seen[epoch]['entry'] += 1
        elif b[0] == 0x68:
            assert inventory_entry(b) == s['world']['inventory']; seen[epoch]['bag'] += 1
        elif b[0] == 0x43:
            assert parse_quest_snapshot(b) == {'1': 2, '2': 1}; seen[epoch]['quest'] += 1
        elif b[0] == 0x67:
            key = str(b[1]) + ':' + str(b[2]); assert key not in seen[epoch]['pets']
            seen[epoch]['pets'][key] = b[1:].hex()
    for epoch, found in seen.items():
        assert [found[k] for k in ('entry', 'bag', 'quest')] == [1, 1, 1]
        assert found['pets'] == {k:v['record_hex'] for k,v in by_epoch[epoch]['world']['pets'].items()}
    return dict(status='verified_actual_task2_leaf_route_and_recovery', source_commit=r['source_commit'],
        report_sha256=sha(report_path), terminal_sha256=sha(terminal_path), raw_sha256=sha(raw_path),
        route_verified=True, recovery_verified=True, full_other_assets_verified=True,
        actual_game_server=True, actual_browser=True, entries=[[s['epoch'], s['world']['map'], s['world']['player']['cell']] for s in entries],
        transitions=transitions, actual_movement_updates=len(walks), raw_packets=len(packets),
        screenshots_checked=len(r['screenshots']), source_files_checked=len(r['source_sha256']),
        static_files_checked=len(r['static_sha256']), recovery=r['recovery'], offline_epoch=terminal['epoch'],
        limitations=['No natural357, combat, task2 submission, SQL persistence or full visual parity claim.',
            'Raw75 and authentication/B1 payload excluded; actual SSE75 and transport counters checked.'])


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--folder', type=Path, required=True)
    p.add_argument('--terminal', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    result = review(args.folder, args.terminal)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(result['status'])
