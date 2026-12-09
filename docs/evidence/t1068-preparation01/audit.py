import json,sys,hashlib,copy,struct,datetime
from pathlib import Path
from collections import Counter
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1068-preparation01-review')
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import npc300_recall_preparation as f
from test_fireball_live import differences
from pet_control import parse_pet_control
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((ROOT/'var/t1068-preparation01/report.json').read_text());runtime=json.loads((ROOT/'var/t1068-preparation01-runtime.json').read_text());lease=json.loads((ROOT/'var/t1068-preparation01-lease-active.json').read_text())
rows=[json.loads(l) for l in (ROOT/'var/t1068-preparation01/packets.ndjson').read_text().splitlines()]
rec=r['recall_preparation'];initial=rec['initial'];obs=rec['observations'][-1];b,a=obs['before'],obs['after'];failed=r['steps'][-1]['state'];epoch=b['epoch']
prefix=[x for x in rows if x['epoch']==epoch and x['received_ms']<=b['bridge_ms']]
entry=f.entry_proof(prefix,b);life=f.preparation_lifecycle(b,prefix)
request=[q['body'] for q in r['requests'] if q['path']==f.PATH];assert len(request)==1;body=request[0]
assert body['expected_source']==b['world']['pets']['0:0'];tracker=f.PetRecall(body['request_id'],0,life)
raw=[x for x in rows if b['bridge_ms']<x['received_ms']<=a['bridge_ms']];assert raw==obs['raw'];result=None;states=[]
for row in f.preparation_frames(raw,epoch,b['world']['player']['entity_id']):
 packet=bytes.fromhex(row['data']);pre=copy.copy(life);seq=life.snapshot()['last_sequence']+1;life.apply(packet,epoch,seq);result=tracker.observe(packet,pre,life,epoch,seq)
 states.append(dict(opcode=hex(packet[0]),result=result,replay_sequence=seq,received_ms=row['received_ms']))
assert result=='confirmed';assert dict(tracker.public(),status=result)==a['world']['pet_operation'];assert f._rows(life.snapshot()['records'])==a['world']['pets'];assert life.snapshot()['revision']==a['world']['pet_roster_revision']
assert f.send_delta(b,a,0x8c)=={'zone:send:140':1}
assert f.full_assets(a['world'])==f.full_assets(failed['world'])
non_source=[k for k in b['world']['pets'] if k!='0:0'];assert len(non_source)==7
for key in non_source:assert b['world']['pets'][key]==a['world']['pets'][key]
old,new=b['world']['pets']['0:0'],a['world']['pets']['1:0']
full_b,full_a=f.full_assets(b['world']),f.full_assets(a['world']);full_b.pop('pets');full_a.pop('pets');assert full_b==full_a
original=bytes.fromhex(old['record_hex']);destination=bytes.fromhex(new['record_hex'])
raw_diffs=[dict(offset=i,before=x,after=y) for i,(x,y) in enumerate(zip(original,destination)) if x!=y]
raw_changes=differences(old,new)
tail=[q for q in rows if q['received_ms']>a['bridge_ms']];tail_evidence=[]
for row in f.preparation_frames(tail,epoch,b['world']['player']['entity_id']):
 packet=bytes.fromhex(row['data']);event=parse_pet_control(packet);pre=f._rows(life.snapshot()['records']);life.apply(packet,epoch,life.snapshot()['last_sequence']+1);post=f._rows(life.snapshot()['records']);tail_evidence.append(dict(raw=row,event=event,differences=differences(pre,post)))
