import sys,json,hashlib,collections,subprocess,datetime as dt
from pathlib import Path
from copy import copy,deepcopy
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1084-actual-review');sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'gateway')]
from entry import map_entry
from gameplay import inventory_entry
from skills import skill_list,skill_points
from quest_state import parse_quest_snapshot
from pet_synthesis_technique import parse_synthesis_techniques
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from pet_summon import PetSummon
from pet_positive_skill import PetPositiveSelfCast
from pet_control import parse_pet_control
from skill_cast import skill_alarm
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rd(p):return json.loads((ROOT/p).read_text())
base='var/t1081-pet18-self-actual01/';paths=[base+'report.json',base+'packets.ndjson',base+'offline-after.json','var/t1084-runtime01.json','var/t1084-lease01-active.json','var/t1084-lease01.json']
r=rd(paths[0]);offline=rd(paths[2]);runtime=rd(paths[3]);lease=rd(paths[4]);released=rd(paths[5]);steps={a['step']:a['state'] for a in r['steps']};first=steps['fresh_entry'];last=steps['failed_current'];rows=list(map(json.loads,(ROOT/paths[1]).read_text().splitlines()));checks={}
def ck(k,v):checks[k]=bool(v);assert v,k
def dif(a,b,p=''):
 if type(a)!=type(b):return [dict(path=p,before=a,after=b)]
 if isinstance(a,dict):return [dict(path=p+'/'+k,missing=True) for k in sorted(a.keys()^b.keys())]+sum([dif(a[k],b[k],p+'/'+k) for k in sorted(a.keys()&b.keys())],[])
 if isinstance(a,list):return [dict(path=p,before=a,after=b)] if len(a)!=len(b) else sum([dif(x,y,p+'/'+str(i))for i,(x,y)in enumerate(zip(a,b))],[])
 return [] if a==b else [dict(path=p,before=a,after=b)]
