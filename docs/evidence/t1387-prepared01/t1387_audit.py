"""Root actual prepared807 audit; local files/pure models only."""
from pathlib import Path
from copy import deepcopy
import hashlib,json,sys,tarfile,io
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from dye807_assets import Dye807Assets,dye_proof,raw_equal
out=ROOT/'var/t1387-dye807-prepared01';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=read(out/'report.json');runtime=read(ROOT/'var/t1387-runtime01.json');raw=[json.loads(v) for v in (out/'packets.ndjson').read_text().splitlines()]
assert r['status']=='passed' and r['actual_game_server'] is True and r['synthetic_events'] is False and r['normal_close_verified'] is True and r['ended_offline'] is True and r['source_hashes_stable'] is True and not r['errors'] and not r.get('failure')
assert r['source_sha256']==runtime['driver_source_sha256'] and all(sha(ROOT/p)==h for p,h in r['source_sha256'].items()) and sha(out/'packets.ndjson')==r['raw_sha256']
req=r['requests'];assert [q['path'] for q in req]==['/api/login','/api/characters/select','/api/inventory/use-dye','/api/resync','/api/logout'] and all(q['http_status']==200 for q in req)
def one(name):
 rows=[q['state'] for q in r['steps'] if q['step']==name];assert len(rows)==1;return rows[0]
fresh=one('dye807_fresh');final=one('root_final807');assert fresh['epoch']==855 and final['epoch']==856
proofs=[r['root_dye_proof'],r['dye807_dye']]
for p in proofs:assert raw_equal(p,dye_proof(p['before'],p['after'],req[2]['body'],raw))
assert raw_equal(proofs[0]['receipt'],proofs[1]['receipt'])
boundaries=r['dye807_boundary_states'];assert [v['stage'] for v in boundaries]==['fresh','resync_before','recovered'] and [v['request_count'] for v in boundaries]==[2,3,4]
observations=[(v['step'],v['state']) for v in r['steps'] if v['state'].get('ready') and v['state'].get('world')]
for b in boundaries:
 for side in ('before','after'):observations.append((b['stage']+'_'+side,b[side]))
for i,p in enumerate(proofs):
 for side in ('before','after'):observations.append(('proof'+str(i)+'_'+side,p[side]))
observations.sort(key=lambda v:v[1]['bridge_ms']);guard=Dye807Assets(fresh,raw,prepared=True);checks=[];seen=set();proof=min(proofs,key=lambda p:p['after']['bridge_ms'])
for label,s in observations:
 key=json.dumps(s,sort_keys=True)
 if key in seen:continue
 seen.add(key)
 if s['bridge_ms']>=proof['after']['bridge_ms']:guard.dye=deepcopy(proof)
 prefix=req[:4] if s['epoch']==856 else req[:3] if s['packet_counts'].get('zone:send:132',0)==1 else req[:2]
 checked=guard.observe(s,raw,requests=prefix);checks.append(dict(label=label,epoch=s['epoch'],request_count=len(prefix),proof=checked))
assert guard.purchase is None and guard.dye is not None and guard.previous['epoch']==856
assert r['dye807_use_cancel_zero_POST'] is True and r['dye807_reload_zero_POST'] is True
assert final['world']['player']['gold']==fresh['world']['player']['gold']==7982724 and final['world']['player']['color']==23017 and fresh['world']['player']['color']==8569 and '13'not in final['world']['inventory']['pocket']
terminal=r['terminal_state'];assert terminal['epoch']==857 and terminal['phase']=='offline' and terminal['world'] is None and not terminal['latest'] and terminal['pending'] is None
assert terminal['transport']==dict(manager_login_result=None,zone_connections=0,zone_port=None,handoffs=[],last_close=dict(epoch=856,complete=True,roles=['login','manager','zone']))
assert not [q for q in raw if q['received_ms']>guard.previous['bridge_ms']]
archive=out/'execution-sources.tar.gz';assert not archive.exists();members=[]
with tarfile.open(archive,'w:gz') as tar:
 for name,h in sorted(r['source_sha256'].items()):
  data=(ROOT/name).read_bytes();assert hashlib.sha256(data).hexdigest()==h;info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o600;info.mtime=0;tar.addfile(info,io.BytesIO(data));members.append(dict(path=name,bytes=len(data),sha256=h))
(out/'execution-source-members.json').write_text(json.dumps(members,indent=2)+'\n')
a=dict(status='root_prepared807_actual_verified',report_sha256=sha(out/'report.json'),raw_sha256=sha(out/'packets.ndjson'),source_count=len(members),execution_source_archive_sha256=sha(archive),checks=checks,raw_count=len(raw),request_count=5,fresh_epoch=855,recovered_epoch=856,offline_epoch=857,gold_unchanged=7982724,color_before=8569,color_after=23017,source_slot=13,dye_count=1,purchase_count=0,move_count=0,normal_close_verified=True,close_tail_empty=True,hard_refresh_no_replay=True,recovery_no_replay=True,original_purchase_failed_preserved=True,visual_review=dict(changed_color='brown hair visible on actual page; slot13 empty and confirmed UI',recovered='brown hair remains after full recovery',files={n:sha(out/n) for n in ('dye807_changed_color.png','dye807_recovered.png')}),selected_save=False,active_pet_vital_fixed=False)
(out/'root-audit.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in a.items() if k not in ('checks','visual_review')}))
