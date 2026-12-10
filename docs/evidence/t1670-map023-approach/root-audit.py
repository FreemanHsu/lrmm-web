from pathlib import Path
from copy import deepcopy
import sys,json,hashlib,tarfile,importlib.util
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import slot2_route023_assets as route
p=ROOT/'var/t1670-growth01';r=json.loads((p/'report.json').read_text());rows=[json.loads(x)for x in(p/'packets.ndjson').read_text().splitlines()]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
require=route.require;equal=route.c.raw_equal
require(r['source_commit'].startswith('f8573b6b')and r['status']=='failed'and r['failure']['message']=='Navigation preview refused: No bounded safe normal party segment','Exact preserved original planner failure')
require(r['normal_close_verified']is True and r['ended_offline']is True and r['source_hashes_stable']is True and r['within_root_budget']is True and not r['errors'],'Normal close/source budget and no browser errors')
with tarfile.open(p/'execution-sources.tar.gz')as tf:
 members={v.name:v for v in tf.getmembers()}
 require(set(members)==set(r['source_sha256']),'Complete frozen execution sources')
 for name,h in r['source_sha256'].items():
  require(hashlib.sha256(tf.extractfile(members[name]).read()).hexdigest()==h,'Frozen source archive mismatch')
  require(sha(ROOT/name)==h,'Actual executed source changed before root replay')
require(sha(p/'packets.ndjson')==r['raw_sha256'],'Original raw digest')
checks=r['root_asset_checks'];fresh=checks[0]['state'];require(fresh['epoch']==927 and fresh['world']['map']=='003','Actual927 fresh')
spec=importlib.util.spec_from_file_location('fixed925_root_audit',ROOT/'var/t1662/reentry_assets.py');ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
require(equal(mapping,r['completed_predecessor_mapping']),'Actual925 to927 complete fresh bridge')
a=route.Route023Assets(fresh,rows,allow_terminal_interior=True);moves=[]
for item in checks:
 proof=item['proof'];s=item['state']
 if proof.get('kind')in('ordinary_route72','gate_route72'):
  got=a.accept_move(s,proof['body'],r['requests'],rows,proof['geometry'],final_gate=proof['kind']=='gate_route72');moves.append(got)
 else:got=a.observe(s,rows)
 require(equal(got,proof),'Every saved complete root asset proof exactly replays')
require(equal(moves,r['route_proofs'])and len(moves)==12 and all(v['kind']=='ordinary_route72'for v in moves),'Only12 normal moves, no actual gate')
require(len(r['move_prewrite_checks'])==24 and len(r['dispatch_moves'])==12,'Exactly paired arm/dispatch')
for q in r['move_prewrite_checks']:
 require(q['final_gate']is False,'No gate intent')
 route.intent(q['before'],q['body'],q['geometry'],final_gate=False,allow_terminal_interior=True)
require([q['path']for q in r['requests']]==['/api/login','/api/characters/select']+['/api/move']*12+['/api/logout']and all(q['http_status']==200 for q in r['requests']),'Exact unique15 HTTP200 intents')
require([v['body']for v in r['dispatch_moves']]==[q['body']for q in r['requests']if q['path']=='/api/move'],'Actual dispatch bodies equal sent requests')
last=checks[-1]['state'];tail=[q for q in rows if q['received_ms']>last['bridge_ms']]
require([q['data']for q in tail]==['6d1084','78fa8002877b8176a5dbda1f','781e80026d90698e59dcda1f','6d0080'],'Exact known actual four-tail boundary')
visible=route.old.remote_visibility(927,rows)
require(all(bytes.fromhex(q['data'])[0]in(0x6d,0x78)for q in tail),'Visibility-only tail')
require(len(rows)==295 and all(q['epoch']==927 for q in rows),'Original295 raw single927')
require(set(last['world']['pets'])=={f'1:{i}'for i in range(6)} and last['world']['player']['experience']=='65939'and last['world']['player']['gold']==8004624 and last['world']['player']['stats'][10:14]==[73,15,73,15],'Unchanged full owner/six pockets endpoint')
require(last['world']['player']['cell']==[23,178]and last['latest'][0]['cell']==[111,143]and last['latest'][0]['target']==[116,142],'Original cachedcell versus actual75 separated')
t=r['terminal_state'];require(t['epoch']==928 and t['phase']=='offline'and t['world']is None and t['pending']is None and not t['connected']and not t['ready']and not t['latest']and t['transport']['zone_connections']==0 and equal(t['transport']['last_close'],dict(epoch=927,complete=True,roles=['login','manager','zone'])),'Complete normal close927')
result=dict(status='root_actual927_normal_moves_verified_route_incomplete',report_sha256=sha(p/'report.json'),raw_sha256=sha(p/'packets.ndjson'),source_archive_sha256=sha(p/'execution-sources.tar.gz'),source_count=len(r['source_sha256']),raw_count=len(rows),root_checks=len(checks),moves=12,prewrites=24,post_count=15,all_http200=True,full_assets_verified=True,route_completed=False,new_gate_observed=False,normal_close_verified=True,offline_epoch=928,active_pet_remains=False,tail=tail,tail_visibility_verified=True,full_world_after_tail_verified=False,persistence_verified=False,global_vital_rollback_resolved=False,latest_original_motion=last['latest'],elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(ROOT/'var/t1674/root-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in('tail','latest_original_motion')},ensure_ascii=False))
