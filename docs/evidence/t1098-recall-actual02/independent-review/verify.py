"""Finite offline review against execution git blobs and frozen untracked inputs."""
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
import sys,json,hashlib,collections,importlib.util
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent;SRC=OUT/'source';sys.dont_write_bytecode=True
sys.path[:0]=[str(SRC/'tests/browser'),str(SRC/'gateway')]
import test_pet_target_live as d
import test_quest2_return_submit_live as recovery
from entry import map_entry
from gameplay import inventory_entry
from skills import skill_list,skill_points
from quest_state import parse_quest_snapshot
from pet_synthesis_technique import parse_synthesis_techniques
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
p=ROOT/'var/t1090-pet18-other-actual02';r=read(p/'report.json');rows=[json.loads(z) for z in (p/'packets.ndjson').read_text().splitlines()]
runtime=read(ROOT/'var/t1098-runtime01.json');lease=read(ROOT/'var/t1098-lease01-active.json');released=read(ROOT/'var/t1098-lease01.json');offline=read(ROOT/'var/t1098-offline-after.json')
assert r['status']=='observed_recall_and_recovery_observed_requires_root_review' and not r['errors'] and not r.get('failure') and not r.get('cleanup_error')
assert len(rows)==60 and {q['epoch'] for q in rows}=={771,772} and sha(p/'packets.ndjson')==r['raw_sha256']
assert len(r['source_sha256'])==556 and r['source_sha256']==runtime['driver_source_sha256']
assert sha(ROOT/'var/t1098-runtime01.json')==r['root_runtime_sha256']==lease['runtime_sha256']
assert sha(ROOT/'var/t1098-lease01-active.json')==r['root_lease_sha256']
for field,key,path in [('root_script_sha256','script_sha256','var/t1060_root_runner_before_t1068.py'),('root_wrapper_sha256','wrapper_sha256','var/t1084_self_cast_root.py'),('continuation_sha256','continuation_sha256','var/t1098_recall_continuation.py')]:assert r[field]==lease[key]==sha(SRC/path)
assert runtime['metadata_sha256']==lease['metadata_sha256']==sha(SRC/'var/t1091_metadata.py') and r['metadata_max_bytes']==lease['metadata_max_bytes']==16777216
assert released['status']=='released' and released['report_sha256']==sha(p/'report.json') and released['offline_after_sha256']==sha(ROOT/'var/t1098-offline-after.json')
for k,v in lease.items():
 if k!='status':assert released[k]==v
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/recall','/api/resync','/api/logout'] and all(q['http_status']==200 for q in r['requests'])
assert r['limits']==dict(max_seconds=600,business_seconds=480,revive=0,summon=0,cast18=0,recall=1,resync=1,move=0,combat=0)
steps={q['step']:q['state'] for q in r['steps']};online=[q for q in r['steps'] if q['state']['phase']=='online'];x=SimpleNamespace(report={},save=lambda:None)
snapshot_checks=[]
for q in online:
 s=q['state'];life=d.preparation_lifecycle(s,rows);prefix=d.snapshot_rx_prefix(s,rows)
 d.positive_other_scope(s)
 # Independently decode all captured complete economic/identity snapshots.
 e=next(z for z in prefix if z['data'].startswith('66'));entry=map_entry(bytes.fromhex(e['data']),e['received_ms'])
 assert entry['map']==s['world']['map']
 for k,v in entry['player'].items():assert s['world']['player'][k]==v,(q['step'],'owner',k)
 for opcode,decoder,key in [('68',inventory_entry,'inventory'),('4a',skill_list,'skills'),('46',skill_points,'skill_points'),('43',parse_quest_snapshot,'quests'),('44',parse_synthesis_techniques,'synthesis_techniques')]:
  frame=[z for z in prefix if z['data'].startswith(opcode)][-1];assert decoder(bytes.fromhex(frame['data']))==s['world'][key],(q['step'],key)
 raw44=next(bytes.fromhex(z['data']) for z in prefix if z['data'].startswith('44'))
 assert s['world']['initial_sections']['0x44']==dict(bytes=len(raw44)-1,payload_hex=raw44[1:].hex())
 snapshot_checks.append(dict(step=q['step'],epoch=s['epoch'],clock=s['bridge_ms'],pet_revision=life.snapshot()['revision'],pet_sha256=d.positive_digest(s['world']['pets']),raw_prefix_count=len(prefix)))
