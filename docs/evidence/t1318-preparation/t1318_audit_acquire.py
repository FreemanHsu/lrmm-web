"""Root read-only exact two-purchase audit; no game writes or SQL."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import hashlib,importlib.util,json,sys,tarfile
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_equipment_enchant_live as f
from refined_attack_assets import asset_observation
from shop import shop_catalog
from pet_summon_session import strict_equal
P=ROOT/'var/t1318-acquire01';PROFILE='refined-accuracy-stone-880-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def put(p,v):
 assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def one(r,name):
 a=[q['state'] for q in r['steps'] if q['step']==name];assert len(a)==1;return a[0]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
r=read(P/'report.json');rows=[json.loads(x) for x in (P/'packets.ndjson').read_text().splitlines()]
assert r['status']=='observed_refined_acquire_requires_root_review' and r['mode']=='acquire'
assert r['actual_game_server'] is True and r['synthetic_events'] is False and not r['errors']
assert r['source_hashes_stable'] and r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required']
assert r['refined_profile_id']==PROFILE and r['refined_phase']=='acquisition'
paths=['/api/login','/api/characters/select']+['/api/shop/open','/api/shop/close','/api/shop/open','/api/shop/buy','/api/shop/close']*2+['/api/logout']
assert [q['path'] for q in r['requests']]==paths and all(q['http_status']==200 for q in r['requests'])
assert sha(P/'packets.ndjson')==r['raw_sha256']
for n,h in r['source_sha256'].items():assert sha(ROOT/n)==h,n
archive=ROOT/'docs/evidence/t1318-acquire01/execution-sources.tar.gz'
with tarfile.open(archive,'r:gz') as tar:
 assert len(tar.getmembers())==len(r['source_sha256']) and set(tar.getnames())==set(r['source_sha256'])
 for n,h in r['source_sha256'].items():assert hashlib.sha256(tar.extractfile(n).read()).hexdigest()==h

initial,last=one(r,'refined_fresh'),one(r,'refined_before_close');records=r['refined_attack_receipts']
assert [e['kind'] for e in records]==['purchase','purchase'] and [e['receipt']['item'] for e in records]==[201,880]
entry=f.refined_entry_proof(rows,initial);assert entry==r['refined_fresh_raw']==r['root_fresh_raw']
catalogs=[v for v in rows if v['epoch']==initial['epoch'] and bytes.fromhex(v['data'])[0]==0x9c];assert len(catalogs)==4
proofs=[]
for index,e in enumerate(records):
 item=(201,880)[index];resource=(33,57)[index];before,after,op=e['before'],e['after'],e['receipt']
 for packet,label in zip(catalogs[index*2:index*2+2],('initial_quote_'+str(item),'purchase_catalog_'+str(item))):
  state=one(r,label);c=state['shop_session']['catalog']
  assert shop_catalog(bytes.fromhex(packet['data']))=={k:c[k] for k in ('npc','mode','tax_ratio','items')}
  assert packet['received_ms']<=state['bridge_ms'] and c['resource']==resource
 a=one(r,'initial_quote_'+str(item))['shop_session']['catalog'];c=before['shop_session']['catalog']
 assert strict_equal({k:a[k] for k in ('npc','mode','tax_ratio','resource','items')},{k:c[k] for k in ('npc','mode','tax_ratio','resource','items')})
 quote,row=f.RefinedFlow.purchase_quote(SimpleNamespace(evasion=True,profile=deepcopy(f.ACCURACY_PROFILE),sources=deepcopy(f.ACCURACY_SOURCES)),c,item)
 requests=[q for q in r['requests'] if q['path']=='/api/shop/buy' and q['body']['request_id']==op['request_id']];assert len(requests)==1
 assert strict_equal(requests[0]['body'],dict(epoch=before['epoch'],npc_key=f"5:{c['npc']}",expected_resource=resource,revision=c['revision'],slot=row['slot'],expected=quote,request_id=op['request_id']))
 economic=[v for v in f.refined_interval(rows,before,after) if bytes.fromhex(v['data'])[0] in (0x85,0xbe,0xc4)]
 assert [bytes.fromhex(v['data'])[0] for v in economic]==[0x85,0xbe]
 check=object.__new__(f.RefinedFlow);check.evasion=True;check.profile=deepcopy(f.ACCURACY_PROFILE);check.sources=deepcopy(f.ACCURACY_SOURCES);check.last_result=(before,after,op);check.rows=lambda offset:rows;check.x=SimpleNamespace(report={},save=lambda:None)
 f.one_command(before,after,157);f.RefinedFlow.prove(check,'purchase',0,gold=after['world']['player']['gold'],slots={op['slot']:after['world']['inventory']['pocket'][str(op['slot'])]})
 assert check.x.report['raw_proofs']['purchase']==r['root_transaction_raw'][index]['proof']
 proofs.append(dict(item=item,slot=op['slot'],quote=quote,raw=economic,receipt=op))
assert [v for v in rows if bytes.fromhex(v['data'])[0] in (0x85,0xbe,0xc4)]==[v for p in proofs for v in p['raw']]
assert all(v['epoch']==initial['epoch'] for v in rows)
opens=[q['state'] for q in r['root_write_preimages'] if q['stage']=='dispatch_/api/shop/open'];assert len(opens)==4
for i,packet in enumerate(catalogs):
 assert opens[i]['bridge_ms']<packet['received_ms']
 if i+1<len(opens):assert packet['received_ms']<opens[i+1]['bridge_ms']
observations=[]
for q in r['steps']+r['root_write_preimages']+r['refined_asset_observations']:
 state=q['state']
 if state.get('world') and state['ready']:
  completed=[e for e in records if state['bridge_ms']>=e['after']['bridge_ms']]
  assert type(state['world']['player']['budget']) is int and state['world']['player']['budget']==initial['world']['player']['budget']==5
  proof=asset_observation(initial,initial,state,completed,mode='acquisition',profile_id=PROFILE)
  observations.append(dict(label=q.get('step',q.get('stage','driver_observation')),proof=proof))
full=asset_observation(initial,initial,last,records,mode='acquisition',profile_id=PROFILE)
assert f.writes(last)=={'zone:send:100':1,'zone:send:105':1,'zone:send:155':4,'zone:send:157':2}
assert last['shop_session']['catalog'] is None and last['world']['player']['gold']==initial['world']['player']['gold']-sum(e['receipt']['total_price'] for e in records)
assert initial['world']['player']['gold']==4154074835
for slot in ('1','13','14','15','19','20','21','22'):assert strict_equal(initial['world']['inventory']['pocket'][slot],last['world']['inventory']['pocket'][slot])
assert not any(bytes.fromhex(v['data'])[0] in (0x75,0xb0,0xbc,0x45) for v in rows)
assert last['latest']==initial['latest'] and last['world']['player']['cell']==last['latest'][0]['cell']==last['latest'][0]['target']
tail=[v for v in rows if v['received_ms']>last['bridge_ms']];role=deepcopy(last['world']['player'])
from synergy_upgrade_assets import _bd
for row in tail:
 assert row['epoch']==last['epoch'] and row['received_ms']<=r['terminal_state']['bridge_ms']
 _bd(role,bytes.fromhex(row['data']))
close_tail=dict(raw=tail,derived_player_after_raw=role,actual_snapshot_after_tail_available=False)
m=module('t1318_audit_envelope','var/t1318_root_runner.py');cross=module('t1318_audit_cross',m.CROSS)
old,audit,ref=m.reviewed_predecessor();saved=r['predecessor_fresh_mapping'];current_end=saved['duration_budget']['intervals'][-1]['end']
clock_end=dict(utc=current_end,monotonic_ms=r['clock_start']['monotonic_ms']+saved['duration_budget']['monotonic_seconds']*1000)
replayed=m.predecessor_fresh(initial,current_start=r['clock_start'],current_fresh=clock_end);assert m.json_equal(saved,replayed)
s=m.attest(read(m.DEPLOY));terminal=r['terminal_state']
assert all(m.json_equal(s[k],terminal[k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
assert s['epoch']==last['epoch']+1 and s['transport']['last_close']==dict(epoch=last['epoch'],complete=True,roles=['login','manager','zone'])
result=dict(status='root_acquisition_verified',report_sha256=sha(P/'report.json'),raw_sha256=r['raw_sha256'],source_count=len(r['source_sha256']),raw_rows=len(rows),entry=entry,actual_catalogs=catalogs,purchases=proofs,asset_observations=observations,acquisition_assets=full,predecessor_fresh_mapping=replayed,normal_close_verified=True,no_scroll=True,no_moves=True,no_enchant=True,movement_raw_verified=True,saved_endpoint=last['latest'][0]['target'],saved_endpoint_source='actual initial66; no move/send114/receive75 and latest unchanged',selected_sql_verified=False)
result.update(close_tail=close_tail,execution_source_archive_sha256=sha(archive),material_item=880)
put(P/'root-audit.json',result);put(ROOT/'var/t1318-acquire01-offline-after.json',s)
lease=read(ROOT/'var/t1318-acquire01-lease-active.json');lease.update(status='released',normal_close_verified=True,offline_epoch=s['epoch'],report_sha256=result['report_sha256'],raw_sha256=r['raw_sha256'],ended_utc=r['observed_end_utc'])
put(ROOT/'var/t1318-acquire01-lease.json',lease)
print(json.dumps({k:result[k] for k in ('status','source_count','raw_rows','normal_close_verified','no_scroll','no_moves','no_enchant')}))
