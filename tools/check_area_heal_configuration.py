"""Two bounded read-only rows: original skill12 levels1/2 and target masks."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
ROOT=Path(__file__).resolve().parents[1]
QUERY="SELECT COALESCE(d.skill_index,-1),COALESCE(d.level,-1),COALESCE(d.consumedMp,-1),COALESCE(d.maxTargetDistance,-1),COALESCE(d.targetRange,-1),COALESCE(d.requireSP,-1),COALESCE(d.continuityTime,-1),COALESCE(d.coolTime,-1),COALESCE(p.skillIndex,-1),COALESCE(p.targetRangeClass,-1),COALESCE(p.positiveEffect,-1),COALESCE(p.effectIndex,-1),COALESCE(p.effectingStat,-1),COALESCE(p.maxLevel,-1),COALESCE(LENGTH(p.targetClass),-1),COALESCE(CAST(p.targetClass AS BINARY)=CAST('t1111000' AS BINARY),-1),COALESCE(LENGTH(p.pkTargetClass),-1),COALESCE(CAST(p.pkTargetClass AS BINARY)=CAST('t1111010' AS BINARY),-1),(SELECT COUNT(*) FROM S_Data.s_SkillData dc WHERE dc.skill_index=12 AND dc.level=d.level),(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.skillIndex=12) FROM S_Data.s_SkillData d JOIN S_Data.s_SkillProperty p ON p.skillIndex=d.skill_index WHERE d.skill_index=12 AND d.level IN (1,2) ORDER BY d.level LIMIT 3;"
EXPECTED=[[12,1,70,8,4,15,0,6000,12,1,1,0,10,2,8,1,8,1,1,1],
          [12,2,100,8,4,45,0,5000,12,1,1,0,10,2,8,1,8,1,1,1]]

def classify(rows):
    return (type(rows) is list and len(rows)==2 and all(type(r) is list and len(r)==20
            and all(type(v) is int for v in r) for r in rows) and rows==EXPECTED)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();out=a.output.resolve()
    if not out.is_relative_to(ROOT/'var')or out.exists():p.error('Fresh var output required')
    paths=('tools/check_area_heal_configuration.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py','docs/tasks/T859-area-heal-scope.md')
    hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
    r={'read_only':True,'actual_game_server':False,'query':QUERY,'expected_original':EXPECTED,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_sha256':hashes,'observed_at_utc':datetime.now(timezone.utc).isoformat(),'complete':False,'console_logged_out':False,'limits':['Current DB observation, not runtime memory or a successful cast.','Area membership, relationship and recovery remain server-authoritative; no actual cast claim.']}
    try:
        result=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,))
        r.update(rows=result.get('tabular_rows',[]),console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'))
        r['complete']=r['console_logged_out']is True and classify(r['rows'])
    except Exception as e:r['error_type']=type(e).__name__
    r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
    r['complete']=r['complete']and r['source_hashes_stable'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:r[k]for k in ('complete','console_logged_out','source_hashes_stable')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
