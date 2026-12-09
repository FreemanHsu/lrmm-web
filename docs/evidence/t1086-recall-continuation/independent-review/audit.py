import sys,json,hashlib,collections,subprocess,ast,datetime as dt
from pathlib import Path
from copy import copy,deepcopy
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1086-actual-review');sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'gateway')]
from entry import map_entry,entity_entry
from gameplay import inventory_entry
from skills import skill_list,skill_points
from quest_state import parse_quest_snapshot
from pet_synthesis_technique import parse_synthesis_techniques
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from pet_recall import PetRecall
from storage_pet import matches_transfer_record
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rd(p):return json.loads((ROOT/p).read_text())
P=['var/t1081-pet18-self-actual02/report.json','var/t1081-pet18-self-actual02/packets.ndjson','var/t1086-recovery-current01.json','var/t1086-owned-cleanup01/report.json','var/t1086-owned-cleanup02/report.json','var/t1086-owned-cleanup02/recovery-state.json','var/t1086-owned-cleanup02/recovery-metadata.json','var/t1086-owned-cleanup02/offline-after.json','var/t1086-lease01.json','var/t1086-lease01-active.json','var/t1086-runtime01.json','var/t1086_owned_cleanup.py','var/t1086_owned_cleanup02.py','var/t1086-owned-cleanup01.log','var/t1086-owned-cleanup02.log']
r=rd(P[0]);early=rd(P[2]);c1=rd(P[3]);c2=rd(P[4]);recovered=rd(P[5]);meta=rd(P[6]);offline=rd(P[7]);released=rd(P[8]);lease=rd(P[9]);runtime=rd(P[10]);steps={z['step']:z['state']for z in r['steps']};fresh=steps['fresh_entry'];before=steps['before_recall'];after=steps['recall_result'];last=c2['steps'][0]['state'];rows=list(map(json.loads,(ROOT/P[1]).read_text().splitlines()));checks={}
def ck(n,v):checks[n]=bool(v);assert v,n
def diff(a,b,p=''):
 if type(a)!=type(b):return [dict(path=p,before=a,after=b)]
 if isinstance(a,dict):return [dict(path=p+'/'+k,missing=True)for k in sorted(a.keys()^b.keys())]+sum([diff(a[k],b[k],p+'/'+k)for k in sorted(a.keys()&b.keys())],[])
 if isinstance(a,list):return [dict(path=p,before=a,after=b)]if len(a)!=len(b)else sum([diff(x,y,p+'/'+str(i))for i,(x,y)in enumerate(zip(a,b))],[])
 return []if a==b else [dict(path=p,before=a,after=b)]
ck('original_failed_kept',r['status']=='failed' and r['actual_outcome']=='recall_confirmed' and not r['ended_offline'] and not r['normal_close_verified'] and r['failure']['message']=='Recovery metadata bound exceeded' and r['save_claim'] is False)
paths=['/api/login','/api/characters/select','/api/pets/recall','/api/resync'];ck('four_original_requests',[q['path']for q in r['requests']]==paths and all(q['http_status']==200 for q in r['requests']))
ck('cleanup1_no_new_requests',c1['requests']==r['requests'] and c1['status']=='cleanup_running' and not c1.get('ended_offline') and 'Timeout 45000ms' in (ROOT/P[13]).read_text())
ck('cleanup2_one_new_logout',c2['requests'][:-1]==r['requests'] and c2['requests'][-1]==dict(path='/api/logout',body={},http_status=200) and c2['resumed_prior_request_count']==4)
ck('errors_none',not r['errors'] and not c1['errors'] and not c2['errors'])
ck('raw_hash',r['raw_sha256']==sha(ROOT/P[1]));ck('runtime_lease_hash',r['root_runtime_sha256']==c2['root_runtime_sha256']==lease['runtime_sha256']==released['runtime_sha256']==sha(ROOT/P[10]) and r['root_lease_sha256']==c2['root_lease_sha256']==sha(ROOT/P[9]))
ck('release_refs',released['report_sha256']==sha(ROOT/P[0]) and released['cleanup_report_sha256']==sha(ROOT/P[4]) and released['offline_after_sha256']==sha(ROOT/P[7]) and c1['previous_report_sha256']==c2['previous_report_sha256']==sha(ROOT/P[0]))
ck('cleanup_script_hashes',c1['cleanup_script_sha256']==sha(ROOT/P[11]) and c2['cleanup_script_sha256']==sha(ROOT/P[12]))
ck('source_envelope',r['source_sha256']==c1['source_sha256']==c2['source_sha256']==runtime['driver_source_sha256'] and len(r['source_sha256'])==554)
ck('exclusive_identity',lease['owner']=='root' and lease['character']=='1707120702' and lease['slot']==2 and lease['before_offline_epoch']==runtime['offline_state']['epoch']==steps['login_gateway']['epoch']==764 and lease['gateway_pid']==r['gateway_pid_attested']==runtime['gateway_pid'])
ck('released_chain',released['status']=='released' and released['offline_epoch']==767 and dt.datetime.fromisoformat(lease['issued_at_utc'])<dt.datetime.fromisoformat(released['released_at_utc'])<dt.datetime.fromisoformat(lease['expires_at_utc']))
for label,s in [('terminal',c2['terminal_state']),('fresh_offline_after',offline)]:ck(label,s['epoch']==767 and s['retry']==1 and s['phase']=='offline' and not s['connected'] and not s['ready'] and s['world'] is None and s['pending'] is None and s['latest']==[] and s['transport']['zone_connections']==0 and s['transport']['handoffs']==[] and s['transport']['last_close']==dict(epoch=766,complete=True,roles=['login','manager','zone']))
ck('cleanup_success_flags',c2['status']=='normal_close_verified' and c2['ended_offline'] and c2['normal_close_verified'] and c2['no_repeated_business'])
# Run only the archived pure auth function, no script/module startup or services.
source=subprocess.check_output(['git','show',r['source_commit']+':tests/browser/test_quest2_return_submit_live.py'],cwd=ROOT,text=True);node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='auth_progress')
def require(v,message):
 if not v:raise AssertionError(message)
