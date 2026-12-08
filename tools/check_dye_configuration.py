"""One bounded read-only query: original806/807/808 fixed-color ordinary dye effects."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
ROOT=Path(__file__).resolve().parents[1]
QUERY='SELECT COALESCE(i.idx,-1),COALESCE(i.type,-1),COALESCE(i.maxCnt,-1),COALESCE(i.require_level,-1),COALESCE(i.require_type,-1),COALESCE(i.require_value,-1),COALESCE(i.equip_type,-1),COALESCE(i.duration_type,-1),COALESCE(i.restrict_type,-1),COALESCE(i.make_synergy_type,-1),COALESCE(i.make_synergy_level,-1),COALESCE(e.item_idx,-1),COALESCE(e.effective_type,-1),COALESCE(e.effective_sub_type,-1),COALESCE(e.effective_value,-1),(SELECT COUNT(*) FROM S_Data.s_item ic WHERE ic.idx=i.idx),(SELECT COUNT(*) FROM S_Data.s_ItemEffectiveData ec WHERE ec.item_idx=i.idx) FROM S_Data.s_item i JOIN S_Data.s_ItemEffectiveData e ON e.item_idx=i.idx WHERE i.idx IN (806,807,808) ORDER BY i.idx LIMIT 4;'
EXPECTED=[[item,2]+[0]*9+[item,5,200,color,1,1] for item,color in ((806,8569),(807,23017),(808,22176))]

def classify(rows):
    return type(rows)is list and len(rows)==3 and all(type(r)is list and len(r)==17 and all(type(v)is int for v in r) for r in rows) and rows==EXPECTED

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();out=a.output.resolve()
    if not out.is_relative_to(ROOT/'var')or out.exists():p.error('Fresh var output required')
    paths=('tools/check_dye_configuration.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py','docs/evidence/t783-dye-item-source.json')
    hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
    r={'read_only':True,'actual_game_server':False,'query':QUERY,'expected_original':EXPECTED,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_sha256':hashes,'observed_at_utc':datetime.now(timezone.utc).isoformat(),'complete':False,'console_logged_out':False,'limits':['Current DB configuration, not runtime memory or actual dye use.','Only ordinary806/807/808; no random dye or pet-target generalization.']}
    try:
        result=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,))
        r.update(rows=result.get('tabular_rows',[]),console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'))
        r['complete']=r['console_logged_out']is True and classify(r['rows'])
    except Exception as e:r['error_type']=type(e).__name__
    r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
    r['complete']=r['complete']and r['source_hashes_stable'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:r[k]for k in ('complete','console_logged_out','source_hashes_stable')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
