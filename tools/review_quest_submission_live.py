"""Offline root review of T592 actual submission; no network or gameplay writes."""
from pathlib import Path
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'gateway'))
from entry import map_entry
from gameplay import inventory_entry
from npc import npc_dialog
from quest_state import parse_quest_snapshot,parse_quest_update

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def review(directory,terminal):
 r=json.loads((directory/'report.json').read_text());t=json.loads(terminal.read_text())
 assert r['status']=='passed' and r['actual_game_server'] and r['real_browser'] and not r['synthetic_events']
 assert all(r[k] is True for k in ('ended_offline','normal_close_verified','protected_assets_verified','source_hashes_stable','protected_assets_unchanged','quest1_completed','post_submit_reentry_verified','cancel_zero_POST','completed_menu_no_repeat','same_session_refresh_zero_POST'))
 assert not r['errors'] and not r['root_action_required'] and not r['budget']['poisoned']
 assert r['budget']['counts']=={'/api/login':1,'/api/characters/select':1,'/api/move':18,'/api/npc/open':2,'/api/quests/action':1,'/api/npc/close':2,'/api/resync':1,'/api/logout':1}
 tracked=set(subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines());checked=0
 for p,h in r['source_sha256'].items():
  if p in tracked:
   assert hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest()==h,p;checked+=1
  else:assert sha(ROOT/p)==h,p
 for p,h in r['static_sha256'].items():assert sha(ROOT/'web'/p)==h,p
 for s in r['screenshots']:assert sha(directory/s['file'])==s['sha256']
 code=subprocess.check_output(['git','show',r['source_commit']+':tests/browser/test_quest_submit_live.py'],cwd=ROOT,text=True)
 ns={'__file__':str(ROOT/'tests/browser/test_quest_submit_live.py'),'__name__':'frozen_review'};exec(compile(code,'frozen_review','exec'),ns)
 steps={s['step']:s['state'] for s in r['steps']};assert len(steps)==len(r['steps'])
 reference=ns['historical']()
 for name,s in steps.items():
  if s.get('world'):ns['assets'](reference,s,[{'1':1},{'1':2}])
 last=steps['before_normal_close'];sub=r['submission'];op=r['submit_receipt']
 assert sub['before']==steps['before_submit'] and sub['after']==steps['submit_terminal']
 assert sub['receipt']==op==ns['receipt'](sub['after'],sub['body']) and op['status']=='confirmed'
 assert sub['before']['world']['quests']=={'1':1} and sub['after']['world']['quests']=={'1':2}
 assert [q['body'] for q in r['requests'] if q['path']=='/api/quests/action']==[sub['body']]
 assert op['request_id']=='277e41ab-ce2f-4b9a-879c-2f5917650301' and op['epoch']==193
 ns['prior_receipt'](op,steps['after_owned_recovery']);ns['prior_receipt'](op,last)
 ns['audit'](steps['before_resync'],moves=18,menus=3,updates=1,gates=1)
 ns['audit'](last,moves=0,menus=0,updates=0,gates=0)
 assert r['recovery']['prior_connection_close']==dict(epoch=192,complete=True,roles=['login','manager','zone'])
 ns['offline'](t,195,attempt=194,zones=1,retry=1)
 assert {k:v for k,v in t.items() if k!='bridge_ms'}=={k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}
 raw=directory/'transition-packets-epochs192-194.ndjson';rows=[json.loads(x) for x in raw.read_text().splitlines()]
 entries=[];snapshots=[];updates=[];dialogs=[];bags=[];b0=[]
 for x in rows:
  assert set(x)=={'epoch','received_ms','data'} and x['epoch'] in (192,193,194)
  b=bytes.fromhex(x['data']);e=x['epoch']
  assert b[0] in (0x66,0x67,0x68,0x6a,0x6c,0x6d,0x78,0x77,0xb0,0x42,0x43,0xa7)
  if b[0]==0x66:
   p=map_entry(b,x['received_ms']);p['player'].update(hp=p['player']['stats'][10],max_hp=p['player']['stats'][12])
   assert p['player']==steps['entry_'+str(e)]['world']['player'];entries.append([e,p['map'],p['player']['cell']])
  if b[0]==0x68:bags.append([e,inventory_entry(b)])
  if b[0]==0x43:snapshots.append([e,parse_quest_snapshot(b)])
  if b[0]==0x42:updates.append([e,parse_quest_update(b)])
  if b[0]==0xa7:dialogs.append(npc_dialog(b));assert e==193
  if b[0]==0xb0:b0.append(e)
 assert entries==[[192,'003',[186,53]],[193,'057',[173,85]],[194,'057',[173,85]]]
 assert b0==[192] and snapshots==[[192,{'1':1}],[193,{'1':1}],[194,{'1':2}]]
 assert updates==[[193,{'quest':1,'state':2}]] and len(dialogs)==3 and dialogs[1]==op['observed']['dialog']
 assert [d['options'] for d in dialogs]==[[{'id':12,'text':'好的','text_encoding_valid':True}],[],[]]
 assert bags==[[e,reference['inventory']] for e in (192,193,194)]
 assert all(sum(x['epoch']==e and x['data'].startswith('67') for x in rows)==6 for e in (192,193,194))
 wires=[x for x in r['events'] if x['type']=='wire_update'];assert len(wires)==len(r['walks'])==18
 for w,event in zip(r['walks'],wires):
  assert w['actual_wire_update']==event and event['epoch']==192 and event['position_valid'] is True
  assert event['target']==w['plan']['target'] and event['request_id']==w['response']['request_id']
 assert last['world']['quests']=={'1':2} and last['world']['player']['gold']==282476
 from quest_bead_save_model import resolved_operations
 resolved_operations(last)
 return dict(status='verified_actual_task1_submission_and_recovery',source_commit=r['source_commit'],
  actual_game_server=True,actual_browser=True,report_sha256=sha(directory/'report.json'),terminal_sha256=sha(terminal),
  source_files_checked=len(r['source_sha256']),tracked_equal_git=checked,loaded_static_files=len(r['static_sha256']),
  screenshots_verified=len(r['screenshots']),raw_non_auth_packets=len(rows),raw_sha256=sha(raw),entries=entries,
  raw_quest_snapshots=snapshots,raw_quest_updates=updates,original_dialog_count=3,submit_request_id=op['request_id'],
  actual_movement_updates=18,movement_evidence='18 current SSE wire_update and cumulative received75 count; capture policy excludes raw75',
  full_other_assets_unchanged=True,final_player=last['world']['player'],cancel_zero_POST=True,completed_menu_no_repeat=True,
  same_session_refresh_zero_POST=True,recovery=r['recovery'],terminal=dict(epoch=195,retry=1,closed_attempt=194),
  save_inspection_authorized=True,complete_final_public_snapshot_verified=True,no_unresolved_economic_result=True,quest1_completion_confirmed=True,
  limits=['Selected quest log/hidden-switch SQL still pending.','Only task1 specific loop; not all quests or full client.','Original dialog mentions3000GP but script reward is commented out; actual gold/beads unchanged.'])
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--terminal',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 result=review(a.source.resolve(),a.terminal.resolve());a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result['status'])