g={'require':require,'deepcopy':deepcopy};exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'historical_auth_progress','exec'),g)
origin=dict(epoch=765,complete=True,roles=['login','manager','zone']);proof=g['auth_progress'](recovered,meta,{},start_epoch=766,start_retry=1,origin_close=origin,extra_available=False,expected_map='057',expected_character='1707120702')
ck('auth_progress_independent',proof==c2['recovery_proof'] and proof['accepted'] and not proof['extra_used'])
fields={'id','type','epoch','bridge_ms','phase','retry','reason','attempt','stage','shape','result','direction','role','opcode','bytes'}
ck('metadata_only_allowlist',len(meta)==25 and all(set(z)<=fields and z['type']in('phase','protocol','login_status') and after['last_event_id']<z['id']<=recovered['last_event_id'] and z['bridge_ms']<=recovered['bridge_ms'] for z in meta))
bounds=c2['metadata_bounds'];ck('bounded_original_window',bounds['end']-bounds['start']==bounds['bytes']==7704191 and bounds['limit']==16*1024*1024 and 2*1024*1024<bounds['bytes']<bounds['limit'] and bounds['start']==r['authentication_journal_offset'])
ck('same_recovered_identity',all(s['epoch']==766 and s['retry']==1 and s['world']['player']['name']=='1707120702' and s['world']['map']=='057' and s['transport']==recovered['transport']for s in [early,recovered,last,c1['steps'][0]['state']]))
# Recheck main receive capture only within authorized epochs/time bounds.
lo=min(z['received_ms']for z in rows);hi=c2['terminal_state']['bridge_ms'];window=[]
with (ROOT/'var/transition-packets.ndjson').open()as f:
 for line in f:
  z=json.loads(line)
  if z.get('epoch')in(765,766)and lo<=z.get('received_ms',-1)<=hi:window.append(z)
ck('main_capture_no_missing_tail',window==rows)
seen=set();unique=[];duplicates=[]
for i,z in enumerate(rows):
 key=(z['epoch'],z['received_ms'],z['data'])
 if key in seen:duplicates.append(dict(line=i+1,epoch=z['epoch'],opcode=z['data'][:2]))
 else:seen.add(key);unique.append(z)
ck('capture_counts',len(rows)==56 and len(unique)==54 and len(duplicates)==2 and all(z['opcode']=='46'for z in duplicates))
ops={e:dict(collections.Counter(z['data'][:2]for z in unique if z['epoch']==e))for e in [765,766]}
for epoch,s in [(765,after),(766,last)]:
 for op,n in ops[epoch].items():ck(f'raw_count_{epoch}_{op}',s['packet_counts'].get('zone:receive:'+str(int(op,16)))==n)
