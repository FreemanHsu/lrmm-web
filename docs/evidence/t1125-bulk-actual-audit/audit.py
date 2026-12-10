import collections,copy,datetime as dt,hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1125-bulk-actual-audit')
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import pet_revive_all_flow as flow
import test_quest2_return_submit_live as recovery
from pet_lifecycle import PetLifecycle
from pet_revive_all_intent import PetReviveAllIntent
from owner_pet_session import _rows
from pet_revive_price import quote
from shop import gold_update
from pet_summon_session import strict_equal
from entry import pet_entry
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda name:json.loads((ROOT/name).read_text())
r=read('var/t1114-actual03/report.json');runtime=read('var/t1114-runtime03.json');lease=read('var/t1114-lease03-active.json');released=read('var/t1114-lease03.json');offline=read('var/t1114-offline-after03.json');deployment=read('var/t1123-deployment01.json');startup=read('var/t1123-startup01.json')
raw=(ROOT/'var/t1114-actual03/packets.ndjson').read_bytes();rows=[json.loads(q)for q in raw.splitlines()]
assert hashlib.sha256(raw).hexdigest()==r['raw_sha256']
assert sha(ROOT/'var/t1114-runtime03.json')==r['root_runtime_sha256']==lease['runtime_sha256']
assert sha(ROOT/'var/t1114-lease03-active.json')==r['root_lease_sha256']
assert sha(ROOT/'var/t1123-deployment01.json')==runtime['deployment_sha256']
assert sha(ROOT/'var/t1123-startup01.json')==runtime['startup_record_sha256']==deployment['startup_record_sha256']
assert sha(ROOT/'assets-manifest.json')==runtime['manifest_sha256']==startup['manifest_sha256']==deployment['manifest_sha256']
head='9f74c741ce47468e8095ef6b15d8a6cd5bc59596'
assert r['source_commit']==runtime['execution_source_commit']==runtime['source_commit']==lease['source_commit']==deployment['source_commit']==startup['source_commit']==head
assert r['source_sha256']==runtime['driver_source_sha256'] and runtime['source_sha256']==deployment['source_sha256']
source_checks={p:sha(ROOT/p)==h for p,h in r['source_sha256'].items()};loaded_checks={p:sha(ROOT/p)==h for p,h in runtime['source_sha256'].items()}
assert all(source_checks.values()) and all(loaded_checks.values())
assert r['status']=='observed_bulk_revive_recovery_requires_root_review' and r.get('failure') is None and not r['errors'] and r.get('cleanup_error') is None
assert r['actual_game_server'] is True and r['synthetic_events'] is False
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select',flow.OPEN,flow.PAY,flow.CLOSE,'/api/resync','/api/logout']
assert all(q['http_status']==200 for q in r['requests'])
assert r['requests'][1]['body']==dict(epoch=784,selection_id=3,slot=2,name='1707120702')
steps={q['step']:q['state']for q in r['steps']};fresh=steps['bulk_revive_fresh'];before=steps['bulk_before_confirm'];after=steps['bulk_result'];recovered=steps['bulk_recovered'];final=steps['bulk_before_close'];terminal=r['terminal_state']
body=r['requests'][3]['body'];assert strict_equal(body,r['bulk_body'])
assert strict_equal({k:v for k,v in body.items()if k!='request_id'},flow.selection(before))
assert len(body['expected_pockets'])==20 and strict_equal(body['expected_pockets'],[before['world']['pets'].get(f'1:{i}')for i in range(20)])
assert [i for i,p in enumerate(body['expected_pockets'])if p and p['variant']==1]==[3,4]
assert [(q['pocket_slot'],q['source_generation'],q['level'],q['fee'],q['maximum_fee'])for q in body['expected_quotes']]==[(3,4,38,8901,22698),(4,5,38,8901,22698)]
assert quote(38,100)['fee']==8901 and max(quote(38,t)['fee']for t in range(256))==22698
assert body['expected_gold']==8004626 and body['maximum_total_fee']==45396
entry_before=flow.entry_proof(rows,fresh);entry_after=flow.entry_proof(rows,recovered,revived=True)
# First independently bind exact RX service window and packet-counter delta.
service_frames=[q for q in rows if q['epoch']==784 and steps['bulk_before_open']['bridge_ms']<q['received_ms']<=steps['bulk_service']['bridge_ms'] and q['data'].startswith('9c')]
assert len(service_frames)==2 and service_frames[0]==service_frames[1] and service_frames[0]['data']=='9c060064'
assert steps['bulk_service']['packet_counts']['zone:receive:156']-steps['bulk_before_open']['packet_counts'].get('zone:receive:156',0)==1
assert body['expected_service']==steps['bulk_service']['pet_revive_service']['service']
# Reconstruct six true original67s; only actual two A4s mutate them in epoch784.
life=PetLifecycle(784)
for sequence,q in enumerate([q for q in rows if q['epoch']==784 and q['data'].startswith('67')],1):life.apply(bytes.fromhex(q['data']),784,sequence)
assert strict_equal(_rows(life.snapshot()['records']),before['world']['pets'])
frames=[q for q in rows if q['epoch']==784 and before['bridge_ms']<q['received_ms']<=after['bridge_ms']]
assert [q['data'][:2]for q in frames]==['be','a4','be','a4']
assert [q['data']for q in frames if q['data'].startswith('a4')]==['a403','a404']
assert [gold_update(bytes.fromhex(q['data']))for q in frames if q['data'].startswith('be')]==[7995725,7986824]
events=[q for q in r['bulk_events']if q['epoch']==784 and before['last_event_id']<q['id']<=after['last_event_id']]
assert all(a['id']<b['id']for a,b in zip(events,events[1:]))
receipt=after['pet_revive_all_operation'];assert strict_equal(receipt,r['bulk_proof']['receipt']) and receipt['status']=='confirmed' and receipt['epoch']==784
assert [(q['be_sequence'],q['a4_sequence'])for q in receipt['targets']]==[(32,33),(34,35)]
snap=life.snapshot();pure=PetReviveAllIntent(body['request_id'],life,expected_pockets=[snap['records'].get(f'1:{i}')for i in range(20)],service=body['expected_service'],expected_service=body['expected_service'],quotes=body['expected_quotes'],maximum_total_fee=45396,gold=8004626,sequence=31)
model_stages=[pure.public()];bindings=[];gold=8004626
for index,q in enumerate(frames):
 packet=bytes.fromhex(q['data']);seq=32+index;previous=copy.copy(life);previous_gold=gold
 if packet[0]==0xbe:gold=gold_update(packet)
 else:life.apply(packet,784,seq)
 status=pure.observe(packet,previous,life,784,seq,gold_before=previous_gold,gold_after=gold)
 model_stages.append(pure.public())
 if packet[0]==0xbe:
  gold_events=[e for e in events if e['type']=='gold' and e['gold']==gold and e['received_ms']==q['received_ms']]
  progress=[e for e in events if e['type']=='pet_revive_all_operation' and strict_equal(e['operation'],pure.public())]
  assert len(gold_events)==len(progress)==1 and gold_events[0]['id']<progress[0]['id']
  bindings.append(dict(raw=q,sequence=seq,gold_event=gold_events[0]['id'],progress_event=progress[0]['id']))
 else:
  owners=[e for e in events if e['type']=='owner_pets' and e['opcode']==0xa4 and e['sequence']==seq and e['received_ms']==q['received_ms'] and strict_equal(e['pets'],_rows(life.snapshot()['records']))]
  progress=[e for e in events if e['type']=='pet_revive_all_operation' and strict_equal(e['operation'],pure.public())]
  assert len(owners)==len(progress)==1 and bindings[-1]['progress_event']<owners[0]['id']<progress[0]['id']
  bindings.append(dict(raw=q,sequence=seq,owner_event=owners[0]['id'],progress_event=progress[0]['id']))
