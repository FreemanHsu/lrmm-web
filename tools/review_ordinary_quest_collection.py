"""Offline root review of actual ordinary quest-bead collection and pre-pickup recovery.
Run against an immutable report and its unique non-auth transition-packets file.
Tracked sources are checked against frozen Git; generated resources must still match.
"""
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
 counts=r['budget']['counts'];assert not r['budget']['poisoned']
 assert all(counts.get('/api/'+x)==1 for x in ('login','characters/select','resync','logout'))
 assert set(counts)<=set('/api/'+x for x in ('login','characters/select','attack','stop','resync','move','pickup','logout'))
 assert 1<=counts['/api/pickup']<=3 and counts.get('/api/attack',0)<=3 and counts.get('/api/move',0)+counts.get('/api/stop',0)<=80
 tracked=set(subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines());checked=0
 for p,h in r['source_sha256'].items():
  if p in tracked:
   assert hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest()==h,p;checked+=1
  else:assert sha(ROOT/p)==h,p
 for p,h in r['static_sha256'].items():assert sha(ROOT/'web'/p)==h,p
 for row in r['screenshots']:assert sha(source/row['file'])==row['sha256']
 code=subprocess.check_output(['git','show',r['source_commit']+':tests/browser/test_quest_collection_live.py'],cwd=ROOT,text=True)
 ns={'__file__':str(ROOT/'tests/browser/test_quest_collection_live.py'),'__name__':'frozen_review'};exec(compile(code,'frozen_review','exec'),ns)
 step=lambda name:next(x['state'] for x in r['steps'] if x['step']==name)
 before=step('before_resync');after=step('after_owned_recovery');last=step('before_normal_close')
 initial=next(x['state'] for x in r['steps'] if x['step'].startswith('entry_'));old_epoch=initial['epoch'];new_epoch=after['epoch']
 assert new_epoch==old_epoch+1 and initial['world']['player']['name']=='1707120702'
 ns['assets'](ns['resume_reference'](),before,r['events'],pocket=initial['world']['inventory']['pocket'])
 ns['recovered_assets'](before,after,initial['world']['inventory']['pocket'])
 assert r['recovery']['trigger']=='normal_pickup_UI_zero81' and r['recovery']['no_old_POST_replay']
 assert len(r['pickups'])==counts['/api/pickup']
 for pick in r['pickups']:ns['receipt'](pick['before'],pick['after'],pick['body'],r['events'])
 ns['assets']({k:deepcopy(after['world'][k]) for k in ns['FIELDS']},last,r['events'],pocket=r['pickups'][-1]['after']['world']['inventory']['pocket'])
 files=list(source.glob('transition-packets-*.ndjson'));assert len(files)==1;raw=files[0]
 rows=[json.loads(x) for x in raw.read_text().splitlines()];assert all(x['epoch'] in (old_epoch,new_epoch) for x in rows)
 bodies=[(x['epoch'],bytes.fromhex(x['data'])) for x in rows]
 entries=[(x['epoch'],map_entry(bytes.fromhex(x['data']),x['received_ms'])) for x in rows if x['data'].startswith('66')]
 assert [(epoch,e['map'],e['player']['cell']) for epoch,e in entries]==[(old_epoch,'003',initial['world']['player']['cell']),(new_epoch,'003',after['world']['player']['cell'])]
 assert [inventory_entry(b) for _,b in bodies if b[0]==0x68]==[initial['world']['inventory'],after['world']['inventory']]
 assert [inventory_delta(b) for epoch,b in bodies if epoch==new_epoch and b[0]==0x85]==[(p['receipt']['slot'],p['receipt']['item_observed']) for p in r['pickups']]
 who=(3<<13)|after['world']['player']['entity_id']
 assert [(epoch,struct.unpack('<HH',b[1:])) for epoch,b in bodies if b[0]==0x87]==[(new_epoch,(who,p['body']['expected']['id'])) for p in r['pickups']]
 drops=[(epoch,ground_entry(b)) for epoch,b in bodies if b[0]==0x70]
 for pick in r['pickups']:
  assert any(epoch==old_epoch and all(d.get(k)==pick['body']['expected'][k] for k in ('kind','item','count','cell')) for epoch,d in drops)
  assert any(epoch==new_epoch and all(d.get(k)==pick['body']['expected'][k] for k in ('id','kind','item','count','cell')) for epoch,d in drops)
 growth=[player_growth_notice(b) for epoch,b in bodies if epoch==old_epoch and b[0] in (0xb6,0xb8)]
 own=[attack_event(b,initial['world']['player']['entity_id']) for epoch,b in bodies if epoch==old_epoch and b[0]==0x7b]
 assert any(f['kill_verified'] for f in r['fights']) and any(e['damage']>0 for e in own)
 gold=[int.from_bytes(b[1:],'little') for _,b in bodies if b[0]==0xbe];assert gold and gold[-1]==last['world']['player']['gold']
 ns['offline'](r['terminal_state'],new_epoch+1,attempt=new_epoch,zones=1,retry=1)
 return dict(status='verified_live_natural_bead_pickup_with_pre_pickup_recovery',source_commit=r['source_commit'],actual_game_server=True,actual_browser=True,report_sha256=sha(source/'report.json'),source_files_checked=len(r['source_sha256']),tracked_equal_git=checked,loaded_static_files=len(r['static_sha256']),raw_non_auth_packets=len(rows),raw_sha256=sha(raw),full_other_assets_verified=True,entry_positions=[e['player']['cell'] for _,e in entries],pickups=[p['receipt'] for p in r['pickups']],pickup_epoch=new_epoch,recovery=r['recovery'],battle=dict(own_damage=[e['damage'] for e in own],level=[initial['world']['player']['level'],last['world']['player']['level']],gold=[initial['world']['player']['gold'],last['world']['player']['gold']],actual_growth=growth,random_drops=[d for epoch,d in drops if epoch==old_epoch]),terminal=dict(epoch=new_epoch+1,retry=1,closed_attempt=new_epoch),final_player=last['world']['player'],last_reported_segment={k:last['latest'][0][k] for k in ('cell','target')},limits=['Post-pickup relog and selected SQL still pending.','Only recorded natural bead(s) sampled; full task reward loop remains open.','No pet core or unrelated drop picked.'])
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();result=review(a.source.resolve());a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result['status'])
