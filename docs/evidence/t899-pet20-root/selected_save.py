"""One fixed owned-pet SELECT after the actual failed20/recall/normal logout.

Reuses the shared echo-safe transport. No game action or database mutation.
"""
import argparse,hashlib,json,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
from check_enchant_result_save import offline

OWNER='p.id_idx=h.id_idx AND p.hero_order=h.hero_order'
SELECTED=OWNER+' AND p.position=1 AND p.hench_order=1'
FIELDS=('monster_type','baselevel','sex','state','hp','mp','item_slot_total')
QUERY=('SELECT h.id_idx,h.hero_order,h.hero_type,h.gold,'
 '(SELECT COUNT(*) FROM gamedata.u_hero c WHERE c.id_idx=1 AND c.hero_order=2),'
 '(SELECT COUNT(*) FROM gamedata.u_hench_1 p WHERE '+OWNER+'),'
 '(SELECT COUNT(*) FROM gamedata.u_hench_1 p WHERE '+OWNER+' AND p.position=0),'
 '(SELECT COUNT(*) FROM gamedata.u_hench_1 p WHERE '+SELECTED+'),'+
 ','.join('COALESCE((SELECT p.`'+f+'` FROM gamedata.u_hench_1 p WHERE '+SELECTED+' LIMIT 1),-1)' for f in FIELDS)+','
 '(SELECT COUNT(*) FROM gamedata.u_hench_1 p WHERE '+OWNER+' AND p.position=1 AND p.hench_order=6)'
 " FROM gamedata.u_hero h WHERE h.id_idx=1 AND h.hero_order=2 AND h.hero_type=0 AND BINARY h.name=BINARY '1707120702' LIMIT 2;")

def expectation(r):
 assert r['actual_game_server'] is True and r['synthetic_events'] is False
 assert r['status']=='observed_failed_requires_root_review' and r['actual_outcome']=='failed'
 assert r['ended_offline'] and r['normal_close_verified'] and r['source_hashes_stable'] and not r['errors']
 assert r['cast_receipt']['status']=='failed' and r['cast_receipt']['raw_result']==0 and not r['cast_receipt']['mp_observed']
 assert sum(q['path']=='/api/skill/pet-target' for q in r['requests'])==1
 assert r['cast_send_delta']=={'zone:send:152':1}
 states={x['step']:x['state'] for x in r['steps']}
 assert len(states)==len(r['steps'])
 selected=[]
 for label in ('recall_result','recovered','relogged','final_assets'):
  s=states[label];w=s['world'];p=w['pets']['1:1']
  assert s['ready'] and s['phase']=='online' and w['player']['name']=='1707120702'
  assert len(w['pets'])==6 and all(v['storage']==1 for v in w['pets'].values()) and '1:6' not in w['pets']
  assert (p['resource'],p['level'],p['stats'][10],p['stats'][11])==(208,16,131,50)
  selected.append([1,2,0,w['player']['gold'],1,6,0,1,p['resource'],p['level'],p['sex'],p['variant'],p['stats'][10],p['stats'][11],p['equipment_slots'],0])
 assert all(x==selected[0] for x in selected)
 terminal=r['terminal_state'];assert terminal['phase']=='offline' and terminal['world'] is None and not terminal['connected'] and terminal['transport']['last_close']['complete']
 return selected[0],terminal['epoch']

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--report',type=Path,required=True);p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 out=a.output.resolve();assert a.execute and out.parent==ROOT/'var' and not out.exists()
 source=a.report.resolve();data=source.read_bytes();r=json.loads(data);want,epoch=expectation(r)
 raw=source.with_name('packets.ndjson').read_bytes();assert hashlib.sha256(raw).hexdigest()==r['raw_sha256']
 offline(epoch)
 paths=(Path(__file__).relative_to(ROOT).as_posix(),'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','tools/check_enchant_result_save.py')
 def hashes():return {s:hashlib.sha256((ROOT/s).read_bytes()).hexdigest() for s in paths}
 h=hashes();result=dict(read_only=True,actual_game_server=False,query=QUERY,expected=want,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=h,report_sha256=hashlib.sha256(data).hexdigest(),raw_sha256=r['raw_sha256'],observed_at_utc=datetime.now(timezone.utc).isoformat(),complete=False,console_logged_out=False,limits=['Only selected pocket1 type/level/sex/state/HPMP/equipment-slot count, old pocket6 absence, owned total/active count and GP; not full database or permanent serial mapping.','Actual failed result0 only; no claim for success, resistance, debit persistence or crash durability.'])
 try:
  reply=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,))
  result.update(rows=reply.get('tabular_rows',[]),console_logged_out=reply['console_logged_out']);offline(epoch)
  result['complete']=result['console_logged_out'] is True and result['rows']==[want] and all(type(v)is int for v in result['rows'][0])
 except Exception as e:result['error_type']=type(e).__name__
 result['source_hashes_stable']=hashes()==h;result['report_stable']=source.read_bytes()==data and source.with_name('packets.ndjson').read_bytes()==raw
 result['complete']=result['complete'] and result['source_hashes_stable'] and result['report_stable']
 out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result.get(k) for k in ('complete','console_logged_out','source_hashes_stable','report_stable','error_type')}));return 0 if result['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