assert status=='confirmed' and strict_equal(pure.public(),receipt) and strict_equal(_rows(life.snapshot()['records']),after['world']['pets'])
assert all(sum(e['type']=='pet_revive_all_operation' and strict_equal(e.get('operation'),s)for e in events)==1 for s in model_stages)
assert receipt['confirmed_total_fee']==17802 and receipt['observed_gold']==7986824 and receipt['pending_gold'] is None and receipt['partial_observed'] is False
assert after['world']['player']['gold']==gold==7986824 and before['world']['player']['gold']-gold==17802
assert after['packet_counts']['zone:send:199']==1 and before['packet_counts'].get('zone:send:199',0)==0
assert after['packet_counts']['zone:receive:190']==2 and after['packet_counts']['zone:receive:164']==2
# Independently re-execute the existing stricter full proof too, without trusting report flags.
replayed_proof=flow.receipt_proof(before,after,body,rows,r['bulk_events'])
assert json.dumps(replayed_proof,sort_keys=True,allow_nan=False)==json.dumps(r['bulk_proof'],sort_keys=True,allow_nan=False)  # Evidence includes exact finite received_ms floats; API strict_equal deliberately rejects floats.
# All asset steps, including final recovery; only target variant transitions and real debit allowed.
asset_evidence=[];previous=fresh
for q in r['steps']:
 s=q['state']
 if s.get('world') is None:continue
 revived=s['world']['pets']['1:3']['variant']==0
 evidence=flow.asset_observation(fresh,previous,s,revived=revived,spent=17802 if revived else 0)
 asset_evidence.append(dict(step=q['step'],epoch=s['epoch'],evidence=evidence));previous=s
 assert s['world']['player']['stats']==fresh['world']['player']['stats'] and s['latest'][0]['cell']==s['latest'][0]['target']==[105,106]
 if s['epoch']==784:
  for key,p in fresh['world']['pets'].items():assert p['origin']==s['world']['pets'][key]['origin'] and p['generation']==s['world']['pets'][key]['generation']
 else:assert s['epoch']==785