expected={'zone:send:100':1,'zone:send:105':1,'zone:send:140':1};ck('765_only_one_recall_wire',{k:v for k,v in after['packet_counts'].items()if k.startswith('zone:send:')and v}==expected)
ck('766_no_gameplay_write',{k:v for k,v in last['packet_counts'].items()if k.startswith('zone:send:')and k!='zone:send:None'and v}=={'zone:send:100':1,'zone:send:105':1})
# Valid lifecycle starts only after the unique66, not its preceding BC.
lifeops={0x67,0xbc,0xbd,0x53,0x8e,0x8f}
def frames(epoch):
 current=[z for z in unique if z['epoch']==epoch];idx=[i for i,z in enumerate(current)if z['data'].startswith('66')];assert len(idx)==1
 return [z for z in current[idx[0]+1:]if bytes.fromhex(z['data'])[0]in lifeops]
def replay_prefix(epoch,count):
 life=PetLifecycle(epoch)
 for seq,z in enumerate(frames(epoch)[:count],1):life.apply(bytes.fromhex(z['data']),epoch,seq)
 return life
snapshot_prefixes=[]
for label,s in [('fresh765',fresh),('before_recall',before),('recall_result',after),('recovered766',recovered),('cleanup766',last)]:
 fs=frames(s['epoch']);candidates=[]
 for n in range(len(fs)+1):
  life=replay_prefix(s['epoch'],n)
  if _rows(life.snapshot()['records'])==s['world']['pets']and life.snapshot()['revision']==s['world']['pet_roster_revision']:candidates.append(n)
 ck('unique_accepted_prefix_'+label,len(candidates)==1)
 n=candidates[0];snapshot_prefixes.append(dict(snapshot=label,epoch=s['epoch'],matched_lifecycle_prefix_length=n,revision=s['world']['pet_roster_revision'],raw_received_before_snapshot_not_in_projection=[dict(opcode=z['data'][:2],received_ms=z['received_ms'])for z in fs[n:]if z['received_ms']<=s['bridge_ms']]))
life=replay_prefix(765,7);body=r['requests'][2]['body'];recall=PetRecall(body['request_id'],0,life);result=None
for z in r['recall_proof']['raw']:
 ck('recall_frame_is_original_'+z['data'][:2],z in rows);old=copy(life);seq=life.snapshot()['last_sequence']+1;packet=bytes.fromhex(z['data']);life.apply(packet,765,seq);result=recall.observe(packet,old,life,765,seq)
ck('independent_recall_confirmed',result=='confirmed'and dict(recall.public(),status=result)==r['recall_proof']['receipt']==after['world']['pet_operation']and _rows(life.snapshot()['records'])==after['world']['pets'])
ck('exact_recall_body',body['epoch']==765 and body['active_slot']==0 and body['expected_source']==before['world']['pets']['0:0'] and set(body)=={'epoch','active_slot','expected_source','request_id'})
for epoch,s in [(765,after),(766,recovered)]:
 rr=[z for z in unique if z['epoch']==epoch];get=lambda op:bytes.fromhex(next(z['data']for z in rr if z['data'].startswith(op)))
 er=next(z for z in rr if z['data'].startswith('66'));p=map_entry(get('66'),er['received_ms'])['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12]);ck('owner66_'+str(epoch),p==s['world']['player'])
 for name,value in [('inventory',inventory_entry(get('68'))),('skills',skill_list(get('4a'))),('skill_points',skill_points(get('46'))),('quests',parse_quest_snapshot(get('43'))),('synthesis_techniques',parse_synthesis_techniques(get('44')))]:ck(f'{name}_raw_{epoch}',value==s['world'][name])
protected=['player','inventory','skills','skill_points','quests','synthesis_techniques','initial_sections'];pd=[]
for a,b,label in [(fresh,after,'fresh_to_recall'),(after,recovered,'recall_to_recovery'),(recovered,last,'recovery_to_cleanup'),(early,last,'early_recovery_to_cleanup')]:
 d=sum([diff(a['world'][k],b['world'][k],'/'+k)for k in protected],[]);ck('protected_'+label,not d);pd.append(dict(stage=label,differences=d))
pets=[]
for key,p in after['world']['pets'].items():
 q=recovered['world']['pets'][key];a=bytes.fromhex(p['origin']['record_hex']);b=bytes.fromhex(q['origin']['record_hex']);ofs=[i for i,(v,w)in enumerate(zip(a,b))if v!=w]
 ck('pet_valid_raw_'+key,len(a)==len(b)==120 and hashlib.sha256(a).hexdigest()==p['origin']['raw_hash']and hashlib.sha256(b).hexdigest()==q['origin']['raw_hash'])
 ck('pet_transfer_'+key,matches_transfer_record(a.hex(),b.hex()) and ofs==([96,97,98,99]if key=='1:5'else []))
 ignore={'generation','record_hex','raw_hash','origin'};ck('pet_decoded_'+key,{k:v for k,v in p.items()if k not in ignore}=={k:v for k,v in q.items()if k not in ignore})
 pets.append(dict(key=key,resource=p['resource'],vitals_before=p['stats'][10:14],vitals_after=q['stats'][10:14],generation_before=p['generation'],generation_after=q['generation'],different_offsets=ofs,before96_99=a[96:100].hex(),after96_99=b[96:100].hex(),same92_95=a[92:96]==b[92:96],before_sha256=hashlib.sha256(a).hexdigest(),after_sha256=hashlib.sha256(b).hexdigest()))
for key,p in before['world']['pets'].items():
 if key!='0:0':ck('non_source_same_entry_'+key,p==after['world']['pets'][key])
ck('mp_chain',fresh['world']['pets']['0:0']['stats'][10:14]==[610,55,610,65]and before['world']['pets']['0:0']['stats'][10:14]==after['world']['pets']['1:5']['stats'][10:14]==recovered['world']['pets']['1:5']['stats'][10:14]==[610,58,610,65])
ck('no_self_replay',all(z['data'][:2]not in('99','45')for z in unique)and not any(q['path']in('/api/skill/pet-positive','/api/pets/summon')for q in c2['requests']))
tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines());sources={};mismatch=[]
for p,h in r['source_sha256'].items():
 if p in tracked:data=subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT);origin='historical_execution_commit'
 else:data=(ROOT/p).read_bytes();origin='retained_source'
 valid=hashlib.sha256(data).hexdigest()==h;sources[p]=dict(sha256=h,verified_by=origin,matches=valid)
 if not valid:mismatch.append(p)
