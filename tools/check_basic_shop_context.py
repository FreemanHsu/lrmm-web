"""Opt-in fixed read-only current NPC90 / item3704 configuration checks.

Own game client must be offline; root holds the shared console/SQL lease.
No game protocol requests, DB mutations, service restarts or raw secret output.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import urllib.request
from check_inventory_save import load_credentials,run_console

ROOT=Path(__file__).resolve().parents[1]
QUERY=('SELECT 1,idx,type,birth_zone_idx,birth_zone_x,birth_zone_y,0,0 FROM S_Data.s_npc WHERE idx=90 '
       'UNION ALL SELECT 2,npc_idx,sale_type,sale_idx,buy_ratio,0,0,0 FROM S_Data.s_npc_sale WHERE sale_idx=3704 '
       'UNION ALL SELECT 3,idx,type,price,maxCnt,require_level,restrict_type,0 FROM S_Data.s_item WHERE idx=3704;')
REFERENCE='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 output=a.output.resolve()
 if not output.is_relative_to(ROOT/'var') or output.exists():raise ValueError('Use a new report path under var')
 state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5))
 if state['phase']!='offline' or state['connected']:raise ValueError('Owned game client must be offline')
 credentials=load_credentials(a.setup_doc)
 result=run_console({**credentials,'query':QUERY})
 rows=result['tabular_rows']
 if any(len(row)!=8 or row[0] not in (1,2,3) for row in rows):raise ValueError('Unexpected static configuration columns')
 if sum(row[0]==1 for row in rows)!=1 or sum(row[0]==3 for row in rows)!=1:raise ValueError('Expected one NPC and item row')
 fingerprint=run_console({**credentials,'operation':'server_fingerprint'})
 report={'read_only':True,'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'query':QUERY,'rows':rows,
         'columns':{'1':['tag','idx','type','map','x','y','padding','padding'],'2':['tag','npc_idx','sale_type','sale_idx','buy_ratio','padding','padding','padding'],
                    '3':['tag','idx','type','price','maxCnt','require_level','restrict_type','padding']},
         'console_logged_out':result['console_logged_out'] and fingerprint['console_logged_out'],'fingerprints':fingerprint['fingerprints'],
         'all_fingerprints_match_research':bool(fingerprint['fingerprints']) and all(r['sha256']==REFERENCE for r in fingerprint['fingerprints']),
         'tool_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         'limits':['Current database and running executable hashes, not process-memory catalog or service activity','Current visible NPC index, 9C order/tax and actual purchase remain unverified','No gameplay request, asset change, probability edit or DB write']}
 output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:report[k] for k in ('rows','console_logged_out','all_fingerprints_match_research')}))
if __name__=='__main__':main()
