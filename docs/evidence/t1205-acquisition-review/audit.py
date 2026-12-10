"""T1205 offline independent audit; no wrapper import/main/attest or transport."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_equipment_enchant_live import refined_entry_proof,refined_interval,writes
from refined_attack_assets import asset_observation
from shop_purchase import OrdinaryPurchase
from shop_purchase_profile import ordinary_purchase_profile
from gameplay import inventory_delta
from shop import shop_catalog
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
p=ROOT/'var/t1201-acquire01';r=read(p/'report.json');audit=read(p/'root-audit.json');runtime=read(ROOT/'var/t1201-acquire01-runtime.json');active=read(ROOT/'var/t1201-acquire01-lease-active.json');released=read(ROOT/'var/t1201-acquire01-lease.json');offline=read(ROOT/'var/t1201-acquire01-offline-after.json')
inputs=[p/'report.json',p/'packets.ndjson',p/'root-audit.json',ROOT/'var/t1201-acquire01-runtime.json',ROOT/'var/t1201-acquire01-lease-active.json',ROOT/'var/t1201-acquire01-lease.json',ROOT/'var/t1201-acquire01-offline-after.json',ROOT/'var/t1201_cross_entry.py']
pins={str(q.relative_to(ROOT)):sha(q) for q in inputs}
assert r['status']=='observed_refined_acquire_requires_root_review' and r['actual_game_server'] is True and r['synthetic_events'] is False and r['errors']==[]
assert audit['status']=='root_acquisition_verified' and audit['report_sha256']==released['report_sha256']==sha(p/'report.json')
assert audit['raw_sha256']==r['raw_sha256']==released['raw_sha256']==sha(p/'packets.ndjson')
assert r['source_hashes_stable'] is True and len(r['source_sha256'])==582
changed=[n for n,h in r['source_sha256'].items() if sha(ROOT/n)!=h];assert not changed,changed
assert r['source_commit']==active['source_commit']==runtime['execution_source_commit']
assert r['source_commit'].startswith('1d10070a') and runtime['source_commit'].startswith('eb73db8c')
assert runtime['driver_source_sha256']==r['source_sha256']
assert r['root_runtime_sha256']==active['runtime_sha256']==sha(ROOT/'var/t1201-acquire01-runtime.json')
assert r['root_lease_sha256']==sha(ROOT/'var/t1201-acquire01-lease-active.json')
assert r['root_script_sha256']==active['wrapper_sha256']==sha(ROOT/'var/t1201_root_runner01.py')
assert runtime['deployment_sha256']==sha(ROOT/'var/t1199-deployment01.json')
rows=[json.loads(x) for x in (p/'packets.ndjson').read_text().splitlines()]
assert len(rows)==35 and all(x['epoch']==807 for x in rows)
assert all(a['received_ms']<=b['received_ms'] for a,b in zip(rows,rows[1:]))
def one(name):
 ss=[q['state'] for q in r['steps'] if q['step']==name];assert len(ss)==1;return ss[0]
initial,last=one('refined_fresh'),one('refined_before_close')
assert refined_entry_proof(rows,initial)==r['refined_fresh_raw']==r['root_fresh_raw']==audit['entry']
paths=['/api/login','/api/characters/select']+['/api/shop/open','/api/shop/close','/api/shop/open','/api/shop/buy','/api/shop/close']*2+['/api/logout']
assert [q['path'] for q in r['requests']]==paths and all(q['http_status']==200 for q in r['requests'])
assert len(r['authentication_boundaries'])==1 and r['authentication_boundaries'][0]['context']==dict(epoch=807,retry=0,last_close=None)
assert initial['world']['player']['name']=='arlen1707' and initial['world']['map']=='057'
assert writes(initial)=={'zone:send:100':1,'zone:send:105':1}
assert writes(last)=={'zone:send:100':1,'zone:send:105':1,'zone:send:155':4,'zone:send:157':2}
records=r['refined_attack_receipts'];assert len(records)==2
catalogs=[q for q in rows if bytes.fromhex(q['data'])[0]==0x9c];assert len(catalogs)==4
purchases=[]
for i,(item,resource,price,slot) in enumerate([(201,33,2500,20),(877,57,5000000,21)]):
 rec=records[i];before,after,op=rec['before'],rec['after'],rec['receipt'];assert rec['kind']=='purchase'
 assert op['item']==item and op['slot']==slot and op['unit_price']==op['total_price']==price
 old=before['world']['inventory']['pocket'];pocket=deepcopy(old)
 assert slot==next(n for n in range(80) if str(n) not in old)
 c=before['shop_session']['catalog'];assert c['resource']==resource and c['tax_ratio']==100
 for raw,state in zip(catalogs[i*2:i*2+2],[one('initial_quote_'+str(item)),one('purchase_catalog_'+str(item))]):
  parsed=shop_catalog(bytes.fromhex(raw['data']));assert parsed=={k:state['shop_session']['catalog'][k] for k in ('npc','mode','tax_ratio','items')}
  assert state['shop_session']['catalog']['resource']==resource and raw['received_ms']<=state['bridge_ms']
 assert shop_catalog(bytes.fromhex(catalogs[2*i]['data']))==shop_catalog(bytes.fromhex(catalogs[2*i+1]['data']))
 q=next(x for x in c['items'] if x['kind']==2 and x['resource']==item);assert q['base_price']==price
 request=next(x for x in r['requests'] if x['path']=='/api/shop/buy' and x['body']['request_id']==op['request_id'])
 assert request['body']==dict(epoch=807,npc_key=f"5:{c['npc']}",expected_resource=resource,revision=c['revision'],slot=q['slot'],expected=dict(kind=2,resource=item,base_price=price,tax_ratio=100,quantity=1,total=price,profile_id=ordinary_purchase_profile(item)['profile_id']),request_id=op['request_id'])
 interval=refined_interval(rows,before,after);economic=[x for x in interval if bytes.fromhex(x['data'])[0] in (0x85,0xbe,0xc4)]
 assert [bytes.fromhex(x['data'])[0] for x in economic]==[0x85,0xbe]
 model=OrdinaryPurchase(op['request_id'],old,before['world']['player']['gold'],0,profile=ordinary_purchase_profile(item),quantity=1,unit_price=price)
 trajectories=[]
 for replay_sequence,raw in enumerate(economic,1):
  body=bytes.fromhex(raw['data'])
  if body[0]==0x85:
   actual_slot,row=inventory_delta(body);assert actual_slot==slot and row==dict(slot=slot,item=item,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
   pocket[str(slot)]=row;model.observe_inventory(pocket,slot,replay_sequence);assert model.public()['status']=='pending'
  else:
   assert len(body)==5;gold=int.from_bytes(body[1:],'little');model.observe_gold(gold,replay_sequence)
  trajectories.append(model.public())
 expected=model.public();expected.update(epoch=807,npc_key=f"5:{c['npc']}",npc_resource=resource,catalog_revision=c['revision'],catalog_slot=q['slot'])
 assert expected==op==after['world']['shop_operation'] and expected['status']=='confirmed'
 assert pocket==after['world']['inventory']['pocket'] and gold==after['world']['player']['gold']
 cancelled=one('buy_'+str(item)+'_cancel');assert writes(cancelled).get('zone:send:157',0)==i
 assert writes(after)['zone:send:157']==i+1
 purchases.append(dict(item=item,slot=slot,price=price,receipt=expected,raw=economic,model_trajectory=trajectories,replay_sequence_is_derived_not_wire=True))
assert records[0]['receipt']['request_id']!=records[1]['receipt']['request_id']
observations=[]
for q in r['steps']+r['root_write_preimages']+r['refined_asset_observations']:
 s=q['state']
 if not s.get('world') or not s['ready']:continue
 completed=[e for e in records if s['bridge_ms']>=e['after']['bridge_ms']]
 evidence=asset_observation(initial,initial,s,completed,mode='acquisition',profile_id='refined-evasion-stone-877-v1')
 assert s['world']['player']['budget']==5 and s['world']['player']['effects']==[]
 observations.append(dict(label=q.get('step',q.get('stage','driver')),proof=evidence))
full=asset_observation(initial,initial,last,records,mode='acquisition',profile_id='refined-evasion-stone-877-v1');assert full==audit['acquisition_assets']
assert initial['world']['player']['gold']==4169082335 and last['world']['player']['gold']==4164079835
assert initial['world']['player']['gold']-last['world']['player']['gold']==5002500
assert last['latest']==initial['latest'] and last['shop_session']['catalog'] is None
assert not any(bytes.fromhex(x['data'])[0] in (0x75,0xb0,0xbc,0x45,0xc4) for x in rows)
assert not [x for x in rows if x['received_ms']>last['bridge_ms']]
assert audit['saved_endpoint_source']=='actual initial66; no move/send114/receive75 and latest unchanged'
assert audit['saved_endpoint']==last['latest'][0]['cell']==last['latest'][0]['target']==last['world']['player']['cell']
spec=importlib.util.spec_from_file_location('cross',ROOT/'var/t1201_cross_entry.py');cross=importlib.util.module_from_spec(spec);spec.loader.exec_module(cross)
old=read(ROOT/'var/t1176-prepared02/report.json');old_a=read(ROOT/'var/t1176-prepared02/root-audit.json');saved=r['predecessor_fresh_mapping']
clock_end=dict(utc=saved['duration_budget']['intervals'][-1]['end'],monotonic_ms=r['clock_start']['monotonic_ms']+1000*saved['duration_budget']['monotonic_seconds'])
mapping=cross.from_876(old,old_a,initial,current_start=r['clock_start'],current_fresh=clock_end);assert mapping==saved==audit['predecessor_fresh_mapping']
assert r['normal_close_verified'] is r['ended_offline'] is True and r['root_action_required'] is False
terminal=r['terminal_state']
for key in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'):assert terminal[key]==offline[key]
assert offline['epoch']==808 and offline['phase']=='offline' and offline['ready'] is offline['connected'] is False and offline['world'] is offline['pending'] is None
assert offline['transport']['last_close']==dict(epoch=807,complete=True,roles=['login','manager','zone'])
assert released['status']=='released' and released['offline_epoch']==808 and released['normal_close_verified'] is True
assert active['before_offline_epoch']==runtime['offline_state']['epoch']==806 and active['slot']==0
assert all(sha(ROOT/n)==h for n,h in r['source_sha256'].items())
assert all(sha(ROOT/n)==h for n,h in pins.items())
out=dict(status='independent_finite_acquisition_verified',report_sha256=sha(p/'report.json'),raw_sha256=r['raw_sha256'],source_count=582,source_commit=r['source_commit'],loaded_commit=runtime['source_commit'],raw_count=35,posts=13,purchases=purchases,asset_observations=observations,full_assets=full,long_offline_mapping=mapping,normal_close_epoch=807,offline_epoch=808,lease_released=True,endpoint=audit['saved_endpoint'],no_moves=True,no_enchant=True,no_return=True,no_tail_rx_after_final=True,source_stable=True,input_sha256=pins,selected_sql_verified=False,vital_rollback_resolved=False)
(ROOT/'var/t1205/audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ('status','source_count','raw_count','posts','offline_epoch','lease_released','source_stable')}))
