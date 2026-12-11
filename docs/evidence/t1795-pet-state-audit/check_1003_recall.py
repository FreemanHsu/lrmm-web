"""Pinned offline1003 recall/1004 closure audit. Stdout only; no transport."""
import ast,copy,hashlib,json,sys
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
R=HERE.parents[2]
sys.path.insert(0,str(R/'gateway'))
from pet_lifecycle import PetLifecycle
from pet_recall import PetRecall
from owner_pet_session import _rows

pins=json.loads((HERE/'1003-recall-inputs.json').read_text())
inputs={p:(R/p).read_bytes()for p in pins}
for p,b in inputs.items():assert hashlib.sha256(b).hexdigest()==pins[p],p
def data(path):return json.loads(inputs[path])
def packet_rows(path):return [json.loads(x)for x in inputs[path].splitlines()if x.strip()]
base='var/daily-loop/'
before=data(base+'entry01/state.json');after=data(base+'recall01/state.json')
offline=data(base+'offline01/state.json');closed=data(base+'offline_tail01/state.json')
entryrows=packet_rows(base+'entry01/packets.ndjson')
rows=packet_rows(base+'recall01/packets.ndjson')
allrows=packet_rows(base+'offline_tail01/packets.ndjson')
lease=data(base+'lease01-released.json')
assert len(rows)==1133 and len(allrows)==1171 and allrows[:len(rows)]==rows
assert rows[:len(entryrows)]==entryrows
assert all(a['received_ms']<=b['received_ms']for a,b in zip(allrows,allrows[1:]))
assert all(r['epoch']==1003 for r in allrows)
assert before['epoch']==after['epoch']==1003
assert after['phase']=='online' and after['ready'] and after['connected']
assert all(r['received_ms']<=after['bridge_ms'] for r in rows)
for folder in ('recall01','offline01','offline_tail01'):
    manifest=data(base+folder+'/manifest.json')
    for filename,expected in manifest['files'].items():
        assert hashlib.sha256(inputs[base+folder+'/'+filename]).hexdigest()==expected

def owned(b):
    return b[0]in(0x67,0x53,0x8e,0x8f,0x90,0x91,0xa4) or b[0]in(0xbc,0xbd,0xb6,0xb8)and b[1]<3
entry_index=next(i for i,r in enumerate(rows)if r['data'].startswith('66'))
life=PetLifecycle(1003);sequence=0
for row in rows[entry_index+1:]:
    if row['received_ms']>before['bridge_ms']:break
    b=bytes.fromhex(row['data'])
    if owned(b):sequence+=1;life.apply(b,1003,sequence)
assert _rows(life.snapshot()['records'])==before['world']['pets']
receipt=after['world']['pet_operation']
assert receipt['kind']=='pet_recall' and receipt['status']=='confirmed'
assert receipt['active_slot']==0 and receipt['pocket_slot']==1
intent=PetRecall(receipt['request_id'],0,life)
proof=[]
for i,row in enumerate(rows):
    if row['received_ms']<=before['bridge_ms']:continue
    b=bytes.fromhex(row['data'])
    if owned(b):
        prior=copy.copy(life);sequence+=1;life.apply(b,1003,sequence)
        outcome=intent.observe(b,prior,life,1003,sequence)
        proof.append(dict(line=i+1,raw=row,outcome=outcome))
    else:
        assert b[0]in(0x6a,0x6b,0x6c,0x6d,0x78),'Unexpected non-recall packet'
assert [p['raw']['data'][:2]for p in proof]==['bc','53','8e','67']
assert [p['outcome']for p in proof]==[None,None,None,'confirmed']
assert dict(intent.public(),status='confirmed')==receipt
assert _rows(life.snapshot()['records'])==after['world']['pets']
assert life.snapshot()['revision']==after['world']['pet_roster_revision'] and not life.snapshot()['retired']
w0,w1=before['world'],after['world']
protected=('map','player','inventory','skills','skill_points','quests','synthesis_techniques','initial_sections','skill_effects')
for key in protected:assert w0[key]==w1[key],key
for key,p in w0['pets'].items():
    if key!='0:0':assert p==w1['pets'][key],key
assert set(w1['pets'])=={f'1:{i}'for i in range(6)}
source,target=w0['pets']['0:0'],w1['pets']['1:1']
raw0=bytes.fromhex(source['origin']['record_hex']);raw1=bytes.fromhex(target['origin']['record_hex'])
rawchanges=[i for i in range(120)if raw0[i]!=raw1[i]]
assert rawchanges==[0,1,61,96,97,98,99]
assert raw0[:2]==b'\x00\x00' and raw1[:2]==b'\x01\x01' and raw0[61]==0 and raw1[61]==3
assert source['stats']==target['stats'] and target['stats'][10:14]==[211,62,211,62]
assert source['experience']==target['experience']=='104969' and source['level']==target['level']==22

