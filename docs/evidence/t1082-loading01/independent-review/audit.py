import sys,json,hashlib,collections,subprocess,datetime as dt
from pathlib import Path
from copy import deepcopy
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1084-loading-review')
sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from entry import map_entry,entity_entry
from gameplay import inventory_entry
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from skills import skill_list,skill_points
from quest_state import parse_quest_snapshot
from pet_synthesis_technique import parse_synthesis_techniques
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads((ROOT/p).read_text())
def diff(a,b,p=''):
 if type(a)!=type(b):return [dict(path=p,before=a,after=b)]
 if isinstance(a,dict):return [dict(path=p+'/'+k,missing=True) for k in sorted(a.keys()^b.keys())]+sum([diff(a[k],b[k],p+'/'+k) for k in sorted(a.keys()&b.keys())],[])
 if isinstance(a,list):return [dict(path=p,before=a,after=b)] if len(a)!=len(b) else sum([diff(v,w,p+'/'+str(i)) for i,(v,w) in enumerate(zip(a,b))],[])
 return [] if a==b else [dict(path=p,before=a,after=b)]
paths=['var/t1082-loading01/report.json','var/t1082-loading01/packets.ndjson','var/t1082-loading01/offline-after.json','var/t1082-lease01.json','var/t1082-lease01-active.json','var/t1082-runtime01.json','var/t1082-deployment01.json','var/t1064-loading01/report.json','var/t1064-loading01/packets.ndjson','var/t1064-loading01/root-audit.json']
report=read(paths[0]);offline=read(paths[2]);lease=read(paths[3]);active=read(paths[4]);runtime=read(paths[5]);deployment=read(paths[6]);old=read(paths[7])
steps={v['step']:v['state'] for v in report['steps']};older={v['step']:v['state'] for v in old['steps']};s=steps['final_assets'];fresh=steps['fresh_entry'];w=s['world'];prior=older['final_assets']['world']
checks={}
def check(name,value):
 checks[name]=bool(value)
 assert value,name
check('report_scope',report['actual_game_server'] is True and report['synthetic_events'] is False and report['character_slot']==2)
check('exact_three_requests',report['requests']==[{'path':'/api/login','body':{'select_character':True},'http_status':200},{'path':'/api/characters/select','body':{'epoch':761,'selection_id':3,'slot':2,'name':'1707120702'},'http_status':200},{'path':'/api/logout','body':{},'http_status':200}])
check('entry_epoch_and_identity',s['epoch']==fresh['epoch']==761 and s['retry']==0 and w['map']=='057' and w['player']['name']=='1707120702' and w['player']['cell']==[88,113])
check('source_ref_links',report['source_sha256']==runtime['driver_source_sha256'] and report['source_commit']==runtime['source_commit']==deployment['source_commit']=='3d248031451cb23961bdf6e0ef7cb682a29fd9c3')
check('hash_chain',report['root_runtime_sha256']==active['runtime_sha256']==lease['runtime_sha256']==sha(ROOT/paths[5]) and report['root_lease_sha256']==sha(ROOT/paths[4]) and runtime['deployment_sha256']==sha(ROOT/paths[6]) and lease['report_sha256']==sha(ROOT/paths[0]) and lease['offline_after_sha256']==sha(ROOT/paths[2]))
check('lease_identity_release',lease['status']=='released' and active['status']=='active' and lease['owner']=='root' and lease['slot']==2 and lease['character']=='1707120702' and lease['offline_epoch']==762 and lease['before_offline_epoch']==runtime['offline_state']['epoch']==steps['login_gateway']['epoch']==760 and lease['gateway_pid']==runtime['gateway_pid']==deployment['gateway_pid']==report['gateway_pid_attested'])
check('lease_close_predecessor',lease['before_last_close']==runtime['offline_state']['transport']['last_close']==steps['login_gateway']['transport']['last_close'])
check('script_refs',report['root_script_sha256']==active['script_sha256']==sha(ROOT/'var/t1060_root_runner_before_t1068.py') and report['observer_sha256']==runtime['observer_sha256']==active['observer_sha256']==sha(ROOT/'var/t1082_observe_slot2.py'))
check('release_within_lease',dt.datetime.fromisoformat(lease['issued_at_utc'])<=dt.datetime.fromisoformat(lease['released_at_utc'])<dt.datetime.fromisoformat(lease['expires_at_utc']))
check('deployment_runtime_sources',all(runtime[k]==deployment[k] for k in ['source_commit','source_sha256','manifest_sha256','assets','gateway_pid','gateway_lstart','ssh_pid','ssh_lstart','http_sha256']))
for label,end in [('terminal',report['terminal_state']),('independent_offline',offline)]:
 check(label+'_normal_close',end['epoch']==762 and end['retry']==0 and end['phase']=='offline' and end['world'] is None and end['pending'] is None and end['latest']==[] and not end['ready'] and not end['connected'] and end['transport']['zone_connections']==0 and end['transport']['handoffs']==[] and end['transport']['last_close']=={'epoch':761,'complete':True,'roles':['login','manager','zone']})