print('PASS',len(rows),'packets;',len(online),'online snapshots original full pet reducers +66/68/4A/46/43/44 decoded')
before=steps['before_recall'];after=steps['recall_result'];request=r['requests'][2];body=request['body'];assert body['active_slot']==0 and body['epoch']==771 and body['expected_source']==before['world']['pets']['0:0']
proof=d.positive_lifecycle(before,after,body,body['request_id'],d.preparation_lifecycle(before,rows),rows,summon=False)
assert proof==r['recall_proof'];assert [z['data'][:2] for z in proof['raw']]==['bc','53','8e','67'];assert proof['receipt']['pocket_slot']==5
assert d.writes(before)=={'zone:send:100':1,'zone:send:105':1}
assert d.writes(after)=={'zone:send:100':1,'zone:send:105':1,'zone:send:140':1}
assert d.writes(steps['recovered'])=={'zone:send:100':1,'zone:send:105':1}
base_report=read(ROOT/r['baseline_report']);base_proof=read(ROOT/r['baseline_proof']);base=next(q['state'] for q in base_report['steps'] if q['step']==base_proof['baseline_step'])
assert sha(ROOT/r['baseline_report'])==r['baseline_sha256']==base_proof['report_sha256'] and sha(ROOT/r['baseline_proof'])==r['baseline_proof_sha256']
assert base_report['status']=='failed' and base_report['actual_outcome']=='result_observed'
assert d.positive_digest(base)==lease['baseline_state_sha256']==base_proof['baseline_state_sha256']
d.positive_compare(x,base,steps['fresh_entry'],'fresh',before_key='0:0',after_key='0:0',self_pet=True,allow_cross_entry_packet_fields=True)
for a,b in zip(online,online[1:]):
 if (a['step'],b['step'])==('before_recall','recall_result'):d.positive_other_compare(x,a['state'],b['state'],'adjacent_'+b['step'],lifecycle=proof)
 else:d.positive_other_compare(x,a['state'],b['state'],'adjacent_'+b['step'])
assert all(not v['protected_differences'] for v in x.report['positive_asset_observations'].values())
assert base['world']['pets']['0:0']['stats'][10:14]==[610,51,610,65]
assert steps['fresh_entry']['world']['pets']['0:0']['stats'][10:14]==[610,54,610,65]
assert before['world']['pets']['0:0']['stats'][10:14]==after['world']['pets']['1:5']['stats'][10:14]==steps['recovered']['world']['pets']['1:5']['stats'][10:14]==[610,65,610,65]
# Every BD0 decoded in receive order, including natural timer before the first fresh snapshot.
mp_updates=[dict(epoch=q['epoch'],received_ms=q['received_ms'],value=int.from_bytes(bytes.fromhex(q['data'])[3:5],'little')) for q in rows if q['data'].startswith('bd000b')]
assert [q['value'] for q in mp_updates]==[54,57,60,63,65]
entry67=next(q for q in rows if q['epoch']==771 and q['data'].startswith('670000'))
entry_mp=int.from_bytes(bytes.fromhex(entry67['data'])[85:87],'little')
assert entry_mp==base['world']['pets']['0:0']['stats'][11]==51 and entry67['received_ms']<mp_updates[0]['received_ms']<steps['fresh_entry']['bridge_ms']
for key in ('recall_ui_after_choice','recall_ui_before_arm'):
 u=r[key];assert u['ready'] and u['validSelection'] and not u['disabled'] and not u['gate'] and not u['sending'] and not u['flight'] and u['pending']==0
 assert u['epoch']==771 and u['active']==0 and u['pocket']==5 and u['kind']=='pet_recall' and u['source']==body['expected_source']==u['current']
u=r['recall_ui_before_choice'];assert not u['validSelection'] and u['disabled'] and u['source'] is None and not u['gate'] and not u['flight'] and not u['sending']
assert 0<(steps['recall_mp_settled']['bridge_ms']-steps['fresh_entry']['bridge_ms'])/1000<40
print('PASS single BC/53/8E/67 recall0->5, zero summon/cast/move, complete adjacent assets, MP54/57/60/63/65, actual UI enabled')
# Bounded read of recorded metadata only; retain no packet payloads or credentials.
journal=ROOT/'var/standalone-events.ndjson';offset=r['authentication_journal_offset'];size=journal.stat().st_size;assert 0<=size-offset<=16*1024*1024
with journal.open('rb') as f:f.seek(offset);data=f.read(size-offset)
metadata=[]
allowed=('id','type','epoch','bridge_ms','phase','retry','reason','attempt','stage','shape','result','direction','role','opcode','bytes','selection')
for line in data[:data.rfind(b'\n')+1].splitlines():
 q=json.loads(line)
 if q['id']>r['terminal_state']['last_event_id']:break
 if q['type'] in ('phase','protocol','login_status','character_selection'):
  assert q['bridge_ms']<=r['terminal_state']['bridge_ms'];metadata.append({k:q[k] for k in allowed if k in q})
