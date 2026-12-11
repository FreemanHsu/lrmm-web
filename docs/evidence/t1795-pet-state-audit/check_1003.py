"""Offline saved-field check of root's real1003 capture; no execute entry point."""
from pathlib import Path
import json,hashlib,importlib.util,copy,struct
from collections import Counter
R=Path(__file__).resolve().parents[3]
pins=json.loads((Path(__file__).parent/'1003-inputs.json').read_text())
for path,expected in pins.items():
    assert hashlib.sha256((R/path).read_bytes()).hexdigest()==expected,path
source=R/'var/t1792/reentry_assets.py'
spec=importlib.util.spec_from_file_location('t1795_reference_readonly',source)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
paths=['var/daily-loop/entry01/state.json','var/daily-loop/entry01/packets.ndjson']
raw={p:(R/p).read_bytes() for p in paths}
s=json.loads(raw[paths[0]]);rows=[json.loads(x) for x in raw[paths[1]].splitlines() if x.strip()]
assert s['epoch']==1003
ref=m.load_reference()  # Read-only pinned source/original packet/closure verification.
# This validates full packet projections, not the candidate's execution-time budget.
proof=m.entry_proof(s,rows,fresh=False)
logical=m.c.logical_rows(m.c.prefix(s,rows));packets=[bytes.fromhex(q['data']) for q in logical]
allowed={0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0x6a,0x6b,0x6c,0x6d,0x78,0x70,0x71,0x77,0xbc,0xbd}
assert all(b[0]in allowed for b in packets)
counts=Counter(b[0]for b in packets)
rx={int(k[13:]):v for k,v in s['packet_counts'].items() if k.startswith('zone:receive:')}
assert {k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts) if rx.get(k,0)!=counts.get(k,0)}=={0x65:1,0xce:1}
assert m.command_writes(s)=={'zone:send:100':1,'zone:send:105':1}
assert s['pending'] is None and s['world']['pet_operation'] is None
assert s['world']['combat']=={'target':None,'events':[]} and not s['world']['pickup_pending']
want=copy.deepcopy(ref['state']['world']['player']);want['entity_id']=proof['initial_owner']['entity_id']
for k in ('hp','mp','max_hp','max_mp'):want.pop(k,None)
assert m.equal(want,proof['initial_owner'])
changes=[]
for key,p in ref['state']['world']['pets'].items():
    q=s['world']['pets'][key];initial=proof['initial_pets'][key]
    before=m.origin_bytes(p);after=m.origin_bytes(q)
    expected=bytes.fromhex(ref['active_origin_mapping']['expected_hex']) if key=='0:0' else before
    view=m.view(p)
    if key=='0:0':view['budget']=0
    assert m.equal(view,initial) and m.equal(initial,m.view(q))
    assert all(expected[i]==after[i] for i in range(120) if i not in range(96,100))
    changes.append(dict(key=key,source_original=before.hex(),expected_serialization=expected.hex(),
        actual_original=after.hex(),offsets_from_expected=[i for i in range(120)if expected[i]!=after[i]],
        stats=q['stats'],level=q['level'],experience=q['experience']))
x,y=m.full_assets(ref['state']['world']),m.full_assets(s['world'])
x['player']=copy.deepcopy(s['world']['player']);y['player']=copy.deepcopy(s['world']['player'])
assert m.equal(x,y)
assert s['world']['pets']['0:0']['stats'][10:14]==[211,62,211,62]
assert all((R/p).read_bytes()==v for p,v in raw.items()),'Original input changed during read'
result=dict(status='1001_to_1003_full_saved_assets_verified',prior_epoch=1001,new_epoch=1003,
    state_bridge_ms=s['bridge_ms'],snapshot_rx_rows=len(logical),original_capture_rows=len(rows),
    inputs={p:hashlib.sha256(v).hexdigest()for p,v in raw.items()},
    helper_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    full_original66_and_inventory_skills_quests_44_verified=True,
    six_original120B_verified_except_existing_96_99=True,
    active_new67_budget_zero_serialization_verified=True,raw_pet_changes=changes,
    owner=proof['owner'],initial_pet_vitals=proof['initial_pets']['0:0']['stats'][10:14],
    command_writes=m.command_writes(s),
    note='No old180s clock manufactured; execution heartbeat cap is not a saved-field rule. Read-only helper load_reference and entry_proof(fresh=False) reused; independent zero-business/RX/full120B checks restored fresh-only asset checks. This is an entry snapshot, not current recall ARM or server arrival authorization.',
    global_vital_rollback_resolved=False,normal_recall_blocked_by_saved_assets=False)
print(json.dumps(result,ensure_ascii=False,indent=2))
