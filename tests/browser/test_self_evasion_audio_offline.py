"""T454: original evasion WAV in actual Chrome, normal index and real wall time.
Only authority is synthetic. No live cast/API/account/SQL/shared cache writes.
Reuse T450 state fixture/guards; instrumentation retains the actual Audio instance,
play promise and performance clock. Never grants late audio extra eligibility.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import http.server
import json
import os
import subprocess
from pathlib import Path
import threading
import time
import traceback
from urllib.parse import unquote, urlsplit
from playwright.sync_api import sync_playwright
from test_self_evasion_offline import GUARD, SETUP as BASE_SETUP

ROOT=Path(__file__).resolve().parents[2]
WAV_SHA='076a03932244b78d123afdbcc84b1e45890dc8fd2ef3cb9a01005037e1232f93'
PACK_SHA='8d768d4b2eeb87568fe168e7db8ce3815fea30bddbf74f8c4b335a86059e44d0'
AUDIO_SETUP=r"""()=>{
 const p=selfEvasionPresentation;
 if(!p.pack)throw Error('original pack unavailable');
 const banner=document.createElement('div');banner.textContent='T454 OFFLINE / SYNTHETIC · 合成收据 · 无实服施放';
 banner.style='position:absolute;top:10px;left:10px;z-index:999;background:#8b1616;color:white;padding:10px;pointer-events:none';
 document.querySelector('.stage').append(banner);
 const h=window.__t454={rows:[],marks:[],castId:null,
  mark(name){this.marks.push({name,at_ms:performance.now()})},
  operation(id){return {kind:'self_evasion',request_id:id,epoch:worldPreview.live.epoch,skill:1,level:1,target:'self',status:'confirmed',expected:{mp:80,cost:7,effect:1},mp_observed:true,success_observed:true,effect_observed:true,raw_result:1}},
  async cast(id){this.castId=id;this.mark('emit:'+id);await __t450.emit(this.operation(id));},
  export(){return {marks:this.marks,rows:this.rows.map(({audio,...row})=>({...row,final:{paused:audio.paused,currentTime:audio.currentTime,ended:audio.ended,volume:audio.volume,readyState:audio.readyState,duration:Number.isFinite(audio.duration)?audio.duration:null}}))}}
 };
 const factory=p.audioFactory;
 p.audioFactory=url=>{
  const audio=factory(url),row={cast:h.castId,url,native_audio:audio instanceof HTMLAudioElement,started_ms:p.current.started,events:[],audio};
  const record=(type,extra={})=>row.events.push({type,at_ms:performance.now(),since_cast_ms:performance.now()-row.started_ms,currentTime:audio.currentTime,paused:audio.paused,readyState:audio.readyState,...extra});
  h.rows.push(row);record('created');
  for(const type of ['loadedmetadata','playing','ended','error','pause','abort','emptied'])audio.addEventListener(type,()=>record(type,{duration:Number.isFinite(audio.duration)?audio.duration:null,error_code:audio.error?.code??null}));
  const play=audio.play;
  audio.play=function(...args){record('play-call');const result=play.apply(this,args);result.then(()=>record('play-resolved'),error=>record('play-reject',{name:error.name,message:error.message}));return result};
  return audio;
 };
}"""

def scenarios(page,out,report,server):
    def check(expression):
        assert page.evaluate(expression),expression
    def done(name):report['checks'].append({'name':name,'passed':True})
    def cast(name):page.evaluate('(id)=>__t454.cast(id)',name)
    def wait_event(index,event):
        page.wait_for_function('([i,e])=>__t454.rows[i]?.events.some(x=>x.type===e)',arg=[index,event],timeout=7000)
    def row(index):return page.evaluate('(i)=>__t454.export().rows[i]',index)
    page.evaluate('()=>__t450.seed(454)')
    check('!selfEvasionPresentation.soundEnabled && __t454.rows.length===0')
    page.locator('#sound-enabled').check()
    page.locator('#sound-volume').fill('0.35');page.locator('#sound-volume').dispatch_event('input')
    before=page.evaluate('JSON.stringify(worldPreview.liveWorld.player.stats)')
    cast('natural')
    wait_event(0,'playing')
    check('__t454.rows[0].audio.volume===0.35 && selfEvasionPresentation.soundStates.get(__t454.rows[0].audio).playing')
    cast('natural');check('__t454.rows.length===1')
    page.wait_for_function('performance.now()-__t454.rows[0].started_ms>=1100')
    check('selfEvasionPresentation.current===null && selfEvasionPresentation.sounds.size===1 && !__t454.rows[0].audio.paused')
    report['natural_after_1025']=page.evaluate('()=>({since_cast_ms:performance.now()-__t454.rows[0].started_ms,audioTime:__t454.rows[0].audio.currentTime,activeAnimation:!!selfEvasionPresentation.current})')
    wait_event(0,'ended');check('selfEvasionPresentation.sounds.size===0')
    first=row(0)
    assert first['native_audio'] and any(e['type']=='loadedmetadata' and abs(e['duration']-30749/22050)<0.001 for e in first['events'])
    assert next(e['since_cast_ms'] for e in first['events'] if e['type']=='playing')<1025
    assert not any(e['type'] in ('error','play-reject') for e in first['events'])
    done('real original WAV starts before unchanged 1025ms deadline, outlives visual cleanup and naturally ends; duplicate does not create audio')

    cast('movement')
    wait_event(1,'playing')
    page.evaluate("()=>__t450.event({type:'update',slot:0,generation:0,motion_revision:1,cell:worldPreview.data.spawn,target:worldPreview.data.spawn,budget:4,deadline:0,received_ms:performance.now(),delay_ms:0})")
    check('selfEvasionPresentation.pose()===null && selfEvasionPresentation.current!==null && selfEvasionPresentation.sounds.size===1 && !__t454.rows[1].audio.paused')
    page.locator('#sound-volume').fill('0.2');page.locator('#sound-volume').dispatch_event('input')
    check('__t454.rows[1].audio.volume===0.2')
    page.locator('#sound-enabled').uncheck()
    check('selfEvasionPresentation.sounds.size===0 && __t454.rows[1].audio.paused && __t454.rows[1].audio.currentTime===0')
    cast('muted');check('__t454.rows.length===2')
    page.locator('#sound-enabled').check();check('__t454.rows.length===2')
    done('authoritative synthetic movement cancels pose while audio continues; normal volume applies; sound off stops and resets, muted cast and enabling do not replay')

    cast('connection')
    wait_event(2,'playing')
    page.evaluate("()=>{__t454.mark('connection-invalidated');return __t450.event({type:'phase',phase:'reconnecting'})}")
    check('selfEvasionPresentation.current===null && selfEvasionPresentation.sounds.size===0 && __t454.rows[2].audio.paused && __t454.rows[2].audio.currentTime===0')
    page.evaluate("async()=>{const op={...__t454.operation('recovered'),epoch:455};await __t450.seed(455,80,op);await __t450.emit(op);await __t450.emit({...op,request_id:'prior',prior_session:true})}")
    check('__t454.rows.length===3 && selfEvasionPresentation.current===null')
    done('connection invalidation clears real audio; hydrated terminal receipt, duplicate and prior-session authority do not replay')

    # Only static audio response delivery is delayed. Browser/production clocks and
    # deadline are unchanged; no fake Audio or artificially pending play promise.
    server.audio_delay=1.35
    cast('late-static-load')
    page.wait_for_function('performance.now()-__t454.rows[3].started_ms>=1100')
    check('selfEvasionPresentation.current===null && selfEvasionPresentation.sounds.size===0 && __t454.rows[3].audio.paused')
    wait_event(3,'loadedmetadata')
    page.wait_for_timeout(200)
    check('selfEvasionPresentation.sounds.size===0 && __t454.rows[3].audio.paused && __t454.rows[3].audio.currentTime===0')
    late=row(3)
    assert not any(e['type']=='playing' for e in late['events']),late
    assert any(e['type']=='play-reject' for e in late['events']),late
    done('real audio load delayed 1350ms expires at original deadline and never starts after metadata arrives')
    server.audio_delay=0
    assert page.evaluate('JSON.stringify(worldPreview.liveWorld.player.stats)')==before
    report['audio']=page.evaluate('()=>__t454.export()')
    report['synthetic_results']=page.evaluate('()=>({events:__t450.events,forbidden:__t450Forbidden,posts:__t450.posts,reads:__t450.reads})')
    assert not report['synthetic_results']['forbidden'] and not report['synthetic_results']['posts'] and report['synthetic_results']['reads']==0
    assert report['static_response_sha256']['/evasion/0088.wav']==WAV_SHA
    assert report['static_response_sha256']['/evasion/evasion-assets.js']==PACK_SHA
    report['audio_wav_sha256']=WAV_SHA
    report['boundaries']=['Synthetic authority only; zero live casts, game/API requests or real MP persistence evidence.',
      'Actual Chrome HTMLAudioElement, original WAV HTTP bytes and real clock; sound checkbox/volume use production controls.',
      'Playing/ended are browser observations, not human listening or physical output-device verification.',
      'One intentional 1350ms static WAV response delay tests unchanged 1025ms startup cutoff.',
      'Network guards are browser/static-server boundaries, not an OS-wide network audit. No screenshots needed.']

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', default='075a49e', help='Reviewed production web source commit')
    parser.add_argument('--output', required=True, help='Fresh var/t454-audio-* directory')
    args=parser.parse_args(argv)
    out=(ROOT/args.output).resolve()
    if out.parent!=ROOT/'var' or not out.name.startswith('t454-audio-') or out.exists():
        parser.error('output must be a fresh var/t454-audio-* directory')
    web=(ROOT/'web').resolve()
    fallback=Path(os.environ.get('LRMM_WEB_CACHE','/Users/jun/Repos/lrmm-web/web')).resolve()
    if not (web/'index.html').is_file():parser.error('LRMM_WEB_ROOT must contain normal web/index.html')
    out.mkdir(parents=True)
    (out/'test-source.py').write_bytes(Path(__file__).read_bytes())
    (out/'fixture-source.py').write_bytes((ROOT/'tests/browser/test_self_evasion_offline.py').read_bytes())
    report={'status':'running','synthetic':True,'actual_game_server':False,'actual_browser':False,
            'started_utc':datetime.now(timezone.utc).isoformat(),'web_root':str(web),'readonly_generated_fallback':str(fallback),
            'screenshots':[],'audio':[],'checks':[],'static_requests':[],'static_response_sha256':{},'blocked_requests':[],'errors':[],'console':[],
            'source_sha256':{str(Path(__file__).resolve()):sha(Path(__file__)),str(ROOT/'tests/browser/test_self_evasion_offline.py'):sha(ROOT/'tests/browser/test_self_evasion_offline.py')},'cleanup':{},
            'boundaries':['Synthetic stats/skills/MP-99-45 receipts/effects/snapshots/SSE/HTTP only; no real cast, packets, timing or persistence evidence.',
                          'Normal production page, UI, LiveConnection and dispatcher; only transport is replaced.',
                          'Static loopback server and browser route blocks; this is not an OS-wide network audit.',
                          'A synthetic banner is inserted into the original panel for screenshots; layout is otherwise unchanged.']}
    started=time.monotonic();server=thread=browser=pw=None
    origin=''

    def static_path(method,url):
        parsed=urlsplit(url)
        if method!='GET' or parsed.scheme!='http' or parsed.netloc!=urlsplit(origin).netloc or parsed.query:
            return None
        path=unquote(parsed.path)
        if path.startswith('/api') or '..' in Path(path).parts:return None
        relative=Path(path.lstrip('/') or 'index.html')
        if any(part.startswith('.') for part in relative.parts) or relative.suffix not in {'.html','.js','.png','.webp','.json','.css','.ico','.wav'} or any(word in str(relative).lower() for word in ('config','credential','token','journal')):return None
        target=(web/relative).resolve()
        if target.is_relative_to(web) and target.is_file():return target
        # Only absent generated assets may fall back; tracked files always fail closed.
        if 'web/'+relative.as_posix() in paths:return None
        target=(fallback/relative).resolve()
        return target if target.is_relative_to(fallback) and target.is_file() else None

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self,*a,**kw):super().__init__(*a,directory=str(web),**kw)
        def log_message(self,*a):pass
        def do_GET(self):
            target=static_path('GET',origin+self.path)
            if not target:
                report['blocked_requests'].append({'layer':'server','path':self.path});self.send_error(403);return
            report['source_sha256'].setdefault(str(target),sha(target))
            payload=target.read_bytes()
            if target.name=='0088.wav' and getattr(self.server,'audio_delay',0):time.sleep(self.server.audio_delay)
            self.send_response(200);self.send_header('Content-Type',self.guess_type(str(target)));self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
        def do_POST(self):
            report['blocked_requests'].append({'layer':'server','method':self.command});self.send_error(403)
        do_HEAD=do_PUT=do_PATCH=do_DELETE=do_OPTIONS=do_CONNECT=do_POST

    try:
        report['tracked_web_sha256']={}
        baseline_commit=subprocess.check_output(['git','rev-parse',args.baseline+'^{commit}'],cwd=ROOT,text=True).strip()
        paths=subprocess.check_output(['git','ls-files','web'],cwd=ROOT,text=True).splitlines()
        for relative in paths:
            target=web/Path(relative).relative_to('web')
            baseline=subprocess.check_output(['git','show',baseline_commit+':'+relative],cwd=ROOT)
            digest=hashlib.sha256(baseline).hexdigest()
            assert target.is_file() and sha(target)==digest, 'tracked production file differs: '+relative
            report['tracked_web_sha256'][relative]=digest
        report['production_baseline']=baseline_commit
        class StaticServer(http.server.ThreadingHTTPServer):
            # Normal page loads many independent scripts/atlases concurrently.
            request_queue_size=128
        server=StaticServer(('127.0.0.1',0),Handler)
        assert server.server_port!=18800
        origin=f'http://127.0.0.1:{server.server_port}';report['static_origin']=origin
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        pw=sync_playwright().start()
        browser=pw.chromium.launch(executable_path=os.environ.get('LRMM_CHROME','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),headless=True,
                                  args=['--disable-background-networking','--disable-component-update','--no-first-run'])
        report.update(actual_browser=True,browser_version=browser.version)
        context=browser.new_context(viewport={'width':1440,'height':1000},service_workers='block')
        def route(r):
            target=static_path(r.request.method,r.request.url)
            if target and len(report['static_requests'])<512 and time.monotonic()-started<180:
                report['static_requests'].append(urlsplit(r.request.url).path);r.continue_()
            else:
                report['blocked_requests'].append({'layer':'browser','url':r.request.url,'method':r.request.method});r.abort()
        context.route('**/*',route)
        def ws(route):report['blocked_requests'].append({'layer':'websocket'});route.close()
        context.route_web_socket('**/*',ws)
        context.add_init_script(GUARD)
        page=context.new_page();page.set_default_timeout(15000)
        page.on('pageerror',lambda e:report['errors'].append(str(e)))
        page.on('console',lambda m:(report['console'].append({'type':m.type,'text':m.text}),report['errors'].append('console: '+m.text) if m.type=='error' else None))
        def response(res):
            target=static_path(res.request.method,res.url)
            if target and res.status==200:
                digest=hashlib.sha256(res.body()).hexdigest()
                report['static_response_sha256'][urlsplit(res.url).path]=digest
                assert digest==report['source_sha256'][str(target)]
        page.on('response',response)
        page.goto(origin+'/',wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.selfEvasionUI')
        report['setup']=page.evaluate(BASE_SETUP)
        page.evaluate(AUDIO_SETUP)
        scenarios(page,out,report,server)
        assert not report['errors'] and not report['blocked_requests'], report['errors']+report['blocked_requests']
        assert time.monotonic()-started<180
        browser.close();report['cleanup']['browser_closed']=not browser.is_connected();browser=None
        report['status']='passed'
    except Exception as e:
        report.update(status='failed',failure_type=type(e).__name__,failure=str(e),traceback=traceback.format_exc())
        if browser:
            try:
                report['audio']=page.evaluate('()=>window.__t454?__t454.export():null')
                report['synthetic_results']=page.evaluate('()=>window.__t450?({events:__t450.events,forbidden:__t450Forbidden}):null')
            except Exception:pass
    finally:
        if browser:
            try:browser.close();report['cleanup']['browser_closed']=not browser.is_connected()
            except Exception:report['cleanup']['browser_closed']=not browser.is_connected()
        if pw:
            try:pw.stop()
            except Exception:report['status']='failed'
        if server:
            if thread:server.shutdown()
            server.server_close()
            if thread:thread.join(timeout=5)
            report['cleanup']['server_closed']=thread is None or not thread.is_alive()
        report['source_hashes_stable']=all(Path(p).is_file() and sha(Path(p))==digest for p,digest in report['source_sha256'].items())
        if not report['source_hashes_stable'] or not all(report['cleanup'].values()):report['status']='failed'
        report['screenshot_sha256']={name:sha(out/name) for name in report['screenshots']}
        report['elapsed_seconds']=round(time.monotonic()-started,3)
        report['finished_utc']=datetime.now(timezone.utc).isoformat()
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:report.get(k) for k in ('status','browser_version','failure','source_hashes_stable','cleanup','elapsed_seconds')},ensure_ascii=False))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