ck('original_failed_preserved',r['status']=='failed' and r['actual_outcome']=='failed' and r['failure']['message']=='Actual lifecycle prefix differs from frozen current pets; no write' and r['save_claim'] is False)
ck('original_raw_hash',r['raw_sha256']==sha(ROOT/paths[1]))
ck('five_exact_paths',[a['path'] for a in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/skill/pet-positive','/api/logout'] and all(a['http_status']==200 for a in r['requests']))
ck('no_errors_cleanup',not r['errors'] and not r.get('cleanup_error') and r['ended_offline'] and r['normal_close_verified'])
ck('refs',r['root_runtime_sha256']==lease['runtime_sha256']==released['runtime_sha256']==sha(ROOT/paths[3]) and r['root_lease_sha256']==sha(ROOT/paths[4]) and released['report_sha256']==sha(ROOT/paths[0]) and released['offline_after_sha256']==sha(ROOT/paths[2]))
ck('wrapper_refs',r['root_wrapper_sha256']==runtime['wrapper_sha256']==lease['wrapper_sha256'] and r['root_script_sha256']==lease['script_sha256'])
ck('lease_lifecycle',lease['status']=='active' and released['status']=='released' and released['offline_epoch']==764 and lease['before_offline_epoch']==runtime['offline_state']['epoch']==steps['login_gateway']['epoch']==762 and lease['before_last_close']==runtime['offline_state']['transport']['last_close']==steps['login_gateway']['transport']['last_close'] and lease['gateway_pid']==runtime['gateway_pid']==r['gateway_pid_attested'])
ck('bounded_time',dt.datetime.fromisoformat(lease['issued_at_utc'])<=dt.datetime.fromisoformat(released['released_at_utc'])<dt.datetime.fromisoformat(lease['expires_at_utc']))
for name,s in [('terminal',r['terminal_state']),('offline_after',offline)]:
 ck(name+'_close',s['epoch']==764 and s['retry']==0 and s['phase']=='offline' and not s['ready'] and not s['connected'] and s['world'] is None and s['pending'] is None and s['latest']==[] and s['transport']['zone_connections']==0 and s['transport']['handoffs']==[] and s['transport']['last_close']==dict(epoch=763,complete=True,roles=['login','manager','zone']))
seen=set();unique=[];dupes=[]
for i,z in enumerate(rows):
 key=(z['epoch'],z['received_ms'],z['data'])
 if key in seen:dupes.append(dict(line=i+1,opcode=z['data'][:2],received_ms=z['received_ms']))
 else:seen.add(key);unique.append(z)
ck('capture_duplicates',len(rows)==30 and len(unique)==29 and len(dupes)==1 and dupes[0]['opcode']=='46')
ck('raw_epoch_order',all(z['epoch']==763 for z in unique) and all(a['received_ms']<=b['received_ms']for a,b in zip(unique,unique[1:])))
ops=collections.Counter(z['data'][:2] for z in unique)
ck('only_expected_raw_ops',ops=={'66':1,'43':1,'67':6,'68':1,'4a':1,'46':1,'44':1,'6a':12,'8f':1,'bc':1,'bd':2,'99':1})
for op,n in ops.items():ck('counter_'+op,last['packet_counts'].get('zone:receive:'+str(int(op,16)))==n)
ck('only_one_summon_and_one_skill',{k:v for k,v in last['packet_counts'].items() if k.startswith('zone:send:') and v}=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':1,'zone:send:152':1})
entry=next(z for z in unique if z['data'].startswith('66'));p=map_entry(bytes.fromhex(entry['data']),entry['received_ms'])['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12]);ck('owner_from66_unchanged',p==first['world']['player']==last['world']['player'])
get=lambda op:bytes.fromhex(next(z['data']for z in unique if z['data'].startswith(op)))
for label,decoded in [('inventory',inventory_entry(get('68'))),('skills',skill_list(get('4a'))),('skill_points',skill_points(get('46'))),('quests',parse_quest_snapshot(get('43'))),('synthesis_techniques',parse_synthesis_techniques(get('44')))]:ck('raw_'+label,decoded==first['world'][label]==last['world'][label])
lifeops={0x67,0x8f,0xbc,0xbd}
def replay(until):
 life=PetLifecycle(763);seq=0
 for z in unique:
  b=bytes.fromhex(z['data'])
  if z['received_ms']<=until and b[0] in lifeops:seq+=1;life.apply(b,763,seq)
 return life
ledger=[]
for name,s in steps.items():
 if not s.get('world'):continue
 life=replay(s['bridge_ms']);ck('snapshot_replay_'+name,_rows(life.snapshot()['records'])==s['world']['pets'] and life.snapshot()['revision']==s['world']['pet_roster_revision'])
 selected=next((key,v)for key,v in s['world']['pets'].items() if v['resource']==278)
 ledger.append(dict(step=name,bridge_ms=s['bridge_ms'],source_key=selected[0],generation=selected[1]['generation'],vitals=selected[1]['stats'][10:14],projection_revision=selected[1]['projection_revision'],roster_revision=s['world']['pet_roster_revision']))
life=replay(steps['before_summon']['bridge_ms']);summonbody=r['requests'][2]['body'];summon=PetSummon(summonbody['request_id'],5,0,life);result=None
for z in unique:
 if steps['before_summon']['bridge_ms']<z['received_ms']<=steps['summon_result']['bridge_ms'] and bytes.fromhex(z['data'])[0] in lifeops:
  old=copy(life);b=bytes.fromhex(z['data']);seq=life.snapshot()['last_sequence']+1;life.apply(b,763,seq);result=summon.observe(b,old,life,763,seq)
ck('summon_independent_confirmed',result=='confirmed' and dict(summon.public(),status=result)==steps['summon_result']['world']['pet_operation']==r['summon_proof']['receipt'])
body=r['requests'][3]['body'];op=r['cast_receipt'];ck('exact_self_target',body['caster']==dict(slot=0,generation=7,resource=278,level=35) and body['target']==dict(kind=0,id=22,entry_generation=9,generation=7) and body['epoch']==763 and body['expected']==dict(skill=18,level=3,mp_cost=16))
ck('write_baseline_52',steps['before_cast']['world']['pets']['0:0']['stats'][11]==52 and op['expected']['mp']==52 and steps['before_cast']['bridge_ms']<=op['started_ms']<=op['write_started_ms'] and op['cooldown_until']==op['write_started_ms']+5000)
tracker=PetPositiveSelfCast(body['request_id'],body['caster'],body['target'],52,65,0);alarm=None
for seq,z in enumerate(unique,1):
 if z['received_ms']<=op['write_started_ms']:continue
 b=bytes.fromhex(z['data'])
 if b[0]==0x99:alarm=skill_alarm(b);tracker.observe_alarm(alarm,seq)
 elif b[0] in (0xbc,0xbd):
  q=parse_pet_control(b);values=dict(enumerate(q['stats'])) if q['opcode']==0xbc else {q['index']:q['value']};tracker.observe_stats(q['active_slot'],values,seq)
ck('self_failed_raw_replay',all(op[k]==v for k,v in tracker.public().items()) and op['status']=='failed' and op['raw_result']==0 and op['result_observed'] and not op['mp_observed'] and not op['effect_observed'])
ck('one_exact_raw99',alarm==dict(caster_kind=0,target_kind=0,target_id=22,skill=18,raw_result=0))
ck('hard_refresh',r['hard_refresh_zero_POST'] and steps['cast_result']['pet_positive_operation']==steps['hard_refreshed']['pet_positive_operation']==op and steps['cast_result']['packet_counts']==steps['hard_refreshed']['packet_counts'] and steps['cast_result']['epoch']==steps['hard_refreshed']['epoch']==763)
ck('cancel_zero',r['cancel_zero_POST'] and steps['summon_result']['packet_counts']==steps['before_cast']['packet_counts'])
protected=['player','inventory','skills','skill_points','quests','synthesis_techniques','initial_sections'];pd=sum([dif(first['world'][k],last['world'][k],'/'+k)for k in protected],[]);ck('all_protected_decoded',not pd)
non_source=[]
for key,p in first['world']['pets'].items():
 if key=='1:5':continue
 q=last['world']['pets'][key];ck('non_source_'+key,p==q);non_source.append(dict(key=key,resource=p['resource'],raw_sha256=p['origin']['raw_hash'],equal_all_fields=True))
source0=first['world']['pets']['1:5'];source1=last['world']['pets']['0:0'];ck('source_origin120_unchanged',source0['origin']==source1['origin'] and len(bytes.fromhex(source1['origin']['record_hex']))==120)
source_diff=dif(source0,source1)
ck('only_selected_lifecycle_and_mp_changes',{z['path']for z in source_diff}=={'/record_hex','/raw_hash','/projection_revision','/generation','/stats/11','/storage','/provenance','/slot'})
mp_rows=[]
for z in unique:
 b=bytes.fromhex(z['data'])
 if b[0] in (0xbc,0xbd):mp_rows.append({'received_ms':z['received_ms'],'opcode':hex(b[0]),'parsed':parse_pet_control(b)})
ck('mp_natural_increases',[z['parsed'].get('value')for z in mp_rows if z['opcode']=='0xbd']==[52,55])
tail=[z for z in unique if z['received_ms']>last['bridge_ms']];ck('no_captured_tail_after_failed_current',not tail)
before=steps['before_recall'];future=[z for z in unique if z['received_ms']>before['bridge_ms'] and bytes.fromhex(z['data'])[0] in lifeops];unbounded=replay(float('inf'))
ck('tool_time_cut_failure',len(future)==1 and future[0]['data']=='bd000b3700' and _rows(unbounded.snapshot()['records'])!=before['world']['pets'] and _rows(replay(before['bridge_ms']).snapshot()['records'])==before['world']['pets'])
ck('551_source_envelope',len(r['source_sha256'])==551 and r['source_sha256']==runtime['driver_source_sha256'])
ck('loaded_backend_separate_from_driver_commit',all((r['source_sha256'][p] if p in r['source_sha256'] else sha(ROOT/p))==h for p,h in runtime['source_sha256'].items()))
tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines());sources={};mismatch=[]
for p,h in r['source_sha256'].items():
 if p in tracked:data=subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT);origin='historical_execution_commit'
 else:data=(ROOT/p).read_bytes();origin='retained_source'
 same=hashlib.sha256(data).hexdigest()==h;sources[p]=dict(sha256=h,matches=same,origin=origin)
 if not same:mismatch.append(p)
ck('551_historical_sources',not mismatch)
audit=dict(status='verified_partial_failed_run',original_status=r['status'],actual_skill_outcome='failed_raw99_0_no_observed_MP_debit',whole_flow_accepted=False,checks=checks,sha256={p:sha(ROOT/p)for p in paths},execution_commit=r['source_commit'],loaded_backend_commit=runtime['source_commit'],requests=[{'path':q['path'],'http_status':q['http_status']}for q in r['requests']],raw_counts={'capture_rows':len(rows),'unique_captured_rx':len(unique),'duplicates':dupes,'opcodes':dict(ops),'zone_receive_total':sum(v for k,v in last['packet_counts'].items()if k.startswith('zone:receive:'))},summon={'independent_status':result,'source_pocket':5,'active_slot':0,'generation_before':6,'generation_after':7},self_result={'alarm':alarm,'public_receipt':op,'replayed':tracker.public(),'tail_interpretation':'52 to55 MP is positive natural recovery; no16 debit captured. Terminal failed remains frozen.'},mp_event_ledger=mp_rows,snapshot_ledger=ledger,assets={'protected_differences':pd,'non_source':non_source,'selected_differences':source_diff,'source_origin_sha256':source1['origin']['raw_hash'],'cross_entry_comparison_not_performed_after764':True,'owner':last['world']['player'],'inventory':last['world']['inventory'],'skills':last['world']['skills'],'skill_points':last['world']['skill_points'],'quests':last['world']['quests']},driver_failure={'frozen_snapshot_ms':before['bridge_ms'],'future_BD_ms':future[0]['received_ms'],'delta_ms':future[0]['received_ms']-before['bridge_ms'],'frozen_MP':52,'unbounded_replay_MP':55,'frozen_revision':9,'unbounded_revision':10,'bounded_replay_matches':True,'recall_sent':False,'resync_sent':False},capture_tail_after_failed_current=tail,close={'public_epoch':763,'offline_epoch':764,'normal_close':r['terminal_state']['transport']['last_close'],'released':released['status']},source_count=551,source_mismatches=mismatch,loaded_backend_file_count=len(runtime['source_sha256']),loaded_backend_extra_noncode_paths=[p for p in runtime['source_sha256'] if p not in r['source_sha256']],report_source_stability_flag_present='source_hashes_stable' in r,limitations=['Failed original report retained; observed skill failed is not complete flow acceptance.','No self effect/benefit/duration/save proof and no successful cast to retry.','MP55 is last online observation, not a post-close persistence acknowledgement.','Fresh continuation must rebind actual active source and compare all assets before a recall-only request.'])
(OUT/'source-verification.json').write_text(json.dumps(sources,indent=2)+'\n');(OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'status':audit['status'],'checks':len(checks),'MP':[49,52,55],'source_mismatches':mismatch,'future_BD_delta_ms':audit['driver_failure']['delta_ms'],'no_recall_resync':True},indent=2))