# Two new received entry records prove restoration; never contribute to old ACK.
recovered_life=PetLifecycle(785);raw_changes=[]
for sequence,q in enumerate([q for q in rows if q['epoch']==785 and q['data'].startswith('67')],1):
 packet=bytes.fromhex(q['data']);recovered_life.apply(packet,785,sequence);parsed=pet_entry(packet);key=f"{parsed['storage']}:{parsed['slot']}";old=fresh['world']['pets'][key];now=recovered['world']['pets'][key]
 assert all(strict_equal(v,now[k])for k,v in parsed.items())
 oldraw=bytes.fromhex(old['record_hex']);newraw=bytes.fromhex(now['record_hex']);offsets=[i for i,(a,b)in enumerate(zip(oldraw,newraw))if a!=b]
 allowed=set(range(96,100))|({30,82,83,84,85}if parsed['slot']in(3,4)else set())
 assert set(offsets)<=allowed
 if parsed['slot']in(3,4):
  assert newraw[30]==0 and list(int.from_bytes(newraw[i:i+2],'little')for i in(82,84))==after['world']['pets'][key]['stats'][10:12]
 assert now['stats']==after['world']['pets'][key]['stats']
 raw_changes.append(dict(slot=parsed['slot'],resource=parsed['resource'],level=parsed['level'],offsets=offsets,before_raw_hash=old['raw_hash'],after_raw_hash=now['raw_hash'],before_stats=old['stats'],after_stats=now['stats'],before_variant=old['variant'],after_variant=now['variant']))
assert strict_equal(_rows(recovered_life.snapshot()['records']),recovered['world']['pets'])
for s in(recovered,final):
 assert strict_equal(s['pet_revive_all_operation'],dict(receipt,prior_session=True)) and s['pet_revive_all_operations']==[]
 assert flow.writes(s)=={'zone:send:100':1,'zone:send:105':1}
 assert not any(q['data'].startswith(('be','a4'))for q in rows if q['epoch']==785)
