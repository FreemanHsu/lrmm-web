"""One fixed read-only SELECT for311, effect, rank3/rank0 and NPC77 sale.
Only configuration, no game connection, DB write or purchase permission.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
from datetime import datetime,timezone
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'docs/evidence/t804-random-enchant-source.json'
ORIGINAL=json.loads(SOURCE.read_text())
ITEMS=(311,)
ROWS={r['item']:r['fields'] for r in ORIGINAL['item_rows']}
FIELDS=tuple(k for k in ROWS[311]if k!='name')
assert len(FIELDS)==49
QUERY=('SELECT '+','.join('COALESCE(i.`'+f+'`,-1)'for f in FIELDS)+
 ',(SELECT COUNT(*) FROM S_Data.s_item d WHERE d.idx=311)'+
 ',(SELECT COUNT(*) FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=311)'+
 ',COALESCE((SELECT e.effective_type FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=311 LIMIT 1),-1)'+
 ',COALESCE((SELECT e.effective_sub_type FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=311 LIMIT 1),-1)'+
 ',COALESCE((SELECT e.effective_value FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=311 LIMIT 1),-1)'+
 ',(SELECT COUNT(*) FROM S_Data.s_ItemRankInfo r WHERE r.rank=0)'+
 ',(SELECT COUNT(*) FROM S_Data.s_ItemRankInfo r WHERE r.rank=3)'+
 ',COALESCE((SELECT r.ect_broken_rate FROM S_Data.s_ItemRankInfo r WHERE r.rank=3 LIMIT 1),-1)'+
 ',(SELECT COUNT(*) FROM S_Data.s_npc n WHERE n.idx=77)'+
 ''.join(',COALESCE((SELECT n.`'+f+'` FROM S_Data.s_npc n WHERE n.idx=77 LIMIT 1),-1)'for f in ('type','birth_zone_idx','birth_zone_x','birth_zone_y','sell_type','sell_ratio'))+
 ',(SELECT COUNT(*) FROM S_Data.s_npc_sale s WHERE s.npc_idx=77 AND s.sale_idx=311)'+
 ',COALESCE((SELECT s.sale_type FROM S_Data.s_npc_sale s WHERE s.npc_idx=77 AND s.sale_idx=311 LIMIT 1),-1)'+
 ',COALESCE((SELECT s.buy_ratio FROM S_Data.s_npc_sale s WHERE s.npc_idx=77 AND s.sale_idx=311 LIMIT 1),-1)'+
 ' FROM S_Data.s_item i WHERE i.idx=311 LIMIT 2;')
EXPECTED=[[int(ROWS[311][f])for f in FIELDS]+[1,1,3,1,0,0,1,60,1,2,57,155,50,2,50,1,2,50]]

def classify_rows(rows):
 return (type(rows)is list and len(rows)==1 and type(rows[0])is list
         and all(type(v)is int for v in rows[0]) and rows==EXPECTED)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();out=a.output.resolve()
 if out.parent!=ROOT/'var' or out.exists():p.error('Fresh direct var output required')
 paths=(Path(__file__).relative_to(ROOT).as_posix(),'tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py',SOURCE.relative_to(ROOT).as_posix(),'docs/evidence/t790-equipment-upgrade-source.json')
 hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
 r=dict(read_only=True,actual_game_server=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=hashes,observed_at_utc=datetime.now(timezone.utc).isoformat(),query=QUERY,fields=list(FIELDS)+['item_count','effect311_count','effect_type','effect_subtype','effect_value','rank0_count','rank3_count','rank3_broken','npc77_count','npc_type','npc_map','npc_x','npc_y','npc_sell_type','npc_sell_ratio','sale_count','sale_type','sale_ratio'],expected_original=EXPECTED,complete=False,console_logged_out=False,limits=['Current configuration only, not loaded memory or actual stock/use.','No purchase, source acquisition, enchant or random sample.'])
 try:
  result=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,));r.update(rows=result.get('tabular_rows',[]),console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'))
  r['complete']=r['console_logged_out']is True and classify_rows(r['rows'])
 except Exception as e:r['error_type']=type(e).__name__
 r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths};r['complete']=r['complete']and r['source_hashes_stable'];out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:r.get(k)for k in ('complete','console_logged_out','source_hashes_stable','error_type')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