check('success_flags',report['status']=='observed_normal_entry_and_close' and report['ended_offline'] and report['normal_close_verified'] and report['source_hashes_stable'] and report['zero_business_intents'] and not report['errors'])
rows=list(map(json.loads,(ROOT/paths[1]).read_text().splitlines()));check('raw_hash',sha(ROOT/paths[1])==report['raw_sha256'])
unique=[];seen=set();duplicates=[]
for i,r in enumerate(rows):
 key=(r['epoch'],r['received_ms'],r['data'])
 if key in seen:duplicates.append({'line_1based':i+1,'epoch':r['epoch'],'received_ms':r['received_ms'],'opcode':r['data'][:2],'data':r['data']})
 else:unique.append(r);seen.add(key)
check('capture_count',len(rows)==25 and len(unique)==24 and len(duplicates)==1 and duplicates[0]['opcode']=='46')
check('capture_epoch_order',all(r['epoch']==761 for r in rows) and all(a['received_ms']<=b['received_ms'] for a,b in zip(rows,rows[1:])))
ops=collections.Counter(r['data'][:2] for r in unique);check('captured_opcode_set',ops=={'66':1,'43':1,'67':6,'68':1,'4a':1,'46':1,'44':1,'6a':12})
for op,count in ops.items():check('counter_'+op,s['packet_counts'].get('zone:receive:'+str(int(op,16)))==count)
check('zero_business_wire_writes',{k:v for k,v in s['packet_counts'].items() if k.startswith('zone:send:') and v}=={'zone:send:100':1,'zone:send:105':1})
check('single_zone',s['transport']['zone_connections']==1 and s['transport']['handoffs']==[] and s['transport']['zone_port']==20167)
packet=lambda op:bytes.fromhex(next(r['data'] for r in unique if r['data'].startswith(op)))
entryrow=next(r for r in unique if r['data'].startswith('66'));entry=map_entry(packet('66'),entryrow['received_ms']);owner=entry['player'];owner.update(hp=owner['stats'][10],max_hp=owner['stats'][12]);check('owner_raw66',owner==w['player']==fresh['world']['player'])
life=PetLifecycle(761)
for seq,r in enumerate(unique,1):
 if r['data'].startswith('67'):life.apply(bytes.fromhex(r['data']),761,seq)
check('six_raw67_full_projection',_rows(life.snapshot()['records'])==w['pets']==fresh['world']['pets'] and len(w['pets'])==6 and all(k.startswith('1:') for k in w['pets']))
check('inventory_raw68',inventory_entry(packet('68'))==w['inventory']==fresh['world']['inventory'])
check('skills_raw4a',skill_list(packet('4a'))==w['skills']==fresh['world']['skills'])
check('points_raw46',skill_points(packet('46'))==w['skill_points']==fresh['world']['skill_points']==8)
check('quests_raw43',parse_quest_snapshot(packet('43'))==w['quests']==fresh['world']['quests']=={'1':2,'2':2})
check('techniques_raw44',parse_synthesis_techniques(packet('44'))==w['synthesis_techniques']==fresh['world']['synthesis_techniques'])
for op in ['68','44']:check('section_'+op,w['initial_sections']['0x'+op]=={'bytes':len(packet(op))-1,'payload_hex':packet(op)[1:].hex()})
for r in unique:
 if r['data'].startswith('6a'):
  e=entity_entry(bytes.fromhex(r['data']));actual=w['entities'][e['key']];check('entity_'+e['key'],all(actual[k]==v for k,v in e.items()))
