"""Opt-in, exclusive real-session NPC281 placement/text regression.

Requires logged-out gateway and the owned character already in111/(133,87).
Moves one adjacent free cell and back; opens only read-only choice1. No paid
branch, inventory use, combat, pickup or pet management. Always logs out.
"""
import copy,hashlib,json,os,subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/npc-placement-live';OUT.mkdir(parents=True,exist_ok=True)
def stable(inv):return {k:{s:{f:v for f,v in i.items() if f!='duration'} for s,i in rows.items()} for k,rows in inv.items()}
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
 page=browser.new_page(viewport={'width':1440,'height':1200});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 report={'status':'running','actual_server':True,'real_browser':True,'steps':[],
  'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
  'source_sha256':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['gateway/standalone.py','gateway/entry.py','gateway/pet_snapshot.py','gateway/navigation_blocks.py','gateway/npc.py','web/navigation.js','web/npc-ui.js','web/world-player.js',str(Path(__file__).relative_to(ROOT))]}}
 def state():return page.evaluate('worldPreview.live.get("/api/state")')
 def record(label):
  s=state();w=s.get('world');report['steps'].append({'step':label,'phase':s['phase'],'epoch':s['epoch'],'map':w['map'] if w else None,'latest':s['latest'],
   'inventory':copy.deepcopy(w['inventory']) if w else None,'pets':copy.deepcopy(w['pets']) if w else None,
   'pets_snapshot_complete':w.get('pets_snapshot_complete') if w else None,'npc_block_centers':w.get('npc_block_centers') if w else None,'packet_counts':s['packet_counts']})
  (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');return s
 def login():page.locator('#live-connect').click();page.wait_for_function('worldPreview.live.ready',timeout=40000)
 def move(cell):
  page.evaluate('cell=>{const r=worldPreview.command(cell);if(r.status!=="ok")throw Error("Route rejected "+r.status)}',cell)
  page.wait_for_function('cell=>{const w=worldPreview;return !w.live.pending.size&&w.sim.player.cell.x===cell.x&&w.sim.player.cell.y===cell.y&&[w.sim.player,...w.sim.pets].every(a=>!a.route.length&&!a.action)}',arg=cell,timeout=15000)
  page.wait_for_timeout(500)
  s=state();assert next(u for u in s['latest'] if u['slot']==0)['target']==[cell['x'],cell['y']]
 try:
  page.goto('http://127.0.0.1:18800/');page.wait_for_function('!!window.npcUI');assert state()['phase']=='offline'
  login();page.wait_for_function('worldPreview.liveWorld.npc_block_centers.some(c=>c[0]===133&&c[1]===89)')
  before=record('before');assert before['world']['map']=='111';assert before['latest'][0]['target']==[133,87]
  initial=stable(before['world']['inventory']);assert before['world']['pets_snapshot_complete']
  pets=before['world']['pets'];assert len(pets)==6 and all(len(x['record_hex'])==240 for x in pets.values())
  counts=before['packet_counts'].get('zone:send:114',0)
  projection=page.evaluate('''()=>{const w=worldPreview,g={x:132,y:88};return {rawFlag:w.nav.baseFlags[w.nav.id(g)],flag:w.nav.flags[w.nav.id(g)],walkable:w.nav.walkable(g),native:w.nav.findNative(w.sim.player.cell,g).status,command:w.command(g).status,sourceWalkable:w.nav.walkable({x:133,y:87})}}''')
  assert projection==dict(rawFlag=0,flag=7,walkable=False,native='blocked',command='blocked',sourceWalkable=True),projection
  refusal=page.evaluate('''async()=>{const w=worldPreview,s=await w.live.get('/api/state'),targets=s.latest.sort((a,b)=>a.slot-b.slot).map(u=>u.target);targets[0]=[132,88];try{await w.live.post('/api/move',{epoch:s.epoch,targets});return null}catch(e){return e.message}}''')
  assert refusal and state()['packet_counts'].get('zone:send:114',0)==counts
  report['blocked_without_72']={'projection':projection,'gateway_refusal':refusal}
  move({'x':132,'y':87});record('adjacent_free_move');move({'x':133,'y':87});record('returned')
  npc=next(e for e in state()['world']['entities'].values() if e['kind']==5 and e['resource']==281)
  page.select_option('#npc-list',npc['key']);page.locator('#npc-open').click();page.wait_for_function('npcUI.flow.dialog?.resource===281')
  d=state()['npc_session']['dialog'];shown=page.locator('#npc-text').text_content()
  assert d['text_encoding_valid'] is True and '@@' in d['text'] and shown==d['text'].replace('@','\n')
  assert '\n\n' in shown and '@' not in shown and page.locator('#npc-text *').count()==0
  assert page.locator('#npc-options button:enabled').count()==0
  report['text_projection']={'raw':d['text'],'shown':shown,'option_ids':[o['id'] for o in d['options']]}
  page.screenshot(path=str(OUT/'live.png'));page.locator('#npc-close').click()
  epoch=state()['epoch'];page.evaluate('worldPreview.live.fault(800)');page.wait_for_function('epoch=>worldPreview.live.ready&&worldPreview.live.epoch>epoch',arg=epoch,timeout=40000)
  page.wait_for_function('worldPreview.liveWorld.npc_block_centers.some(c=>c[0]===133&&c[1]===89)',timeout=15000)
  after=record('recovered');assert after['world']['pets_snapshot_complete'];assert [133,89] in after['world']['npc_block_centers']
  assert not after['npc_session']['dialog'];assert stable(after['world']['inventory'])==initial
  assert set(after['world']['pets'])==set(pets)
  for k,v in pets.items():assert all(after['world']['pets'][k][f]==v[f] for f in ['storage','slot','resource','name','variant'])
  assert page.evaluate('!worldPreview.nav.walkable({x:132,y:88})')
  assert not errors,errors
  report.update(status='passed',inventory_unchanged=True,existing_pet_identity_unchanged=True,js_errors=errors)
 except Exception as e:
  report.update(status='failed',error=type(e).__name__+': '+str(e),js_errors=errors);raise
 finally:
  try:
   page.evaluate('worldPreview.live.post("/api/logout",{})');report['ended_offline']=record('normal_logout')['phase']=='offline'
  finally:
   (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');browser.close()
   print(json.dumps({'status':report['status'],'ended_offline':report.get('ended_offline')}))
