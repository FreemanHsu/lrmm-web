"""Verify failed T613 precombat approach and root-owned recovery closure."""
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
    folder = ROOT / 'docs/evidence/t613-natural-leaf-actual01'
    r = d.read(folder / 'report.json')
    before = d.read(ROOT / 'docs/evidence/t613-before-root-close.json')
    terminal = d.read(ROOT / 'docs/evidence/t613-offline-final-state-01.json')
    close = d.read(ROOT / 'docs/evidence/t613-root-close-01.json')
    assert r['status'] == 'failed' and r['actual_game_server'] and not r['synthetic_events']
    assert r['error']['message'] == 'Unrequested recovery; close only'
    assert not r['fights'] and not r['pickups'] and len(r['walks']) == 1
    assert [v['path'] for v in r['requests']] == [d.LOGIN, d.SELECT, d.MOVE, d.RESYNC]
    tracked = set(subprocess.check_output(['git', 'ls-files'], cwd=ROOT, text=True).splitlines())
    for path, expected in r['source_sha256'].items():
        value = (hashlib.sha256(subprocess.check_output(['git', 'show', r['source_commit'] + ':' + path], cwd=ROOT)).hexdigest()
                 if path in tracked else d.sha(ROOT / path))
        assert value == expected, path
    for path, expected in r['static_sha256'].items():
        assert d.sha(ROOT / 'web' / path) == expected
    for image in r['screenshots']:
        assert d.sha(folder / image['file']) == image['sha256']
    states = {v['step']: v['state'] for v in r['steps']}
    initial, pre = states['entry_213'], states['before_resync']
    reference = {k:initial['world'][k] for k in d.FIELDS}
    d.assets(reference, pre)
    d.recovered_assets(pre, before, reference['inventory']['pocket'])
    assert before['epoch'] == 215 and before['retry'] == 2 and before['world']['map'] == '023'
    assert before['world']['player']['cell'] == [208, 66]
    assert before['transport']['last_close'] == dict(epoch=214, complete=True, roles=['login', 'manager'])
    assert before['transport']['zone_connections'] == 1 and not before['transport']['handoffs']
    for s in (pre, before):
        assert not any(s['packet_counts'].get(k, 0) for k in ('zone:send:122', 'zone:send:129', 'zone:receive:123', 'zone:receive:133'))
    d.movement(initial, pre, [208, 66], r['walks'][0]['response'])
    assert r['walks'][0]['actual_wire_update'] in r['events']
    d.offline(terminal, 216, attempt=215, zones=1, retry=2)
    assert close['path'] == '/api/logout' and close['body'] == {} and close['result'] == {'offline': True}
    raw = [json.loads(line) for line in (folder / 'transition-packets.ndjson').read_text().splitlines()]
    counts = {213: [0, 0, 0, 0], 215: [0, 0, 0, 0]}
    for row in raw:
        assert row['epoch'] in counts
        b = bytes.fromhex(row['data']); s = initial if row['epoch'] == 213 else before
        assert b[0] in (0x66, 0x67, 0x68, 0x43, 0x6a, 0x6c, 0x6d, 0x77, 0x78)
        if b[0] == 0x66:
            p = map_entry(b, row['received_ms'])['player']; p.update(hp=p['stats'][10], max_hp=p['stats'][12])
            assert p == s['world']['player']; counts[row['epoch']][0] += 1
        elif b[0] == 0x68:
            assert inventory_entry(b) == reference['inventory']; counts[row['epoch']][1] += 1
        elif b[0] == 0x43:
            assert parse_quest_snapshot(b) == {'1': 2, '2': 1}; counts[row['epoch']][2] += 1
        elif b[0] == 0x67:
            key = str(b[1]) + ':' + str(b[2]); assert b[1:].hex() == s['world']['pets'][key]['record_hex']
            counts[row['epoch']][3] += 1
    assert all(v == [1, 1, 1, 6] for v in counts.values())
    return dict(status='verified_partial_precombat_and_owned_close', source_commit=r['source_commit'],
        report_sha256=d.sha(folder / 'report.json'), terminal_sha256=d.sha(ROOT / 'docs/evidence/t613-offline-final-state-01.json'),
        before_close_sha256=d.sha(ROOT / 'docs/evidence/t613-before-root-close.json'),
        root_close_sha256=d.sha(ROOT / 'docs/evidence/t613-root-close-01.json'),
        full_other_assets_verified=True, actual_movement_updates=1, raw_packets=len(raw),
        source_files_checked=len(r['source_sha256']), offline_epoch=216, current_cell=[208, 66],
        attacks=0, pickups=0, collection_verified=False,
        limitations=['Approach stopped before attack; actual197 visible, no natural drop or combat evidence.',
                    'Original driver failed during extra manager-auth retry; root closure does not turn it into passed.'])


if __name__ == '__main__':
    result = review()
    (ROOT / 'docs/evidence/t613-root-verification-01.json').write_text(json.dumps(result, indent=2) + '\n')
    print(result['status'])