(OUT/'metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
spec=importlib.util.spec_from_file_location('frozen_auth',SRC/'docs/evidence/t1033-subset-actual03/execution-script.py');auth=importlib.util.module_from_spec(spec);spec.loader.exec_module(auth)
a=steps['login_roster'];authrows=[q for q in r['authentication_boundaries'][0]['events'] if q['id']<=a['last_event_id']]
initial_auth=auth.auth_boundary(runtime['offline_state'],a,[r['requests'][0]],authrows)
assert initial_auth['context']==r['authentication_boundaries'][0]['context'] and initial_auth['selection_id']==4 and not initial_auth['cleanup_only']
origin=dict(epoch=771,complete=True,roles=['login','manager','zone']);s=steps['recovered'];events=[q for q in metadata if after['last_event_id']<q['id']<=s['last_event_id']]
recovery_proof=recovery.auth_progress(s,events,{},start_epoch=772,start_retry=1,origin_close=origin,expected_map='057',expected_character=d.CHARACTER)
assert recovery_proof==r['root_boundaries'][0]['proof'] and recovery_proof['accepted'] and not recovery_proof['extra_used']
for s in (r['terminal_state'],offline):
 assert s['mode']=='standalone' and s['phase']=='offline' and s['epoch']==773 and not s['ready'] and not s['connected'] and s['world'] is None and s['pending'] is None
 assert s['transport']['last_close']==dict(epoch=772,complete=True,roles=['login','manager','zone']) and s['transport']['zone_connections']==0
assert r['ended_offline'] and r['normal_close_verified'] and released['source_files_verified']==556
print('PASS original auth boundary, recorded metadata auth_progress771->772, exact logout773/complete772 close/released')
wire_records=[]
for a,b,ak,bk,label in [(base,steps['fresh_entry'],'0:0','0:0','baseline_to_fresh'),(before,after,'0:0','1:5','recall'),(after,steps['recovered'],'1:5','1:5','recovery')]:
 for key,pet in a['world']['pets'].items():
  target=bk if key==ak else key;now=b['world']['pets'][target];raw=d.origin_bytes(pet);wire=d.origin_bytes(now)
  wire_records.append(dict(boundary=label,before_key=key,after_key=target,before=raw.hex(),after=wire.hex(),before_sha256=hashlib.sha256(raw).hexdigest(),after_sha256=hashlib.sha256(wire).hexdigest(),offsets=[i for i,(u,v) in enumerate(zip(raw,wire)) if u!=v],before_vitals=pet['stats'][10:14],after_vitals=now['stats'][10:14]))
result=dict(status='verified_finite_remaining_recall_recovery_and_close',source_audit=read(OUT/'source-audit.json'),original_partial_status=base_report['status'],current_status=r['status'],packet_count=len(rows),snapshot_checks=snapshot_checks,recall_proof=proof,mp_updates=mp_updates,entry_raw_caster_mp=dict(epoch=771,value=entry_mp,received_ms=entry67['received_ms'],fresh_snapshot_mp=54,interpretation='Actual new67 MP51 then observed BD54 before fresh snapshot; selected observation only, no general persistence repair'),asset_audits=x.report['positive_asset_observations'],pet_wire_boundaries=wire_records,initial_auth=initial_auth,recovery_auth=recovery_proof,metadata_bounds=dict(offset=offset,read_bytes=len(data),cap=16*1024*1024,metadata_rows=len(metadata)),normal_close=offline['transport']['last_close'],release_status=released['status'],limitations=['Original partial other actual01 remains failed; completed business is not repeated.','Fresh current54 vs prior51 is recorded, not proof of general active HP/MP persistence.','This selected pocket65 is observed again after recovery772; no full-save, effect, or general persistence repair claim.','New UI readouts prove this continuation selection was valid/enabled; previous timeout DOM cause remains unproven.'])
result['source_audit'].pop('checks')
(OUT/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
inputs=[p/'report.json',p/'packets.ndjson',ROOT/'var/t1098-runtime01.json',ROOT/'var/t1098-lease01-active.json',ROOT/'var/t1098-lease01.json',ROOT/'var/t1098-execution01.log',ROOT/'var/t1098-offline-after.json',ROOT/r['baseline_report'],ROOT/r['baseline_proof']]
(OUT/'input-sha256.json').write_text(json.dumps({str(f.relative_to(ROOT)):sha(f) for f in inputs},indent=2)+'\n')
