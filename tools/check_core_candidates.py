"""Read-only positive core-rate candidates in the three currently built maps."""
import argparse,hashlib,json,urllib.request
from pathlib import Path
from check_inventory_save import load_credentials,run_console
QUERIES=[]
for zone in (57,111,112):
 condition=' OR '.join(f'm.zone_idx{i}={zone}' for i in range(6))
 QUERIES.append(f'SELECT DISTINCT 104,{zone},m.monster_type,s.start_base_level,s.core_rate FROM S_Data.s_mob m JOIN S_Data.s_monster s ON s.type=m.monster_type WHERE s.core_rate>0 AND ({condition}) ORDER BY s.core_rate DESC,m.monster_type LIMIT 20;')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--logout-owned-console',action='store_true',help='Only after confirming the current console shell belongs to this task');a=p.parse_args()
 s=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state'))
 if s['phase']!='offline' or s['connected']:raise ValueError('Offline inspection required')
 credentials=load_credentials(a.setup_doc);results=[run_console({**credentials,'query':query,'logout_existing':a.logout_owned_console}) for query in QUERIES]
 rows=[x[1:] for r in results for x in r['tabular_rows'] if len(x)==5 and x[0]==104]
 result={'read_only':True,'console_logged_out':all(r['console_logged_out'] for r in results),'queries':QUERIES,'columns':['map','resource','start_base_level','core_rate'],'rows':rows,'probe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'runtime_rates_verified':False}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
