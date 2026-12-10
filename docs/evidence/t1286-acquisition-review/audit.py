"""T1286 offline independent audit; no wrapper import/main/attest or transport."""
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
p=ROOT/'var/t1279-acquire01';r=read(p/'report.json');audit=read(p/'root-audit.json');runtime=read(ROOT/'var/t1279-acquire01-runtime.json');active=read(ROOT/'var/t1279-acquire01-lease-active.json');released=read(ROOT/'var/t1279-acquire01-lease.json');offline=read(ROOT/'var/t1279-acquire01-offline-after.json')
inputs=[p/'report.json',p/'packets.ndjson',p/'root-audit.json',ROOT/'var/t1279-acquire01-runtime.json',ROOT/'var/t1279-acquire01-lease-active.json',ROOT/'var/t1279-acquire01-lease.json',ROOT/'var/t1279-acquire01-offline-after.json',ROOT/'var/t1201_cross_entry.py']
pins={str(q.relative_to(ROOT)):sha(q) for q in inputs}
assert r['status']=='observed_refined_acquire_requires_root_review' and r['actual_game_server'] is True and r['synthetic_events'] is False and r['errors']==[]
assert audit['status']=='root_acquisition_verified' and audit['report_sha256']==released['report_sha256']==sha(p/'report.json')
assert audit['raw_sha256']==r['raw_sha256']==released['raw_sha256']==sha(p/'packets.ndjson')
assert r['source_hashes_stable'] is True and len(r['source_sha256'])==601
changed=[n for n,h in r['source_sha256'].items() if sha(ROOT/n)!=h];assert not changed,changed
assert r['source_commit']==active['source_commit']==runtime['execution_source_commit']
assert r['source_commit']==runtime['source_commit']=='5e34d5a6eda4417936bf020e0c58de7908c1a9b5'
assert runtime['driver_source_sha256']==r['source_sha256']
assert r['root_runtime_sha256']==active['runtime_sha256']==sha(ROOT/'var/t1279-acquire01-runtime.json')
assert r['root_lease_sha256']==sha(ROOT/'var/t1279-acquire01-lease-active.json')
assert r['root_script_sha256']==active['wrapper_sha256']==sha(ROOT/'var/t1279_root_runner.py')
assert runtime['deployment_sha256']==sha(ROOT/'var/t1279-deployment01.json')
rows=[json.loads(x) for x in (p/'packets.ndjson').read_text().splitlines()]
assert len(rows)==42 and all(x['epoch']==822 for x in rows)
assert all(a['received_ms']<=b['received_ms'] for a,b in zip(rows,rows[1:]))
def one(name):
 ss=[q['state'] for q in r['steps'] if q['step']==name];assert len(ss)==1;return ss[0]
initial,last=one('refined_fresh'),one('refined_before_close')
entry=refined_entry_proof(rows,initial)
assert entry==r['refined_fresh_raw']==r['root_fresh_raw']==audit['entry']
paths=['/api/login','/api/characters/select']+['/api/shop/open','/api/shop/close','/api/shop/open','/api/shop/buy','/api/shop/close']*2+['/api/logout']
assert [q['path'] for q in r['requests']]==paths and all(q['http_status']==200 for q in r['requests'])
assert len(r['authentication_boundaries'])==1 and r['authentication_boundaries'][0]['context']==dict(epoch=822,retry=0,last_close=None)
assert initial['world']['player']['name']=='arlen1707' and initial['world']['map']=='057'
assert writes(initial)=={'zone:send:100':1,'zone:send:105':1}
assert writes(last)=={'zone:send:100':1,'zone:send:105':1,'zone:send:155':4,'zone:send:157':2}
records=r['refined_attack_receipts'];assert len(records)==2
catalogs=[q for q in rows if bytes.fromhex(q['data'])[0]==0x9c];assert len(catalogs)==4
purchases=[]
for i,(item,resource,price,slot) in enumerate([(201,33,2500,21),(878,57,5000000,22)]):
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
 assert request['body']==dict(epoch=822,npc_key=f"5:{c['npc']}",expected_resource=resource,revision=c['revision'],slot=q['slot'],expected=dict(kind=2,resource=item,base_price=price,tax_ratio=100,quantity=1,total=price,profile_id=ordinary_purchase_profile(item)['profile_id']),request_id=op['request_id'])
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
 expected=model.public();expected.update(epoch=822,npc_key=f"5:{c['npc']}",npc_resource=resource,catalog_revision=c['revision'],catalog_slot=q['slot'])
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
 evidence=asset_observation(initial,initial,s,completed,mode='acquisition',profile_id='refined-strength-stone-878-v1')
 assert s['world']['player']['budget']==5 and s['world']['player']['effects']==[]
 observations.append(dict(label=q.get('step',q.get('stage','driver')),proof=evidence))
