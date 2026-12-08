"""One bounded numeric SELECT for original875/201/5910 and exact875 effect.
Only configuration, no game connection, DB write or purchase permission.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
from datetime import datetime,timezone
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'docs/evidence/t790-enchant-acquisition.json'
ORIGINAL=json.loads(SOURCE.read_text())
ITEMS=(201,875,5910)
ROWS={int(r['fields']['idx']):r['fields']for r in ORIGINAL['item_rows']}
FIELDS=tuple(k for k in ROWS[875]if k!='name')
assert len(FIELDS)==49 and set(ITEMS)<=ROWS.keys()
QUERY=('SELECT '+','.join('COALESCE(i.`'+f+'`,-1)'for f in FIELDS)+
 ',(SELECT COUNT(*) FROM S_Data.s_item d WHERE d.idx=i.idx)'+
 ',(SELECT COUNT(*) FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=875)'+
 ',COALESCE((SELECT e.effective_type FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=875 LIMIT 1),-1)'+
 ',COALESCE((SELECT e.effective_sub_type FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=875 LIMIT 1),-1)'+
 ',COALESCE((SELECT e.effective_value FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=875 LIMIT 1),-1)'+
 ' FROM S_Data.s_item i WHERE i.idx IN (201,875,5910) ORDER BY i.idx LIMIT 4;')
EXPECTED=[[int(ROWS[item][f])for f in FIELDS]+[1,1,3,1,0]for item in ITEMS]


def classify_rows(rows):
 # s_item idx is ordered by the deployed column's text semantics. Identity,
 # uniqueness and every numeric value matter; SQL row order is not a rule.
 if type(rows)is not list or len(rows)!=len(ITEMS):return False
 if any(type(row)is not list or len(row)!=len(FIELDS)+5 or any(type(v)is not int for v in row)for row in rows):return False
 index=FIELDS.index('idx');by_id={row[index]:row for row in rows}
 return len(by_id)==len(ITEMS) and set(by_id)==set(ITEMS) and [by_id[item]for item in ITEMS]==EXPECTED

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();out=a.output.resolve()
 if out.parent!=ROOT/'var' or out.exists():p.error('Fresh direct var output required')
 paths=(Path(__file__).relative_to(ROOT).as_posix(),'tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py',SOURCE.relative_to(ROOT).as_posix(),'docs/evidence/t790-equipment-upgrade-source.json')
 hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
 r=dict(read_only=True,actual_game_server=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=hashes,observed_at_utc=datetime.now(timezone.utc).isoformat(),query=QUERY,fields=list(FIELDS)+['item_count','effect875_count','effect875_type','effect875_sub_type','effect875_value'],expected_original=EXPECTED,complete=False,console_logged_out=False,limits=['Current configuration only, not loaded memory or actual stock/use.','No purchase, source acquisition, enchant or random sample.'])
 try:
  result=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,));r.update(rows=result.get('tabular_rows',[]),console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'))
  r['complete']=r['console_logged_out']is True and classify_rows(r['rows'])
 except Exception as e:r['error_type']=type(e).__name__
 r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths};r['complete']=r['complete']and r['source_hashes_stable'];out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:r.get(k)for k in ('complete','console_logged_out','source_hashes_stable','error_type')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
