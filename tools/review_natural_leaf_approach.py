"""Root review of actual02: real approach, bounded authentication and recovery.
No combat or random-drop success is inferred from this partial run.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests/browser'))
import test_natural_leaf_live as d
from entry import map_entry
from gameplay import inventory_entry
from quest_state import parse_quest_snapshot


def review():
    folder = ROOT / 'docs/evidence/t613-natural-leaf-actual02'
    r = d.read(folder / 'report.json')
    terminal_path = ROOT / 'docs/evidence/t613-offline-final-state-02.json'
    terminal = d.read(terminal_path)
    assert r['status'] == 'partial' and r['actual_game_server'] and r['real_browser'] and not r['synthetic_events']
    assert not r['errors'] and not r['root_action_required'] and not r['fights'] and not r['pickups']
    assert r['stop_reason_before_recovery'] == r['stop_reason'] == 'target_identity_or_generation_changed'
    assert r['ended_offline'] and r['normal_close_verified'] and r['source_hashes_stable'] and r['protected_assets_verified']
    assert not r['collection_confirmed'] and not r['budget']['poisoned']
    assert r['budget']['counts'] == {d.LOGIN:1, d.SELECT:1, d.MOVE:3, d.RESYNC:1, d.LOGOUT:1}
    tracked = set(subprocess.check_output(['git', 'ls-files'], cwd=ROOT, text=True).splitlines())
    for path, expected in r['source_sha256'].items():
        value = (hashlib.sha256(subprocess.check_output(['git', 'show', r['source_commit'] + ':' + path], cwd=ROOT)).hexdigest()
                 if path in tracked else d.sha(ROOT / path))
        assert value == expected, path
    for path, expected in r['static_sha256'].items():
        assert d.sha(ROOT / 'web' / path) == expected
    for picture in r['screenshots']:
        assert d.sha(folder / picture['file']) == picture['sha256']
    steps = {x['step']:x['state'] for x in r['steps']}
    old = d.read(ROOT / 'docs/evidence/t613-before-root-close.json')
    reference = {k:old['world'][k] for k in d.FIELDS}
    for name in ('entry_218', 'before_resync', 'entry_219', 'after_owned_recovery', 'before_normal_close'):
        d.recovered_assets(old, steps[name], reference['inventory']['pocket'])
    first, pre, last = steps['entry_218'], steps['before_resync'], steps['before_normal_close']
    assert first['world']['player']['cell'] == [208, 66] and last['world']['player']['cell'] == [175, 84]
    assert pre['packet_counts']['zone:receive:117'] == pre['packet_counts']['zone:send:114'] == 3
    for s in (pre, last):
        assert not any(s['packet_counts'].get(k, 0) for k in ('zone:send:122', 'zone:send:129', 'zone:receive:123', 'zone:receive:133'))
        assert not s['world']['combat']['target'] and not s['world']['pickup_pending']
    wires = [e for e in r['events'] if e['type'] == 'wire_update']
    assert len(wires) == len(r['walks']) == 3
    for row, event in zip(r['walks'], wires):
        assert row['actual_wire_update'] == event and event['epoch'] == 218 and event['position_valid']
        assert event['target'] == row['plan']['target'] and event['request_id'] == row['response']['request_id']
        assert not event.get('position_requires_resync') and event['generation'] == row['before']['generation']
        assert event['received_ms'] > row['before']['received_ms']
    assert len(r['authentication_boundaries']) == 2
    extra_used = False
    for boundary in r['authentication_boundaries']:
        closes = {}; proof = None
        for snapshot in boundary['snapshots']:
            s = dict(snapshot, mode='standalone', world=last['world'] if snapshot['phase'] == 'online' else None)
            proof = d.auth_progress(s, [e for e in r['events'] if e['id'] <= s['last_event_id']], closes,
                start_epoch=boundary['start_epoch'], start_retry=boundary['start_retry'],
                origin_close=boundary['origin_close'], extra_available=not extra_used, goal=boundary['goal'])
        assert proof and proof['accepted'] and all(boundary[k] == v for k,v in proof.items())
        extra_used |= proof['extra_used']
    assert extra_used and r['authentication_boundaries'][0]['actual_closes']['217'] == dict(epoch=217, complete=True, roles=['login', 'manager'])
    assert r['authentication_boundaries'][1]['actual_closes']['218'] == dict(epoch=218, complete=True, roles=['login', 'manager', 'zone'])
    assert last['transport']['last_close'] == dict(epoch=218, complete=True, roles=['login', 'manager', 'zone'])
    d.offline(terminal, 220, attempt=219, zones=1, retry=2)
    assert {k:v for k,v in terminal.items() if k != 'bridge_ms'} == {k:v for k,v in r['terminal_state'].items() if k != 'bridge_ms'}
    raw = [json.loads(x) for x in (folder / 'transition-packets.ndjson').read_text().splitlines()]
    counts = {218:[0,0,0,0], 219:[0,0,0,0]}
    for row in raw:
        assert row['epoch'] in counts; b = bytes.fromhex(row['data']); s = first if row['epoch'] == 218 else last
        assert b[0] in (0x66,0x67,0x68,0x43,0x6a,0x6c,0x6d,0x77,0x78)
        if b[0] == 0x66:
            p = map_entry(b, row['received_ms'])['player']; p.update(hp=p['stats'][10], max_hp=p['stats'][12])
            assert p == s['world']['player']; counts[row['epoch']][0] += 1
        elif b[0] == 0x68:
            assert inventory_entry(b) == reference['inventory']; counts[row['epoch']][1] += 1
        elif b[0] == 0x43:
            assert parse_quest_snapshot(b) == {'1':2,'2':1}; counts[row['epoch']][2] += 1
        elif b[0] == 0x67:
            assert b[1:].hex() == s['world']['pets'][str(b[1])+':'+str(b[2])]['record_hex']; counts[row['epoch']][3] += 1
    assert all(v == [1,1,1,6] for v in counts.values())
    return dict(status='verified_partial_approach_recovery', source_commit=r['source_commit'],
        report_sha256=d.sha(folder / 'report.json'), terminal_sha256=d.sha(terminal_path),
        full_other_assets_verified=True, attacks=0, pickups=0, actual_movement_updates=3,
        collection_confirmed=False, recovery_verified=True, bounded_manager_retry_verified=True,
        offline_epoch=220, current_cell=[175,84], raw_packets=len(raw),
        root_viewed=['00-entry-218.png','01-entry-219.png'],
        loaded_new_actor_atlases=[n for n in (198,215,247,256) if r['reads'].get('/gameplay/'+str(n)+'.png') == 1],
        limitations=['Target left view before attack; no combat/drop/pickup success.',
                    'New four atlases loaded; screenshot visibly confirms198 and existing197, not all four actors or original timing.'])


if __name__ == '__main__':
    result = review()
    (ROOT / 'docs/evidence/t613-root-verification-02.json').write_text(json.dumps(result, indent=2) + '\n')
    print(result['status'])
