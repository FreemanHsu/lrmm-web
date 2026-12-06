"""Opt-in read-only hashes of running LoginServer/Manager, no auth traffic."""
import argparse,datetime,hashlib,json,urllib.request
from pathlib import Path
from check_inventory_save import load_credentials,run_console
ROOT=Path(__file__).resolve().parents[1]
REFERENCE={'GameManagerServer':'74c0984ce25221bf8840d5dfc6aaebfdb68e635e3fec714ad9ad5fecfd3babc8','LoginServer':'63f2af2bc55b668408007d712dae226a2c05fdfec704984a1db0cc2190bc2149'}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
 output=a.output.resolve()
 if not output.is_relative_to(ROOT/'var') or output.exists():raise ValueError('Use a new report path under var')
 state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5))
 if state['phase']!='offline' or state['connected']:raise ValueError('Owned game client must be offline')
 result=run_console({**load_credentials(a.setup_doc),'operation':'login_fingerprint'})
 rows=result['login_fingerprints']
 report={'read_only':True,'observed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'fingerprints':rows,
         'matches_research':{r['process'] for r in rows}==set(REFERENCE) and all(r['sha256']==REFERENCE[r['process']] for r in rows),'console_logged_out':result['console_logged_out'],
         'tool_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256((ROOT/'tools/check_inventory_save.py').read_bytes()).hexdigest(),
         'limits':['Executable hash only, not process-memory session/key/billing state','No authentication payload, gameplay request, database write or service restart']}
 output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
 if not report['matches_research']:raise ValueError('Running login/manager fingerprints missing or different; sanitized report retained')
if __name__=='__main__':main()
