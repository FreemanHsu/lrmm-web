"""Normal right-drag selection and left-click subset movement; synthetic authority only.

Uses the existing fully isolated run_page harness. This candidate is not a live
server driver, and its fixture layout/events are not historical movement proof.
"""
import argparse
import json
from offline_page import ROOT, run_page
from test_fireball_offline import HISTORY, SETUP

# Reuse the ordinary page hydration and deferred post interception from the
# existing member tests. Only the explicit synthetic geometry differs.
LAYOUT = r'''async () => {
 const v=window.worldPreview,N=window.WorldNavigation,s=window.__fireState; // Mutate the exact object captured by existing __seedFire.
 const c=s.latest.find(a=>a.slot===0).cell,base={x:c[0],y:c[1]},origin=N.gridToWorld(...c),cells=[];
 for(let radius=1;radius<=5;radius++)for(let dx=-radius;dx<=radius;dx++)for(let dy=-radius;dy<=radius;dy++){
  if(Math.max(Math.abs(dx),Math.abs(dy))!==radius)continue;
  const g={x:base.x+dx,y:base.y+dy};
  if(v.nav.walkable(g)&&v.nav.findNative(base,g,1).status==='ok')cells.push({cell:[g.x,g.y],p:N.gridToWorld(g.x,g.y)});
 }
 let layout=null;
 for(const last of cells){
  if(Math.abs(last.p.x-origin.x)<12||Math.abs(last.p.y-origin.y)<12)continue;
  const b={left:Math.min(origin.x,last.p.x)-4,right:Math.max(origin.x,last.p.x)+4,
   top:Math.min(origin.y,last.p.y)-4,bottom:Math.max(origin.y,last.p.y)+4};
  const outside=cells.filter(a=>a!==last&&(a.p.x<b.left-8||a.p.x>b.right+8||a.p.y<b.top-8||a.p.y>b.bottom+8));
  if(outside.length>=2){layout=[c,outside[0].cell,outside[1].cell,last.cell];break}
 }
 if(!layout)throw Error('No bounded synthetic sparse rectangle layout');
 s.epoch=window.__marqueeEpoch=(window.__marqueeEpoch??2524)+1;s.entry_generation=s.world.map_collision.entry_generation;
 s.world.map_collision.epoch=s.epoch;s.world.skill_effects.epoch=s.epoch;
 s.world.player.cell=[...layout[0]];s.world.player.name='OFFLINE / SYNTHETIC MARQUEE';
 s.world.owner_motion_eligibility={epoch:s.epoch,entry_generation:s.entry_generation,generation:0,
  kind:'entry',confirmed:true,target:null,motion_revision:null};
 for(const m of s.latest){
  m.cell=[...layout[m.slot]];m.target=[...m.cell];m.position_valid=true;m.motion_revision=0;
  if(m.slot)m.position_source='wire_76'; // Explicit synthetic stationary authority, not an original packet.
 }
 // Keep the existing monster and add harmless synthetic NPC/drop shapes so
 // right-button tests can prove *none* of the ordinary pick dispatches ran.
 s.world.entities['5:66']={key:'5:66',kind:5,id:66,resource:66,entry_generation:900002,
  cell:[c[0]-2,c[1]],status:0,direction:0,budget:0,received_ms:performance.now()};
 s.world.drops={'7':{id:7,kind:0,item:201,count:1,cell:[c[0],c[1]-2]}};
 window.__fireState=s;await window.__seedFire();v.setPaused(true);v.render();
 window.__calls=[];window.__picks=[];window.__applies=[];
 const banner=document.querySelector('#marquee-offline-banner')||document.createElement('p');
 banner.id='marquee-offline-banner';banner.textContent='OFFLINE / SYNTHETIC · 框选与移动回包均为隔离测试';
 document.getElementById('member-selection').prepend(banner);
 window.__fixtureLayout=layout;
}'''
INSTRUMENT = r'''() => {
 for(const [name,object] of [['npc',window.npcUI],['gameplay',window.gameplay]]){
  if(!object||typeof object.pickAt!=='function')throw Error('Missing ordinary pick dispatcher');
  if(object.__marqueeOriginalPick)continue;
  const original=object.pickAt;object.__marqueeOriginalPick=original;
  object.pickAt=function(...args){window.__picks.push({name,args});return original.apply(this,args)};
 }
 const ui=window.memberSelectionUI;
 if(!ui.__marqueeOriginalApply){
  const original=ui.applyMembers;if(typeof original!=='function')throw Error('Missing atomic member interface');
  ui.__marqueeOriginalApply=original;
  ui.applyMembers=function(...args){const result=original.apply(this,args);window.__applies.push(structuredClone(result));return result};
 }
 window.__prefs=()=>JSON.stringify(Object.keys(localStorage).sort().map(k=>[k,localStorage.getItem(k)]));
}'''
RECTANGLE = r'''() => {
 const v=worldPreview,c=v.camera,points=[v.sim.player,...v.sim.pets].map(a=>({slot:a.serverSlot,x:a.pos.x-c.x,y:a.pos.y-c.y}));
 const chosen=points.filter(a=>a.slot===0||a.slot===3),canvas=document.getElementById('world');
 const start={x:Math.min(...chosen.map(a=>a.x))-4,y:Math.min(...chosen.map(a=>a.y))-4};
 const end={x:Math.max(...chosen.map(a=>a.x))+4,y:Math.max(...chosen.map(a=>a.y))+4};
 if(start.x<0||start.y<0||end.x>=canvas.width||end.y>=canvas.height)throw Error('Fixture rectangle outside canvas');
 const hits=points.filter(p=>p.x>=start.x&&p.x<=end.x&&p.y>=start.y&&p.y<=end.y).map(a=>a.slot).sort();
 if(JSON.stringify(hits)!=='[0,3]')throw Error('Fixture must select sparse owner+third pet');
 return {start,end,points};
}'''


