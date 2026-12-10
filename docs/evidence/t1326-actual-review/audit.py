"""T1326 independent finite disk-only audit; never imports root runner/attest."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from copy import deepcopy
from collections import Counter
import datetime as dt,hashlib,importlib.util,io,json,subprocess,tarfile,gzip
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1326'
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_equipment_enchant_live import refined_entry_proof,refined_interval,refined_enchant_proof,refined_selection,writes
from refined_attack_assets import asset_observation,equal
from gameplay import inventory_delta
from shop import shop_catalog
from shop_purchase import OrdinaryPurchase
from shop_purchase_profile import ordinary_purchase_profile
from synergy_upgrade_assets import _bd,_player_equal
from test_self_effect_family_live import EXISTING_TIMERS
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
PROFILE='refined-accuracy-stone-880-v1'
def one(r,name):
 a=[q['state']for q in r['steps']if q['step']==name];assert len(a)==1,(name,len(a));return a[0]
def put(name,data):(OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
def body(row):return bytes.fromhex(row['data'])
def sources(r,phase):
 arc=ROOT/f'docs/evidence/t1318-{phase}01/execution-sources.tar.gz';pins=r['source_sha256'];changed=[]
 with tarfile.open(arc,'r:gz')as tar:
  ms=tar.getmembers();assert len(ms)==len(pins)==len(set(m.name for m in ms)) and set(tar.getnames())==set(pins)
  for m in ms:
   assert m.isfile() and hashlib.sha256(tar.extractfile(m).read()).hexdigest()==pins[m.name],m.name
   if sha(ROOT/m.name)!=pins[m.name]:changed.append(m.name)
 assert not changed,changed
 tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines());names=[n for n in pins if n in tracked]
 blobs=io.BytesIO(subprocess.check_output(['git','cat-file','--batch'],cwd=ROOT,input=''.join(r['source_commit']+':'+n+'\n'for n in names).encode()))
 for n in names:
  header=blobs.readline().split();assert header[1]==b'blob';blob=blobs.read(int(header[2]));assert blobs.read(1)==b'\n'
  assert hashlib.sha256(blob).hexdigest()==pins[n],n
 for name in ('report.json','packets.ndjson'):
  archived=ROOT/f'docs/evidence/t1318-{phase}01/actual/{name}.gz'
  assert gzip.decompress(archived.read_bytes())==(ROOT/f'var/t1318-{phase}01/{name}').read_bytes()
 return dict(count=len(pins),tracked_git_blobs=len(names),other_sources=len(pins)-len(names),archive_sha256=sha(arc),source_commit=r['source_commit'])
results={};reports={};allpins={}
for phase,epoch,count,nsource in (('acquire',836,35,614),('prepared',838,57,618)):
 p=ROOT/f'var/t1318-{phase}01';r=read(p/'report.json');reports[phase]=r;rootaudit=read(p/'root-audit.json')
 rows=[json.loads(line)for line in (p/'packets.ndjson').read_text().splitlines()];ev=read(OUT/f'{phase}-events.json')
 active=read(ROOT/f'var/t1318-{phase}01-lease-active.json');released=read(ROOT/f'var/t1318-{phase}01-lease.json');runtime=read(ROOT/f'var/t1318-{phase}01-runtime.json');offline=read(ROOT/f'var/t1318-{phase}01-offline-after.json')
 assert len(rows)==count and len(r['source_sha256'])==nsource
 assert r['status']==f'observed_refined_{phase}_requires_root_review' and not r['errors'] and not r.get('failure')
 assert r['actual_game_server'] is True and r['synthetic_events'] is False and r['source_hashes_stable'] is True
 assert r['normal_close_verified'] is r['ended_offline'] is True and r['root_action_required'] is False
 assert r['refined_profile_id']==PROFILE and r['refined_material_item']==880
 assert sha(p/'report.json')==rootaudit['report_sha256']==released['report_sha256']
 assert sha(p/'packets.ndjson')==r['raw_sha256']==rootaudit['raw_sha256']==released['raw_sha256']
 assert r['source_commit']==active['source_commit']==runtime['execution_source_commit']==runtime['source_commit']=='615cd5506c62fc20ca9cc2223725e6ee030e1195'
 assert r['source_sha256']==runtime['driver_source_sha256']
 assert r['root_runtime_sha256']==active['runtime_sha256']==sha(ROOT/f'var/t1318-{phase}01-runtime.json')
 assert r['root_lease_sha256']==sha(ROOT/f'var/t1318-{phase}01-lease-active.json')
 assert r['root_script_sha256']==active['wrapper_sha256']==sha(ROOT/'var/t1318_root_runner.py')
 assert active['owner']==released['owner']=='root' and active['mode']==released['mode']==phase
 assert active['status']=='active' and released['status']=='released' and released['normal_close_verified'] is True
 assert type(active['slot'])is int and active['slot']==0 and active['before_offline_epoch']==epoch-1
 assert all(type(active[k])is int and active[k]==v for k,v in r['limits'].items())
 issued,expires=[dt.datetime.fromisoformat(active[k])for k in ('issued_at_utc','expires_at_utc')]
 assert issued.utcoffset()==expires.utcoffset()==dt.timedelta(0) and (expires-issued).total_seconds()==600
 assert issued<=dt.datetime.fromisoformat(r['observed_start_utc'])<dt.datetime.fromisoformat(r['observed_end_utc'])<expires
 initial,last=one(r,'refined_fresh'),one(r,'refined_before_close');assert initial['epoch']==epoch
 entries={epoch:refined_entry_proof(rows,initial)};bases={epoch:initial}
 assert entries[epoch]==r['refined_fresh_raw']==r['root_fresh_raw']
 if phase=='prepared':
  recovered=one(r,'refined_recovered');assert recovered['epoch']==epoch+1
  entries[epoch+1]=refined_entry_proof(rows,recovered);bases[epoch+1]=recovered
  assert entries[epoch+1]==r['refined_recovery_raw']
 assert all(a['received_ms']<=b['received_ms']for a,b in zip(rows,rows[1:]))
 assert all(a['id']<b['id'] and a['bridge_ms']<=b['bridge_ms']for a,b in zip(ev,ev[1:]))
 allowed={0x66,0x43,0x67,0x68,0x4a,0x46,0x44,0x6a,0xbd,0x85}|({0x9c,0xbe}if phase=='acquire'else{0xc4})
 assert all(body(q)[0]in allowed and q['epoch']in entries for q in rows)
 paths=['/api/login','/api/characters/select']+(['/api/shop/open','/api/shop/close','/api/shop/open','/api/shop/buy','/api/shop/close']*2 if phase=='acquire'else['/api/inventory/enchant','/api/resync'])+['/api/logout']
 assert [q['path']for q in r['requests']]==paths and all(q['http_status']==200 for q in r['requests'])
 assert r['requests'][1]['body']==dict(epoch=epoch,selection_id=3 if phase=='acquire'else 4,slot=0,name='arlen1707')
 assert r['requests'][-1]['body']=={}
 records=r['refined_attack_receipts'];transactions=[]
 if phase=='acquire':
  assert len(records)==2;catalogs=[v for v in rows if body(v)[0]==0x9c];assert len(catalogs)==4
  for i,(item,resource,price)in enumerate(((201,33,2500),(880,57,5000000))):
   rec=records[i];before,after,op=rec['before'],rec['after'],rec['receipt'];assert rec['kind']=='purchase' and op['item']==item
   c=before['shop_session']['catalog'];slot=op['slot'];old=before['world']['inventory']['pocket'];pocket=deepcopy(old)
   assert slot==next(n for n in range(80)if str(n)not in old)==23+i
   assert c['resource']==resource and c['tax_ratio']==100
   for raw,label in zip(catalogs[2*i:2*i+2],('initial_quote_'+str(item),'purchase_catalog_'+str(item))):
    state=one(r,label);assert shop_catalog(body(raw))=={k:state['shop_session']['catalog'][k]for k in ('npc','mode','tax_ratio','items')}
    assert raw['received_ms']<=state['bridge_ms']
   quote=next(v for v in c['items']if v['kind']==2 and v['resource']==item);assert quote['base_price']==price
   requests=[q for q in r['requests']if q['path']=='/api/shop/buy'and q['body']['request_id']==op['request_id']];assert len(requests)==1
   assert equal(requests[0]['body'],dict(epoch=epoch,npc_key=f"5:{c['npc']}",expected_resource=resource,revision=c['revision'],slot=quote['slot'],expected=dict(kind=2,resource=item,base_price=price,tax_ratio=100,quantity=1,total=price,profile_id=ordinary_purchase_profile(item)['profile_id']),request_id=op['request_id']))
   raw=[q for q in refined_interval(rows,before,after)if body(q)[0]in(0x85,0xbe,0xc4)];assert [body(q)[0]for q in raw]==[0x85,0xbe]
   model=OrdinaryPurchase(op['request_id'],old,before['world']['player']['gold'],0,profile=ordinary_purchase_profile(item),quantity=1,unit_price=price)
   target,row=inventory_delta(body(raw[0]));assert target==slot;pocket[str(slot)]=row;model.observe_inventory(pocket,slot,1);assert model.public()['status']=='pending'
   gold=int.from_bytes(body(raw[1])[1:],'little');model.observe_gold(gold,2)
   expected=dict(model.public(),epoch=epoch,npc_key=f"5:{c['npc']}",npc_resource=resource,catalog_revision=c['revision'],catalog_slot=quote['slot'])
   assert equal(expected,op)and expected['status']=='confirmed'and pocket==after['world']['inventory']['pocket']and gold==after['world']['player']['gold']
   oe=[q for q in ev if q['type']=='shop_operation'and q['operation']['request_id']==op['request_id']];assert [q['operation']['status']for q in oe]==['pending','pending','confirmed']and oe[-1]['operation']==op
   de=[q for q in ev if q['type']=='inventory_delta'and q['slot']==slot];assert len(de)==1 and de[0]['before']is None and de[0]['item']==row
   ge=[q for q in ev if q['type']=='gold'and oe[0]['id']<q['id']<oe[-1]['id']];assert len(ge)==1 and ge[0]['gold']==gold and ge[0]['received_ms']==raw[1]['received_ms']
   assert before['last_event_id']<oe[0]['id']<de[0]['id']<oe[1]['id']<ge[0]['id']<oe[2]['id']<=after['last_event_id']
   assert writes(one(r,'buy_'+str(item)+'_cancel')).get('zone:send:157',0)==i and writes(after)['zone:send:157']==i+1
   transactions.append(dict(item=item,slot=slot,price=price,raw=raw,receipt=op,sse_ids=[oe[0]['id'],de[0]['id'],oe[1]['id'],ge[0]['id'],oe[2]['id']],model_sequence_is_local_not_wire=True))
  assert records[0]['receipt']['request_id']!=records[1]['receipt']['request_id']
 else:
  assert len(records)==1 and records[0]['kind']=='enchant';rec=records[0];before,after,op=rec['before'],rec['after'],rec['receipt'];request=r['requests'][2]['body']
  assert equal(request,dict(refined_selection(before,profile_id=PROFILE),request_id=op['request_id']))
  proof=refined_enchant_proof(before,after,request,rows,profile_id=PROFILE);assert proof==r['refined_enchant_proof']==r['root_transaction_raw'][0]['proof']
  oe=[q for q in ev if q['type']=='inventory_operation'];assert [q['operation']['status']for q in oe]==['pending','confirmed']and oe[-1]['operation']==op
  de=[q for q in ev if q['type']=='inventory_delta'];assert len(de)==2 and [q['slot']for q in de]==[24,23]
  for d in de:assert d['before']==before['world']['inventory']['pocket'][str(d['slot'])]and d['item']==after['world']['inventory']['pocket'].get(str(d['slot']))
  assert before['last_event_id']<oe[0]['id']<de[0]['id']<de[1]['id']<oe[1]['id']<=after['last_event_id']
  assert op['expected_after']['target']==dict(slot=23,item=201,count=1,option=32,option_level=1,duration=0,synergy=0,synergy_level=0)
  assert writes(one(r,'refined_enchant_cancel'))=={'zone:send:100':1,'zone:send:105':1}
  reload=one(r,'refined_reloaded');assert writes(reload)==writes(after)=={'zone:send:100':1,'zone:send:105':1,'zone:send:195':1}
  assert reload['world']['inventory_operation']==op and reload['epoch']==epoch
  pres=[q['state']for q in r['steps']if q['step']=='refined_before_resync'];assert len(pres)==2 and pres[0]==pres[1]
  assert r['requests'][3]['body']==dict(epoch=epoch)and writes(last)=={'zone:send:100':1,'zone:send:105':1}
  assert last['world']['inventory_operation']is None and recovered['entry_generation']>initial['entry_generation']
  bound=r['root_boundaries'];assert len(bound)==1 and bound[0]['proof']['accepted']is True and bound[0]['proof']['epoch']==epoch+1
  assert bound[0]['proof']['actual_closes']=={str(epoch):dict(epoch=epoch,complete=True,roles=['login','manager','zone'])}
  transactions.append(dict(request=request,proof=proof,sse_ids=[oe[0]['id'],de[0]['id'],de[1]['id'],oe[1]['id']]))
 states=[q['state']for q in r['steps']+r['root_write_preimages']+r['refined_asset_observations']if q['state'].get('world')and q['state']['ready']]
 for rec in records:states += [rec['before'],rec['after']]
 states.sort(key=lambda s:s['bridge_ms']);previous=initial;proofs=[];bd=[q for q in rows if body(q)[0]==0xbd]
 for state in states:
  completed=[e for e in records if e['after']['bridge_ms']<=state['bridge_ms']]
  proof=asset_observation(initial,previous,state,completed,mode='acquisition'if phase=='acquire'else'prepared',profile_id=PROFILE);proofs.append(proof);previous=state
  base=bases[state['epoch']];rawplayer=entries[state['epoch']]['player66'];expected=deepcopy(base['world']['player']);expected['stats']=deepcopy(rawplayer['stats']);expected['hp']=expected['stats'][10];expected['gold']=rawplayer['gold']
  if 'mp'in expected:expected['mp']=expected['stats'][11]
  for q in rows:
   if q['epoch']!=state['epoch']or q['received_ms']>state['bridge_ms']:continue
   if body(q)[0]==0xbd:_bd(expected,body(q))
   elif body(q)[0]==0xbe:expected['gold']=int.from_bytes(body(q)[1:],'little')
  assert expected==state['world']['player'],'Owner full projection differs from66/BD/BE'
  assert state['world']['pets']==base['world']['pets']and state['latest']==base['latest']
  assert type(expected['budget'])is int and expected['budget']==5 and expected['effects']==[]
  assert state['world']['map']=='057'and expected['cell']==initial['world']['player']['cell']
  for slot in ('1','13','14','15','19','20','21','22'):assert state['world']['inventory']['pocket'][slot]==initial['world']['inventory']['pocket'][slot]
 full=asset_observation(initial,initial,last,records,mode='acquisition'if phase=='acquire'else'prepared',profile_id=PROFILE)
 assert full==rootaudit['acquisition_assets'if phase=='acquire'else'prepared_assets']
 tail=[q for q in rows if q['received_ms']>last['bridge_ms']];role=deepcopy(last['world']['player'])
 for q in tail:assert q['epoch']==last['epoch']and q['received_ms']<=r['terminal_state']['bridge_ms'];_bd(role,body(q))
 assert rootaudit['close_tail']==dict(raw=tail,derived_player_after_raw=role,actual_snapshot_after_tail_available=False)
 if phase=='prepared':
  old=deepcopy(initial['world']['player'])
  for q in rows:
   if q['epoch']==epoch and body(q)[0]==0xbd:_bd(old,body(q))
  new=deepcopy(recovered['world']['player']);new['stats']=deepcopy(entries[epoch+1]['player66']['stats']);new['hp']=new['stats'][10]
  _player_equal(old,new)
  rawdiff={k:[i for i,(a,b)in enumerate(zip(bytes.fromhex(initial['world']['pets'][k]['record_hex']),bytes.fromhex(recovered['world']['pets'][k]['record_hex'])))if a!=b]for k in initial['world']['pets']}
  assert all(set(v)<=set(range(96,100))for v in rawdiff.values())
 else:rawdiff={}
 for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'):assert offline[k]==r['terminal_state'][k]
 assert offline['phase']=='offline'and offline['world']is offline['pending']is None and offline['ready']is offline['connected']is False
 assert offline['epoch']==released['offline_epoch']==last['epoch']+1
 assert offline['transport']['last_close']==dict(epoch=last['epoch'],complete=True,roles=['login','manager','zone'])
 assert ev[-1]['id']==r['terminal_state']['last_event_id'] and ev[-1]['type']=='phase'and ev[-1]['phase']=='offline'
 assert [q['result']for q in ev if q['type']=='login_status']==([1]if phase=='acquire'else[1,1])
 timerrows=[]
 for group,inventory in initial['world']['inventory'].items():
  for slot,row in inventory.items():
   if (group,row['item'])in EXISTING_TIMERS:timerrows.append(dict(group=group,slot=slot,item=row['item'],before=row['duration'],after=last['world']['inventory'][group][slot]['duration']))
 assert len(timerrows)==9
 result=dict(status='independently_verified_finite_actual',original_status=r['status'],phase=phase,source=sources(r,phase),raw_count=len(rows),raw_opcodes=dict(Counter(hex(body(q)[0])for q in rows)),posts=len(r['requests']),transactions=transactions,full_snapshots_checked=len(states),full_asset_proof=full,timers=timerrows,all_owner_bd=bd,owner_hp_before=initial['world']['player']['hp'],owner_hp_after=last['world']['player']['hp'],gold_before=initial['world']['player']['gold'],gold_after=last['world']['player']['gold'],eight_pet_raw_recovery_changed_offsets=rawdiff,tail=tail,phase_events=[{k:q[k]for k in ('id','epoch','phase','retry')}for q in ev if q['type']=='phase'],normal_close_epoch=last['epoch'],offline_epoch=offline['epoch'],selected_sql_verified=False,active_pet_rollback_resolved=False)
 results[phase]=result
 for path in [p/'report.json',p/'packets.ndjson',p/'root-audit.json',OUT/f'{phase}-events.json']+[ROOT/f'var/t1318-{phase}01{suffix}.json'for suffix in ('-runtime','-lease-active','-lease','-offline-after')]:allpins[str(path.relative_to(ROOT))]=sha(path)
 print(phase,len(states),'full snapshots',len(rows),'raw',result['source']['tracked_git_blobs'],'tracked sources verified',flush=True)
# Current prepared preimage must carry both acquired full eight-field records.
a=reports['acquire'];p=reports['prepared'];a_last=one(a,'refined_before_close');p_first=one(p,'refined_fresh')
for rec in a['refined_attack_receipts']:
 slot=str(rec['receipt']['slot']);assert p_first['world']['inventory']['pocket'][slot]==rec['after']['world']['inventory']['pocket'][slot]
assert a_last['world']['player']['gold']==p_first['world']['player']['gold']==4149072335
assert results['acquire']['gold_before']==4154074835 and results['prepared']['gold_after']==4149072335
assert results['acquire']['owner_hp_after']==results['prepared']['owner_hp_before']==results['prepared']['owner_hp_after']==39543
assert all(sha(ROOT/n)==h for n,h in allpins.items())
put('audit.json',dict(status='independent880_acquire_prepared_verified',phases=results,input_sha256=allpins,scope='Disk-only original packets/model/SSE/full snapshots; no live actions, no SQL; no battle effect/active-pet rollback conclusion'))
print('Independent finite880 audit passed')