ck('554_sources_match',not mismatch)
ck('loaded_backend_205_match',all((r['source_sha256'][p]if p in r['source_sha256']else sha(ROOT/p))==h for p,h in runtime['source_sha256'].items()))
audit=dict(status='verified_recall_recovery_and_separate_normal_cleanup',original_failed_report_preserved=True,original_whole_flow_passed=False,checks=checks,sha256={p:sha(ROOT/p)for p in P},execution_commit=r['source_commit'],loaded_backend_commit=runtime['source_commit'],requests={'original_paths':paths,'cleanup01_new_POSTs':0,'cleanup02_new_POSTs':['/api/logout'],'total_recall':1,'total_resync':1,'total_cast':0,'total_summon':0,'total_logout':1},raw={'lines':len(rows),'unique_records':len(unique),'duplicates':duplicates,'opcode_counts_by_epoch':ops,'main_filtered_window_rows':len(window),'main_extra_tail':[],'window_bounds_ms':[lo,hi],'pre66_BC_765':next(z for z in unique if z['epoch']==765 and z['data'].startswith('bc')),'note':'Initial BC before66 is retained but not seeded into new lifecycle; 46 duplicated per entry.'},snapshot_prefixes=snapshot_prefixes,recall={'receipt':r['recall_proof']['receipt'],'independent_result':result,'wire_order':['BC','53','8E','67']},recovery={'proof':proof,'metadata_bounds':bounds,'metadata_allowlist_rows':25,'single_manager_result':1,'extra_auth_used':False,'map':'057'},assets={'protected':pd,'pet_cross_entry':pets,'owner':recovered['world']['player'],'inventory':recovered['world']['inventory'],'skills':recovered['world']['skills'],'skill_points':recovered['world']['skill_points'],'quests':recovered['world']['quests'],'mp_sequence':[55,58,58],'full_raw_equal_selected':False,'selected_116B_plus_address_and92_95_preserved':True},cleanup={'first_report_status':c1['status'],'first_failure_external_log':'Page.expect_response timeout45000ms; zero logout dispatched','second_report_status':c2['status'],'misleading_inherited_actual_outcome':c2['actual_outcome'],'interpretation':'recall_not_attempted is cleanup constructor default; original recall remains confirmed and cleanup added no gameplay','terminal_close':c2['terminal_state']['transport']['last_close'],'offline_epoch':767,'retry':1,'lease_status':released['status']},source_count=554,source_mismatches=mismatch,limitations=['Original failed resync flow and cleanup01 report are not rewritten passed.','Recovery entry observes recalled selected MP58; does not settle general active HP/MP persistence debt or promise next login values.','No new skill/effect/save/SQL success claimed.','Only local preserved artifacts and bounded gameplay RX read; no live process or network verification.'])
(OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n');(OUT/'source-verification.json').write_text(json.dumps(sources,indent=2)+'\n');print(json.dumps({'status':audit['status'],'checks':len(checks),'selected_raw_offsets':[96,97,98,99],'source_mismatches':mismatch,'cleanup01_POSTs':0,'cleanup02_logout':1},indent=2))