def verify(page, out, report):
 report.update(synthetic_authority=True,historical_shape=HISTORY,
  limits=['No actual game request, wire packet, asset or persistence acceptance.',
          'Positions, NPC/drop additions and request/wire/update events are explicit synthetic fixtures.',
          'Nonempty replacement and empty preservation are web adaptations; no original hover/Windows parity claim.',
          'Blur and invalidation use labelled synthetic lifecycle changes; pointer gestures use normal Playwright input.'])
 state=next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='recovered')
 setup=SETUP.replace('OFFLINE FIREBALL','OFFLINE MARQUEE').replace('1725','2524')
 def check(js,label):
  if not page.evaluate(js):
   report['failure_context']=page.evaluate('''()=>({selection:memberSelectionUI.snapshot(),context:worldPreview.memberContext(),rect:worldPreview.marqueeRect,
    camera:worldPreview.camera,progress:worldPreview.moveProgress(),calls:__calls.map(c=>({path:c.path,body:c.body})),picks:__picks,applies:__applies,
    points:[worldPreview.sim.player,...worldPreview.sim.pets].map(a=>({slot:a.serverSlot,pos:a.pos,cell:a.cell,route:a.route})),status:document.getElementById('status').textContent})''')
   raise AssertionError(label)
  report['checks'].append(label)
 def seed():
  page.evaluate(setup,state);page.evaluate(LAYOUT);page.wait_for_load_state('networkidle')
  page.evaluate(INSTRUMENT);page.locator('#world').scroll_into_view_if_needed()
  page.evaluate('worldPreview.render()')
  check("worldPreview.memberContext().ready&&memberSelectionUI.snapshot().actors.length===4&&__calls.length===0",'synthetic stationary four-member hydration ready; no business POST')
 def point(p):
  return page.evaluate('''p=>{const c=document.getElementById('world'),b=c.getBoundingClientRect();return {x:b.left+p.x*b.width/c.width,y:b.top+p.y*b.height/c.height}}''',p)
 def move(p):
  q=point(p);page.mouse.move(q['x'],q['y'],steps=5)
 def start(rect=None):
  rect=rect or page.evaluate(RECTANGLE);move(rect['start']);page.mouse.down(button='right');move(rect['end']);return rect
 def finish():
  page.mouse.up(button='right');page.evaluate('worldPreview.render()')
 def save_before():
  page.evaluate('''()=>{window.__beforeSelection=memberSelectionUI.snapshot();window.__beforeCamera=JSON.stringify(worldPreview.camera);
   window.__beforePrefs=__prefs();window.__beforePicks=__picks.length;window.__beforePosts=__calls.length;window.__beforeApplies=__applies.length}''')
 def unchanged(label):
  check("JSON.stringify(memberSelectionUI.snapshot())===JSON.stringify(__beforeSelection)&&__calls.length===__beforePosts&&__picks.length===__beforePicks&&__applies.length===__beforeApplies&&worldPreview.marqueeRect===null",label)

 page.wait_for_function("typeof window.MemberMarquee==='function'&&typeof window.rectangleMembers==='function'&&typeof window.memberSelectionUI?.applyMembers==='function'")
 seed();save_before();start()
 check("worldPreview.marqueeRect!==null&&JSON.stringify(memberSelectionUI.snapshot())===JSON.stringify(__beforeSelection)&&__calls.length===0&&__picks.length===0",'held right drag shows rectangle and leaves selection untouched with no pick or POST')
 page.locator('#world').screenshot(path=str(out/'marquee-held-synthetic.png'))
 finish()
 check("memberSelectionUI.snapshot().mode==='subset'&&JSON.stringify(memberSelectionUI.snapshot().actors.map(a=>a.slot))==='[0,3]'&&memberSelectionUI.snapshot().revision===__beforeSelection.revision+1&&__applies.length===1&&__applies[0].applied&&__calls.length===0&&__picks.length===0&&JSON.stringify(worldPreview.camera)===__beforeCamera&&__prefs()===__beforePrefs&&worldPreview.marqueeRect===null",'right release applies sparse [0,3] once; no camera pan, picks, POST or preference writes')
 # Empty and short-click cancellation must not silently select all or none.
 save_before()
 empty=page.evaluate('''()=>{const c=document.getElementById('world'),v=worldPreview,ps=[v.sim.player,...v.sim.pets].map(a=>({x:a.pos.x-v.camera.x,y:a.pos.y-v.camera.y}));for(const x of [20,c.width-60])for(const y of [20,c.height-60])if(ps.every(p=>p.x<x||p.x>x+30||p.y<y||p.y>y+30))return {start:{x,y},end:{x:x+30,y:y+30}};throw Error('No fixture empty rectangle')}''')
 start(empty);finish();unchanged('empty rectangle preserves exact sparse selection and sends nothing')
 # Normal right short-click at each existing pick domain. The original methods
 # stay callable; instrumentation only observes and would expose any leak.
 picks=page.evaluate('''()=>{const v=worldPreview,N=WorldNavigation,c=v.camera;return [v.liveWorld.entities['4:23'].cell,v.liveWorld.entities['5:66'].cell,v.liveWorld.drops['7'].cell].map(cell=>{const p=N.gridToWorld(...cell);return {x:p.x-c.x,y:p.y-c.y-10}})}''')
 for p in picks:
  save_before();q=point(p);page.mouse.click(q['x'],q['y'],button='right');unchanged('right short click does not reach NPC/monster/drop pick dispatch')
 save_before();page.keyboard.down('Shift')
 try:start();finish()
 finally:page.keyboard.up('Shift')
 unchanged('modified right gesture is cancelled without selection or command')
 save_before();start();page.evaluate("window.dispatchEvent(new Event('blur'))");finish()
 unchanged('synthetic window blur clears held gesture and cannot apply on release')
 save_before();start();page.keyboard.press('m')
 check("document.getElementById('world-map-panel').open&&worldPreview.marqueeRect===null&&__calls.length===0",'normal M modal cancels held rectangle before scene input can continue')
 finish();page.keyboard.press('Escape');unchanged('modal close does not resurrect cancelled gesture or invoke a pick')
 # Invalidation must be checked against a new frame even with no pointermove.
 seed();start();page.evaluate('''()=>{const v=worldPreview,p=v.live.ownerPets['0:2'],m=v.live.motion.get(3),a=v.sim.pets.find(a=>a.serverSlot===3);p.generation++;m.generation=p.generation;a.generation=p.generation;v.render()}''');finish()
 check("__applies.length===0&&__calls.length===0&&__picks.length===0&&worldPreview.marqueeRect===null",'same-slot generation replacement cancels without applying stale members')
 seed();start();page.evaluate("()=>{worldPreview.live.generation++;worldPreview.render()}");finish()
 check("__applies.length===0&&__calls.length===0&&__picks.length===0&&worldPreview.marqueeRect===null",'connection generation change with same epoch and entry cancels held gesture')
 seed();start();page.evaluate("()=>{worldPreview.live.epoch++;worldPreview.render()}");finish()
 check("__applies.length===0&&__calls.length===0&&__picks.length===0&&worldPreview.marqueeRect===null",'epoch mismatch cancels before stale release')
 seed();start();page.evaluate('''async()=>{const v=worldPreview,m=v.live.motion.get(3);await __fireEvent({...m,type:'update',target:[m.cell[0]+1,m.cell[1]],motion_revision:m.motion_revision+1,budget:5,received_ms:performance.now(),deadline:v.live.serverNow()});v.render()}''');finish()
 check("__applies.length===0&&__calls.length===0&&__picks.length===0&&worldPreview.marqueeRect===null",'synthetic authoritative motion invalidates a held stationary rectangle without resend')
 # Normal responsive layout performs the identical canvas-backing calculation.
 page.set_viewport_size({'width':430,'height':932});seed();save_before();start();finish()
 check("JSON.stringify(memberSelectionUI.snapshot().actors.map(a=>a.slot))==='[0,3]'&&__applies.length===1&&__calls.length===0&&__picks.length===0&&document.getElementById('world').getBoundingClientRect().width<document.getElementById('world').width&&document.documentElement.scrollWidth<=innerWidth+1",'normal narrow CSS-scaled canvas selects the same sparse identities with zero POST')
 page.locator('#world').screenshot(path=str(out/'marquee-mobile-synthetic.png'))
 page.set_viewport_size({'width':1440,'height':1100});seed();save_before()
 # Real mixed-button sequence: Chromium may report the second down as a
 # pointermove with buttons=3, not another pointerdown.
 q=point({'x':100,'y':100});page.mouse.move(q['x'],q['y'])
 page.mouse.down(button='left');page.mouse.down(button='right');page.mouse.up(button='right');page.mouse.up(button='left')
 unchanged('normal left/right chord and releases cannot leak to picks, movement or selection')
 save_before()
 # Preserve existing left drag camera behaviour; never mix it with selection.
 q=point({'x':100,'y':100});page.mouse.move(q['x'],q['y']);page.mouse.down();page.mouse.move(q['x']+40,q['y']+25,steps=5);page.mouse.up()
 check("JSON.stringify(worldPreview.camera)!==__beforeCamera&&__calls.length===0&&__applies.length===0&&worldPreview.marqueeRect===null",'existing left drag still pans camera and does not submit a selection')
 seed();start();finish()
 # Pure route inspection finds a visible nearby legal click outside the old
 # NPC/monster/drop pick domains. It must NOT call command/commandSelected.
 target=page.evaluate('''()=>{const v=worldPreview,s=memberSelectionUI.snapshot(),a=v.sim.player,c=document.getElementById('world'),camera=v.camera,N=WorldNavigation;
 const forbidden=p=>Object.values(v.liveWorld.entities).some(e=>{const q=gameplay.pos(e.key)||N.gridToWorld(...e.cell);return e.kind===5?Math.abs(q.x-p.x)<34&&p.y>q.y-75&&p.y<q.y+20:e.kind===4&&Math.abs(q.x-p.x)<36&&p.y>q.y-85&&p.y<q.y+17})||Object.values(v.liveWorld.drops).some(d=>{const q=N.gridToWorld(...d.cell);return Math.abs(q.x-p.x)<28&&Math.abs(q.y-p.y)<34});
 for(let radius=1;radius<=6;radius++)for(let dx=-radius;dx<=radius;dx++)for(let dy=-radius;dy<=radius;dy++){
  const g={x:a.cell.x+dx,y:a.cell.y+dy},p=v.planSelectedMove(g,s),w=N.gridToWorld(g.x,g.y),screen={x:w.x-camera.x,y:w.y-camera.y};
  if(p.status==='ok'&&p.actors.length===2&&p.paths.every(path=>path.length>1&&path.length<=25)&&p.actors.every(row=>JSON.stringify(row.target)!==JSON.stringify(v.live.motion.get(row.slot).target))&&!forbidden(w)&&screen.x>10&&screen.x<c.width-10&&screen.y>10&&screen.y<c.height-10){window.__marqueePlan=p;return {screen,goal:g,plan:p}}
 }throw Error('No nearby legal pointer route in synthetic fixture')}''')
 rpoint=point(target['screen']);page.mouse.click(rpoint['x'],rpoint['y'])
 check("__calls.length===1&&__calls[0].path==='/api/move-members'&&JSON.stringify(__calls[0].body.actors)===JSON.stringify(__marqueePlan.actors)&&JSON.stringify(__calls[0].body.actors.map(a=>a.slot))==='[0,3]'&&worldPreview.live.pending.size===2",'actual normal left click uses right-selected sparse identities in one existing move-members request')
 report['synthetic_move']={'goal':target['goal'],'plan':target['plan'],'request':page.evaluate('({path:__calls[0].path,body:__calls[0].body})')}
 page.evaluate('''async()=>{const l=worldPreview.live,p=__marqueePlan;await __fireEvent({type:'request',source:'selected_members',slots:p.actors.map(a=>a.slot),targets:p.actors.map(a=>a.target)});window.__memberRequestId=l.lastId;
 for(const a of p.actors){const m=l.motion.get(a.slot);await __fireEvent({...m,type:'wire_update',request_id:__memberRequestId,target:a.target,motion_revision:(m.motion_revision||0)+1})}
 __calls[0].resolve({request_id:__memberRequestId,waiting_slots:[]});await Promise.resolve();await Promise.resolve()}''')
 check("worldPreview.live.pending.size===0&&worldPreview.moveProgress()==='pending'&&__calls.length===1",'synthetic request and wire events clear transport wait but do not invent projected arrival')
 page.evaluate('''async()=>{const v=worldPreview;for(const a of __marqueePlan.actors){const m=v.live.motion.get(a.slot);await __fireEvent({...m,type:'update',request_id:__memberRequestId,target:a.target,motion_revision:(m.motion_revision||0)+1,received_ms:performance.now(),deadline:v.live.serverNow(),budget:5})}
 for(let i=0;i<500&&v.moveProgress()!=='reached';i++)v.advance(25);v.render()}''')
 check("worldPreview.moveProgress()==='reached'&&__calls.length===1&&JSON.stringify(memberSelectionUI.snapshot().actors.map(a=>a.slot))==='[0,3]'",'synthetic selected projections complete without another request; no actual server claim')
 page.locator('#world').screenshot(path=str(out/'marquee-selected-moved-synthetic.png'))
 page.locator('#member-selection').screenshot(path=str(out/'marquee-member-panel-synthetic.png'))


if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--output',required=True)
 args=parser.parse_args()
 raise SystemExit(run_page(args.output,'t1524-member-marquee-',
  (__file__,HISTORY,'tests/browser/test_fireball_offline.py','tests/browser/test_fireball_live.py',
   'tests/browser/test_member_groups_offline.py','tests/browser/test_member_selection_offline.py',
   'web/member-marquee.js','web/member-selection-ui.js','web/world-player.js','web/navigation.js',
   'web/live-connection.js','web/gameplay-ui.js','web/npc-ui.js','docs/tasks/T1517-member-marquee-contract.md'),verify))