assert strict_equal(steps['bulk_reload']['pet_revive_all_operation'],receipt) and steps['bulk_reload']['packet_counts']==steps['bulk_closed']['packet_counts']
assert steps['bulk_reload']['last_event_id']==steps['bulk_closed']['last_event_id']==122
assert r['bulk_cancel_zero_POST'] and r['bulk_hard_reload_zero_POST']
assert flow.writes(steps['bulk_before_resync'])=={'zone:send:100':1,'zone:send:105':1,'zone:send:155':1,'zone:send:199':1}
assert all(s['packet_counts'].get('zone:send:None',0)==0 for s in(fresh,after,steps['bulk_before_resync'],recovered,terminal))
# Independent auth progression from bounded journal metadata, not result labels.
journal=ROOT/'var/standalone-events.ndjson';offset=r['authentication_journal_offset'];assert 0<=journal.stat().st_size-offset<=16*1024*1024
metadata=[]
with journal.open('rb')as stream:
 stream.seek(offset)
 for line in stream:
  q=json.loads(line)
  if q['id']>terminal['last_event_id']:break
  if q['type']in('protocol','phase','login_status'):
   metadata.append({k:v for k,v in q.items()if k in('id','type','epoch','bridge_ms','phase','retry','reason','attempt','stage','shape','result','direction','role','opcode','bytes')})
auth=r['authentication_boundaries'];assert len(auth)==1 and auth[0]['context']==dict(epoch=784,retry=0,last_close=None) and auth[0]['manager_rejections']==0 and auth[0]['authentication_timeouts']==0 and auth[0]['selection_id']==3
assert all(e in metadata or e['type']=='character_selection'for e in auth[0]['events'])
origin=dict(epoch=784,complete=True,roles=['login','manager','zone'])
recovery_events=[q for q in metadata if steps['bulk_before_resync']['last_event_id']<q['id']<=recovered['last_event_id']]
auth_proof=recovery.auth_progress(recovered,recovery_events,{},start_epoch=785,start_retry=1,origin_close=origin,extra_available=True,goal='online',expected_map='057')
assert strict_equal(auth_proof,r['root_boundaries'][0]['proof']) and auth_proof['accepted'] is True and auth_proof['extra_used'] is False
recovery.offline(terminal,786,attempt=785,zones=1,retry=1)
assert terminal['latest']==[] and terminal['packet_counts']==final['packet_counts']
assert r['ended_offline'] is True and r['normal_close_verified'] is True and r['root_action_required'] is False and r['source_hashes_stable'] is True
assert released['status']=='released' and released['ended_offline_epoch']==786 and released['actual_C7']==1 and released['actual_gp_spent']==17802 and released['actual_moves']==0
recovery.offline(offline,786,attempt=785,zones=1,retry=1);assert offline['packet_counts']==terminal['packet_counts']
issued,expires=map(dt.datetime.fromisoformat,(lease['issued_at_utc'],lease['expires_at_utc']));start,end=map(dt.datetime.fromisoformat,(r['observed_start_utc'],r['observed_end_utc']))
assert (expires-issued).total_seconds()==600 and issued<=start<end<expires and(start-issued).total_seconds()<120
assert all(type(lease[k])is int and lease[k]==v for k,v in dict(slot=2,max_logins=1,max_payment=1,max_moves=12,max_gp=45396,max_resync=1,max_seconds=600).items())
out=dict(status='finite_actual_c7_two_target_recovery_verified',source_commit=head,source_count=len(source_checks),loaded_source_count=len(loaded_checks),source_checks_all=True,raw_rows=len(rows),raw_opcode_counts={str(k):v for k,v in collections.Counter((q['epoch'],q['data'][:2])for q in rows).items()},requests=r['requests'],service_frames=service_frames,receipt=receipt,replayed_stages=model_stages,sse_raw_bindings=bindings,asset_evidence=asset_evidence,recovered_pet_wire_changes=raw_changes,entry_before=entry_before,entry_after=entry_after,auth_proof=auth_proof,metadata=metadata,normal_close=terminal['transport']['last_close'],duration_seconds=(end-start).total_seconds(),lease_seconds=600,body_utf8_bytes=len(json.dumps(body,ensure_ascii=False,separators=(',',':')).encode()),raw_outbound_c7_captured=False,sequence_source='actual SSE pending_gold and owner_pets.sequence; raw capture itself lacks absolute RX seq',visual_review='preview two targets 17802/45396/current8004626; confirmed two8901/2of2/current7986824; original PNGs inspected')
(OUT/'evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:out[k]for k in('status','source_commit','source_count','loaded_source_count','raw_rows','normal_close','duration_seconds','body_utf8_bytes')},indent=2))
print('SSE bindings',bindings)
print('Recovered raw changes',[(q['slot'],q['offsets'])for q in raw_changes])
