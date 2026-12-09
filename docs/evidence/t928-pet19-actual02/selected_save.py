"""One bounded fixed owned-roster SELECT, using shared echo-safe transport."""
import argparse,hashlib,json,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_inventory_save import load_credentials
from check_enchant_result_save import offline
QUERY=("SELECT h.id_idx,h.hero_order,h.hero_type,h.gold,p.position,p.hench_order,p.monster_type,p.baselevel,p.sex,p.state,p.hp,p.mp,p.item_slot_total FROM gamedata.u_hero h JOIN gamedata.u_hench_1 p ON p.id_idx=h.id_idx AND p.hero_order=h.hero_order WHERE h.id_idx=1 AND h.hero_order=0 AND h.hero_type=0 AND BINARY h.name=BINARY 'arlen1707' ORDER BY p.position,p.hench_order LIMIT 25;")
def expected(r):
 assert r['status']=='observed_confirmed_requires_root_review' and r['actual_outcome']=='confirmed'
 assert r['ended_offline'] and r['normal_close_verified'] and r['terminal_state']['epoch']==540 and r['terminal_state']['world']is None
 assert r['cast_receipt']['skill']==19 and r['cast_receipt']['raw_result']==1 and r['cast_send_delta']=={'zone:send:152':1}
 assert sum(q['path']=='/api/skill/pet-target'for q in r['requests'])==1 and not any(q['path'].startswith('/api/pets/')for q in r['requests'])
 w=next(z['state']['world']for z in r['steps']if z['step']=='relogged')
 assert w['player']['name']=='arlen1707' and len(w['pets'])==8 and w['pets']['0:0']['resource']==543 and w['pets']['1:5']['resource']==1318
 return [[1,0,0,w['player']['gold'],p['storage'],p['slot'],p['resource'],p['level'],p['sex'],p['variant'],*p['stats'][10:12],p['equipment_slots']]for _,p in sorted(w['pets'].items())]
def compare(rows,want):
 assert type(rows)is list and len(rows)==8 and all(type(r)is list and len(r)==13 and all(type(v)is int for v in r)for r in rows)
 assert len({tuple(r[4:6])for r in rows})==8
 identity=all(a[:10]+a[12:]==b[:10]+b[12:]for a,b in zip(rows,want))
 return dict(roster_placement_and_identity=identity,gold=all(a[3]==b[3]for a,b in zip(rows,want)),vital_differences=[dict(storage=a[4],slot=a[5],resource=a[6],sql_hp_mp=a[10:12],last_public_hp_mp=b[10:12])for a,b in zip(rows,want)if a[10:12]!=b[10:12]])
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve()
 assert a.execute and out.parent==ROOT/'var' and not out.exists()
 folder=Path(__file__).parent;data=(folder/'report.json').read_bytes();r=json.loads(data);raw=(folder/'packets.ndjson').read_bytes();assert hashlib.sha256(raw).hexdigest()==r['raw_sha256'];want=expected(r);offline(540)
 paths=[Path(__file__).relative_to(ROOT).as_posix(),'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','tools/check_enchant_result_save.py']
 def hashes():return {s:hashlib.sha256((ROOT/s).read_bytes()).hexdigest()for s in paths}
 h=hashes();result=dict(read_only=True,query=QUERY,expected=want,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=h,report_sha256=hashlib.sha256(data).hexdigest(),raw_sha256=r['raw_sha256'],observed_at_utc=datetime.now(timezone.utc).isoformat(),complete=False,console_logged_out=False,limits=['Only current eight owned pet placements/types/levels/sex/state/HPMP/equipment-slot count and GP; no full database, serial identity or equipment-duration SQL claim.','One read after normaloffline540; no SQL preimage/transaction/save-queue barrier or crash durability claim.'])
 try:
  reply=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,));result.update(rows=reply.get('tabular_rows',[]),console_logged_out=reply['console_logged_out']);offline(540)
  result['comparison']=compare(result['rows'],want)
  result['complete']=result['console_logged_out']is True and result['comparison']['roster_placement_and_identity'] and not result['comparison']['vital_differences']
 except Exception as e:result['error_type']=type(e).__name__
 result['source_hashes_stable']=h==hashes();result['report_stable']=(folder/'report.json').read_bytes()==data and(folder/'packets.ndjson').read_bytes()==raw
 result['complete']=result['complete']and result['source_hashes_stable']and result['report_stable'];out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result.get(k)for k in ('complete','console_logged_out','comparison','error_type')},ensure_ascii=False));return 0 if result['complete']else 1
if __name__=='__main__':raise SystemExit(main())
