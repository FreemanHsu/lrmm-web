"""Opt-in REAL SERVER: walk 112->111 and read resource281; never select paid options.

Exclusive master lease required. Uses only reviewed choice1, close, refresh and
owned disconnect. Leaves the character near NPC281 in111 and logs out.
"""
import copy,hashlib,json,os,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/npc-live';OUT.mkdir(parents=True,exist_ok=True)
def stable(inv):return {k:{s:{f:v for f,v in i.items() if f!='duration'} for s,i in rows.items()} for k,rows in inv.items()}
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
 page=browser.new_page(viewport={'width':1440,'height':1200});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 report={'actual_server':True,'real_browser':True,'status':'running','steps':[],
   'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
   'source_sha256':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['gateway/standalone.py','gateway/dialogs.py','gateway/npc.py','gateway/npc_policy.py','web/npc-ui.js','web/world-player.js',str(Path(__file__).relative_to(ROOT))]}}
 def state():return page.evaluate('worldPreview.live.get("/api/state")')
 def record(label):
  s=state();w=s.get('world');report['steps'].append({'step':label,'epoch':s['epoch'],'phase':s['phase'],'map':w['map'] if w else None,'cell':s['latest'][0]['target'] if s['latest'] else None,
    'inventory':copy.deepcopy(w['inventory']) if w else None,'npc_session':s.get('npc_session'),'a6_sends':s['packet_counts'].get('zone:send:166',0)})
  (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');return s
 def login():page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=40000)
 def walk(goal,transition=False,stop_resource=None):
  return page.evaluate('''async({goal,transition,stop_resource})=>{
   const w=worldPreview,epoch=w.live.epoch;let previous=null,repeated=0;
   for(let step=0;step<1000;step++){
    if(w.live.epoch!==epoch&&transition)return 'transition';if(!w.live.ready)throw Error('Walking interrupted');
    if(w.live.pending.size||[w.sim.player,...w.sim.pets].some(a=>a.route.length)){await new Promise(r=>setTimeout(r,100));continue}
    const near=Object.values(w.liveWorld.entities).find(e=>e.kind===5&&e.resource===stop_resource&&Math.max(Math.abs(e.cell[0]-w.sim.player.cell.x),Math.abs(e.cell[1]-w.sim.player.cell.y))<=12);if(near)return 'within_dialog_range';
    const position=JSON.stringify(w.sim.player.cell);repeated=position===previous?repeated+1:0;previous=position;if(repeated>=3)throw Error('Server repeatedly prevented movement progress');
    const path=w.nav.find(w.sim.player.cell,goal);if(path.status!=='ok')throw Error('No path to NPC area');if(path.path.length<=1)return 'arrived';
    let target=path.path[1];for(let i=Math.min(6,path.path.length-1);i>0;i--){const q=w.nav.findNative(w.sim.player.cell,path.path[i]);if(q.status==='ok'&&q.path.length<10){target=path.path[i];break}}
    w.command(target);await new Promise(r=>setTimeout(r,250));
   }throw Error('Walk timed out')
  }''',{'goal':goal,'transition':transition,'stop_resource':stop_resource})
 def open_dialog(key):
  page.select_option('#npc-list',key);page.locator('#npc-open').click()
  page.wait_for_function('npcUI.flow.dialog?.resource===281',timeout=12000)
 def refuse(path,obj):
  return page.evaluate('''async({path,obj})=>{try{await worldPreview.live.post(path,obj);return null}catch(e){return e.message}}''',{'path':path,'obj':obj})
 try:
  page.goto('http://127.0.0.1:18800/');page.wait_for_function('!!window.npcUI');assert state()['phase']=='offline'
  login();before=record('before');initial=stable(before['world']['inventory'])
  if before['world']['map']=='112':
   walk({'x':22,'y':178},True);page.wait_for_function('worldPreview.live.ready&&worldPreview.data.map==="111"',timeout=25000)
  assert state()['world']['map']=='111'
  goal=page.evaluate('''()=>{const w=worldPreview;for(let d=1;d<=3;d++)for(let x=133-d;x<=133+d;x++)for(let y=89-d;y<=89+d;y++){const c={x,y};if(w.nav.walkable(c)&&w.nav.find(w.sim.player.cell,c).status==='ok')return c}throw Error('No safe walkable NPC approach')}''')
  walk(goal,stop_resource=281);page.wait_for_function('Object.values(npcUI.world.entities).some(e=>e.kind===5&&e.resource===281)',timeout=15000)
  nearby=record('near_npc');npc=next(e for e in nearby['world']['entities'].values() if e['kind']==5 and e['resource']==281)
  assert stable(nearby['world']['inventory'])==initial
  open_dialog(npc['key']);opened=record('menu_received');d=opened['npc_session']['dialog'];count=opened['packet_counts'].get('zone:send:166',0)
  assert [o['id'] for o in d['options']]==[2,3,4,5,6,7]
  assert page.locator('#npc-options button:enabled').count()==0
  request={'epoch':opened['epoch'],'request_id':d['request_id'],'npc_key':npc['key'],'expected_resource':281}
  replay=page.evaluate('obj=>worldPreview.live.post("/api/npc/open",obj)',request)
  assert replay['status']=='received' and state()['packet_counts'].get('zone:send:166',0)==count
  refusal=refuse('/api/npc/select',dict(request,request_id='unreviewed-branch',choice=2,revision=d['revision']))
  assert refusal and state()['packet_counts'].get('zone:send:166',0)==count;report['unreviewed_branch_rejected']=refusal
  page.reload();page.wait_for_function('!!window.npcUI');login();page.wait_for_function('npcUI.flow.dialog?.resource===281')
  assert state()['epoch']==opened['epoch'] and state()['packet_counts'].get('zone:send:166',0)==count
  page.locator('#npc-dialog').screenshot(path=str(OUT/'menu.png'))
  page.locator('#npc-close').click();page.wait_for_function('!npcUI.flow.dialog&&!npcUI.flow.pending')
  assert state()['packet_counts'].get('zone:send:166',0)==count;report['close_no_a6']=True
  open_dialog(npc['key']);second=record('reopened');d2=second['npc_session']['dialog']
  refusal=refuse('/api/npc/close',{'epoch':second['epoch'],'request_id':d['request_id']});assert refusal
  assert state()['npc_session']['dialog']['request_id']==d2['request_id'];report['old_close_rejected']=True
  page.locator('#live-fault').click();page.wait_for_function('(epoch)=>worldPreview.live.ready&&worldPreview.live.epoch>epoch',arg=second['epoch'],timeout=40000)
  recovered=record('recovered');assert recovered['npc_session']['dialog'] is None and recovered['packet_counts'].get('zone:send:166',0)==0
  assert stable(recovered['world']['inventory'])==initial
  assert refuse('/api/npc/open',request);report['old_epoch_rejected']=True
  page.wait_for_function('Object.values(npcUI.world.entities).some(e=>e.kind===5&&e.resource===281)',timeout=15000)
  key=next(e['key'] for e in state()['world']['entities'].values() if e['kind']==5 and e['resource']==281)
  open_dialog(key);record('manual_reopen_after_recovery')
  page.locator('#npc-close').click();page.wait_for_function('!npcUI.flow.dialog&&!npcUI.flow.pending')
  assert not errors,errors
  report.update(status='passed',inventory_unchanged=True,js_errors=errors,
    limits=['281 initial dialog only; paid/teleport branches not executed','partial response disconnect tested separately','NPC art remains placeholder'])
 except Exception as e:
  report.update(status='failed',error=type(e).__name__+': '+str(e),js_errors=errors)
  try:record('failure_observed_state')
  except Exception:pass
  raise
 finally:
  try:
   page.evaluate('worldPreview.live.post("/api/logout",{})');report['ended_offline']=record('normal_logout')['phase']=='offline'
  finally:
   (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
   print(json.dumps({'status':report['status'],'ended_offline':report.get('ended_offline'),'steps':[s['step'] for s in report['steps']]}))
   browser.close()
