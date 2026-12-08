"""Bounded named-family, read-only learning configuration observation; no game writes."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
ROOT=Path(__file__).resolve().parents[1]
FIELDS=('skillIndex','rquireUpdateType','learningGold','learningSP')
QUERY=('SELECT '+','.join('COALESCE('+f+',-1)' for f in FIELDS)+
       ' FROM S_Data.s_SkillProperty WHERE skillIndex IN (1,2,3,7) ORDER BY skillIndex LIMIT 5;')
TARGET_QUERY=('SELECT '+','.join('COALESCE('+f+',-1)' for f in FIELDS)+
       ' FROM S_Data.s_SkillProperty WHERE skillIndex IN (4,8) ORDER BY skillIndex LIMIT 3;')
FAMILIES={'self':(QUERY,[1,2,3,7]),'target':(TARGET_QUERY,[4,8])}


def rows_by_skill(rows, *, family="self"):
    if family not in FAMILIES:raise ValueError("Unknown reviewed learning family")
    keys=FAMILIES[family][1]
    if (type(rows) is not list or len(rows)!=len(keys) or any(type(r) is not list or len(r)!=4
            or any(type(v) is not int for v in r) for r in rows)
            or sorted(r[0] for r in rows)!=keys):
        raise ValueError('Exactly one numeric row for each reviewed skill required')
    return {str(row[0]):dict(zip(FIELDS,row)) for row in rows}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    p.add_argument('--family',choices=tuple(FAMILIES),default='self')
    a=p.parse_args();out=a.output.resolve();query=FAMILIES[a.family][0]
    if not out.is_relative_to(ROOT/'var') or out.exists():p.error('Fresh var output required')
    paths=('tools/check_learning_family_configuration.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py')
    hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}
    result=run_fixed_query(load_credentials(a.setup_doc),query,allowed_queries=tuple(x[0] for x in FAMILIES.values()))
    r=dict(read_only=True,actual_game_server=False,query=query,family=a.family,rows=result.get('tabular_rows',[]),
           source_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True,cwd=ROOT).strip(),source_sha256=hashes,
           observed_at_utc=datetime.now(timezone.utc).isoformat(),console_logged_out=result['console_logged_out'],
           diagnostic=result.get('diagnostic'),limitations=['Current DB observation only; original classification and real learning required'])
    try:r['profiles']=rows_by_skill(r['rows'],family=a.family);r['complete']=r['console_logged_out'] is True
    except ValueError as e:r.update(complete=False,error=str(e))
    assert hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in paths}
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:r[k] for k in ('complete','console_logged_out')}))


if __name__=='__main__':main()
