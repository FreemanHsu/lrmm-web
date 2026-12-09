"""Fixed owned arlen GP/SP, full skills and bag/equipment counts after normal logout.

Shared read-only console; no game login, arbitrary SQL, DB writes or retries.
Options/durations/pets and crash durability are deliberately not claimed.
"""
import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
from check_enchant_result_save import offline, require

ROOT = Path(__file__).resolve().parents[1]
OWNER = "h.id_idx=1 AND h.hero_order=0 AND BINARY h.name=BINARY 'arlen1707'"
QUERY = ("SELECT 0,COALESCE(h.gold,-1),COALESCE(h.skill_point,-1),0,(SELECT COUNT(*) FROM gamedata.u_hero h WHERE "+OWNER+") FROM gamedata.u_hero h WHERE "+OWNER+
 " UNION ALL SELECT 1,COALESCE(s.skillIndex,-1),COALESCE(s.skillLevel,-1),COALESCE(s.skillPoint,-1),(SELECT COUNT(*) FROM gamedata.u_HeroSkill d WHERE d.heroIndex=s.heroIndex AND d.heroSocketNum=s.heroSocketNum AND d.skillIndex=s.skillIndex) FROM gamedata.u_HeroSkill s WHERE s.heroIndex=1 AND s.heroSocketNum=0 AND EXISTS(SELECT 1 FROM gamedata.u_hero h WHERE "+OWNER+")"+
 " UNION ALL SELECT 2,COALESCE(i.item_idx,-1),i.socket_type,i.socket_num,COALESCE(i.count,-1) FROM gamedata.u_item i WHERE i.id_idx=1 AND i.hero_order=0 AND i.socket_type IN (0,2) AND EXISTS(SELECT 1 FROM gamedata.u_hero h WHERE "+OWNER+") ORDER BY 1,2,3,4 LIMIT 160;")