def sends(s):return {k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:') and k!='zone:send:None'}
assert sends(before)=={'zone:send:100':1,'zone:send:105':1}
assert sends(after)==sends(offline)==sends(closed)==dict(sends(before),**{'zone:send:140':1})
for s,rs in ((after,rows),(offline,allrows),(closed,allrows)):
    duplicate=[i for i,r in enumerate(rs)if r['data'].startswith('46')]
    assert duplicate==[11,12]
    assert rs[11].get('redactions')==[] and 'redactions'in rs[11]
    assert rs[12]=={k:v for k,v in rs[11].items()if k!='redactions'}
    logical=rs[:12]+rs[13:]
    counts=Counter(int(r['data'][:2],16)for r in logical)
    rx={int(k[13:]):v for k,v in s['packet_counts'].items()if k.startswith('zone:receive:')}
    assert {k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}=={0x65:1,0xce:1}
for s in (offline,closed):
    assert s['epoch']==1004 and s['phase']=='offline' and not s['connected'] and not s['ready']
    assert s['world']is None and not s['latest'] and s['pending']is None
    assert s['transport']==dict(last_close=dict(epoch=1003,complete=True,roles=['login','manager','zone']),
        manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert lease['status']=='released' and lease['offline_epoch']==1004 and lease['normal_close']==closed['transport']['last_close']

# Reuse exactly one audited pure visibility function, no transport module import.
tree=ast.parse(inputs['tests/browser/owner_pet_positive_assets.py'].decode())
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='_remote_monster_tail')
def require(ok,msg):
    if not ok:raise AssertionError(msg)
ns={'require':require,'deepcopy':copy.deepcopy}
exec(compile(ast.Module(body=[node],type_ignores=[]),'pure_remote_tail','exec'),ns)
entities=copy.deepcopy(w1['entities']);generation=w1['entity_generation'];tailproof=[]
for row in allrows[len(rows):]:
    assert after['bridge_ms']<row['received_ms']<=offline['bridge_ms']
    generation,event=ns['_remote_monster_tail'](entities,generation,1003,row);tailproof.append(event)
assert Counter(r['data'][:2]for r in allrows[len(rows):])=={'6c':5,'78':30,'6d':3}
assert all((R/p).read_bytes()==b for p,b in inputs.items()),'Input changed during audit'
result=dict(status='1003_single_recall_and_1004_normal_close_verified',inputs=pins,
    entry_epoch=1003,offline_epoch=1004,entry_snapshot_rows=sum(r['received_ms']<=before['bridge_ms']for r in rows),
    recall_snapshot_rows=len(rows),closed_RX_rows=len(allrows),
    command_counts_before=sends(before),command_counts_recall=sends(after),command_counts_offline=sends(offline),
    empty_heartbeat_counts=[s['packet_counts'].get('zone:send:None',0)for s in (before,after,offline)],
    raw_TX_body_captured=False,TX_boundary='One opcode8C send is supported by counters, local receipt and matching original RX; no captured original TX body, no byte-level outbound claim.',
    recall_receipt=receipt,original_recall_chain=proof,
    all_pets_production_projection_verified=True,non_target_five_pets_exact=True,protected_fields_exact=list(protected),
    source_original120B=raw0.hex(),target_original120B=raw1.hex(),source_target_raw_changes=rawchanges,
    target=dict(storage=1,slot=1,resource=208,level=22,experience='104969',vitals=[211,62,211,62],budget=3),
    complete_six_pockets=True,tail_count=len(tailproof),tail_proof=tailproof,tail_owned_assets_changed=False,
    full_RX_coverage=True,RX_metadata_gaps={'65':1,'ce':1},
    known_dual_capture=dict(opcode='46',original_lines=[12,13],logical_count=1,
        rule='Exact adjacent equal epoch/time/body; first redactions=[], second lacks key. Original rows retained.'),
    legacy_offline_capture_empty_preserved=inputs[base+'offline01/packets.ndjson']==b'',
    normal_close=closed['transport']['last_close'],lease_status=lease['status'],
    lease_legacy_release_field=lease.get('release'),
    browser_timeout_boundary='Root reports a nonexistent generic lookup timed out after successful logout. UI trace not supplied here; later offline state, unchanged8C counter and complete RX/close are independently verified. No browser retry performed by audit.',
    save_after_recall_verified=False,global_vital_rollback_resolved=False)
print(json.dumps(result,ensure_ascii=False,indent=2))
