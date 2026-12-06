"""Fixed read-only gate/NPC route and deployed-script fingerprints; no gameplay."""
import argparse,datetime,hashlib,json,urllib.request
from pathlib import Path
from check_inventory_save import load_credentials,run_console
ROOT=Path(__file__).resolve().parents[1]
QUERY=('SELECT 1,from_zone_idx,from_zone_attr,dest_zone_idx,dest_zone_layer,0 FROM S_Data.s_gate WHERE from_zone_idx IN (111,112,113,114) '
       'UNION ALL SELECT 2,idx,type,birth_zone_idx,birth_zone_x,birth_zone_y FROM S_Data.s_npc WHERE birth_zone_idx IN (111,112,113,114) ORDER BY 1,2,3;')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 out=a.output.resolve();assert out.is_relative_to(ROOT/'var') and not out.exists()
 state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert state['phase']=='offline' and not state['connected']
 credentials=load_credentials(a.setup_doc);result=run_console({**credentials,'query':QUERY});rows=result['tabular_rows']
 assert rows and all(len(r)==6 and r[0] in (1,2) for r in rows)
 deployment=run_console({**credentials,'operation':'npc_deployment'})
 scripts=[]
 for row in deployment['npc_scripts']:
  if bytes.fromhex(row['name_hex']).startswith(b'quest41_'):scripts.append(row)
 assert scripts, 'Missing deployed quest41 fingerprint'
 report={'read_only':True,'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'query':QUERY,'rows':rows,'quest41_deployment':scripts,
         'console_logged_out':result['console_logged_out'] and deployment['console_logged_out'],'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         'limits':['Database/config and on-disk deployed Lua only; not active in-memory routing or payment success','No game command, DB write, item use or currency change']}
 out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()
