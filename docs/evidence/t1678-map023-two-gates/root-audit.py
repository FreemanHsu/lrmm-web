from pathlib import Path
from copy import deepcopy
import sys,json,hashlib,tarfile,importlib.util
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import slot2_route023_assets as route
p=ROOT/'var/t1678-growth01';r=json.loads((p/'report.json').read_text());rows=[json.loads(x)for x in(p/'packets.ndjson').read_text().splitlines()]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();require=route.require;equal=route.c.raw_equal
require(r['source_commit'].startswith('0ac05d83')and r['status']!='running','Exact completed execution only')
require(r['normal_close_verified']is True and r['ended_offline']is True and r['source_hashes_stable']is True and r['within_root_budget']is True and not r['errors'],'Normal close/source budget and no browser errors')
with tarfile.open(p/'execution-sources.tar.gz')as tf:
 members={v.name:v for v in tf.getmembers()};require(set(members)==set(r['source_sha256']),'Complete frozen execution sources')
 for name,h in r['source_sha256'].items():
  require(hashlib.sha256(tf.extractfile(members[name]).read()).hexdigest()==h,'Frozen source archive mismatch')
  require(sha(ROOT/name)==h,'Executed source changed before replay')
require(sha(p/'packets.ndjson')==r['raw_sha256'],'Original raw digest')
checks=r['root_asset_checks'];fresh=checks[0]['state'];require(fresh['epoch']==929 and fresh['world']['map']=='003','Actual929 fresh')
spec=importlib.util.spec_from_file_location('fixed927_root_audit',ROOT/'var/t1676/reentry_assets.py');ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock']);require(equal(mapping,r['completed_predecessor_mapping']),'Actual927 to929 complete fresh/save-location bridge')
a=route.Route023Assets(fresh,rows,allow_terminal_interior=True);moves=[]
for item in checks:
 proof=item['proof'];s=item['state']
 if proof.get('kind')in('ordinary_route72','gate_route72'):
  got=a.accept_move(s,proof['body'],r['requests'],rows,proof['geometry'],final_gate=proof['kind']=='gate_route72');moves.append(got)
 else:got=a.observe(s,rows)
 require(equal(got,proof),'Every complete root asset proof exactly replays')
require(equal(moves,r['route_proofs'])and 1<=len(moves)<=140,'Full exact bounded movement ledger')
gates=[v for v in moves if v['kind']=='gate_route72']
require([(v['transition']['from_map'],v['transition']['to_map'],v['epoch'],v['handoff'])for v in gates]==[('003','006',930,True),('006','023',931,False)],'Both actual normal gates and distinct transports')
require(len(r['move_prewrite_checks'])==2*len(moves)and len(r['dispatch_moves'])==len(moves),'Paired arm/dispatch')
for q in r['move_prewrite_checks']:route.intent(q['before'],q['body'],q['geometry'],final_gate=q['final_gate'],allow_terminal_interior=True)
require([q['path']for q in r['requests']]==['/api/login','/api/characters/select']+['/api/move']*len(moves)+['/api/logout']and all(q['http_status']==200 for q in r['requests']),'Unique normal HTTP200 only')
require([v['body']for v in r['dispatch_moves']]==[q['body']for q in r['requests']if q['path']=='/api/move'],'Dispatch bodies exactly sent')
last=checks[-1]['state'];tail=[q for q in rows if q['received_ms']>last['bridge_ms']]
require(last['epoch']==931 and last['world']['map']=='023'and all(q['epoch']==931 for q in tail),'Current023 tail only')
require(all(bytes.fromhex(q['data'])[0]in(0x6a,0x6b,0x6c,0x6d,0x70,0x71,0x77,0x78)for q in tail),'Only separately replayed visibility tail; otherwise stop for exact review')
visibility=route.old.remote_visibility(931,[q for q in rows if q['epoch']==931])
for q in tail:
 b=bytes.fromhex(q['data'])
 if b[0]==0x70:route.ground_entry(b)
 elif b[0]in(0x71,0x77):require(len(b)==3,'Exact ground removal')
require(set(last['world']['pets'])=={f'1:{i}'for i in range(6)}and last['world']['player']['experience']=='65939'and last['world']['player']['gold']==8004624 and last['world']['player']['stats'][10:14]==[73,15,73,15],'Full unchanged owner/six pockets endpoint')
require(fresh['world']['player']['cell']==[116,142],'New original66 confirms previous actual75 saved target')
t=r['terminal_state'];require(t['epoch']==932 and t['phase']=='offline'and t['world']is None and t['pending']is None and not t['connected']and not t['ready']and not t['latest']and t['transport']['zone_connections']==0 and equal(t['transport']['last_close'],dict(epoch=929,complete=True,roles=['login','manager','zone','zone'])),'Complete multi-zone original-attempt close929')
search=r.get('route_search',{});observations=search.get('observations',[]);qualified=observations[-1]['geometry'].get('candidates',[])if observations else[]
require(search.get('max_moves')==24 and search.get('max_seconds')==300 and search.get('navigation_only')is True,'Bounded navigation-only search')
from fireball_prerequisite_growth import current_target
for o in observations:
 for item in o['geometry'].get('candidates',[]):require(equal(current_target(o['state'],item['entity']['key'],map_id='023')['entity'],item['entity']),'Original current197 identity')
result=dict(status='root_actual929_930_931_route_verified',execution_status=r['status'],failure=r.get('failure'),report_sha256=sha(p/'report.json'),raw_sha256=sha(p/'packets.ndjson'),source_archive_sha256=sha(p/'execution-sources.tar.gz'),source_count=len(r['source_sha256']),raw_count=len(rows),root_checks=len(checks),moves=len(moves),gates=2,prewrites=len(r['move_prewrite_checks']),post_count=len(r['requests']),all_http200=True,full_assets_verified=True,route_completed=True,normal_close_verified=True,offline_epoch=932,original_attempt=929,active_pet_remains=False,tail=tail,tail_visibility_verified=True,full_world_after_tail_verified=False,prior927_saved_target_verified=True,latest931_saved_target_verified=False,global_vital_rollback_resolved=False,latest_original_motion=last['latest'],search_qualified197=qualified,search_observations=len(observations),detours=len(r.get('bounded_detour_plans',[])),elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(ROOT/'var/t1680/root-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in('tail','latest_original_motion','search_qualified197')},ensure_ascii=False))
