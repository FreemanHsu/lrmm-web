"""Reproduce root actual03 combat/health-stop checks without a game connection."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests/browser'))
import test_natural_leaf_live as d
from gameplay import attack_event, inventory_entry
from entry import map_entry
from quest_state import parse_quest_snapshot


def review():
    folder = ROOT / 'docs/evidence/t613-natural-leaf-actual03'
    r = d.read(folder / 'report.json')
    t = d.read(ROOT / 'docs/evidence/t613-offline-final-state-03.json')
    proof = d.read(ROOT / 'docs/evidence/t613-root-verification-03.json')
    assert r['status'] == 'partial' and r['stop_reason'] == 'half_health_or_death'
    assert not r['errors'] and not r['root_action_required'] and r['normal_close_verified'] and r['ended_offline']
    assert proof['report_sha256'] == d.sha(folder / 'report.json') and proof['source_commit'] == r['source_commit']
    assert proof['terminal_sha256'] == d.sha(ROOT / 'docs/evidence/t613-offline-final-state-03.json')
    tracked = set(subprocess.check_output(['git', 'ls-files'], cwd=ROOT, text=True).splitlines())
    for path, expected in r['source_sha256'].items():
        value = (hashlib.sha256(subprocess.check_output(['git', 'show', r['source_commit'] + ':' + path], cwd=ROOT)).hexdigest()
                 if path in tracked else d.sha(ROOT / path))
        assert value == expected, path
    for path, expected in r['static_sha256'].items():
        assert d.sha(ROOT / 'web' / path) == expected
    for image in r['screenshots']:
        assert d.sha(folder / image['file']) == image['sha256']
    steps = {x['step']:x['state'] for x in r['steps']}
    initial, last = steps['entry_221'], steps['before_normal_close']
    reference = {k:initial['world'][k] for k in d.FIELDS}
    for row in r['steps']:
        if row['state'].get('world'):
            d.assets(reference, row['state'], r['events'])
    assert r['budget'] == dict(counts={d.LOGIN:1,d.SELECT:1,d.MOVE:5,d.ATTACK:1,d.STOP:1,d.LOGOUT:1}, poisoned=False)
    assert len(r['fights']) == 1 and not r['pickups'] and not r.get('recovery') and not r['fights'][0]['kill_verified']
    assert not last['world']['combat']['target'] and not last['world']['pickup_pending']
    assert last['world']['player']['hp'] == 10 and last['world']['player']['gold'] == 282476
    rows = [json.loads(x) for x in (folder / 'transition-packets.ndjson').read_text().splitlines()]
    attacks, vitals = [], []
    counts = [0,0,0,0]
    for row in rows:
        assert row['epoch'] == 221; b = bytes.fromhex(row['data'])
        assert b[0] in (0x66,0x67,0x68,0x43,0x6a,0x6c,0x6d,0x6e,0x77,0x78,0x7b,0x7c,0xbd)
        if b[0] in (0x7b,0x7c): attacks.append(attack_event(b, initial['world']['player']['entity_id']))
        if b[0] == 0xbd:
            assert len(b) == 5 and b[1] == 3 and b[2] == 10; vitals.append(int.from_bytes(b[3:5], 'little'))
        if b[0] == 0x66:
            p = map_entry(b,row['received_ms'])['player']; p.update(hp=p['stats'][10],max_hp=p['stats'][12])
            assert p == initial['world']['player']; counts[0] += 1
        if b[0] == 0x68: assert inventory_entry(b) == reference['inventory']; counts[1] += 1
        if b[0] == 0x43: assert parse_quest_snapshot(b) == {'1':2,'2':1}; counts[2] += 1
        if b[0] == 0x67:
            assert b[1:].hex() == reference['pets'][str(b[1])+':'+str(b[2])]['record_hex']; counts[3] += 1
    assert counts == [1,1,1,6]
    assert attacks == [{k:e[k] for k in ('source','target','flags','damage','extra','opcode')} for e in r['events'] if e['type'] == 'combat']
    assert vitals == [27,8,10] == [e['value'] for e in r['events'] if e['type'] == 'vitals' and e.get('actor_kind') == 3 and e.get('index') == 10]
    d.offline(t,222,attempt=221,zones=1,retry=0)
    assert {k:v for k,v in t.items() if k != 'bridge_ms'} == {k:v for k,v in r['terminal_state'].items() if k != 'bridge_ms'}
    assert proof['raw_packets'] == len(rows) and proof['final_motion'] == last['latest']
    return proof['status']


if __name__ == '__main__':
    print(review())
