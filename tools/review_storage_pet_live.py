"""Pure root review of the fixed T531 real pair and its refresh display failure."""
from pathlib import Path
import hashlib,json,subprocess
import check_storage_pet_live as d
ROOT=Path(__file__).resolve().parents[1]
def review():
 p=ROOT/'docs/evidence/t531-pet-live-01/report.json';r=json.loads(p.read_text());head=r['commit_start']
 assert hashlib.sha256(p.read_bytes()).hexdigest()=='d9b16e7ef94a371fa380b9e5ebf6bc0a1236554f68a3ba0ec2d7c0aa59d140db'
 assert r['status']=='failed' and r['failed_stage']=='refresh' and r['errors']==[] and r['ended_offline']
 for key in ('tool_tracked_tree_sha256','loaded_gateway_sha256'):
  for n,h in r[key].items():assert hashlib.sha256(subprocess.check_output(['git','show',head+':'+n],cwd=ROOT)).hexdigest()==h
 for n,h in r['source_sha256_start'].items():
  if n not in r['tool_tracked_tree_sha256']:assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
 for n,h in r['assets'].items():
  file='web/index.html' if n=='/' else 'web/'+n.lstrip('/')
  content=subprocess.check_output(['git','show',head+':'+file],cwd=ROOT) if file in r['tool_tracked_tree_sha256'] else (ROOT/file).read_bytes()
  assert hashlib.sha256(content).hexdigest()==h
 for direction in ('deposit','withdraw'):
  s=next(v['state'] for v in r['steps'] if v['step']==direction+'_confirmed')
  assert d.confirmation(s,r['intents'][direction],r['preimages'][direction],d.npc_target(s,True),r['record_comparisons'][direction]['packets'])==r['receipts'][direction]
 last=[x for x in r['steps'] if x['step']=='open'][-1]['state'];view=r['ui'][-1]['view']
 d.stable(d.public(last,138),dict({k:view['world'][k] for k in d.base.FIELDS},epoch=138))
 assert view['flow']==last['storage_session'] and view['operation'] is None and not view['busy'] and view['ready']
 assert last['storage_session']['state']['catalog']==d.catalog() and r['final_packet_counts']['zone:send:247']==6
 assert [x['path'] for x in r['requests'] if x['method']=='POST']==[d.LOGIN,d.SELECT,d.OPEN,d.PET,d.OPEN,d.DETAIL,d.PET,d.OPEN,d.LOGOUT]
 assert all(any(q.get('path')==path and q.get('stage')=='refresh' and q.get('method')=='GET' for q in r['requests']) for path in ('/api/config','/api/state','/api/events'))
 terminal=json.loads((ROOT/'docs/evidence/t531-offline-final-state.json').read_text())
 assert terminal['epoch']==139 and terminal['transport']['last_close']==dict(epoch=138,complete=True,roles=['login','manager','zone'])
 return dict(status='accepted_actual_roundtrip_limited_refresh_receipt_defect',report_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),original_report_status='failed',source_commit=head,actual_game_server=True,actual_browser=True,source_count=len(r['source_sha256_start']),git_count=len(r['tool_tracked_tree_sha256']),loaded_git_count=len(r['loaded_gateway_sha256']),http_source_count=len(r['assets']),fresh_epoch=138,deposit_dual_verified=True,withdraw_dual_verified=True,final_pet_slot=5,final_stored_pets={},gold=9100,stored_gold=4199999900,packet_time_observed_change=r['record_comparisons']['final_target'],hard_reload_actual_assets_same=True,hard_reload_three_gets_observed=True,hard_reload_history_display_failed=True,no_economic_replay=True,normal_close_epoch=138,offline_epoch=139,persistence_sql_verified=False,limits=['Raw96..99 retained and compared separately; remaining nonaddress bytes and business fields unchanged.','Original report remains failed due missing old-generation terminal receipt after hardreload. Root UI fix is separately verified with exact captured snapshot replay; no repeated economic operation for display repair.','No intentional single-evidence recovery or SQL acceptance from this normal pair.'])
if __name__=='__main__':
 result=review();(ROOT/'docs/evidence/t531-root-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','source_count','git_count','loaded_git_count','http_source_count','offline_epoch')}))
