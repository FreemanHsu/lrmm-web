"""Root finite normal single-member movement, using existing owned-session guards.
Never imported by default tests. No casts/economy/learning/retry/recovery injection.
"""
import sys,json,time,hashlib,subprocess
from pathlib import Path
from copy import deepcopy
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
from live_owned_session import OwnedSession,ORIGIN,require,source_hashes
from owner_weaken_assets import check as asset_check
from test_owner_weaken_live import reviewed_assets
from test_pet_target_live import ready,read_rows
from test_pet_heal_live import writes
from test_fireball_live import INTERIOR_PARTY
from protocol import decode_update
from entry import map_entry
from playwright.sync_api import sync_playwright
def validate_fresh(s,rows):
 require(s['world']['map']=='003' and s['world']['player'].get('status',0)==0 and s['world']['player']['hp']>0,'Fresh living003 required')
 require(s['world']['player']['effects'] in ([],[dict(kind=29,slot=14)]),'Only absent effect or current authoritative29 permitted; no recast')
 require(s['pending']is None,'Fresh pending must be empty')
 require(s['world']['player']['gold']==4169084835 and s['world']['skill_points']==80,'Known owned GP/SP preimage differs')
 source=s['world']['inventory']['pocket'].get('1',{});require(source.get('item')==8593 and source.get('count')==94,'Known unchanged return scroll preimage differs')
 for skill,level,points in ((9,1,5),(10,1,5),(29,2,65)):
  require([q for q in s['world']['skills']if q['skill']==skill]==[dict(skill=skill,level=level,allocated_sp=points)],'Known learned skill preimage differs; never relearn/reallocate')
 entries=[map_entry(bytes.fromhex(q['data']),0)for q in rows if q['epoch']==s['epoch']and bytes.fromhex(q['data'])[0]==0x66]
 require(len(entries)==1,'Unique original fresh66 required')
 entry=entries[0]['player'];require(entry['effects']==s['world']['player']['effects']and entry['budget']==s['world']['player']['budget'],'Fresh original66 budget/effect mismatch')
 require(type(entry['budget'])is int and 1<=entry['budget']<=31,'Current authoritative budget required')
 return dict(original66_budget=entry['budget'],original66_effects=entry['effects'],owner_status_omitted='status'not in s['world']['player'])

