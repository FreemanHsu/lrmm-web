"""One numeric SELECT of owned slot2 GP/SP and all learned rows after normal logout.
Reuses the private console transport. Never writes DB or reconnects the game.
"""
import argparse,hashlib,json,subprocess
from datetime import datetime,timezone
from pathlib import Path
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
ROOT=Path(__file__).resolve().parents[1]
OWNER="h.id_idx=1 AND h.hero_order=2 AND BINARY h.name=BINARY '1707120702'"
QUERY=("SELECT 0,COALESCE(h.gold,-1),COALESCE(h.skill_point,-1),0,(SELECT COUNT(*) FROM gamedata.u_hero h WHERE "+OWNER+") FROM gamedata.u_hero h WHERE "+OWNER+
       " UNION ALL SELECT 1,COALESCE(s.skillIndex,-1),COALESCE(s.skillLevel,-1),COALESCE(s.skillPoint,-1),(SELECT COUNT(*) FROM gamedata.u_HeroSkill d WHERE d.heroIndex=s.heroIndex AND d.heroSocketNum=s.heroSocketNum AND d.skillIndex=s.skillIndex) FROM gamedata.u_HeroSkill s WHERE s.heroIndex=1 AND s.heroSocketNum=2 AND EXISTS(SELECT 1 FROM gamedata.u_hero h WHERE "+OWNER+") ORDER BY 1,2 LIMIT 34;")

def expected_rows(report):
    if not (report.get('status')=='passed' and report.get('actual_game_server') is True and report.get('synthetic_events') is False
            and report.get('ended_offline') is True and report.get('normal_close_verified') is True
            and report.get('source_hashes_stable') is True and not report.get('errors')):raise ValueError('Completed actual owned learning required')
    terminal=report['terminal_state']
    if terminal['phase']!='offline' or terminal['connected'] or terminal['transport']['last_close']['complete'] is not True:raise ValueError('Normal close required')
    states=[x['state'] for x in report['steps'] if x['step']=='recovered']
    if len(states)!=1:raise ValueError('Exactly one recovered result required')
    w=states[0]['world'];p=w['player'];skills=w['skills']
    if p['name']!='1707120702' or p['type']!=0 or not w['skills_snapshot_complete']:raise ValueError('Owned complete skill state required')
    if len(skills)>31 or len({s['skill']for s in skills})!=len(skills):raise ValueError('Unique bounded skills required')
    rows=[[0,p['gold'],w['skill_points'],0,1]]+[[1,s['skill'],s['level'],s['allocated_sp'],1]for s in sorted(skills,key=lambda s:s['skill'])]
    if any(type(v)is not int or v<0 for row in rows for v in row):raise ValueError('Nonnegative exact integer state required')
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--report',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    source=a.report.resolve();out=a.output.resolve()
    if not source.is_relative_to(ROOT) or not out.is_relative_to(ROOT/'var') or out.exists():p.error('In-repository report and fresh var output required')
    raw=source.read_bytes();expected=expected_rows(json.loads(raw))
    paths=(Path(__file__).relative_to(ROOT).as_posix(),'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py')
    hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
    r={'read_only':True,'actual_game_server':False,'query':QUERY,'report':str(source.relative_to(ROOT)),'report_sha256':hashlib.sha256(raw).hexdigest(),'expected':expected,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_sha256':hashes,'observed_at_utc':datetime.now(timezone.utc).isoformat(),'complete':False,'console_logged_out':False,'limits':['Only selected owned GP/SP and full skill rows; not a full database snapshot or transaction/crash durability proof.','Original compressed MYD learning fields remain undecoded; this is actual saved result.']}
    try:
        q=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,))
        r.update(rows=q.get('tabular_rows',[]),console_logged_out=q['console_logged_out'],diagnostic=q.get('diagnostic'))
        r['complete']=r['console_logged_out']is True and type(r['rows'])is list and all(type(row)is list and all(type(v)is int for v in row)for row in r['rows']) and r['rows']==expected
    except Exception as e:r['error_type']=type(e).__name__
    r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths} and source.read_bytes()==raw
    r['complete']=r['complete'] and r['source_hashes_stable'];out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:r[k]for k in ('complete','console_logged_out','source_hashes_stable')}));return 0 if r['complete']else 1
if __name__=='__main__':raise SystemExit(main())
