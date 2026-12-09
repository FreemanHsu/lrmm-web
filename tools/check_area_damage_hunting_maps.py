"""Root-only fixed113/114 spawn hints. Read-only; never claims runtime spawns."""
import argparse,hashlib,json,subprocess
from datetime import datetime,timezone
from pathlib import Path
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
ROOT=Path(__file__).resolve().parents[1]
FIELDS=['idx','monster_type']+[f'{key}{i}' for i in range(6) for key in ('zone_idx','birth_zone_layernum','appear_rate')]
MOBS='SELECT '+','.join('`'+n+'`' for n in FIELDS)+' FROM S_Data.s_mob WHERE '+ ' OR '.join("CAST(zone_idx"+str(i)+" AS CHAR) REGEXP '^0*(113|114)$'" for i in range(6))+' ORDER BY idx LIMIT 65;'
ZONES="SELECT idx,mob_able FROM S_Data.s_zone WHERE CAST(idx AS CHAR) REGEXP '^0*(113|114)$' ORDER BY idx LIMIT 3;"
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve()
 if not out.is_relative_to(ROOT/'var')or out.exists():p.error('Fresh var file required')
 names=('tools/check_area_damage_hunting_maps.py','tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py')
 hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in names}
 r=dict(read_only=True,live_game=False,complete=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=hashes,observed_at=datetime.now(timezone.utc).isoformat(),queries={'mobs':MOBS,'zones':ZONES},fields=FIELDS,limits=['Configuration only, no runtime existence, route or actual target assertion.','Only fixed113/114, six references retained, no rate filtering; overflow rejected.','Different SELECTs are not an atomic snapshot.'])
 try:
  credentials=load_credentials(a.setup_doc)
  for name,q in [('mobs',MOBS),('zones',ZONES)]:
   result=run_fixed_query(credentials,q,allowed_queries=(MOBS,ZONES));r[name]=result.get('tabular_rows',[]);r[name+'_console_logged_out']=result['console_logged_out']
   if result['console_logged_out'] is not True:raise ValueError('Console logout unverified')
  r['complete']=len(r['mobs'])<65 and len(r['zones'])==2 and all(type(row)is list and len(row)==20 and all(type(v)is int for v in row) for row in r['mobs']) and all(type(row)is list and len(row)==2 and all(type(v)is int for v in row) for row in r['zones']) and [v[0] for v in r['zones']]==[113,114]
 except Exception as e:r['error_type']=type(e).__name__
 r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in names};r['complete']=r['complete'] and r['source_hashes_stable'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:r.get(k) for k in ('complete','mobs_console_logged_out','zones_console_logged_out','error_type')}));return 0 if r['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