# Execution is separately leased only after frozen source/runtime verification.
out=root/'var/t990-selected-motion02';out.mkdir(exist_ok=False)
raw=root/'var/transition-packets.ndjson';offset=raw.stat().st_size
extra=(str(Path(__file__).relative_to(root)),'tests/browser/owner_weaken_assets.py','tests/browser/test_owner_weaken_live.py','tests/browser/test_fireball_live.py','tests/browser/test_pet_target_live.py','tests/browser/test_pet_heal_live.py')
r=dict(status='running',actual_game_server=True,synthetic_events=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),limits=['At most one74 for pet1 and one73 for owner; no72/98/7A/economy/transition/retry','Normal key selection and production commandSelected only; no injected authority or coordinates','Authoritative75/76 and local completion separate; no pet vitality save or Windows claim'])
r.update(gateway_pid_attested=74805,ssh_pid_attested=74804)
initial=previous=None;counts=None
with sync_playwright()as pw:
 browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
 x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1050}),out,r,extra_sources=extra)
 def assets(label,s):
  global previous
  result=asset_check(initial,previous,s,prepared=True,skill=9);approved=reviewed_assets(result);r.setdefault('asset_checks',[]).append(dict(step=label,report=result,auto_review=approved));previous=deepcopy(s);x.save()
 def budget(s,pet_count,owner_count):
  expected=deepcopy(counts)
  for opcode,n in ((0x74,pet_count),(0x73,owner_count)):
   if n:expected[f'zone:send:{opcode}']=expected.get(f'zone:send:{opcode}',0)+n
  require(writes(s)==expected,'Unexpected original outbound opcode/count; stop')
 try:
  p=x.page;p.goto(ORIGIN+'/',wait_until='domcontentloaded');p.wait_for_function('!!window.worldPreview?.live&&!!window.memberSelectionUI')
  x.select_owned_character(0,'arlen1707');s=x.wait(ready);x.snapshot('fresh_entry',s)
  r['fresh_authority']=validate_fresh(s,read_rows(raw,offset));x.save()
  initial=previous=deepcopy(s);counts=writes(s);assets('fresh_assets',s)
  for index,slot in enumerate((1,0)):
   p.wait_for_function('e=>{const v=worldPreview,c=v.memberContext();return c.ready&&c.epoch===e&&v.live.collision?.current?.projection?.epoch===e&&!v.live.pending.size&&[v.sim.player,...v.sim.pets].every(a=>!a.action&&!a.route.length&&!a.segment)}',arg=s['epoch'],timeout=20000)
   p.evaluate('document.activeElement?.blur()');p.keyboard.press('2'if slot else'1')
   diagnostic=p.evaluate(r'''slot=>{const v=worldPreview,selection=memberSelectionUI.snapshot(),a=[v.sim.player,...v.sim.pets].find(a=>a.serverSlot===slot),c=v.live.collision?.current?.projection;const rows=[];for(const[dx,dy]of(slot?[[1,0],[0,1],[-1,0],[0,-1]]:[[0,1],[-1,0],[1,0],[0,-1]])){const goal={x:a.cell.x+dx,y:a.cell.y+dy},plan=v.planSelectedMove(goal,selection,{route:'astar',maxSteps:1,maxNativeSteps:1});rows.push({goal,plan,interior:plan.status==='ok'&&(__INTERIOR__)(v,plan)})}return {selection,epoch:v.live.epoch,collision:{epoch:c.epoch,entry_generation:c.entry_generation,revision:c.revision},motion:[...v.live.motion.values()],members:[v.sim.player,...v.sim.pets].map(a=>({slot:a.serverSlot,generation:a.generation,cell:a.cell,history:a.history,action:a.action,route:a.route,segment:a.segment})),candidates:rows}}'''.replace('__INTERIOR__',INTERIOR_PARTY),slot)
   r.setdefault('candidate_diagnostics',[]).append(diagnostic);x.save()
   require(diagnostic['selection']['mode']=='single'and diagnostic['selection']['actors'][0]['slot']==slot,'Normal digit selection missing')
   row=next((q for q in diagnostic['candidates']if q['interior']and q['plan'].get('single')and len(q['plan']['path'])==2),None);require(row is not None,'No safe bounded adjacent candidate; stop without retry')
   current=x.snapshot(f'before_member_{slot}');assets(f'before_member_{slot}',current);budget(current,int(index>0),0)
   require(current['epoch']==initial['epoch']and current['world']['map']=='003','Current entry changed')
   actor=row['plan']['actors'][0];require(actor['generation']==next(u['generation']for u in current['latest']if u['slot']==slot),'Member generation changed')
   untouched={u['slot']:{k:deepcopy(u[k])for k in('cell','target','generation')}for u in current['latest']if u['slot']!=slot}
   row_at=len(read_rows(raw,offset));body=dict(epoch=current['epoch'],actor=actor)
   x.write('/api/move-actor',body,lambda:p.evaluate('g=>worldPreview.commandSelected(g,{route:"astar",maxSteps:1,maxNativeSteps:1})',row['goal']))
   s=x.wait(lambda q:q['epoch']==initial['epoch']and ready(q)and q['pending']is None and any(u['slot']==slot and u['generation']==actor['generation']and u['target']==actor['target']for u in q['latest']),timeout=30)
   p.wait_for_function('worldPreview.moveProgress()==="reached"',timeout=30000)
   s=x.snapshot(f'after_member_{slot}');assets(f'after_member_{slot}',s);budget(s,1,index)
   for u in s['latest']:
    if u['slot']in untouched:require({k:u[k]for k in('cell','target','generation')}==untouched[u['slot']],'Unselected member authoritative motion changed')
   packets=[]
   for q in read_rows(raw,offset)[row_at:]:
    if q['epoch']!=s['epoch']:continue
    b=bytes.fromhex(q['data']);d=decode_update(b)
    if d and d['slot']==slot and d['target']==actor['target']:packets.append(b.hex())
   require(len(packets)==1,'Unique actual matching75/76 start required; no retry')
   r.setdefault('segments',[]).append(dict(slot=slot,actor=actor,original_start_packets=packets,unselected_motion_unchanged=True,local_completion=True,authoritative_state=s['epoch']))
   x.shot(f'member-{slot}-moved');x.save()
  request_count=len(r['requests']);p.reload(wait_until='domcontentloaded');p.wait_for_function('worldPreview.live.ready&&memberSelectionUI.snapshot().mode==="all"',timeout=30000)
  s=x.snapshot('hard_refreshed');assets('hard_refreshed',s);budget(s,1,1);require(len(r['requests'])==request_count,'Hard refresh replayed a command')
  x.shot('hard-refreshed-all-selection');x.close()
  require([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/move-actor','/api/move-actor','/api/logout'],'Unexpected HTTP sequence')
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
print(json.dumps({k:r.get(k)for k in('status','failure','ended_offline','cleanup_error','segments')},ensure_ascii=False));raise SystemExit(r['status']!='passed')