final=f._rows(life.snapshot()['records']);assert len(final)==8 and set(final)==set(a['world']['pets'])
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select',f.PATH,'/api/logout']
assert rec['attempts']==[0] and not rec['receipts'];assert [q['stage'] for q in r['recall_root_boundaries']]==['fresh','confirm_before']
assert r['status']=='failed' and r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required'] and not r['errors']
t=r['terminal_state'];assert all(t[k]==v for k,v in dict(epoch=745,retry=0,mode='standalone',phase='offline',connected=False,ready=False,world=None,pending=None,latest=[]).items())
assert t['transport']['last_close']==dict(epoch=744,complete=True,roles=['login','manager','zone']);assert t['transport']['zone_connections']==0 and t['transport']['handoffs']==[]
assert runtime['offline_state']['epoch']==743 and lease['before_offline_epoch']==743
checks={}
for name,key in [('var/t1068-preparation01-runtime.json','root_runtime_sha256'),('var/t1068-preparation01-lease-active.json','root_lease_sha256'),('var/t1068-preparation01/packets.ndjson','raw_sha256'),('docs/evidence/t1068-root-review/t1060_root_runner.py','root_script_sha256')]:checks[name]=sha(ROOT/name);assert checks[name]==r[key]
assert runtime['driver_source_sha256']==r['source_sha256'];assert lease['runtime_sha256']==r['root_runtime_sha256'];assert lease['script_sha256']==r['root_script_sha256'];assert lease['source_commit']==runtime['source_commit']==r['source_commit']
source_fail=[p for p,h in r['source_sha256'].items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h];assert not source_fail
backend_fail=[p for p,h in runtime['source_sha256'].items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h];assert not backend_fail
for window in r['http_dispatch_windows']:
 assert lease['issued_at_utc']<=window['started_utc']<=window['ended_utc']<=lease['expires_at_utc']
assert lease['phase']=='preparation' and lease['slot']==0 and lease['character']=='arlen1707' and lease['max_recalls']==3
source_bc=[q for q in raw if q['data'].startswith('bc')];assert len(source_bc)==1
initial_source_raw=struct.unpack_from('<14H',original,62)
output=dict(original_report_status=r['status'],all_recalls_verified=False,sourceclamp_observed_unresolved=True,
 evidence_sha256=checks,report_sha256=sha(ROOT/'var/t1068-preparation01/report.json'),source_count=len(r['source_sha256']),source_mismatches=source_fail,backend_count=len(runtime['source_sha256']),backend_mismatches=backend_fail,startup_commit=runtime['startup_commit'],driver_commit=r['source_commit'],
 raw_count=len(rows),raw_opcodes={hex(k):v for k,v in Counter(int(x['data'][:2],16) for x in rows).items()},original_entry_verified=True,model_chain=states,send8c=dict(count=1,captured_tx=False),
 source=dict(from_key='0:0',to_key='1:0',before=old,after=new,original67_stats=list(initial_source_raw),before_projection_stats=old['stats'],raw_record_differences=raw_diffs,source_bc=source_bc),
 non_source_seven_full_equal_through_failed_snapshot=non_source,non_pet_assets_exact_equal=True,assets=full_a,
 post_confirmation_tail=tail,tail_lifecycle_evidence=tail_evidence,raw_replayed_last_pet_stats={k:v['stats'] for k,v in final.items()},tail_snapshot_available=False,
 normal_close=dict(verified=True,terminal_state=t,root_boundaries=r['recall_root_boundaries']),requests=[dict(path=q['path'],http_status=q.get('http_status')) for q in r['requests']],
 limits=['Confirmed is conversion evidence only; original failed unchanged.','Tail after last online snapshot is raw replay, not an observed snapshot or save ACK.','No reconnect or SQL; persistence remains unknown.','Source clamp cause is delegated mechanism study; not classified as permissible.'])
(OUT/'audit.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in output.items() if k in ['original_report_status','all_recalls_verified','sourceclamp_observed_unresolved','source_count','source_mismatches','backend_count','backend_mismatches','raw_count','raw_opcodes','model_chain','non_source_seven_full_equal_through_failed_snapshot','non_pet_assets_exact_equal','tail_lifecycle_evidence']},ensure_ascii=False,indent=2))
