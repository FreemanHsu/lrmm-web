"""Offline T841 evidence review; no network/browser/SQL/process operations.
Reuses T841 existing_assets/entry decoder; this is not independent full decoding.
Usage: python3 -B var/t843-review/verify.py [evidence-directory]
Run from repository root. Prints deterministic JSON; does not modify evidence.
"""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / 'tests/browser'))
import test_self_effect_family_live as driver

evidence = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'var/t841-self-effect-actual01'
r = json.loads((evidence / 'report.json').read_text())
raw = (evidence / 'packets.ndjson').read_bytes()
rows = [json.loads(line) for line in raw.splitlines()]
assert hashlib.sha256(raw).hexdigest() == r['raw_sha256']
assert r['status'] == 'passed' and r['actual_game_server'] and not r['synthetic_events']
assert not r['errors'] and not r.get('failure') and not r.get('cleanup_error')
assert r['source_commit'] == '6318d2ec1da4409ee4dea1946a4958853e1121c6'
for path, expected in r['source_sha256'].items():
    assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected, path
assert len(r['source_sha256']) == 230
assert [q['path'] for q in r['requests']] == list(driver.EXISTING_POSTS)
assert all(q['http_status'] == 200 for q in r['requests'])
assert r['cancel_zero_POST'] == [3, 7]
states = {x['step']: x['state'] for x in r['steps']}
fresh = states['fresh_entry']; owner = fresh['world']['player']['entity_id']
assert owner == 22 and fresh['epoch'] == 451
assert {x['epoch'] for x in rows} == {451, 452, 454}
assert len(rows) == 201
mp = 915; mp_sequence = [mp]; drops = []
for row in rows:
    p = bytes.fromhex(row['data'])
    if row['epoch'] != 451: continue
    value = (int.from_bytes(p[3:5], 'little') if len(p) == 5 and p[:3] == b'\xbd\x03\x0b'
             else int.from_bytes(p[24:26], 'little') if len(p) == 31 and p[:2] == b'\xbc\x03' else None)
    if value is not None:
        if value < mp:
            assert p[0] == 0xbd and mp-value == 50
            drops.append([mp, value, row['received_ms']])
        mp = value; mp_sequence.append(value)
assert [(x[0], x[1]) for x in drops] == [(915, 865), (909, 859)]
cast_results = []
for i, (skill, effect) in enumerate(((3, 3), (7, 5))):
    cast = r['casts'][i]; op = cast['receipt']; request = r['requests'][i+2]['body']
    assert cast['profile'] == driver.EXISTING_PROFILES[i]
    assert op == states['cast_' + str(skill)]['world']['skill_operation']
    assert op['request_id'] == request['request_id'] and op['epoch'] == request['epoch'] == 451
    assert op['status'] == 'confirmed' and op['skill'] == skill and op['level'] == 5
    assert op['expected'] == dict(mp=drops[i][0], cost=50, effect=effect)
    assert request['expected'] == dict(skill=skill, level=5, mp=drops[i][0])
    assert all(op[k] is True for k in ('mp_observed', 'success_observed', 'effect_observed'))
    matched = []
    # Exact current-owner start/end bytes; known 99 prefix omits undefined redacted tail.
    for prefix in (bytes.fromhex(f'99166c01{skill:02x}'),
                   bytes([0x45, 3, owner, 0, 0, 1, skill, effect]),
                   bytes([0x45, 3, owner, 0, 1, 1, skill, effect])):
        found = [x for x in rows if x['epoch'] == 451 and bytes.fromhex(x['data']).startswith(prefix)]
        assert len(found) == 1
        matched.append(found[0])
    alarm, start, end = matched
    assert op['started_ms'] < drops[i][2] < alarm['received_ms'] < start['received_ms'] < end['received_ms']
    assert [alarm['data']] == cast['raw_proofs']['success99']
    assert [start['data']] == cast['raw_proofs']['start45']
    assert [end['data']] == cast['raw_proofs']['end45']
    cast_results.append(dict(skill=skill, mp=drops[i][:2], start45=start['data'], end45=end['data'],
                             observed_duration_ms=round(end['received_ms']-start['received_ms'], 3)))
