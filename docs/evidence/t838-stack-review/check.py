"""T838 offline evidence review: stdlib only, fixed saved inputs, no live imports."""
import copy, hashlib, json, struct, uuid
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
SRC = ROOT / 'docs/evidence/t836-stack-family-actual01'
r = json.loads((SRC/'report.json').read_text())
raw = (SRC/'packets.ndjson').read_bytes()
rows = [json.loads(v) for v in raw.splitlines()]
s = {v['step']: v['state'] for v in r['steps']}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def writes(st): return {k:v for k,v in st['packet_counts'].items() if k.startswith('zone:send:') and k!='zone:send:None' and v}
def record(slot, b):
    item,count,option,level,duration,synergy,synergy_level=struct.unpack('<HHBBIBB',b)
    return dict(slot=slot,item=item,count=count,option=option,option_level=level,duration=duration,synergy=synergy,synergy_level=synergy_level)
def inventory(b):
    assert b[0]==0x68
    result={}; offset=1
    for name in ('pocket','equipment'):
        result[name]={}; count=b[offset];offset+=1
        for _ in range(count):
            slot=b[offset];result[name][str(slot)]=record(slot,b[offset+1:offset+13]);offset+=13
    assert offset==len(b)
    return result
base=r['initial_assets']
assert r['source_commit']=='2e7300c80eed0de73be0a2ad933bb6d093cb984b'
assert r['actual_game_server'] and not r['synthetic_events'] and not r['errors']
assert hashlib.sha256(raw).hexdigest()==r['raw_sha256']
drift=[p for p,h in r['source_sha256'].items() if sha(ROOT/p)!=h]
assert not drift, drift
assert len(r['source_sha256'])==236 and r['source_hashes_stable']
assert r['completed_operations']==['split','merge']
assert len(r['requests'])==9 and all(q['http_status']==200 for q in r['requests'])
assert Counter(q['path']for q in r['requests'])=={'/api/login':2,'/api/characters/select':2,'/api/logout':2,'/api/inventory/transfer':2,'/api/resync':1}
transfers=[q['body']for q in r['requests']if q['path']=='/api/inventory/transfer']
assert len(set(q['request_id']for q in transfers))==2
for q in transfers: assert str(uuid.UUID(q['request_id']))==q['request_id'] and q['epoch']==446
assert s['fresh_entry']['inventory_transfer_capability']=={'profile_id':'ordinary-stack-transfer-v1','items':[311,319,875,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391],'max_count':999}
expected=copy.deepcopy(base)
asset_checks=[]
for label, st in s.items():
    w=st.get('world')
    if not w:continue
    split=label in ('split_result','split_confirmed','merge_cancel','before_merge')
    expected=copy.deepcopy(base)
    if split:
        expected['inventory']['pocket']['18']['count']=2
        expected['inventory']['pocket']['79']=dict(expected['inventory']['pocket']['18'],slot=79,count=1)
    actual={k:copy.deepcopy(w[k])for k in ('map','inventory','skills','skill_points','quests')}
    actual['player']={k:copy.deepcopy(v)for k,v in w['player'].items()if k not in ('cell','entity_id','budget')}
    actual['pets']={k:{f:copy.deepcopy(p[f])for f in base['pets'][k]}for k,p in w['pets'].items()}
    actual['initial_44']=w['initial_sections']['0x44'];actual['synthesis_techniques']=w['synthesis_techniques']
    assert actual==expected,label # Includes exact MP, stronger than allowed bounded recovery.
    assert st['ready'] and st['phase']=='online' and w['map']=='057'
    assert all(w[k]for k in ('pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete','synthesis_techniques_complete'))
    assert len(w['pets'])==6 and all(p['storage']==1 for p in w['pets'].values())
    assert not w['inventory']['equipment'] and w['player']['cell']==[141,48]
    assert sum(v['count']for v in w['inventory']['pocket'].values()if v['item']==319)==3
    n=1 if label in ('split_result','split_confirmed','merge_cancel','before_merge') else 2 if label in ('merge_result','merge_confirmed') else 0
    counts={'zone:send:100':1,'zone:send:105':1}
    if n:counts['zone:send:131']=n
    assert writes(st)==counts,(label,writes(st))
    asset_checks.append(label)
packets85=[v for v in rows if v['data'].startswith('85')]
expected_hex=['8512013f0102000000000000000000','854f013f0101000000000000000000','854f00','8512013f0103000000000000000000']
assert [v['data']for v in packets85]==expected_hex and all(v['epoch']==446 for v in packets85)
for i,label in enumerate(('split','merge')):
    proof=r['raw_proofs'][label]
    assert [v for values in proof.values()for v in values]==packets85[i*2:i*2+2]
    q=transfers[i];op=r['receipts'][label+'_result']
    assert op==s[label+'_result']['world']['inventory_operation']
    assert op==dict(kind='transfer',request_id=q['request_id'],source_slot=q['source_slot'],target_slot=q['target_slot'],count=1,item=q['expected_source'],target_item=q['expected_target'],mode=label,status='confirmed')
    assert (q['source_slot'],q['target_slot'])==((18,79)if i==0 else(79,18)) and q['count']==1
    assert q['expected_source']==s['before_'+label]['world']['inventory']['pocket'][str(q['source_slot'])]
    assert q['expected_target']==s['before_'+label]['world']['inventory']['pocket'].get(str(q['target_slot']))
    assert s['before_'+label]['bridge_ms'] < packets85[i*2]['received_ms'] < packets85[i*2+1]['received_ms'] <= s[label+'_result']['bridge_ms']
entries={}
for label,epoch in [('fresh_entry',446),('recovered',447),('relogged',449)]:
    st=s[label];assert st['epoch']==epoch
    packet=next(v for v in rows if v['epoch']==epoch and v['data'].startswith('68'))
    assert sum(v['epoch']==epoch and v['data'].startswith('68')for v in rows)==1
    assert inventory(bytes.fromhex(packet['data']))==base['inventory']==st['world']['inventory']
    assert packet['data'][2:]==st['world']['initial_sections']['0x68']['payload_hex']
    entries[str(epoch)]={'inventory68_equal':True,'zone_writes':writes(st)}
for st,epoch in [(r['completed_logouts'][0],448),(r['terminal_state'],450)]:
    assert st['epoch']==epoch and st['phase']=='offline' and not st['ready'] and not st['connected'] and st['world'] is None
    assert st['transport']['zone_connections']==0 and st['transport']['last_close']['complete']
assert r['ended_offline'] and r['normal_close_verified']
assert len(r['screenshots'])==6 and all((SRC/p).is_file()for p in r['screenshots'])
result=dict(status='passed_finite_offline_review',source_commit=r['source_commit'],source_hashes_checked=len(r['source_sha256']),source_drift=drift,artifacts_sha256={p.name:sha(p)for p in sorted(SRC.iterdir())if p.is_file()},raw_rows=len(rows),actual85_hex=expected_hex,http_requests=9,unique_transfer_requests=2,asset_states_exact=asset_checks,baseline=dict(pocket_slots=len(base['inventory']['pocket']),pets=len(base['pets']),gold=base['player']['gold']),entries=entries,final_offline_epoch=450,limits=['No live/SQL/serial verification','83 count comes from saved gateway packet_counts; capture is receive-only','Cancel zero POST supported by reviewed guarded runner and fixed request ledger, not independent HTTP timestamps','Representative319 completed roundtrip only; no pending cut/refusal/13 separate items/Windows'])
(OUT/'review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