assetkeys=['player','pets','inventory','skills','skill_points','quests','synthesis_techniques','initial_sections']
assetdiff=sum([diff(prior[k],w[k],'/'+k) for k in assetkeys],[]);entrydiff=sum([diff(fresh['world'][k],w[k],'/'+k) for k in assetkeys],[])
check('all_decoded_assets_vs742',not assetdiff);check('within_loading_assets_exact',not entrydiff)
pets=[]
for key,p in w['pets'].items():
 a=bytes.fromhex(prior['pets'][key]['origin']['record_hex']);b=bytes.fromhex(p['origin']['record_hex']);ofs=[i for i,(v,z) in enumerate(zip(a,b)) if v!=z]
 check('raw120_'+key,len(a)==len(b)==120 and not ofs and hashlib.sha256(b).hexdigest()==p['origin']['raw_hash'])
 pets.append(dict(key=key,resource=p['resource'],level=p['level'],variant=p['variant'],vitals=p['stats'][10:14],raw_sha256=hashlib.sha256(b).hexdigest(),different_offsets=ofs,bytes96_99_before=a[96:100].hex(),bytes96_99_after=b[96:100].hex(),record92_95=b[92:96].hex()))
source={};mismatch=[];commit=report['source_commit']
tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',commit],cwd=ROOT,text=True).splitlines())
for p,h in report['source_sha256'].items():
 if p in tracked:
  data=subprocess.check_output(['git','show',commit+':'+p],cwd=ROOT);kind='historical_commit'
 else:data=(ROOT/p).read_bytes();kind='retained_local_source'
 ok=hashlib.sha256(data).hexdigest()==h
 source[p]={'sha256':h,'verified_by':kind,'matches':ok}
 if not ok:mismatch.append(p)
check('historical_source_536',len(source)==536 and not mismatch)
# The raw sink is selective: auth65 and passive CE are counted but not included.
zone_rx=sum(v for k,v in s['packet_counts'].items() if k.startswith('zone:receive:'))
tail=[{'opcode':r['data'][:2],'received_ms':r['received_ms']} for r in unique if r['received_ms']>s['bridge_ms']]
check('no_captured_tail_after_final',not tail)
audit={'status':'verified_loading_only','checks':checks,'source_commit':commit,'sha256':{p:sha(ROOT/p) for p in paths},'requests':report['requests'],'entry':{'before_epoch':760,'online_epoch':761,'offline_epoch':762,'map':w['map'],'cell':w['player']['cell'],'owner':w['player'],'transport':s['transport']},'raw':{'capture_lines':len(rows),'unique_captured_receive_records':len(unique),'zone_receive_count':zone_rx,'duplicates':duplicates,'unique_opcode_counts':dict(ops),'uncaptured_zone_opcodes':{'0x65':s['packet_counts']['zone:receive:101'],'0xce':s['packet_counts']['zone:receive:206']},'tail_after_final':tail,'last_captured_received_ms':unique[-1]['received_ms'],'final_bridge_ms':s['bridge_ms']},'assets':{'prior_epoch':742,'decoded_differences':assetdiff,'within_loading_differences':entrydiff,'pet_raw_comparison':pets,'inventory':w['inventory'],'skills':w['skills'],'skill_points':8,'quests':w['quests'],'synthesis_techniques':w['synthesis_techniques'],'world_nonasset_differences':diff(prior,w)},'sources':{'count':len(source),'mismatches':mismatch,'evidence':'Historical commit bytes for tracked files; retained bytes for original untracked wrapper/deployment sources. Does not treat subsequent driver integration as runtime drift.'},'boundaries':['25 capture lines are 24 unique captured RX; duplicated SP46 is double recording, not second receive.','No use of 96..99 exception: all six 120B records are exactly equal across742/761.','Only loading and normal close observed; no summon/self18/recall, task write, SQL or save acknowledgement.','Actual process identity is attested by root artifacts; this audit performs no live process or HTTP check.']}
(OUT/'source-verification.json').write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n');(OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':audit['status'],'checks':len(checks),'source_count':len(source),'capture_lines':len(rows),'unique_captured_rx':len(unique),'zone_rx':zone_rx,'asset_differences':len(assetdiff),'pet_raw_changes':0},indent=2))
