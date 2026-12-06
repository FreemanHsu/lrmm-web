"""T070 offline actual Chrome: original self-heal assets and live event integration.

Historical snapshot and explicitly synthetic skill events; rejects every API
request. No gateway, game server, SQL, account, or real cast.
"""
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import subprocess
import threading
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from test_skills_browser import snapshot

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'var/selfheal-presentation-browser'
SOURCES=['web/world-player.js','web/avatar.js','web/selfheal-presentation.js','web/index.html',
         'web/live-connection.js','web/gameplay-ui.js','gateway/entry.py','gateway/standalone.py','web/selfheal/selfheal-assets.js','web/selfheal/0095.wav',
         'tests/browser/test_selfheal_presentation_browser.py']
def hashes():return {f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in SOURCES}
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 report=dict(status='running',offline=True,synthetic=True,actual_game_server=False,source_sha256=hashes(),
             commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),steps=[],errors=[],forbidden=[])
 requests=[]
 class Handler(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*args):pass
  def do_GET(self):
   requests.append(self.path)
   if urlsplit(self.path).path.startswith('/api/'):self.send_error(403);return
   super().do_GET()
  def do_POST(self):report['forbidden'].append(self.path);self.send_error(403)
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'web')))
 threading.Thread(target=server.serve_forever,daemon=True).start();origin=f'http://127.0.0.1:{server.server_port}'
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True)
   try:
    page=browser.new_page(viewport={'width':1440,'height':1100},service_workers='block')
    page.on('pageerror',lambda e:report['errors'].append(str(e)))
    def route(r):
     if r.request.url.startswith(origin+'/') and not urlsplit(r.request.url).path.startswith('/api/') and r.request.method=='GET':r.continue_()
     else:report['forbidden'].append(r.request.url);r.abort()
    page.route('**/*',route);page.goto(origin+'/');page.wait_for_function('!!window.worldPreview && !!window.gameplay')
    page.evaluate('''async seed=>{
     window.testSeed=seed;window.eventId=0;window.castClock=0;selfHealPresentation.now=()=>castClock;
     window.audioEvents=[];const factory=selfHealPresentation.audioFactory;
     selfHealPresentation.audioFactory=url=>{const audio=factory(url);audioEvents.push({url,audio,playing:0,errors:0});const row=audioEvents.at(-1);audio.addEventListener('playing',()=>row.playing++);audio.addEventListener('error',()=>row.errors++);return audio};
     window.emit=e=>worldPreview.live.event({id:++eventId,epoch:worldPreview.live.epoch,...e});
     window.sync=async patch=>{const state=structuredClone(testSeed);state.epoch=70;Object.assign(state,patch);await worldPreview.live.sync(state,worldPreview.live.generation);worldPreview.setPaused(true)};
     window.op=(id,status='confirmed',extra={})=>({kind:'self_heal',skill:6,level:5,target:'self',request_id:id,status,hp_observed:true,mp_observed:true,success_observed:true,...extra});
     const badge=document.createElement('p');badge.textContent='T070 OFFLINE / SYNTHETIC — 原资源浏览器表现，未连接游戏服务器';badge.style='position:absolute;bottom:0;left:0;z-index:3;background:#742c16;color:white;padding:10px;margin:0;pointer-events:none';document.querySelector('.stage').append(badge);
     await sync({transport:{manager_login_result:2}});worldPreview.sim.player.action=0;worldPreview.sim.player.direction=7;
    }''',snapshot())
    assert page.evaluate('!!selfHealPresentation.pack')
    assert page.locator('#login-notice').inner_text()=='登录记录已切换至本次会话。'
    initial_gold=page.evaluate('gameplay.world.player.gold')
    assert page.locator('#gold-balance').inner_text()==f'金币 {initial_gold:,} GP'
    page.evaluate("emit({type:'gold',gold:4294967295})")
    assert page.locator('#gold-balance').inner_text()=='金币 4,294,967,295 GP'
    page.evaluate("emit({type:'gold',epoch:69,gold:0})")
    assert page.evaluate('gameplay.world.player.gold')==4294967295
    page.evaluate("emit({type:'gold',gold:0})")
    assert page.locator('#gold-balance').inner_text()=='金币 0 GP'
    report['steps'].append('Gold snapshot and strict current-epoch absolute events render unsigned 32-bit maximum and zero; no API or purchase inference')
    initial=page.evaluate('JSON.stringify(gameplay.world.player.stats)')
    assert page.evaluate('selfHealPresentation.current===null')
    page.evaluate("emit({type:'skill_operation',operation:op('rejected','rejected',{raw_result:4})})")
    page.evaluate("emit({type:'skill_operation',operation:op('partial','unconfirmed')})")
    page.evaluate("emit({type:'skill_operation',operation:op('pending','pending')})")
    assert page.evaluate('selfHealPresentation.current===null && audioEvents.length===0')
    page.locator('#sound-enabled').check();page.locator('#sound-volume').fill('0.35');page.locator('#sound-volume').dispatch_event('input')
    page.evaluate("emit({type:'skill_operation',operation:op('success')});worldPreview.render()")
    assert page.evaluate('selfHealPresentation.pose().step===0 && worldPreview.sim.player.direction===0 && audioEvents.length===1')
    page.wait_for_function('audioEvents[0].playing===1',timeout=5000)
    assert page.evaluate('audioEvents[0].audio.volume===0.35 && audioEvents[0].audio.duration>2.23 && audioEvents[0].audio.duration<2.25')
    report['steps'].append('Only confirmed current event starts actual equipped action3/direction0, ef140 and once-only decoded original0095.wav; pending/rejected/unconfirmed stay silent')
    page.evaluate('castClock=300;worldPreview.render()');assert page.evaluate('selfHealPresentation.pose().step===8')
    page.locator('#world').screenshot(path=str(OUT/'01-original-selfheal-synthetic.png'))
    page.evaluate("emit({type:'skill_operation',operation:op('success')})")
    assert page.evaluate('audioEvents.length===1 && selfHealPresentation.pose().step===8')
    page.evaluate("emit({type:'skill_operation',epoch:69,operation:op('old')})")
    assert page.evaluate('audioEvents.length===1')
    page.evaluate('castClock=750;worldPreview.render()');assert page.evaluate('selfHealPresentation.pose()===null && selfHealPresentation.current!==null')
    page.evaluate('castClock=2050;worldPreview.render()');assert page.evaluate('selfHealPresentation.current.tick===82')
    page.evaluate('castClock=2075;worldPreview.render()');assert page.evaluate('selfHealPresentation.current===null')
    assert page.evaluate('JSON.stringify(gameplay.world.player.stats)')==initial
    report['steps'].append('Native 750ms actor end; independent effect reset tick2050/removal2075; duplicate and old-epoch events do not restart; no HP/MP changes')
    page.evaluate("emit({type:'skill_operation',operation:op('second')})")
    assert page.evaluate('audioEvents.length===2 && selfHealPresentation.pose().step===0')
    page.evaluate("emit({type:'update',slot:0,cell:worldPreview.sim.player.cell? [worldPreview.sim.player.cell.x,worldPreview.sim.player.cell.y]:[0,0],target:[78,89],budget:5,deadline:0,received_ms:0,delay_ms:0})")
    assert page.evaluate('selfHealPresentation.pose()===null && selfHealPresentation.current!==null')
    page.evaluate("emit({type:'phase',phase:'reconnecting'})")
    assert page.evaluate('selfHealPresentation.current===null && selfHealPresentation.sounds.size===0')
    page.evaluate("async()=>{const state=structuredClone(testSeed);state.epoch=71;state.world.skill_operation=op('snapshot-confirmed');await sync(state);await emit({type:'skill_operation',operation:op('snapshot-confirmed')})}")
    assert page.evaluate('selfHealPresentation.current===null && audioEvents.length===2')
    page.evaluate("emit({type:'skill_operation',operation:op('prior','confirmed',{prior_session:true})})")
    assert page.evaluate('selfHealPresentation.current===null')
    report['steps'].append('Authoritative movement cancels pose only; phase change stops old instance/audio; hydrated terminal and prior_session are never replayed')
    page.locator('#sound-enabled').uncheck()
    page.evaluate("emit({type:'skill_operation',operation:op('muted')})")
    assert page.evaluate('selfHealPresentation.current!==null && audioEvents.length===2')
    page.evaluate("""()=>{
     window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}));
     if(selfHealPresentation.current!==null||selfHealPresentation.destroyed)throw Error('BFCache must clear without permanently destroying');
     let refreshes=0;const live=worldPreview.live,original=live.refresh;
     live.refresh=()=>{refreshes++};window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}));live.refresh=original;
     if(refreshes!==1)throw Error('Restored online page must request fresh snapshot once');
    }""")
    page.evaluate("async()=>{await sync({epoch:72});await emit({type:'skill_operation',operation:op('after-bfcache')})}")
    assert page.evaluate('selfHealPresentation.current!==null && selfHealPresentation.pose().step===0')
    report['steps'].append('BFCache pagehide clears old audio/visual without permanent destroy; restored online pageshow requests refresh, and fresh context can present a new confirmed cast')
    page.evaluate("async()=>{await sync({epoch:73,transport:{manager_login_result:2}});const original=worldPreview.live.disconnect;worldPreview.live.disconnect=async()=>{};try{await document.getElementById('live-disconnect').onclick()}finally{worldPreview.live.disconnect=original}}")
    assert page.locator('#login-notice').inner_text()==''
    report['steps'].append('Successful logout clears result2 notice even without a final phase SSE; disconnect mocked offline and sends no HTTP')
    page.evaluate("emit({type:'phase',phase:'offline'})")
    assert not report['errors'] and not report['forbidden']
    assert not any(urlsplit(x).path.startswith('/api/') for x in requests)
    assert hashes()==report['source_sha256']
    report.update(status='passed',browser=browser.version,api_requests=0,audio=page.evaluate('audioEvents.map(e=>({url:e.url,playing:e.playing,errors:e.errors}))'),source_hashes_stable=True)
    report['limits']=['Synthetic offline events, not a new live cast or Windows side-by-side proof','Headless Chrome decoded/played original audio; no human listening or output-device latency measurement','Native static timing assumptions and RGB565 branch only']
   finally:browser.close()
 except BaseException as e:report.update(status='failed',error=str(e));raise
 finally:
  server.shutdown();server.server_close();(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
  print(json.dumps({k:report.get(k) for k in ('status','api_requests','error')},ensure_ascii=False))
if __name__=='__main__':main()
