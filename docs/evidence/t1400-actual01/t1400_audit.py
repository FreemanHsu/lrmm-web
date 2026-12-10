"""Root actual808 audit; local original evidence and pure models only."""
from pathlib import Path
from copy import deepcopy
import hashlib,json,sys,tarfile,io
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from dye807_assets import Dye807Assets,purchase_proof,dye_proof,raw_equal
out=ROOT/'var/t1400-dye808-actual01';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=read(out/'report.json');runtime=read(ROOT/'var/t1400-runtime01.json');raw=[json.loads(v) for v in (out/'packets.ndjson').read_text().splitlines()]
assert r['status']=='passed' and r['actual_game_server'] is True and r['synthetic_events'] is False and r['normal_close_verified'] is True and r['ended_offline'] is True and r['source_hashes_stable'] is True and not r['errors'] and not r.get('failure')
assert r['source_sha256']==runtime['driver_source_sha256'] and all(sha(ROOT/p)==h for p,h in r['source_sha256'].items()) and sha(out/'packets.ndjson')==r['raw_sha256']
req=r['requests'];assert [q['path'] for q in req]==['/api/login','/api/characters/select','/api/shop/open','/api/shop/buy','/api/shop/close','/api/inventory/use-dye','/api/resync','/api/logout'] and all(q['http_status']==200 for q in req)
def one(name):
 rows=[q['state'] for q in r['steps'] if q['step']==name];assert len(rows)==1;return rows[0]
fresh=one('dye808_fresh');final=one('root_final808');assert fresh['epoch']==859 and final['epoch']==860
purchases=[r['root_purchase_proof'],r['dye808_purchase']];dyes=[r['root_dye_proof'],r['dye808_dye']]
for group,fn,i in [(purchases,purchase_proof,3),(dyes,dye_proof,5)]:
 for p in group:assert raw_equal(p,fn(p['before'],p['after'],req[i]['body'],raw,item=808))
 assert raw_equal(group[0]['receipt'],group[1]['receipt'])
boundaries=r['dye807_boundary_states'];assert [v['stage'] for v in boundaries]==['fresh','resync_before','recovered'] and [v['request_count'] for v in boundaries]==[2,6,7]
counts={'dye808_fresh':2,'dye808_before_buy':3,'dye808_purchase_candidate_unvalidated':4,'dye808_purchased':4,'dye808_before_use':5,'dye808_use_candidate_unvalidated':6,'dye808_dyed':6,'dye808_before_reload':6,'dye808_reloaded':6,'dye808_recovered_before_validation':7,'dye808_final':7,'root_final808':7}
observations=[(v['step'],v['state'],counts[v['step']]) for v in r['steps'] if v['state'].get('ready') and v['state'].get('world')]
for b in boundaries:
 for side in ('before','after'):observations.append((b['stage']+'_'+side,b[side],b['request_count']))
for group,i in [(purchases,3),(dyes,5)]:
 for p in group:
  for side,count in [('before',i),('after',i+1)]:observations.append(('proof_'+side,p[side],count))
observations.sort(key=lambda v:(v[1]['bridge_ms'],v[2]));guard=Dye807Assets(fresh,raw,item=808);checks=[];seen=set()
purchase=min(purchases,key=lambda p:p['after']['bridge_ms']);dye=min(dyes,key=lambda p:p['after']['bridge_ms'])
for label,s,count in observations:
 key=json.dumps([s,count],sort_keys=True)
 if key in seen:continue
 seen.add(key)
 if s['bridge_ms']>=purchase['after']['bridge_ms'] and count>=4:guard.purchase=deepcopy(purchase)
 if s['bridge_ms']>=dye['after']['bridge_ms'] and count>=6:guard.dye=deepcopy(dye)
 checked=guard.observe(s,raw,requests=req[:count]);checks.append(dict(label=label,epoch=s['epoch'],request_count=count,proof=checked))
assert guard.purchase is not None and guard.dye is not None and guard.previous['epoch']==860
assert all(r[k] is True for k in ('dye808_buy_cancel_zero_POST','dye808_use_cancel_zero_POST','dye808_reload_zero_POST'))
slot=purchase['receipt']['slot'];assert slot==dye['receipt']['source_slot']==13 and final['world']['player']['gold']==7982624 and fresh['world']['player']['gold']==7982724 and purchase['receipt']['total_price']==100 and final['world']['player']['color']==22176 and fresh['world']['player']['color']==23017 and str(slot)not in final['world']['inventory']['pocket']
terminal=r['terminal_state'];assert terminal['epoch']==861 and terminal['phase']=='offline' and terminal['world'] is None and not terminal['latest'] and terminal['pending'] is None
assert terminal['transport']==dict(manager_login_result=None,zone_connections=0,zone_port=None,handoffs=[],last_close=dict(epoch=860,complete=True,roles=['login','manager','zone']))
assert not [q for q in raw if q['received_ms']>guard.previous['bridge_ms']]
archive=out/'execution-sources.tar.gz';assert not archive.exists();members=[]
with tarfile.open(archive,'w:gz') as tar:
 for name,h in sorted(r['source_sha256'].items()):
  data=(ROOT/name).read_bytes();assert hashlib.sha256(data).hexdigest()==h;info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o600;info.mtime=0;tar.addfile(info,io.BytesIO(data));members.append(dict(path=name,bytes=len(data),sha256=h))
(out/'execution-source-members.json').write_text(json.dumps(members,indent=2)+'\n')
a=dict(status='root808_actual_verified',report_sha256=sha(out/'report.json'),raw_sha256=sha(out/'packets.ndjson'),source_count=len(members),execution_source_archive_sha256=sha(archive),checks=checks,raw_count=len(raw),request_count=8,fresh_epoch=859,recovered_epoch=860,offline_epoch=861,gold_before=7982724,gold_after=7982624,color_before=23017,color_after=22176,source_slot=slot,dye_count=1,purchase_count=1,move_count=0,normal_close_verified=True,close_tail_empty=True,hard_refresh_no_replay=True,recovery_no_replay=True,visual_review=dict(changed_color='olive green hair visible on actual page; source13 empty and confirmed UI',recovered='olive green hair remains after full recovery',files={n:sha(out/n) for n in ('dye808_changed_color.png','dye808_recovered.png')}),selected_save=False,active_pet_vital_fixed=False)
(out/'root-audit.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in a.items() if k not in ('checks','visual_review')}))
