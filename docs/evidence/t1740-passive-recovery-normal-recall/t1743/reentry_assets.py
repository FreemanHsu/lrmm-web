"""Fixed actual952 normal recall-complete -> future023 strict six-pocket bridge.
No authentication/transport. Historical948 second settlement remains unaccepted.
"""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import hashlib,importlib.util,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
PINS=json.loads((Path(__file__).parent/'pins.json').read_text())
CASE='var/t1740-growth01'
OPAQUE_EVIDENCE=tuple(p for p in PINS if p.endswith('/execution-sources.tar.gz'))
EXTRA=('var/t1743/reentry_assets.py','var/t1743/pins.json',*tuple(p for p in PINS if p not in OPAQUE_EVIDENCE))
def require(v,message):
 if not v:raise AssertionError(message)
def file_sha(p):
 h=hashlib.sha256()
 with (ROOT/p).open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def fixed_bytes(p):
 require(file_sha(p)==PINS[p],'Fixed952 source changed: '+p);return (ROOT/p).read_bytes()
def fixed(p):return json.loads(fixed_bytes(p))
def private(name,path):
 require(file_sha(path)==PINS[path],'Frozen pure dependency '+path)
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
base=private('_t1743_private_six_pocket','var/t1682/reentry_assets.py')
c,route=base.c,base.route
equal,origin_bytes=base.equal,base.origin_bytes

def entry(state,rows):
 proof=base.entry(state,rows)
 p=state['world']['player'];pet=state['world']['pets']['1:1']
 require(p['cell']==[177,140] and p['level']==20 and p['experience']=='75039' and p['gold']==10925871 and p['stats'][10:14]==[73,15,73,15] and state['world']['skill_points']==3,'Fixed952 full owner')
 require(pet['level']==21 and pet['experience']=='82869' and pet['stats'][10:14]==[121,60,196,60],'Strict returned208 initial/current121/60 and actual XP')
 return proof

