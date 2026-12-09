"""Four bounded read-only basic skills for original9 group2 prerequisites."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
from check_enchant_result_save import offline
ROOT=Path(__file__).resolve().parents[1]
QUERY='SELECT COALESCE(p.skillIndex,-1),COALESCE(p.upgradeType,-1),COALESCE(p.maxLevel,-1),(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.skillIndex=p.skillIndex) FROM S_Data.s_SkillProperty p WHERE p.skillIndex IN (1,2,5,7) ORDER BY p.skillIndex LIMIT 5;'
EXPECTED=[[1,2,7,1],[2,2,7,1],[5,2,7,1],[7,2,5,1]]

def classify(rows):
    return type(rows)is list and len(rows)==4 and all(type(row)is list and all(type(v)is int for v in row) for row in rows) and rows==EXPECTED

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();out=a.output.resolve()
    if not out.is_relative_to(ROOT/'var')or out.exists():p.error('Fresh var output required')
    offline(540)
    paths=('tools/check_weaken_prerequisites.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py','tests/fixtures/owner_poison_contract.json')
    hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
    r={'read_only':True,'actual_game_server':False,'query':QUERY,'expected_original':EXPECTED,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_sha256':hashes,'observed_at_utc':datetime.now(timezone.utc).isoformat(),'complete':False,'console_logged_out':False,'limits':['Current DB observation, not runtime memory or a successful cast.','Target resource prohibition bit remains server-authoritative; no all-monster permission claim.']}
    try:
        result=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,))
        r.update(rows=result.get('tabular_rows',[]),console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'))
        offline(540)
        r['complete']=r['console_logged_out']is True and classify(r['rows'])
    except Exception as e:r['error_type']=type(e).__name__
    r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
    r['complete']=r['complete']and r['source_hashes_stable'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:r[k]for k in ('complete','console_logged_out','source_hashes_stable')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