full=asset_observation(initial,initial,last,records,mode='acquisition',profile_id='refined-strength-stone-878-v1');assert full==audit['acquisition_assets']
assert initial['world']['player']['gold']==4164079835 and last['world']['player']['gold']==4159077335
assert initial['world']['player']['gold']-last['world']['player']['gold']==5002500
assert last['latest']==initial['latest'] and last['shop_session']['catalog'] is None
assert not any(bytes.fromhex(x['data'])[0] in (0x75,0xb0,0xbc,0x45,0xc4) for x in rows)
assert not [x for x in rows if x['received_ms']>last['bridge_ms']]
assert audit['saved_endpoint_source']=='actual initial66; no move/send114/receive75 and latest unchanged'
assert audit['saved_endpoint']==last['latest'][0]['cell']==last['latest'][0]['target']==last['world']['player']['cell']
spec=importlib.util.spec_from_file_location('cross',ROOT/'var/t1201_cross_entry.py');cross=importlib.util.module_from_spec(spec);spec.loader.exec_module(cross)
old=read(ROOT/'var/t1255-actual01/report.json');old_a=read(ROOT/'var/t1255-actual01/root-audit.json');saved=r['predecessor_fresh_mapping']
oldlast=cross.unique(old,'root_failed_current');oldentry=cross.unique(old,'synergy_recovered')
anchor=cross.raw_anchor(old,ROOT/'var/t1255-actual01/packets.ndjson',oldentry,'synergy_upgrade_recovery_raw')
clock_end=dict(utc=saved['duration_budget']['intervals'][-1]['end'],monotonic_ms=r['clock_start']['monotonic_ms']+1000*saved['duration_budget']['monotonic_seconds'])
mapping=cross.compare_fresh(oldlast,oldentry,initial,anchor_68_received_ms=anchor,historical_intervals=[dict(start=old['observed_start_utc'],end=old['observed_end_utc'],source='audited1027_actual01')],current_start=r['clock_start'],current_fresh=clock_end)
from synergy_upgrade_assets import _bd
oldtail=deepcopy(oldlast['world']['player']);oldrows=[json.loads(line)for line in (ROOT/'var/t1255-actual01/packets.ndjson').read_text().splitlines()]
tail=[v for v in oldrows if v['received_ms']>oldlast['bridge_ms']]
for row in tail:
 assert row['epoch']==819 and row['received_ms']<=old['terminal_state']['bridge_ms'];_bd(oldtail,bytes.fromhex(row['data']))
assert dict(raw=tail,derived_player_after_raw=oldtail,actual_snapshot_after_tail_available=False)==old_a['close_tail']
assert oldtail['stats'][10:12]==[38397,915] and all(initial['world']['player']['stats'][i]>=oldtail['stats'][i]for i in (10,11))
for name,h in saved['reference_sha256'].items():assert sha(ROOT/name)==h
mapping.update(reference_sha256=saved['reference_sha256'],selected_sql_verified_separately=True,wire_serial_verified=False,last_complete_snapshot='root_failed_current',actual_tail_vital_floor=dict(hp=38397,mp=915),actual_complete_snapshot_after_tail=False)
assert mapping==saved==audit['predecessor_fresh_mapping']
assert r['normal_close_verified'] is r['ended_offline'] is True and r['root_action_required'] is False
terminal=r['terminal_state']
for key in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'):assert terminal[key]==offline[key]
assert offline['epoch']==823 and offline['phase']=='offline' and offline['ready'] is offline['connected'] is False and offline['world'] is offline['pending'] is None
assert offline['transport']['last_close']==dict(epoch=822,complete=True,roles=['login','manager','zone'])
assert released['status']=='released' and released['offline_epoch']==823 and released['normal_close_verified'] is True
deployment=read(ROOT/'var/t1279-deployment01.json')
assert active['before_offline_epoch']==runtime['offline_state']['epoch']==deployment['offline_state']['epoch']==821 and active['slot']==0
assert active['before_last_close']==runtime['offline_state']['transport']['last_close']==deployment['offline_state']['transport']['last_close'] is None
assert initial['epoch']==active['before_offline_epoch']+1
import tarfile,gzip,subprocess,datetime as dt
archive=ROOT/'docs/evidence/t1279-acquire01/execution-sources.tar.gz'
with tarfile.open(archive,'r:gz')as tar:
 members=tar.getmembers();assert len(members)==601 and len({x.name for x in members})==601 and {x.name for x in members}==set(r['source_sha256'])
 for member in members:assert member.isfile() and hashlib.sha256(tar.extractfile(member).read()).hexdigest()==r['source_sha256'][member.name]
tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
tracked_count=0
for name,h in r['source_sha256'].items():
 if name in tracked:
  blob=subprocess.check_output(['git','show',r['source_commit']+':'+name],cwd=ROOT);assert hashlib.sha256(blob).hexdigest()==h,name;tracked_count+=1
assert gzip.decompress((ROOT/'docs/evidence/t1279-acquire01/actual/report.json.gz').read_bytes())==(p/'report.json').read_bytes()
assert gzip.decompress((ROOT/'docs/evidence/t1279-acquire01/actual/packets.ndjson.gz').read_bytes())==(p/'packets.ndjson').read_bytes()
from collections import Counter
counts=Counter(bytes.fromhex(x['data'])[0]for x in rows)
assert counts=={0x66:1,0x43:1,0x67:8,0x68:1,0x4a:1,0x46:2,0x44:1,0x6a:12,0xbd:7,0x9c:4,0x85:2,0xbe:2},counts
bd=[v for v in rows if bytes.fromhex(v['data'])[0]==0xbd]
assert all(bytes.fromhex(v['data'])[:3]==bytes.fromhex('bd030a')for v in bd)
owner0=deepcopy(entry['player66']);owner0.update(hp=owner0['stats'][10],max_hp=owner0['stats'][12])
assert owner0['stats'][10:14]==[38397,915,39543,915]
allstates=[q['state']for q in r['steps']+r['root_write_preimages']+r['refined_asset_observations'] if q['state'].get('world')and q['state']['ready']]
for rec in records:allstates += [rec['before'],rec['after']]
for state in allstates:
 expected_owner=deepcopy(initial['world']['player']);expected_owner['stats']=deepcopy(owner0['stats']);expected_owner['hp']=owner0['hp'];expected_owner['gold']=owner0['gold']
 for raw in rows:
  if raw['received_ms']>state['bridge_ms']:break
  body=bytes.fromhex(raw['data'])
  if body[0]==0xbd:_bd(expected_owner,body)
  elif body[0]==0xbe:expected_owner['gold']=int.from_bytes(body[1:],'little')
 assert expected_owner==state['world']['player'],'Full player differs beyond exact original BD/BE'
 assert state['world']['pets']==initial['world']['pets'],'Full same-entry8pet decoded/raw/generation changed'
 assert state['latest']==initial['latest']
 for key in ('1','15','19','20'):assert state['world']['inventory']['pocket'][key]==initial['world']['inventory']['pocket'][key]
 for group,inventory in initial['world']['inventory'].items():
  for slot,record in inventory.items():assert state['world']['inventory'][group][slot]==record
