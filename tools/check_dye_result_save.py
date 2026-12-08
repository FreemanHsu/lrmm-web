"""One bounded owned color/GP/source-absence SELECT after normal dye logout. No DB writes."""
import argparse,hashlib,json,subprocess
from datetime import datetime,timezone
from pathlib import Path
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
ROOT=Path(__file__).resolve().parents[1]
OWNER="h.id_idx=1 AND h.hero_order=0 AND BINARY h.name=BINARY 'arlen1707'"
QUERY=("SELECT h.id_idx,h.hero_order,h.avatar_head,h.gold,(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=0),(SELECT COUNT(*) FROM gamedata.u_item i WHERE i.id_idx=1 AND i.hero_order=0 AND i.socket_type=0 AND i.socket_num=17),(SELECT COUNT(*) FROM gamedata.u_item i WHERE i.id_idx=1 AND i.hero_order=0 AND i.item_idx=806) FROM gamedata.u_hero h WHERE "+OWNER+" LIMIT 2;")

def expected_rows(report):
    if report.get('actual_game_server')is not True or report.get('synthetic_events')is not False or report.get('status')!='observed_confirmed_requires_asset_review':raise ValueError('Confirmed real source report required')
    terminal=report['terminal_state']
    if terminal['phase']!='offline' or terminal['connected'] or terminal['transport']['last_close']['complete'] is not True:raise ValueError('Normal close required')
    states=[x['state']for x in report['steps']if x['step']=='final_assets']
    if len(states)!=1:raise ValueError('Exactly one final asset state required')
    w=states[0]['world'];p=w['player'];op=report['use_receipt']
    if (p['name']!='arlen1707' or op['status']!='confirmed' or op['source_slot']!=17 or op['item']['item']!=806 or p['color']!=8569 or '17' in w['inventory']['pocket']):raise ValueError('Exact ordinary806/slot17 completed use required')
    # Query counts all ownership locations. Require no remaining806 anywhere
    # in the complete bag/equipment view for this selected absence check.
    if any(r['item']==806 for group in w['inventory'].values()if isinstance(group,dict) for r in group.values()if isinstance(r,dict)):raise ValueError('Additional806 requires separate selected query')
    return [[1,0,p['color'],p['gold'],1,0,0]]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--report',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    source=a.report.resolve();out=a.output.resolve()
    if not source.is_relative_to(ROOT) or not out.is_relative_to(ROOT/'var') or out.exists():p.error('In-repository report and fresh var output required')
    raw=source.read_bytes();expected=expected_rows(json.loads(raw))
    paths=(Path(__file__).relative_to(ROOT).as_posix(),'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py')
    hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
    r={'read_only':True,'actual_game_server':False,'query':QUERY,'report':str(source.relative_to(ROOT)),'report_sha256':hashlib.sha256(raw).hexdigest(),'expected':expected,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_sha256':hashes,'observed_at_utc':datetime.now(timezone.utc).isoformat(),'complete':False,'console_logged_out':False,'limits':['Only owned hair color, GP and source/item absence; not a full database snapshot or crash-durability proof.','Single post-logout selected observation, not a preimage or save queue barrier.']}
    try:
        q=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,))
        r.update(rows=q.get('tabular_rows',[]),console_logged_out=q['console_logged_out'],diagnostic=q.get('diagnostic'))
        r['complete']=r['console_logged_out']is True and type(r['rows'])is list and all(type(row)is list and all(type(v)is int for v in row)for row in r['rows']) and r['rows']==expected
    except Exception as e:r['error_type']=type(e).__name__
    r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths} and source.read_bytes()==raw
    r['complete']=r['complete'] and r['source_hashes_stable'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:r[k]for k in ('complete','console_logged_out','source_hashes_stable')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
