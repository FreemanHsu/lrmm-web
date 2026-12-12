"""Finite normal-index marked-NPC Chrome verification. No game/API access.
Replays T704 state with two explicitly synthetic entity placements, then checks
normal depth order, frame progression, removal and snapshot reconstruction.
"""
import argparse
import functools
import hashlib
import http.server
import json
from pathlib import Path
import threading
import time
from test_hair_avatar_offline import ROOT, CHROME, static_files, request_kind
from test_self_evasion_offline import GUARD

HISTORY=ROOT/'docs/evidence/t704-learning-playable-actual02/report.json'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def sources():
    return {str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),HISTORY,
        ROOT/'tests/browser/test_hair_avatar_offline.py',ROOT/'tests/browser/test_self_evasion_offline.py',*static_files()]}

CHECKS=r'''async state=>{
 const check=(ok,label)=>{if(!ok)throw Error(label)};
 const view=worldPreview,live=view.live;
 check(!window.NPC_MARKED_ASSETS&&!NpcMarkedRenderer.assets,'no marked pack at startup');
 const unrelated=Object.create(GameplayUI.prototype);
 Object.assign(unrelated,{actorAssets:{},images:{}});
 for(const [resource,kind] of [[1348,4],[1420,0],[383,5],['1348',5]]){
  unrelated.sprite(resource,{pos:{x:1,y:1}},0,'other',kind);
 }
 check(!unrelated.markedNpcLoading,'unrelated actor namespace stays cold');
 live.close();state=structuredClone(state);state.epoch=1706;
 state.world.map_collision.epoch=1706;state.world.skill_effects.epoch=1706;
 state.world.player.name='OFFLINE NPC REPLAY';
 state.world.entities={};state.world.drops={};
 for(const [i,resource]of [1348,1420].entries()){
  const [x,y]=state.latest[0].cell,cell=[x+3+i*3,y+3-i*3];
  state.world.entities[`5:${60+i}`]={kind:5,id:60+i,key:`5:${60+i}`,resource,cell,direction:0,budget:1,status:0,level:1,entry_generation:1,received_ms:performance.now()};
 }
 for(const u of state.latest)u.received_ms=performance.now();
 state.world.clock.received_ms=performance.now();
 const first=performance.now();
 await live.sync(state,live.generation);view.setPaused(true);
 check(gameplay.markedNpcLoading,'automatic first encounter');
 await gameplay.markedNpcLoading;
 check(!!NpcMarkedRenderer.assets&&gameplay.markedNpcAssets===NPC_MARKED_ASSETS,'validated pair loaded');
 check(!document.querySelector('script[src="npc-marked-assets.js"]'),'dynamic script released');
 const first_ms=performance.now()-first;
 const banner=document.createElement('div');banner.textContent='OFFLINE REPLAY · 合成NPC位置 · 非实服';
 banner.style='position:absolute;top:8px;left:8px;background:#8b1616;color:white;padding:8px';document.querySelector('.stage').append(banner);
 const canvas=document.getElementById('world'),ctx=canvas.getContext('2d');
 check(ctx.getTransform().isIdentity,'normal canvas device coordinates');
 const original=NpcMarkedRenderer.draw,calls=[];
 NpcMarkedRenderer.draw=function(ctx,a,i,p,c){const start=performance.now(),ok=original(ctx,a,i,p,c);calls.push({resource:a.resource,frame:i,ms:performance.now()-start,ok});return ok};
 const before=JSON.stringify(view.liveWorld);
 for(const elapsed of [0,49,50,1450,1499,1500]){
  for(const r of view.remoteActors.values())r.player.elapsed=elapsed;
  const n=calls.length;view.render();const drawn=calls.slice(n);
  check(drawn.length===2&&drawn.every(d=>d.ok&&d.frame===Math.floor(elapsed%1500/50)),'normal timeline '+elapsed);
 }
 check(JSON.stringify(view.liveWorld)===before,'render preserves authoritative state');
 const order=view.drawOrder;check(order.every((v,i)=>!i||v.y>=order[i-1].y),'world depth order');
 check(order.some(v=>v.id==='5:60')&&order.some(v=>v.id==='5:61'),'entities in normal draw queue');
 // Verify the production dispatcher against an independent byte oracle on a real
 // Canvas, including foot y1100 while its tall top is still on a 760px canvas.
 const results=[];
 for(const resource of [1348,1420]){
  const a=NPC_MARKED_ASSETS[`npc:${resource}`],cv=document.createElement('canvas');cv.width=200;cv.height=760;
  const c=cv.getContext('2d',{willReadFrequently:true}),u=Object.create(GameplayUI.prototype);
  const p={x:100,y:1100},remote={pos:p,elapsed:0,direction:0};
  Object.assign(u,{ctx:c,v:{camera:{x:0,y:0},remoteActors:new Map([['5:0',{player:remote}]])},images:{},actorAssets:{},markedNpcAssets:NPC_MARKED_ASSETS,attacks:new Map(),pos:()=>p});
  for(const frame of [0,15,29]){
   remote.elapsed=frame*50;c.fillStyle='rgb(37,181,109)';c.fillRect(0,0,cv.width,cv.height);
   const expected=c.getImageData(0,0,cv.width,cv.height).data,t=a.textures[frame];let count=0;
   for(const [px,py,k,color]of t.pixels){const x=100+t.dx+px,y=1100+t.dy+py;if(x<0||x>=cv.width||y<0||y>=cv.height)continue;
    const dest=((37>>3)<<11)|((181>>2)<<5)|(109>>3);
    const r=((color>>10)&31)+Math.trunc(((dest>>11)&31)*k/30),g=((color>>5)&31)+Math.trunc(((dest>>6)&31)*k/30),b=(color&31)+Math.trunc((dest&31)*k/30);
    const value=r*2048+g*64+b,g6=(value>>5)&63,index=(y*cv.width+x)*4;
    expected.set([(r<<3)|(r>>2),(g6<<2)|(g6>>4),(b<<3)|(b>>2),255],index);count++;
   }
   u.drawEntity({key:'5:0',kind:5,id:0,resource,status:0,direction:0});
   const actual=c.getImageData(0,0,cv.width,cv.height).data;
   check(count>0&&actual.every((v,i)=>v===expected[i]),'tall crop pixel oracle '+resource+'/'+frame);
   results.push({resource,frame,visible_pixels:count});
  }
 }
 const removed=structuredClone(state);removed.world.entities={};live.close();await live.sync(removed,live.generation);view.setPaused(true);
 let n=calls.length;view.render();check(calls.length===n,'new snapshot removes old NPCs');
 live.close();await live.sync(state,live.generation);view.setPaused(true);
 n=calls.length;view.render();check(calls.length===n+2,'new snapshot rebuilds NPCs');
 window.__markedEvidence={calls,results,order,checks:['ordinary page starts cold','unrelated namespace stays cold','automatic load on first sight','normal depth queue','frame0/1/29/wrap','real Canvas independent pixels','tall foot culling','state preserved','removed/rebuilt snapshot'],state};
 return {checks:__markedEvidence.checks,first_sync_and_load_ms:first_ms,oracle:results,draw_calls:calls.length,draw_ms_max:Math.max(...calls.map(c=>c.ms)),heap_bytes:performance.memory?.usedJSHeapSize};
}'''

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);args=p.parse_args()
    out=(ROOT/args.output).resolve()
    if out.parent!=ROOT/'var' or not out.name.startswith('t706-browser-') or out.exists():raise ValueError('Fresh var/t706-browser-* required')
    out.mkdir();report={'status':'running','actual_game_server':False,'historical_state_replay':True,'synthetic_entity_placement':True,'blocked':[],'errors':[],'cleanup':{}}
    start=time.monotonic();server=browser=pw=None
    try:
        report['source_sha256']=sources();report['historical_report_sha256']=sha(HISTORY)
        allowed={'/'+str(p.relative_to(ROOT/'web'))for p in static_files()}
        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self,*args):pass
        class Server(http.server.ThreadingHTTPServer):request_queue_size=128;daemon_threads=True
        server=Server(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'web')))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();origin='http://127.0.0.1:'+str(server.server_port)
        from playwright.sync_api import sync_playwright
        pw=sync_playwright().start();browser=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--disable-background-networking','--disable-component-update','--no-first-run'])
        report['browser']=browser.version;context=browser.new_context(viewport={'width':1440,'height':1000},service_workers='block')
        count=marked=0
        def route(r):
            nonlocal count,marked
            count+=1
            if r.request.url==origin+'/npc-marked-assets.js':marked+=1
            if count<=512 and time.monotonic()-start<120 and request_kind(r.request.method,r.request.url,origin,allowed)=='static':r.continue_()
            else:report['blocked'].append({'method':r.request.method,'path':r.request.url.split(origin)[-1]});r.abort()
        context.route('**/*',route);context.add_init_script(GUARD)
        page=context.new_page();page.set_default_timeout(20000)
        page.on('pageerror',lambda e:report['errors'].append(str(e)))
        page.on('console',lambda m:report['errors'].append(m.text)if m.type=='error'else None)
        page.goto(origin+'/index.html',wait_until='networkidle');page.wait_for_function('!!window.worldPreview && !!window.gameplay')
        report['load_seconds']=round(time.monotonic()-start,3)
        cdp=context.new_cdp_session(page)
        cdp.send('HeapProfiler.collectGarbage')
        report['startup']=dict(requests=count,marked_requests=marked,heap_bytes=cdp.send('Runtime.getHeapUsage')['usedSize'])
        assert marked==0, 'Eager marked NPC request'
        state=json.loads(HISTORY.read_text())['steps'][-1]['state']
        report['results']=page.evaluate(CHECKS,state);page.wait_for_load_state('networkidle')
        cdp.send('HeapProfiler.collectGarbage')
        report['after_replay']=dict(requests=count,marked_requests=marked,heap_bytes=cdp.send('Runtime.getHeapUsage')['usedSize'])
        assert marked==1, 'Expected one marked NPC request across both resources and re-entry'
        page.locator('.stage').screenshot(path=str(out/'normal-map-offline-replay.png'))
        report['forbidden']=page.evaluate('__t450Forbidden');report['requests']=count
        if report['blocked']or report['errors']or report['forbidden']:raise AssertionError('Browser/isolation errors')
        report['status']='passed'
    except BaseException as e:report['errors'].append(type(e).__name__+': '+str(e));report['status']='failed'
    finally:
        if browser:browser.close();report['cleanup']['browser']='closed'
        if pw:pw.stop();report['cleanup']['playwright']='stopped'
        if server:server.shutdown();server.server_close();thread.join(5);report['cleanup']['server']='closed'
        report['source_hashes_stable']=report.get('source_sha256')==sources()
        if not report['source_hashes_stable']:report['status']='failed'
        report['elapsed_seconds']=round(time.monotonic()-start,3)
        report['screenshots']={p.name:sha(p)for p in out.glob('*.png')}
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:report[k]for k in ('status','errors','cleanup','elapsed_seconds')},ensure_ascii=False))
    return 0 if report['status']=='passed'else 1
if __name__=='__main__':raise SystemExit(main())