assert len({r['requests'][i]['body']['request_id'] for i in (2, 3)}) == 2
assert len([x for x in rows if x['data'].startswith('99')]) == 2
assert len([x for x in rows if x['data'].startswith('45')]) == 4
previous = fresh; casts = 0; checks = []
for step in r['steps']:
    label, s = step['step'], step['state']
    if s['phase'] != 'online': continue
    spent = int(label in ('cast_3', 'cast_7')); casts += spent
    active = driver.EXISTING_PROFILES[casts-1] if spent else None
    changes = driver.existing_assets(fresh, s, previous, casts=casts, spent_since=spent,
              elapsed=(s['bridge_ms']-fresh['bridge_ms'])/1000, active=active)
    expected_sends = {'zone:send:100': 1, 'zone:send:105': 1}
    if s['epoch'] == 451 and casts: expected_sends['zone:send:152'] = casts
    assert {k:v for k,v in s['packet_counts'].items() if k.startswith('zone:send:') and k != 'zone:send:None' and v} == expected_sends
    checks.append(dict(step=label, epoch=s['epoch'], changes=changes)); previous=s
assert len(checks) == 10
for label, key, epoch in [('fresh_entry', 'fresh66', 451), ('recovered', 'recovery66', 452), ('relogged', 'relogin66', 454)]:
    decoded = driver.existing_entry_proof([bytes.fromhex(x['data']) for x in rows if x['epoch']==epoch], states[label])
    assert decoded == r[key] and decoded['effects'] == []
for key, epoch, closed in [('first_normal_close', 453, 452), ('terminal_state', 455, 454)]:
    s=r[key]
    assert s['epoch']==epoch and s['phase']=='offline' and s['world'] is None and not s['connected']
    assert s['transport']['zone_connections']==0
    assert s['transport']['last_close']==dict(epoch=closed, complete=True, roles=['login','manager','zone'])
assert r['ended_offline'] and r['normal_close_verified'] and not r['natural_gains_persistence_claimed']
assert [c['changes'] for c in checks if c['changes']['crossed_epoch']] == r['cross_epoch_vitals']
assert len(r['asset_observations']) == 111
for obs in r['asset_observations']:
    if obs['crossed_epoch']: continue
    for v in obs['vitals']:
        assert v['after'] >= v['before'] or (v['actor']=='owner' and v['index']==11 and v['before']-v['after']==50)
assert len(checks[-1]['changes']['timers']) == 9
screens = {name:hashlib.sha256((evidence/name).read_bytes()).hexdigest() for name in r['screenshots']}
assert len(screens)==6
print(json.dumps(dict(status='passed', report_sha256=hashlib.sha256((evidence/'report.json').read_bytes()).hexdigest(),
    raw_sha256=r['raw_sha256'], source_files=230, raw_packets=len(rows), http_requests=9,
    full_online_snapshots=len(checks), asset_summary_observations=111, casts=cast_results,
    owner_mp_sequence=mp_sequence, final_timers=checks[-1]['changes']['timers'],
    cross_epoch_vitals=r['cross_epoch_vitals'], screenshots=screens,
    helper_boundary='Reuses existing_assets, stable_assets and existing_entry_proof; not independent full packet decoding. 111 poll summaries lack full snapshots; 10 full online snapshots replayed.',
    limits=['No combat benefit/original visual/audio/SQL validation', 'No rejection/unresolved cut/other level or target validation',
            'No outgoing98 identities captured: two writes established by HTTP and zone send counters',
            'Natural pet gains reverted to fresh baseline on recovery; persistence not passed']),ensure_ascii=False,indent=2))
