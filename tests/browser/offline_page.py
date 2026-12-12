"""Shared bounded normal-page Chrome harness; canonical static GETs only.
No game server, config reads, accounts, API or WebSocket access. Import is inert.
"""
import functools
import hashlib
import http.server
import json
from pathlib import Path
import subprocess
import threading
import time
from test_hair_avatar_offline import ROOT, CHROME, static_files, request_kind

GUARD="""(()=>{window.__offlineForbidden=[];const deny=k=>{__offlineForbidden.push(k);throw Error('Offline network blocked: '+k)};window.fetch=()=>deny('fetch');window.XMLHttpRequest=class{constructor(){deny('XHR')}};window.WebSocket=class{constructor(){deny('WebSocket')}};window.EventSource=class{constructor(){deny('EventSource')}};navigator.sendBeacon=()=>deny('sendBeacon');})()"""
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def run_page(output,prefix,extra_sources,verify,*,record=False):
    out=(ROOT/output).resolve()
    if out.parent!=ROOT/'var' or not out.name.startswith(prefix) or out.exists():raise ValueError('Fresh dedicated var output required')
    def sources():
        paths={Path(__file__),ROOT/'tests/browser/test_hair_avatar_offline.py',*(ROOT/p for p in extra_sources),*static_files()}
        return {str(p.relative_to(ROOT)):sha(p) for p in sorted(paths)}
    out.mkdir();r={'status':'running','actual_game_server':False,'actual_browser':False,'blocked':[],'errors':[],'cleanup':{},'checks':[]}
    start=time.monotonic();server=browser=pw=None
    try:
        r['source_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();r['source_sha256']=sources()
        allowed={'/'+str(p.relative_to(ROOT/'web'))for p in static_files()}
        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self,*args):pass
        class Server(http.server.ThreadingHTTPServer):request_queue_size=128;daemon_threads=True
        server=Server(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'web')))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();origin='http://127.0.0.1:'+str(server.server_port)
        from playwright.sync_api import sync_playwright
        pw=sync_playwright().start();browser=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--disable-background-networking','--disable-component-update','--no-first-run'])
        r['browser']=browser.version;r['actual_browser']=True
        video_options=dict(record_video_dir=out,record_video_size=dict(width=1280,height=720)) if record else {}
        context=browser.new_context(viewport={'width':1440,'height':1100},service_workers='block',**video_options)
        count=0
        def route(req):
            nonlocal count
            count+=1
            if count<=512 and time.monotonic()-start<120 and request_kind(req.request.method,req.request.url,origin,allowed)=='static':req.continue_()
            else:r['blocked'].append({'method':req.request.method,'url':req.request.url});req.abort()
        context.route('**/*',route);context.route_web_socket('**/*',lambda ws:(r['blocked'].append({'kind':'WebSocket'}),ws.close()))
        context.add_init_script(GUARD);page=context.new_page();page.set_default_timeout(15000)
        page.on('pageerror',lambda e:r['errors'].append(str(e)));page.on('console',lambda m:r['errors'].append(m.text)if m.type=='error'else None)
        page.goto(origin+'/index.html',wait_until='networkidle');page.wait_for_function('!!window.worldPreview && !!window.gameplay')
        r['load_seconds']=round(time.monotonic()-start,3)
        verify(page,out,r)
        r['requests']=count;r['forbidden']=page.evaluate('__offlineForbidden')
        if record:
            video=page.video
            context.close()
            movie=out/'synthetic.webm'
            video.path().rename(movie)
            r['video']={movie.name:sha(movie)}
        if r['blocked']or r['errors']or r['forbidden']:raise AssertionError('Browser or isolation failure')
        r['status']='passed'
    except BaseException as e:r['errors'].append(type(e).__name__+': '+str(e));r['status']='failed'
    finally:
        for name,resource,close in [('browser',browser,lambda:browser.close()),('playwright',pw,lambda:pw.stop()),('server',server,lambda:(server.shutdown(),server.server_close(),thread.join(5)))]:
            try:
                if resource:close()
                r['cleanup'][name]='closed'if resource else'not_started'
            except BaseException as e:r['cleanup'][name]='failed';r['status']='failed';r['errors'].append(name+': '+type(e).__name__)
        r['source_hashes_stable']=r.get('source_sha256')==sources()
        if not r['source_hashes_stable']:r['status']='failed'
        r['elapsed_seconds']=round(time.monotonic()-start,3);r['screenshots']={p.name:sha(p)for p in out.glob('*.png')}
        (out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:r[k]for k in ('status','errors','cleanup','elapsed_seconds')},ensure_ascii=False))
    return 0 if r['status']=='passed'else 1
