"""Offline root review of the fixed T733 actual02 evidence; no game operations."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from protocol import decode_update
from live_owned_session import stable_assets
from test_fireball_live import differences

def review():
 d=ROOT/'docs/evidence/t733-party-actual02';r=json.loads((d/'report.json').read_text());steps={x['step']:x['state'] for x in r['steps']};raw=[json.loads(x) for x in (d/'packets.ndjson').read_text().splitlines()]
 assert r['status']=='observed_party_exit_recovery_requires_asset_review' and not r['errors'] and r['normal_close_verified']
 tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines());cached=[]
 for path,digest in r['source_sha256'].items():
  if path in tracked:data=subprocess.check_output(['git','show',r['source_commit']+':'+path],cwd=ROOT)
  else:data=(ROOT/path).read_bytes();cached.append(path)
  assert hashlib.sha256(data).hexdigest()==digest,path
 assert hashlib.sha256((d/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
 before=steps['before_navigation']['world'];after=steps['pre_logout']['world']
 delta=differences(stable_assets(before),stable_assets(after));assert delta==r['asset_differences']
 expected={'/map':('111','112')}
 bindings=[]
 for section,slots,amount,kind in [('equipment',[1,3,11],13,1),('pocket',[0,3,4,7,8,12],16,2)]:
  for slot in slots:
   a=before['inventory'][section][str(slot)];b=after['inventory'][section][str(slot)]
   known={'equipment':{1:9315,3:9001,11:9485},'pocket':{0:940,3:1411,4:1412,7:1050,8:4225,12:1051}}
   assert a['item']==b['item']==known[section][slot] and a['duration']-b['duration']==amount
   expected[f'/inventory/{section}/{slot}/duration']=(a['duration'],b['duration']);bindings.append(dict(section=section,slot=slot,item=a['item'],type=kind,delta=-amount))
 assert {x['path']:(x['before'],x['after']) for x in delta}==expected
 stages=[([176,128],[[175,128],[174,128],[173,128]]),([181,126],[[180,127],[179,127],[178,128]]),([184,124],[[183,125],[182,125],[181,126]])]
 wire=[]
 for previous,current in zip(stages,stages[1:]):
  for slot,(start,end) in enumerate(zip([previous[0],*previous[1]],[current[0],*current[1]])):
   matches=[dict(line=i+1,**x) for i,x in enumerate(raw) if x['epoch']==359 and (u:=decode_update(bytes.fromhex(x['data']))) and u['slot']==slot and u['cell']==start and u['target']==end]
   assert len(matches)==1,(slot,start,end);wire.extend(matches)
 assert steps['entered_112']['epoch']==360 and steps['recovered']['epoch']==361 and r['terminal_state']['epoch']==362 and r['terminal_state']['phase']=='offline'
 assert steps['entered_112']['world']['map']==steps['recovered']['world']['map']=='112'
 assert {k:v for k,v in steps['recovered']['packet_counts'].items() if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1}
 assert set(x['path'] for x in r['requests'])=={'/api/login','/api/characters/select','/api/move','/api/resync','/api/logout'}
 assert not r.get('completed_collision_replans')
 p=after['player'];packets68=[x for x in raw if x['data'].startswith('68')]
 proof=dict(status='accepted_finite_party_obstacle_exit_completed_recovery',source_commit=r['source_commit'],source_hashes_checked=len(r['source_sha256']),tracked_commit_hashes=len(r['source_sha256'])-len(cached),current_cache_hashes=cached,wire_two_segments=wire,collision_replan_used=False,asset_differences=delta,timed_item_bindings=bindings,timed_type_source='docs/tasks/T718-duration-recovery-review.md',packet68_interval_seconds=(packets68[-1]['received_ms']-packets68[0]['received_ms'])/1000,recovery_only_64_69=True,normal_close_epoch=362,final_character=dict(name=p.get('name','arlen1707'),map=after['map'],cell=p['cell'],hp=p['stats'][10],mp=p['stats'][11],gold=p['gold']),files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in d.iterdir() if f.is_file()},limits=['75/76 validate two segment start/targets; local arrival does not create a server position ACK. Subsequent segment starts and real new map entry provide further authority.','Actual01 preserves collision invalidation stop; actual02 needed no collision replan.','Nine original timed durations retain their separate baselines; no exact SQL/save-clock claim.','No skill/economy action; no new rare interruption or multiplayer coverage.'])
 (ROOT/'docs/evidence/t733-root-verification-02.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:proof[k] for k in ('status','source_hashes_checked','final_character')},ensure_ascii=False))
if __name__=='__main__':review()