assert last['world']['player']['stats'][10:14]==[38859,915,39543,915]
assert audit['close_tail']==dict(raw=[],derived_player_after_raw=last['world']['player'],actual_snapshot_after_tail_available=False)
assert active['owner']==released['owner']=='root' and active['mode']==released['mode']=='acquire'
issued=dt.datetime.fromisoformat(active['issued_at_utc']);expires=dt.datetime.fromisoformat(active['expires_at_utc'])
assert (expires-issued).total_seconds()==600 and all(type(active[k])is int and active[k]==v for k,v in r['limits'].items())
assert issued<=dt.datetime.fromisoformat(r['observed_start_utc'])<dt.datetime.fromisoformat(r['observed_end_utc'])<expires
assert all(sha(ROOT/n)==h for n,h in r['source_sha256'].items())
assert all(sha(ROOT/n)==h for n,h in pins.items())
events=read(ROOT/'var/t1286/asset-events.json');metadata=read(ROOT/'var/t1286/metadata.json')
assert all(x['epoch']==822 for x in events) and all(a['id']<b['id'] and a['bridge_ms']<=b['bridge_ms']for a,b in zip(events,events[1:]))
sse=[]
for rec in records:
 op=rec['receipt'];befores,afters=rec['before'],rec['after'];rid=op['request_id']
 oe=[x for x in events if x['type']=='shop_operation' and x['operation']['request_id']==rid]
 assert len(oe)==3 and [x['operation']['status']for x in oe]==['pending','pending','confirmed']
 assert oe[-1]['operation']==op and befores['last_event_id']<oe[0]['id']<oe[-1]['id']<=afters['last_event_id']
 delta=[x for x in events if x['type']=='inventory_delta'and x['slot']==op['slot']];assert len(delta)==1 and delta[0]['before']is None and delta[0]['item']==afters['world']['inventory']['pocket'][str(op['slot'])]
 golds=[x for x in events if x['type']=='gold'and oe[0]['id']<x['id']<oe[-1]['id']];assert len(golds)==1 and golds[0]['gold']==afters['world']['player']['gold']
 assert oe[0]['id']<delta[0]['id']<oe[1]['id']<golds[0]['id']<oe[2]['id']
 raw_pair=[x for x in refined_interval(rows,befores,afters)if bytes.fromhex(x['data'])[0]in(0x85,0xbe)]
 assert golds[0]['received_ms']==raw_pair[1]['received_ms'] and raw_pair[0]['received_ms']<=delta[0]['bridge_ms']<golds[0]['bridge_ms']
 sse.append(dict(request_id=rid,pending=oe[0]['id'],inventory_delta=delta[0]['id'],inventory_pending=oe[1]['id'],gold=golds[0]['id'],confirmed=oe[2]['id']))
vitals=[x for x in events if x['type']=='vitals'];assert len(vitals)==7
for raw,event in zip(bd,vitals):
 body=bytes.fromhex(raw['data']);assert event['actor_kind']==3 and event['index']==10 and event['value']==int.from_bytes(body[3:],'little') and raw['received_ms']<=event['bridge_ms']<raw['received_ms']+10
assert [(x['epoch'],x['phase'])for x in metadata if x['type']=='phase']==[(822,'login'),(822,'characters'),(822,'selecting'),(822,'entering'),(822,'online'),(823,'offline')]
assert [x['result']for x in metadata if x['type']=='login_status']==[1]
assert all(x.get('retry',0)==0 for x in metadata) and metadata[-1]['id']==r['terminal_state']['last_event_id']==142
assert r['requests'][1]['body']==dict(epoch=822,selection_id=3,slot=0,name='arlen1707')
assert r['requests'][-1]['body']=={}  # Original OwnedSession.disconnect API; epoch is guarded by root context.
assert r['terminal_state']['bridge_ms']>=metadata[-1]['bridge_ms']>last['bridge_ms']
pins.update({name:sha(ROOT/name)for name in ('var/t1286/asset-events.json','var/t1286/metadata.json')})
out=dict(status='independent_finite_acquisition_verified',report_sha256=sha(p/'report.json'),raw_sha256=r['raw_sha256'],source_count=601,source_commit=r['source_commit'],loaded_commit=runtime['source_commit'],raw_count=42,posts=13,purchases=purchases,asset_observations=observations,full_assets=full,long_offline_mapping=mapping,normal_close_epoch=822,offline_epoch=823,lease_released=True,endpoint=audit['saved_endpoint'],no_moves=True,no_enchant=True,no_return=True,no_tail_rx_after_final=True,source_stable=True,actual_sse=sse,metadata_events=len(metadata),tracked_source_count=tracked_count,archive_sha256=sha(archive),full_snapshot_checks=len(allstates),all_bd=bd,raw_opcode_counts=dict(counts),input_sha256=pins,selected_sql_verified=False,vital_rollback_resolved=False)
(ROOT/'var/t1286/audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ('status','source_count','raw_count','posts','offline_epoch','lease_released','source_stable')}))
