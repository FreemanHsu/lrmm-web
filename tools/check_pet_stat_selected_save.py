"""One root-only numeric SELECT of owned arlen pet0 and ordinary3704 slot18.

No game connection, mutation, retry, arbitrary query, credentials in output or
full save claim. Invoke only after root's normal offline and port checks.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
from datetime import datetime,timezone
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
ROOT=Path(__file__).resolve().parents[1]
OWNER="c.id_idx=1 AND c.hero_order=0 AND BINARY c.name=BINARY 'arlen1707'"
QUERY=("SELECT 7510,h.id_idx,h.hero_order,h.monster_type,h.position,h.hench_order,h.hp,h.mp,(SELECT COUNT(*) FROM gamedata.u_hench_1 x WHERE x.id_idx=1 AND x.hero_order=0 AND x.position=0 AND x.hench_order=0) FROM gamedata.u_hench_1 h JOIN gamedata.u_hero c ON c.id_idx=h.id_idx AND c.hero_order=h.hero_order WHERE "+OWNER+" AND h.position=0 AND h.hench_order=0 AND h.monster_type=1318 UNION ALL SELECT 7511,i.id_idx,i.hero_order,i.item_idx,i.socket_type,i.socket_num,i.count,i.duration,(SELECT COUNT(*) FROM gamedata.u_item x WHERE x.id_idx=1 AND x.hero_order=0 AND x.socket_type=0 AND x.socket_num=18) FROM gamedata.u_item i JOIN gamedata.u_hero c ON c.id_idx=i.id_idx AND c.hero_order=i.hero_order WHERE "+OWNER+" AND i.socket_type=0 AND i.socket_num=18 AND i.item_idx=3704 LIMIT 4;")

def inspect(rows):
 if type(rows)is not list or len(rows)!=2 or any(type(r)is not list or len(r)!=9 or any(type(v)is not int for v in r)for r in rows):raise ValueError('Incomplete numeric selected rows')
 pets=[r for r in rows if r[:6]==[7510,1,0,1318,0,0] and r[8]==1];items=[r for r in rows if r[:6]==[7511,1,0,3704,0,18] and r[8]==1]
 if len(pets)!=1 or len(items)!=1 or not all(0<=v<=65535 for v in pets[0][6:8]) or not 0<items[0][6]<=1000 or items[0][7]!=0:raise ValueError('Selected identity or fields differ')
 return dict(pet_hp=pets[0][6],pet_mp=pets[0][7],ordinary3704_count=items[0][6])

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();out=a.output.resolve()
 if not a.execute or out.parent!=ROOT/'var' or out.exists():p.error('Explicit execution and fresh direct var output required')
 files=('tools/check_pet_stat_selected_save.py','tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py','docs/evidence/t747-pet-item-actual02/report.json')
 hashes={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in files}
 actual=json.loads((ROOT/files[-1]).read_text());assert actual['normal_close_verified'] and actual['terminal_state']['phase']=='offline' and actual['terminal_state']['epoch']==377 and actual['normal_logout_first']
 r=dict(read_only=True,actual_game_server=False,query=QUERY,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=hashes,observed_at_utc=datetime.now(timezone.utc).isoformat(),complete=False,console_logged_out=False,limits=['Current selected SQL fields only; not a save-queue barrier, transaction or full-save proof.','No SQL preimage and no additional item consumption; observations follow normaloffline377.','Existing pinned schema names reused; owner/name/slots/types and unique rows checked.'])
 try:
  result=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,));r.update(rows=result.get('tabular_rows',[]),console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'));r['selected']=inspect(r['rows']);r['complete']=r['console_logged_out']is True
 except Exception as e:r['error_type']=type(e).__name__
 r['source_hashes_stable']=hashes=={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in files};r['complete']=r['complete']and r['source_hashes_stable'];out.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:r.get(k)for k in ('complete','console_logged_out','selected','error_type')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
