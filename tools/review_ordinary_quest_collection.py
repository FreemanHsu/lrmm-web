"""Offline root review of T587 actual natural ordinary bead collection and recovery."""
from pathlib import Path
from copy import deepcopy
import hashlib,json,struct,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'gateway'))
from entry import map_entry
from gameplay import inventory_entry,inventory_delta,ground_entry,attack_event
from player_growth import player_growth_notice

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def review(source):
 r=json.loads((source/'report.json').read_text())
 assert r['status']=='passed' and r['collection_confirmed'] and r['ended_offline'] and r['normal_close_verified']
 assert not r['root_action_required'] and not r['errors'] and r['source_hashes_stable'] and r['protected_assets_verified']
 assert r['budget']==dict(counts={'/api/login':1,'/api/characters/select':1,'/api/attack':1,'/api/stop':1,'/api/resync':1,'/api/move':2,'/api/pickup':1,'/api/logout':1},poisoned=False)
 tracked=set(subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines());checked=0
 for p,h in r['source_sha256'].items():
  assert sha(ROOT/p)==h,p
  if p in tracked:
   assert hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest()==h,p;checked+=1
 for p,h in r['static_sha256'].items():assert sha(ROOT/'web'/p)==h,p
 for row in r['screenshots']:assert sha(source/row['file'])==row['sha256']
 code=subprocess.check_output(['git','show',r['source_commit']+':tests/browser/test_quest_collection_live.py'],cwd=ROOT,text=True)
 ns={'__file__':str(ROOT/'tests/browser/test_quest_collection_live.py'),'__name__':'frozen_review'};exec(compile(code,'frozen_review','exec'),ns)
 step=lambda name:next(x['state'] for x in r['steps'] if x['step']==name)
 before=step('before_resync');after=step('after_owned_recovery');last=step('before_normal_close');initial=step('entry_183')
 ns['assets'](ns['resume_reference'](),before,r['events'],pocket=initial['world']['inventory']['pocket'])
 ns['recovered_assets'](before,after,initial['world']['inventory']['pocket'])
 assert r['recovery']['trigger']=='normal_pickup_UI_zero81' and r['recovery']['no_old_POST_replay']
 assert len(r['pickups'])==1
 pick=r['pickups'][0];ns['receipt'](pick['before'],pick['after'],pick['body'],r['events'])
 ns['assets']({k:deepcopy(after['world'][k]) for k in ns['FIELDS']},last,r['events'],pocket=pick['after']['world']['inventory']['pocket'])
 raw=source/'transition-packets-epochs183-184.ndjson';rows=[json.loads(x) for x in raw.read_text().splitlines()];assert all(x['epoch'] in (183,184) for x in rows)
 bodies=[(x['epoch'],bytes.fromhex(x['data'])) for x in rows]
 entries=[(x['epoch'],map_entry(bytes.fromhex(x['data']),x['received_ms'])) for x in rows if x['data'].startswith('66')]
 assert [(e['map'],e['player']['cell']) for _,e in entries]==[('003',[141,117]),('003',[134,127])]
 assert [inventory_entry(b) for _,b in bodies if b[0]==0x68]==[initial['world']['inventory'],after['world']['inventory']]
 delta=[inventory_delta(b) for epoch,b in bodies if epoch==184 and b[0]==0x85]
 assert delta==[(13,pick['receipt']['item_observed'])]
 who=(3<<13)|after['world']['player']['entity_id'];assert [(epoch,struct.unpack('<HH',b[1:])) for epoch,b in bodies if b[0]==0x87]==[(184,(who,10))]
 drops=[(epoch,ground_entry(b)) for epoch,b in bodies if b[0]==0x70]
 assert any(epoch==183 and d.get('item')==356 and d['count']==1 for epoch,d in drops)
 assert any(epoch==184 and all(d.get(k)==pick['body']['expected'][k] for k in ('id','kind','item','count','cell')) for epoch,d in drops)
 growth=[player_growth_notice(b) for epoch,b in bodies if epoch==183 and b[0] in (0xb6,0xb8)]
 assert growth[0]['level']==10 and growth[1]['experience']=='3100'
 own=[attack_event(b,initial['world']['player']['entity_id']) for epoch,b in bodies if epoch==183 and b[0]==0x7b]
 assert r['fights'][0]['kill_verified'] and any(e['damage']>0 for e in own)
 assert [int.from_bytes(b[1:],'little') for _,b in bodies if b[0]==0xbe]==[172285]
 ns['offline'](r['terminal_state'],185,attempt=184,zones=1,retry=1)
 return dict(status='verified_live_natural_bead_pickup_with_pre_pickup_recovery',source_commit=r['source_commit'],actual_game_server=True,actual_browser=True,report_sha256=sha(source/'report.json'),source_files_checked=len(r['source_sha256']),tracked_equal_git=checked,loaded_static_files=len(r['static_sha256']),raw_non_auth_packets=len(rows),raw_sha256=sha(raw),full_other_assets_verified=True,entry_positions=[e['player']['cell'] for _,e in entries],pickup=pick['receipt'],pickup_epoch=184,recovery=r['recovery'],battle=dict(own_damage=[e['damage'] for e in own],level=[9,10],gold=[114290,172285],experience='3100',random_drops=[d for epoch,d in drops if epoch==183]),terminal=dict(epoch=185,retry=1,closed_attempt=184),final_player=last['world']['player'],last_reported_segment={k:last['latest'][0][k] for k in ('cell','target')},limits=['Post-pickup relog and selected SQL still pending.','Only actual356 natural bead sampled;354/355 and task reward loop remain open.','No pet core or unrelated drop picked.'])
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();result=review(a.source.resolve());a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result['status'])
