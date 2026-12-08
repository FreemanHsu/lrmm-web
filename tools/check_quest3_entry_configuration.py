"""Root-only fixed NPC262 configuration query; one console, no retries/writes.
Reuses the existing bounded T347/T250 transport with separate globals.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from types import FunctionType
import check_lowlevel_spawn_configuration as existing
transport = existing.transport
require = existing.require
ROOT = Path(__file__).resolve().parents[1]
QUERY = ('SELECT 6320,idx,COALESCE(type,-1),COALESCE(birth_zone_idx,-1),'
         'COALESCE(birth_zone_x,-1),COALESCE(birth_zone_y,-1) FROM S_Data.s_npc WHERE idx=262 '
         'UNION ALL SELECT 6321,COUNT(*),0,0,0,0 FROM S_Data.s_npc WHERE idx=262;')

def parse_rows(rows):
 require(type(rows) is list and 1<=len(rows)<=2, 'Bounded result')
 require(all(type(r) is list and len(r)==6 and all(type(n) is int and 0<=n<2**32 for n in r) for r in rows),'Numeric rows')
 counts=[r for r in rows if r[0]==6321];npcs=[r for r in rows if r[0]==6320]
 require(len(counts)==1 and counts[0]==[6321,len(npcs),0,0,0,0] and len(npcs)+1==len(rows),'Complete counted result')
 require(all(r[1]==262 for r in npcs),'Fixed NPC identity')
 return dict(rows=rows,npc=[dict(zip(('idx','type','map','x','y'),r[1:])) for r in npcs],runtime_presence_verified=False)
run_console=FunctionType(existing.run_console.__code__,globals(),'run_console')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--execute-read-only',action='store_true',required=True);a=p.parse_args()
 output=transport.prior.validate_output(a.output);require(output.name.startswith('t632-'),'T632 output')
 for port in (18800,):
  result=subprocess.run(['lsof','-nP',f'-iTCP:{port}','-sTCP:LISTEN'],capture_output=True)
  require(result.returncode==1 and not result.stdout,'Gateway must be stopped')
 source_files=[Path(__file__),Path(existing.__file__),Path(transport.__file__),ROOT/'tools/check_inventory_save.py']
 hashes={str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in source_files}
 head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 for name,digest in hashes.items():require(hashlib.sha256(subprocess.check_output(['git','show',head+':'+name],cwd=ROOT)).hexdigest()==digest,'Committed source required')
 report=dict(tool='T632',source_commit=head,source_sha256=hashes,query=QUERY,read_only=True,maximum_queries=1,retries=0,console_attempts=0,status='prepared',observed_start_utc=datetime.now(timezone.utc).isoformat())
 output.parent.mkdir(parents=True,exist_ok=True)
 def save():output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 save();credentials={}
 try:
  credentials.update(transport.load_credentials(a.setup_doc));report.update(console_attempts=1,status='dispatching');save()
  report.update(observation=run_console(credentials),status='configuration_observed',console_logged_out=True)
 except Exception:
  report.update(status='failed',error='configuration_observation_failed',console_logged_out=False)
 finally:
  credentials.clear();report['observed_end_utc']=datetime.now(timezone.utc).isoformat();save()
 print(json.dumps({k:report[k] for k in ('status','console_attempts','console_logged_out')}))
 return 0 if report['status']=='configuration_observed' else 1
if __name__=='__main__':raise SystemExit(main())
