"""Root finite one-segment observation using existing Flow/checked_walk; no cast."""
import sys,json,hashlib,subprocess,time
from pathlib import Path
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
from live_owned_session import OwnedSession,ORIGIN,require,source_hashes
from test_owner_weaken_live import Flow,checked_walk
from test_fireball_live import INTERIOR_PARTY
from test_pet_target_live import ready,read_rows
from test_self_effect_family_live import speed_scope
from entry import map_entry
from playwright.sync_api import sync_playwright
out=root/'var/t983-haste-motion02';out.mkdir(exist_ok=False);raw=root/'var/transition-packets.ndjson';offset=raw.stat().st_size
extra=(str(Path(__file__).relative_to(root)),'tests/browser/test_owner_weaken_live.py','tests/browser/owner_weaken_assets.py','tests/browser/test_fireball_live.py','tests/browser/test_self_effect_family_live.py')
r=dict(status='running',actual_game_server=True,synthetic_events=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),gateway_pid_attested=38302,limits=['One ordinary interior segment only; no skill98/economy/recovery/transition/retry','Owner75 confirms reported segment, local reached does not rewrite servercurrent','No exact speed/time/Windows claim'])
with sync_playwright()as pw:
 browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
 x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1050}),out,r,extra_sources=extra)
 try:
  p=x.page;p.goto(ORIGIN+'/',wait_until='domcontentloaded');p.wait_for_function('!!window.worldPreview?.live')
  x.select_owned_character(0,'arlen1707');s=x.wait(ready);x.snapshot('fresh_entry',s);speed_scope(s,haste=True)
  require(s['world']['player']['effects']==[dict(kind=29,slot=14)]and s['world']['player']['budget']==7,'Fresh29 effect and actual budget7 required; no cast/retry')
  entries=[map_entry(bytes.fromhex(q['data']),0)for q in read_rows(raw,offset)if q['epoch']==s['epoch']and bytes.fromhex(q['data'])[0]==0x66]
  require(len(entries)==1 and entries[0]['player']['budget']==7 and entries[0]['player']['effects']==[dict(kind=29,slot=14)],'Actual current66 required')
  flow=Flow(x,s,prepared=True,skill=9,moving=True);flow.check(s,'fresh_assets');flow.budget(s)
  p.wait_for_function('e=>{const w=worldPreview;return w.live.ready&&w.live.epoch===e&&w.liveWorld?.map==="003"&&w.live.collision?.current?.epoch===e&&w.sim.pets.length===3&&[w.sim.player,...w.sim.pets].every(a=>!a.action&&!a.route.length&&!a.segment)}',arg=s['epoch'],timeout=20000)
  goal=p.evaluate(r'''()=>{const w=worldPreview,o=w.sim.player.cell;for(const[d,e]of[[1,0],[0,1],[-1,0],[0,-1]]){const g={x:o.x+d,y:o.y+e},plan=w.planMove(g,{route:'astar',maxSteps:8,maxNativeSteps:9});if(plan.status==='ok'&&plan.path.length===2&&plan.target.x===g.x&&plan.target.y===g.y&&(__INTERIOR__)(w,plan))return [g.x,g.y]}return null}'''.replace('__INTERIOR__',INTERIOR_PARTY))
  require(goal is not None,'No current safe adjacent segment; no move');r['goal']=goal;x.save()
  s=checked_walk(x,flow,goal,limit=2);x.snapshot('after_move',s)
  require(len([q for q in r['requests']if q['path']=='/api/move'])==1,'Expected exactly one ordinary move')
  require(s['world']['player']['budget']==7 and s['world']['player']['effects']==[dict(kind=29,slot=14)],'Current budget/effect changed')
  require(p.evaluate('g=>worldPreview.sim.player.budget===7&&worldPreview.sim.player.storedBudget===7&&worldPreview.sim.player.cell.x===g[0]&&worldPreview.sim.player.cell.y===g[1]&&worldPreview.moveProgress()==="reached"',goal),'Normal party move did not reach local endpoint with current budget')
  rows=[bytes.fromhex(q['data'])for q in read_rows(raw,offset)if q['epoch']==s['epoch']]
  moves=[q.hex()for q in rows if len(q)==9 and q[0]==0x75 and list(q[3:5])==goal];require(len(moves)==1,'Unique original75 target missing')
  r['original75']=moves;r['authoritative66_budget']=7;r['local_reached_only']=True
  x.shot('haste-normal-move');x.close();require([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/move','/api/logout'],'Unexpected HTTP')
  r.update(status='passed',source_hashes_stable=source_hashes(extra)==x.source)
 except Exception as e:
  r.update(status='stopped_requires_root_review',failure=dict(type=type(e).__name__,message=str(e)[:400]if isinstance(e,AssertionError)else''))
  try:x.snapshot('failed_current')
  except Exception:pass
 finally:
  try:
   if not(x.owned and r['requests']and r['requests'][-1]['path']=='/api/logout'):x.close()
  except Exception as e:r['cleanup_error']=type(e).__name__
  data=''.join(json.dumps(q)+'\n'for q in read_rows(raw,offset)).encode();(out/'packets.ndjson').write_bytes(data);r['raw_sha256']=hashlib.sha256(data).hexdigest();x.save();browser.close()
print(json.dumps({k:r.get(k)for k in('status','failure','ended_offline','cleanup_error','original75')},ensure_ascii=False))
raise SystemExit(r['status']!='passed')
