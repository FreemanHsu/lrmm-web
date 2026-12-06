"""Opt-in fixed read-only skill-data SELECT; no casts or database writes."""
import argparse,hashlib,json,urllib.request
from pathlib import Path
from check_inventory_save import load_credentials,run_console

QUERY='SELECT skill_index,level,consumedMp,maxTargetDistance,targetRange,requireSP,continuityTime,coolTime FROM S_Data.s_SkillData WHERE skill_index=6 AND level=5;'

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
 a=p.parse_args()
 state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5))
 if state['phase']!='offline' or state['connected']:raise ValueError('Owned game client must be offline')
 credentials=load_credentials(a.setup_doc)
 result=run_console({**credentials,'query':QUERY})
 rows=result['tabular_rows']
 if len(rows)!=1 or len(rows[0])!=8 or rows[0][:2]!=[6,5]:raise ValueError('Unexpected fixed skill-data result')
 fingerprints=run_console({**credentials,'operation':'server_fingerprint'})
 report={'read_only':True,'query':QUERY,'columns':['skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime'],
         'rows':rows,'console_logged_out':result['console_logged_out'] and fingerprints['console_logged_out'],
         'fingerprints':fingerprints['fingerprints'],'tool_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         'limits':['Current database row and running executable hashes; not a process-memory configuration sample','No skill request, resource consumption, probability edit or database write']}
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:report[k] for k in ['read_only','rows','console_logged_out']}))

if __name__=='__main__':main()