def expected(report, observation=None):
    final = observation or report
    require((report.get('status') in ('confirmed_flow_recovery_relogin','learning_allocation_verified_cast_not_attempted') or
             observation is not None and report.get('status')=='stopped_requires_root_review' and report.get('failure',{}).get('message')=='Non-collision invalidation or replan budget exhausted')
            and report.get('actual_game_server') is True and report.get('synthetic_events') is False
            and all(report.get(k) is True for k in ('ended_offline','normal_close_verified','source_hashes_stable'))
            and not report.get('errors') and not report.get('cleanup_error') and not report.get('final_check_error'),
            'Actual complete normally closed flow required')
    if observation is not None:
        require(observation.get('status')=='observed_normal_entry_and_close' and observation.get('zero_business_intents') is True
                and all(observation.get(k) is True for k in ('actual_game_server','ended_offline','normal_close_verified','source_hashes_stable'))
                and observation.get('synthetic_events') is False and not observation.get('errors') and not observation.get('cleanup_error'),
                'Independent normal zero-business observation required')
    terminal=final['terminal_state']
    require(terminal['phase']=='offline' and terminal['world'] is None and terminal['connected'] is False
            and terminal['transport']['zone_connections']==0 and terminal['transport']['last_close']['complete'] is True,
            'Normal offline proof required')
    states={}
    for label in ('fresh_entry','relogged'):
        rows=[x['state'] for x in (observation or report)['steps'] if x['step']=='final_assets'] if label=='relogged' and observation is not None else [x['state'] for x in report['steps'] if x['step']==label]
        require(len(rows)==1 and rows[0]['ready'] is True,'Unique complete source state required')
        states[label]=rows[0]['world']
    before,after=states['fresh_entry'],states['relogged']
    for world in (before,after):
        require(world['player']['name']=='arlen1707' and world['player']['type']==0
                and world['skills_snapshot_complete'] is True,'Owned full skill state required')
    require(all(report['stages'][k] is True for k in ('learned','allocated')),'Three confirmed prerequisites required')
    for kind,path in (('learned','/api/skills/learn'),('allocated','/api/skills/allocate')):
        rows=[q for q in report['requests'] if q['path']==path]; require(len(rows)==1,'Exactly one asset intent required')
        receipt=report['receipts'][kind]
        if kind=='returned':receipt=receipt['operation']
        require(receipt['status']=='confirmed' and receipt['request_id']==rows[0]['body']['request_id'],'Exact confirmed receipt required')
    require(after['player']['gold']==before['player']['gold']-70000 and after['skill_points']==before['skill_points']-5,
            'Exact current learning/point expenditure required')
    skills=lambda w:sorted(w['skills'],key=lambda v:v['skill'])
    require(not any(v['skill']==9 for v in before['skills']) and skills(after)==sorted(before['skills']+[dict(skill=9,level=1,allocated_sp=5)],key=lambda v:v['skill']), 'Exact one newly allocated skill required')
    inventory=lambda w:sorted([[2,i['item'],kind,int(slot),i['count']] for name,kind in (('pocket',0),('equipment',2)) for slot,i in w['inventory'][name].items()])
    wanted=inventory(before); source=before['inventory']['pocket']['1']
    require(source['item']==8593 and source['count']>0,'Actual return source required')
    row=[2,8593,0,1,source['count']];require(wanted.count(row)==1,'Unique source slot required')
    returns=[q for q in report['requests'] if q['path']=='/api/inventory/use-return-scroll']
    if report['stages']['returned']:
        require(len(returns)==1 and report['receipts']['returned']['operation']['status']=='confirmed','One confirmed return required')
        wanted.remove(row)
        if source['count']>1:wanted.append([2,8593,0,1,source['count']-1])
    else:
        require(before['map']=='057' and not returns and report.get('return_skipped'),'Fresh057 skips return without expenditure')
    require(inventory(after)==sorted(wanted),'All bag/equipment counts and slots differ')
    result=[[0,after['player']['gold'],after['skill_points'],0,1]]+[[1,s['skill'],s['level'],s['allocated_sp'],1] for s in skills(after)]+inventory(after)
    require(len(result)<160 and all(type(v)is int and v>=0 for row in result for v in row),'Bounded exact integer expected rows required')
    return sorted(result)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',required=True,type=Path);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--observation',type=Path);a=p.parse_args()
    source=a.report.resolve();out=a.output.resolve()
    require(source.is_relative_to(ROOT) and out.parent==ROOT/'var' and not out.exists(),'Local report and fresh var output required')
    data=source.read_bytes();r=json.loads(data)
    observation_data=a.observation.read_bytes() if a.observation else None
    observation=json.loads(observation_data) if observation_data else None
    observation_raw=a.observation.with_name('packets.ndjson').read_bytes() if a.observation else None
    if observation is not None: require(hashlib.sha256(observation_raw).hexdigest()==observation['raw_sha256'],'Observation RX drift')
    want=expected(r,observation);raw=source.with_name('packets.ndjson').read_bytes()
    require(hashlib.sha256(raw).hexdigest()==r['raw_sha256'],'RX proof drift');epoch=(observation or r)['terminal_state']['epoch'];offline(epoch)
    files=(Path(__file__).relative_to(ROOT).as_posix(),'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','tools/check_enchant_result_save.py')
    hashes=lambda:{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files}
    before=hashes();result=dict(read_only=True,query=QUERY,expected=want,report_sha256=hashlib.sha256(data).hexdigest(),raw_sha256=r['raw_sha256'],source_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True,cwd=ROOT).strip(),source_sha256=before,observed_at_utc=datetime.now(timezone.utc).isoformat(),complete=False,console_logged_out=False,limits=['Selected GP/SP/full skill rows and all bag/equipment item/count/slot only; no options/durations/pets or full database claim.','Normal logout/relogin observation, not crash or save-queue durability proof.'])
    if observation is not None:result.update(observation_sha256=hashlib.sha256(observation_data).hexdigest(),observation_raw_sha256=observation['raw_sha256'])
    try:
        reply=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,));rows=reply.get('tabular_rows',[])
        result.update(rows=rows,console_logged_out=reply['console_logged_out']);offline(epoch)
        result['complete']=reply['console_logged_out'] is True and type(rows)is list and all(type(row)is list and len(row)==5 and all(type(v)is int for v in row)for row in rows) and rows==want
    except Exception as e:result['error_type']=type(e).__name__
    result['source_hashes_stable']=before==hashes();result['report_stable']=source.read_bytes()==data and source.with_name('packets.ndjson').read_bytes()==raw
    if observation is not None:result['report_stable']=result['report_stable'] and a.observation.read_bytes()==observation_data and a.observation.with_name('packets.ndjson').read_bytes()==observation_raw
    result['complete']=result['complete'] and result['source_hashes_stable'] and result['report_stable']
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result.get(k) for k in ('complete','console_logged_out','source_hashes_stable','error_type')}));return 0 if result['complete'] else 1

if __name__=='__main__':raise SystemExit(main())