def load_reference():
 """Pinned root acceptance of passive full assets/motion; local recall/entry/tail replay."""
 for p,h in PINS.items():require(file_sha(p)==h,'Pinned952 evidence/source '+p)
 r=fixed(CASE+'/report.json');audit=fixed('var/t1740/root-audit.json');lease=fixed('var/t1740-lease01.json');replayed=fixed('var/t1740/root-replay/replayed.json')
 require(r['status']==audit['original_status']=='observed_requires_root_review' and not r.get('failure') and not r['errors'],'Preserve actual successful observation requiring root review')
 require(r['actual_game_server']is True and r['synthetic_events']is False,'Actual original only')
 require(audit['status']=='root_actual952_passive_recovery_and_normal_recall_verified' and all(audit[k]is True for k in('full_assets_verified','full_motion_verified','normal_recall_performed','complete_six_pockets','prior950_saved_fields_verified')),'Pinned root passive/recalled assets and motion acceptance')
 require(audit['source_count']==len(r['source_sha256'])==642 and audit['source_archive_sha256']==PINS[CASE+'/execution-sources.tar.gz'] and audit['report_sha256']==lease['report_sha256']==PINS[CASE+'/report.json'] and audit['raw_sha256']==lease['raw_sha256']==r['raw_sha256']==PINS[CASE+'/packets.ndjson'],'Original report/raw/642-source archive binding')
 require(lease['status']=='released' and lease['offline_epoch']==audit['offline_epoch']==953 and lease['normal_close_verified']is True and lease['root_audit_sha256']==PINS['var/t1740/root-audit.json'],'Actual released953/close952')
 require(audit['root_growth_proofs']==len(replayed['checks'])==len(r['root_growth_checks'])==7 and equal(replayed['checks'],r['root_growth_checks']) and audit['prewrite_proofs']==len(r['business_prewrite_checks'])==2 and len(replayed['registration'])==1 and replayed['registration'][0]['phase']=='recall','Actual complete recall-only root proofs, no invented combat cycle')
 require(audit['passive_observations']==len(r['passive_recovery_observations'])==21 and audit['strict_initial_HP']==77 and audit['strict_initial_MP']==19 and audit['passive_ready_HP']==119 and audit['passive_ready_MP']==60,'Accepted genuine passive prefix, not synthetic healing')
 require(audit['opaque_count']==len(r['opaque_evidence_sha256'])==9 and equal(r['opaque_evidence_sha256'],{p:PINS[p]for p in OPAQUE_EVIDENCE if p!=CASE+'/execution-sources.tar.gz'}),'Opaque archives externally SHA-bound, never nested or imported')
 for p in PINS:
  if p.startswith(('tests/browser/','gateway/')):require(r['source_sha256'].get(p)==PINS[p],'Direct pure comparator equals actual execution bytes '+p)
 requests=r['requests'];require([q['path']for q in requests]==['/api/login','/api/characters/select','/api/pets/recall','/api/logout'] and all(type(q['http_status'])is int and q['http_status']==200 for q in requests),'Exactly four actual HTTP200, one recall only')
 require(equal(requests[1]['body'],dict(epoch=952,selection_id=21,slot=2,name='1707120702')) and requests[-1]['body']=={},'Actual selected952 and normal logout')
 rows=[json.loads(v)for v in fixed_bytes(CASE+'/packets.ndjson').splitlines()if v.strip()]
 require(len(rows)==audit['raw_count']==252 and {v['epoch']for v in rows}=={952},'Full actual252 RX')
 last=base.one_state(r,'growth_before_close');fresh=base.one_state(r,'fresh_entry')
 require(len(r['growth_cycles'])==1,'Only one actual recall segment')
 cycle=r['growth_cycles'][0]
 require(cycle['status']=='business_segment_observed' and cycle['recall_only']is True and cycle['prepared_active']is True and cycle['attack_count']==cycle['explicit_moves']==cycle['resync_count']==0 and not cycle.get('summon') and not cycle.get('attack'),'Actual recall-only, never combat')
 require(len(r['dispatch_business'])==1 and r['dispatch_business'][0]['kind']=='recall','Only one actual recall dispatch')
 before=deepcopy(r['dispatch_business'][0]['before']);body=requests[2]['body']
 require(equal(r['dispatch_business'][0]['body'],body) and equal(body,cycle['recall']['body']) and equal(body['expected_source'],before['world']['pets']['0:0']),'Real recall dispatch full source')
 life=base.preparation_lifecycle(last,rows)
 recall=base.positive_lifecycle(before,last,body,body['request_id'],base.preparation_lifecycle(before,rows),rows,summon=False,pocket_slot=1,active_slot=0)
 require(recall['receipt']['status']=='confirmed' and set(last['world']['pets'])=={'1:'+str(i)for i in range(6)},'Actual full53/8E/new67 confirmed six pockets')
 from pet_control import parse_pet_control
 interval=[v for v in c.prefix(last,rows)if v['received_ms']>before['bridge_ms']]
 lifecycle=[bytes.fromhex(v['data'])for v in interval if v['data'][:2]in('bc','bd','53','8e','67')]
 require([b[0]for b in lifecycle]==[0xbc,0x53,0x8e,0x67],'Exact actual equalBC ->53 ->8E ->67 recall sequence')
 bc=parse_pet_control(lifecycle[0]);require(bc['active_slot']==0 and equal(list(bc['stats']),before['world']['pets']['0:0']['stats']) and bc['synergy']==before['world']['pets']['0:0']['synergy'],'Actual complete equal recallBC, no hidden vital change')
 for key,p in fresh['world']['pets'].items():
  if key!='0:0':require(equal(p,last['world']['pets'][key]),'Other five complete original pets unchanged')
 require(equal(base.full_assets(last['world']),base.full_assets(cycle['recall']['after']['world'])),'Recall result equals complete endpoint assets')
 pet=last['world']['pets']['1:1'];require(pet['resource']==208 and pet['variant']==0 and pet['level']==21 and pet['experience']=='82869' and pet['stats'][10:14]==[121,60,196,60] and pet['budget']==origin_bytes(pet)[61]==3 and lifecycle[-1]==b'\x67'+origin_bytes(pet),'Actual new67 directly121/60 XP82869 budget3')
 packets=[bytes.fromhex(v['data'])for v in c.logical_rows(c.prefix(last,rows))]
 def one(code):
  found=[b for b in packets if b[0]==code];require(len(found)==1,'Unique actual '+hex(code));return found[0]
 require(not any(b[0]in(0xb6,0xb8,0xbe,0x7b,0x7c,0x75,0x76,0x8f)for b in packets),'No new growth/gold/attack/move/summon evidence')
 owner=c.map_entry(one(0x66),0)['player'];owner.update(hp=owner['stats'][10],max_hp=owner['stats'][12])
 require(equal(owner,last['world']['player']) and owner['cell']==[177,140] and owner['experience']=='75039' and owner['gold']==10925871 and owner['stats'][10:14]==[73,15,73,15],'Full unchanged actual owner66 endpoint')
 require(equal(c.inventory_entry(one(0x68)),last['world']['inventory']) and len(last['world']['inventory']['pocket'])==18,'Original complete18 inventory/timers')
 for code,parse,key in((0x43,c.parse_quest_snapshot,'quests'),(0x44,c.parse_synthesis_techniques,'synthesis_techniques'),(0x4a,c.skill_list,'skills'),(0x46,c.skill_points,'skill_points')):require(equal(parse(one(code)),last['world'][key]),'Complete original '+key)
 require(last['world']['skill_points']==3 and last['world']['map']=='023' and len(last['latest'])==1 and last['latest'][0]['cell']==last['latest'][0]['target']==[177,140] and not last['world']['combat']['target'],'Actual unchanged owner location and no current combat')
 require(replayed['checks'][-1]['stage']=='complete' and replayed['checks'][-1]['proof']['full_assets_verified']is True,'Pinned complete endpoint proof')
 tail=[v for v in rows if v['received_ms']>last['bridge_ms']];require(tail==audit['tail']==[],'Actual empty tail only')
 counts=Counter(bytes.fromhex(v['data'])[0]for v in c.logical_rows(rows));t=r['terminal_state'];rx={int(k.split(':')[-1]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')}
 require(all(type(v)is int and v>=0 for v in t['packet_counts'].values()),'True nonnegative original counters')
 require({op:rx.get(op,0)-counts.get(op,0)for op in set(rx)|set(counts)if rx.get(op,0)!=counts.get(op,0)}=={0x65:1,0xce:1},'Complete RX closure with original metadata exceptions')
 require(equal(base.command_writes(t),{'zone:send:100':1,'zone:send:105':1,'zone:send:140':1}),'Exactly one recall, zero other business writes')
 require(t['epoch']==953 and t['phase']=='offline' and t['world']is None and t['connected']is False and t['ready']is False and t['latest']==[] and t['pending']is None and equal(t['transport'],dict(last_close=dict(epoch=952,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])),'Normal offline953 completeclose952')
 require(r['normal_close_verified']is True and r['ended_offline']is True and r['source_hashes_stable']is True and not r['root_action_required'],'Original normal cleanup')
 return dict(state=last,rows=rows,owner=owner,prior_pet_operation=deepcopy(last['world']['pet_operation']),prior_combat=deepcopy(last['world']['combat']),tail=tail,offline_epoch=953,online_interval={'start':r['clock_start']['utc'],'end':r['clock_end']['utc']},source_sha256=deepcopy(PINS),last75=None,recall_proof=recall,lifecycle_revision=life.snapshot()['revision'],persistence_verified=False,root_acceptance_verified=True,reference_validation='pinned_root952_passive_recall_plus_local_lifecycle_endpoint_emptytail',historical948_second_settlement_verified=False)

base.load_reference=load_reference

def compare_fresh(fresh,rows,*,current_start,current_fresh):
 require(type(fresh.get('epoch'))is int and fresh['epoch']>953,'Future only after actual953')
 entry(fresh,rows)
 proof=base.compare_fresh(fresh,rows,current_start=current_start,current_fresh=current_fresh)
 proof.update(prior_epoch=952,original_last75=None,owner_position_exception_used=False,reference_validation='actual952_passive_recall_root_accepted',previous_cached_cell=[177,140],expected_saved_cell=[177,140],historical948_second_settlement_verified=False)
 return proof
