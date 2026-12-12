"""Normal page eight groups and subset transport, synthetic authority only."""
import argparse,json
from experience_controls import SOURCE, front, close, focus_source
from offline_page import ROOT,run_page
from test_fireball_offline import HISTORY,SETUP

def verify(page,out,r):
 r.update(synthetic_authority=True,limits=['No actual test-server group movement or attack','No original Windows comparison; Ctrl shortcut check limited to this Chrome'])
 state=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='recovered')
 setup=SETUP.replace('OFFLINE FIREBALL','OFFLINE MEMBER GROUPS').replace('1725','2032')
 def check(js,label):
  if not page.evaluate(js):
   r['failure_context']=page.evaluate("()=>({selection:memberSelectionUI.snapshot(),context:worldPreview.memberContext(),progress:worldPreview.moveProgress(),calls:__calls.map(c=>({path:c.path,body:c.body})),status:document.getElementById('status').textContent})")
   raise AssertionError(label)
  r['checks'].append(label)
 def seed():
  page.evaluate(setup,state);page.wait_for_load_state('networkidle');page.evaluate('worldPreview.render()');front(page,'command-panel')
 seed();check("memberSelectionUI.groupButtons.length===8&&memberSelectionUI.saveButtons.length===8&&__calls.length===0",'normal page exposes eight groups and visible save controls')
 page.evaluate('document.activeElement?.blur()');page.keyboard.press('5');check("JSON.stringify(memberSelectionUI.snapshot().actors.map(a=>a.slot))==='[0,1]'&&memberSelectionUI.snapshot().mode==='subset'&&__calls.length===0",'digit5 selects owner plus pet0 without POST')
 # Checkbox adaptation permits arbitrary sparse group, then normal visible save.
 page.get_by_role('checkbox',name='组合成员：宠物1',exact=True).uncheck();page.get_by_role('checkbox',name='组合成员：宠物3',exact=True).check()
 page.get_by_role('button',name='保存到组 1',exact=True).click();page.evaluate('document.activeElement?.blur()');page.keyboard.press('1')
 check("JSON.stringify(memberSelectionUI.snapshot().actors.map(a=>a.slot))==='[0,3]'&&__calls.length===0",'arbitrary sparse group can overwrite original group1 through visible controls')
 page.locator('#world').focus();page.keyboard.press('Control+8');page.keyboard.press('Backquote');page.keyboard.press('8')
 check("JSON.stringify(memberSelectionUI.snapshot().actors.map(a=>a.slot))==='[0,3]'&&__calls.length===0",'focused game canvas Ctrl8 saves; Backquote remains independent dynamic all')
 focus_source(page);page.keyboard.press('2');check("memberSelectionUI.snapshot().actors.length===2",'focused editing control does not steal digits')
 close(page,'system-panel');front(page,'command-panel');page.evaluate('memberSelectionUI.choose(1)');page.keyboard.press('Control+1');page.keyboard.press('1')
 check("JSON.stringify(memberSelectionUI.snapshot().actors.map(a=>a.slot))==='[0,3]'",'Ctrl outside game surface does not overwrite group1')
 # Recreate only local component to prove normal storage loading without selecting a command.
 page.evaluate("()=>{const before=memberSelectionUI.snapshot();memberSelectionUI.destroy();window.memberSelectionUI=new MemberSelectionUI({container:document.getElementById('member-selection'),gameSurface:document.getElementById('world'),context:worldPreview.memberContext});memberSelectionUI.selectGroup(1)}")
 check("JSON.stringify(memberSelectionUI.snapshot().actors.map(a=>a.slot))==='[0,3]'&&__calls.length===0",'new normal controller loads role-isolated saved slot template')
 plan=page.evaluate('''()=>{const v=worldPreview,s=memberSelectionUI.snapshot(),a=v.sim.player;for(let radius=1;radius<=6;radius++)for(let dx=-radius;dx<=radius;dx++)for(let dy=-radius;dy<=radius;dy++){const g={x:a.cell.x+dx,y:a.cell.y+dy},p=v.planSelectedMove(g,s,{route:'astar',maxSteps:24,maxNativeSteps:24});if(p.status==='ok'&&p.actors.every(r=>JSON.stringify(r.target)!==JSON.stringify(v.live.motion.get(r.slot).target)))return v.commandSelected(g,{route:'astar',maxSteps:24,maxNativeSteps:24})}throw Error('No bounded fixture subset route')}''')
 check("__calls.length===1&&__calls[0].path==='/api/move-members'&&JSON.stringify(__calls[0].body.actors.map(a=>a.slot))==='[0,3]'",'normal movement sends one explicit sparse subset request, no full72 or front-end loop')
 page.evaluate('''async p=>{const l=worldPreview.live;await __fireEvent({type:'request',id:2300,source:'selected_members',slots:p.actors.map(a=>a.slot),targets:p.actors.map(a=>a.target)});window.__memberRequestId=l.lastId;for(const a of p.actors){const m=l.motion.get(a.slot);await __fireEvent({...m,type:'wire_update',request_id:window.__memberRequestId,target:a.target,motion_revision:(m.motion_revision||0)+1})}__calls[0].resolve({request_id:window.__memberRequestId,waiting_slots:[]});await Promise.resolve();await Promise.resolve()}''',plan)
 check("worldPreview.live.pending.size===0&&worldPreview.moveProgress()==='pending'",'immediate authority clears transport wait while delayed motion projection still waits')
 page.evaluate('''async p=>{const v=worldPreview;for(const a of p.actors){const m=v.live.motion.get(a.slot);await __fireEvent({...m,type:'update',request_id:window.__memberRequestId,target:a.target,motion_revision:(m.motion_revision||0)+1,received_ms:performance.now(),deadline:v.live.serverNow(),budget:5})}for(let i=0;i<500&&v.moveProgress()!=='reached';i++)v.advance(25);v.render()}''',plan)
 check("worldPreview.moveProgress()==='reached'&&__calls.length===1",'only selected delayed projections complete the visible segment without resend')
 # Same entry invalidates current selection; templates survive explicit restore.
 page.evaluate("()=>{worldPreview.live.ready=false;memberSelectionUI.sync();worldPreview.live.ready=true;memberSelectionUI.sync()}")
 check("memberSelectionUI.snapshot().mode==='none'&&worldPreview.commandSelected({x:1,y:1}).status==='invalid-selection'&&__calls.length===1",'same-entry readiness loss cancels active group and forbids fallback72')
 page.evaluate('memberSelectionUI.selectGroup(1)');check("JSON.stringify(memberSelectionUI.snapshot().actors.map(a=>a.slot))==='[0,3]'",'explicit group restore resolves current identities after readiness returns')
 page.set_viewport_size({'width':430,'height':932});page.locator('#member-selection').screenshot(path=str(out/'member-groups-mobile.png'))
 check("document.documentElement.scrollWidth<=innerWidth+1",'normal narrow page has no horizontal overflow')
 page.set_viewport_size({'width':1440,'height':1100});page.locator('#member-selection').screenshot(path=str(out/'member-groups-desktop.png'))
 # A current generation replacement cancels the entire selected group.
 page.evaluate("()=>{const l=worldPreview.live,p=l.ownerPets['0:2'],m=l.motion.get(3),a=worldPreview.sim.pets.find(a=>a.serverSlot===3);p.generation++;m.generation=p.generation;a.generation=p.generation;memberSelectionUI.sync()}")
 check("memberSelectionUI.snapshot().mode==='none'&&__calls.length===1",'same-slot replacement cannot silently inherit an active group')
 page.evaluate('memberSelectionUI.selectGroup(1)');check("memberSelectionUI.snapshot().actors.find(a=>a.slot===3).generation===worldPreview.live.ownerPets['0:2'].generation",'explicit stored slot group may select replacement generation')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1032-member-groups-',(__file__,SOURCE,HISTORY,'tests/browser/test_fireball_offline.py','web/member-selection-ui.js','web/navigation.js','web/live-connection.js','web/world-player.js','web/gameplay-ui.js'),verify))
