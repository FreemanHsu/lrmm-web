"""Root-owned fixed map-frontier SELECTs; no game command or database mutation."""
import argparse,hashlib,json,subprocess,urllib.request
from datetime import datetime,timezone
from pathlib import Path
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
ROOT=Path(__file__).resolve().parents[1]
GATES='SELECT COALESCE(from_zone_idx,-1),COALESCE(from_zone_attr,-1),COALESCE(dest_zone_idx,-1),COALESCE(dest_zone_layer,-1) FROM S_Data.s_gate WHERE (from_zone_idx=3 AND from_zone_attr=102) OR (from_zone_idx=6 AND from_zone_attr IN (101,103)) OR (from_zone_idx=23 AND from_zone_attr=104) ORDER BY from_zone_idx,from_zone_attr,dest_zone_idx,dest_zone_layer LIMIT 17;'
ZONE_FIELDS=('idx','min_level','max_level','restriction','item_idx','CollisionLayer','RootZone','Ability','PkZoneFlag','mob_able')
ZONES='SELECT '+','.join('COALESCE(`'+f+'`,-1)'for f in ZONE_FIELDS)+' FROM S_Data.s_zone WHERE idx IN (3,6,23) ORDER BY idx LIMIT 4;'
EXPECTED_GATES=[[3,102,6,103],[6,101,23,104],[6,103,3,102],[23,104,6,101]]
EXPECTED_ZONES=[[m,1,1000,0,0,0,0,0,0,1]for m in (3,6,23)]
GATES014='SELECT COALESCE(from_zone_idx,-1),COALESCE(from_zone_attr,-1),COALESCE(dest_zone_idx,-1),COALESCE(dest_zone_layer,-1) FROM S_Data.s_gate WHERE (from_zone_idx=23 AND from_zone_attr=102) OR (from_zone_idx=14 AND from_zone_attr=103) ORDER BY from_zone_idx,from_zone_attr,dest_zone_idx,dest_zone_layer LIMIT 3;'
ZONES014='SELECT '+','.join('COALESCE(`'+f+'`,-1)'for f in ZONE_FIELDS)+" FROM S_Data.s_zone WHERE CAST(idx AS CHAR) REGEXP '^0*(14|23)$' ORDER BY idx LIMIT 3;"
PROFILES={'map006':(GATES,ZONES,EXPECTED_GATES,EXPECTED_ZONES),
          'map014':(GATES014,ZONES014,[[14,103,23,102],[23,102,14,103]],[[m,1,1000,0,0,0,0,0,0,1]for m in (14,23)])}
def matches(rows,expected):
 return type(rows)is list and len(rows)==len(expected) and all(type(r)is list and len(r)==len(e) and all(type(v)is int for v in r)for r,e in zip(rows,expected)) and sorted(rows)==sorted(expected)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--profile',choices=tuple(PROFILES),required=True);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve()
 gates,zones,expected_gates,expected_zones=PROFILES[a.profile]
 if out.exists()or not out.is_relative_to(ROOT/'var'):p.error('Fresh var output required')
 names=(Path(__file__).relative_to(ROOT).as_posix(),'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py')
 hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in names}
 r=dict(profile=a.profile,read_only=True,actual_game_server=False,complete=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=hashes,observed_utc=datetime.now(timezone.utc).isoformat(),queries={'gates':gates,'zones':zones},zone_fields=ZONE_FIELDS,limits=['Database configuration only, not loaded runtime or successful travel.','No game/DB write; independent SELECTs are not an atomic snapshot.'])
 try:
  state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5))
  if state['phase']!='offline'or state.get('world')is not None:raise ValueError('Root game lease must be idle')
  credentials=load_credentials(a.setup_doc)
  for key,query,expected in [('gates',gates,expected_gates),('zones',zones,expected_zones)]:
   result=run_fixed_query(credentials,query,allowed_queries=(gates,zones));r[key]=dict(rows=result.get('tabular_rows',[]),expected_original=expected,console_logged_out=result['console_logged_out'])
   if result['console_logged_out']is not True:raise ValueError('Console logout unverified')
   r[key]['matches_original']=matches(r[key]['rows'],expected)
  after=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5))
  if after['phase']!='offline'or after.get('world')is not None or after['epoch']!=state['epoch']:raise ValueError('Idle root gateway changed during query')
  r['offline_epoch_before_after']=state['epoch']
  r['complete']=all(r[k]['matches_original']for k in ('gates','zones'))
 except Exception as e:r['error_type']=type(e).__name__
 r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in names};r['complete']=r['complete']and r['source_hashes_stable']
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:r.get(k)for k in ('complete','source_hashes_stable','error_type')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
