"""Root-only fixed read-only skill29 configuration; never enables casting alone."""
import argparse,hashlib,json,subprocess
from datetime import datetime,timezone
from pathlib import Path
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
from check_enchant_result_save import offline
ROOT=Path(__file__).resolve().parents[1]
SOURCE='docs/evidence/t976-owner-haste-contract/source.json'
SOURCE_SHA='15149bca7bedf749a1ee11ed6be20d6c543bc94fc6aac7d886d77913374ab4bc'
def contract():
 raw=(ROOT/SOURCE).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:raise ValueError('Original28 contract changed')
 return json.loads(raw)['deployment_query']
def matches(rows):
 expected=contract()['expected']
 return type(rows)is list and len(rows)==2 and all(type(r)is list and len(r)==25 and all(type(v)is int for v in r)for r in rows)and rows==expected
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--expected-epoch',required=True,type=int);a=p.parse_args();out=a.output.resolve()
 if not out.is_relative_to(ROOT/'var')or out.exists():p.error('Fresh output under repository var required')
 c=contract();query=c['sql'];offline(a.expected_epoch)
 paths=('tools/check_owner_haste_configuration.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py',SOURCE)
 hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
 r=dict(read_only=True,actual_game_server=False,query=query,expected_original=c['expected'],source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=hashes,observed_at_utc=datetime.now(timezone.utc).isoformat(),complete=False,console_logged_out=False,limits=['Current DB configuration only; not runtime memory or fresh learned permission.','Only29 self target planned; no game or save changes.'])
 try:
  result=run_fixed_query(load_credentials(a.setup_doc),query,allowed_queries=(query,));r.update(rows=result.get('tabular_rows',[]),console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'));offline(a.expected_epoch);r['complete']=r['console_logged_out']is True and matches(r['rows'])
 except Exception as e:r['error_type']=type(e).__name__
 r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths};r['complete']=r['complete']and r['source_hashes_stable'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:r[k]for k in('complete','console_logged_out','source_hashes_stable')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
