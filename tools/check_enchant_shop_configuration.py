"""One fixed numeric SELECT: NPC33/57 and exact201/875 sale rows only.
No item re-query, game command, asset change or live quote claim.
"""
import argparse, hashlib, json, subprocess
from pathlib import Path
from datetime import datetime, timezone
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
ROOT=Path(__file__).resolve().parents[1]
QUERY=('SELECT 1,idx,type,birth_zone_idx,birth_zone_x,birth_zone_y,sell_type,sell_ratio FROM S_Data.s_npc WHERE idx IN (33,57) '
       'UNION ALL SELECT 2,npc_idx,sale_type,sale_idx,buy_ratio,0,0,0 FROM S_Data.s_npc_sale WHERE (npc_idx=33 AND sale_idx=201) OR (npc_idx=57 AND sale_idx=875);')
EXPECTED=[[1,33,2,57,97,95,2,50],[1,57,2,57,97,104,2,50],[2,33,2,201,50,0,0,0],[2,57,2,875,50,0,0,0]]

def classify(rows):
 return (type(rows)is list and len(rows)==4 and all(type(r)is list and len(r)==8 and all(type(v)is int for v in r)for r in rows) and sorted(rows)==sorted(EXPECTED))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve()
 if out.parent!=ROOT/'var' or out.exists():p.error('Fresh direct var report required')
 paths=(Path(__file__).relative_to(ROOT).as_posix(),'tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py','docs/evidence/t790-enchant-acquisition.json')
 hashes={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in paths}
 r=dict(read_only=True,actual_game_server=False,observed_at_utc=datetime.now(timezone.utc).isoformat(),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=hashes,query=QUERY,expected_original=EXPECTED,complete=False,console_logged_out=False,limits=['Current static NPC and selected sale configuration only; fresh9C owns availability/price.','No item reread, game session, purchase or DB change.'])
 try:
  result=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,));r.update(rows=result.get('tabular_rows',[]),console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'));r['complete']=r['console_logged_out']is True and classify(r['rows'])
 except Exception as e:r['error_type']=type(e).__name__
 r['source_hashes_stable']=hashes=={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in paths};r['complete'] &= r['source_hashes_stable'];out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:r.get(k)for k in ('complete','console_logged_out','source_hashes_stable','error_type')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
