"""T232 actual Chrome + normal index + production PetReviveUI, SYNTHETIC transport only.

Import/--help are inert. Explicitly authorized finite offline browser acceptance. No real
API is allowed; mock POST/GET are in memory and cannot call fetch.
"""
import argparse
from datetime import datetime, timezone
import functools
import hashlib
import http.server
import importlib.util
import json
import platform
from pathlib import Path
import threading
import time
import traceback
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t232_static_guard', Path(__file__).with_name('test_hair_avatar_offline.py'))
_guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_guard)
request_kind = _guard.request_kind
CHROME = _guard.CHROME
MAX_SECONDS = 180
MAX_REQUESTS = 512


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fresh_output(value):
    out = (ROOT/value).resolve()
    if out.parent != ROOT/'var' or not out.name.startswith('t232-pet-revive-browser-') or out.exists():
        raise ValueError('Fresh dedicated output required')
    return out


def hashes():
    files = _guard.static_files()
    sources = [ROOT/'gateway/pet_revive.py', ROOT/'gateway/pet_revive_session.py', ROOT/'tests/js/test_pet_revive_ui.js', Path(__file__), Path(__file__).with_name('test_hair_avatar_offline.py'),
               ROOT/'tests/unit/test_pet_revive_browser_harness.py']
    return {str(p.relative_to(ROOT)):sha(p) for p in files+sources}


# The browser still loads every production script through the normal index.
# Only transport is replaced; no PetUI/LiveConnection state machine is copied.
GUARD_JS = """(()=>{
 window.__t232Forbidden=[];
 const deny=kind=>{window.__t232Forbidden.push(kind);throw Error('T232 forbidden transport: '+kind)};
 window.fetch=()=>deny('fetch');
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 window.EventSource=class{constructor(){deny('unconfigured EventSource')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
})()"""

SETUP_JS = """({tax})=>{
 const live=worldPreview.live,ui=window.petReviveUI,clone=x=>structuredClone(x);
 const check=(value,label)=>{if(!value)throw Error('T232 '+label)};
 check(ui instanceof PetReviveUI&&live instanceof LiveConnection,'production instances');
 const section=document.createElement('section');section.id='t232-offline';
 section.style='border:5px solid #db2222;background:#14272c;color:#fff;padding:16px;max-width:950px;margin:20px auto';
 const banner=document.createElement('h2');banner.id='t232-banner';
 banner.style='background:#a00000;color:white;padding:14px;margin:0 0 16px;font:bold 20px sans-serif';
 banner.textContent='OFFLINE / SYNTHETIC — 合成 UI 验收 — NO ACTUAL GAME';
 const note=document.createElement('p');note.textContent='真实页面组件；NPC、4B服务投影、税率及请求均为离线合成。没有实际服务回复、费用、扣款或复活。';
 section.append(banner,note,document.getElementById('pet-revive-panel'));document.body.append(section);
 const empty=()=>({service:null,pending:null,uncertain:false});
 const h=window.__t232={live,ui,requests:[],events:[],streams:[],checks:[],settlers:[],refreshes:0,eventId:0,check,empty,
  state(epoch=232){const cell=[119,108];return {
   epoch,ready:true,phase:'online',mode:'standalone',map:'057',delay_ms:0,last_event_id:h.eventId,metrics:[],
   pet_revive_capabilities:{16:{open:true,read_only:true,map:'057',name:'合成助手'},17:{open:true,read_only:true,map:'057',name:'合成助手'},28:{open:true,read_only:true,map:'057',name:'恢复宠物'}},
   pet_revive_service:empty(),
   latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now()}],
   world:{map:'057',clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},
    player:{entity_id:9,name:'OFFLINE SYNTHETIC',type:0,color:8569,level:1,hp:10,max_hp:10,mp:0,max_mp:0,gold:0,appearance:0},
    pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[],skill_points:0,pet_roster_revision:1,pets:{},
    inventory:{pocket:{},equipment:{}},entities:Object.fromEntries([16,17,28,1348,1420].map((resource,i)=>[`5:${i+5}`,{key:`5:${i+5}`,id:i+5,kind:5,resource,cell:[119+i,108]}])),drops:{},pickup_pending:{},combat:{target:null}}}},
  async seed(epoch=232,flow=empty()){live.close();const s=h.state(epoch);s.pet_revive_service=flow;await live.sync(s,live.generation);worldPreview.setPaused(true);check(ui.world===worldPreview.liveWorld,'normal hydration');ui.paint()},
  async snapshot(s){await live.sync(s,live.generation);worldPreview.setPaused(true);ui.paint()},
  async emit(flow,epoch=live.epoch,stream=live.generation){const e={id:++h.eventId,epoch,type:'pet_revive_service',state:clone(flow)};h.events.push({synthetic:true,...clone(e),stream});await live.event(e,stream)},
  service(id,rate=tax){return {...empty(),service:{service:'pet_revive',npc:7,resource:28,mode:0,tax_ratio_raw:rate,revision:1,request_id:id}}},
  pending(id,closed=false){return {...empty(),pending:{npc:7,resource:28,mode:0,status:'pending',request_id:id,closed}}},
  settle(index,status='received'){const s=h.settlers[index];check(s&&!s.done,'one settlement');s.done=true;
   if(status==='error')s.reject(Error('synthetic unknown transport error'));
   else if(status==='rejected')s.reject(Object.assign(Error('synthetic rejected'),{serverRejected:true}));
   else s.resolve({status});},
  post(index){return h.requests.filter(r=>r.method==='POST')[index]},
  done(name){h.checks.push({name,passed:true,synthetic:true})},
  count(){return h.requests.filter(r=>r.method==='POST').length}
 };
 live.post=(path,body)=>{
  check(['/api/pets/revive/open','/api/pets/revive/close'].includes(path),'unexpected mock POST');
  check(Object.keys(body).sort().join(',')===(path.endsWith('/open')?'epoch,expected_resource,npc_key,request_id':'epoch,request_id'),'strict mock body');
  h.requests.push({method:'POST',path,body:clone(body),synthetic:true,actual_network:false});
  return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}));
 };
 live.get=async path=>{check(path==='/api/state','unexpected mock GET');h.requests.push({method:'GET',path,synthetic:true,actual_network:false});return clone(h.refreshState)};
 window.EventSource=class {
  constructor(path){check(path==='/api/events','unexpected mock EventSource');h.refreshes++;h.streams.push(this);queueMicrotask(async()=>{try{await this.onopen();worldPreview.setPaused(true);ui.paint();h.refreshComplete=true}catch(e){h.refreshError=true}})}
  close(){this.closed=true}
 };
 return {production_instances:true,normal_index:true,transport:'IN_MEMORY_ONLY',synthetic:true,actual_game_server:false};
}"""


def service_projection():
    spec=importlib.util.spec_from_file_location('t232_codec',ROOT/'gateway/pet_revive.py')
    codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec)
    body=bytes.fromhex('9c07007d')
    projection=codec.parse_revive_service(body)
    assert projection == {'npc':7,'mode':0,'tax_ratio_raw':125}
    return dict(synthetic=True,wire_hex=body.hex(),projection=projection,actual_game_packet=False)


def scenarios(page,out,report):
    def evaluate(js):return page.evaluate(js)
    def check(js):evaluate('()=>{const h=__t232;h.check('+js+",'browser scenario assertion')}")
    def seed(epoch=232):page.evaluate('(e)=>__t232.seed(e)',epoch)
    def choose(key='5:7'):
        page.locator('#pet-revive-list').select_option(key)
        assert page.locator('#pet-revive-open').is_enabled()
    def click():page.locator('#pet-revive-open').click()
    def settled():page.wait_for_function('!petReviveUI.flight && !petReviveUI.closeFlight')
    def capture(name):
        target=page.locator('#t232-offline')
        assert target.locator('#t232-banner').is_visible()
        filename=name+'.png';target.screenshot(path=str(out/filename))
        assert (out/filename).stat().st_size<4*1024*1024
        report['screenshots'].append(filename)
    def done(name):page.evaluate('(name)=>__t232.done(name)',name)

    check("!h.live.ready && document.getElementById('pet-revive-open').disabled && h.count()===0")
    capture('01-offline-disabled');seed()
    check("JSON.stringify([...document.getElementById('pet-revive-list').options].map(o=>o.value))===JSON.stringify(['','5:5','5:6','5:7'])")
    for key in ('5:5','5:6','5:7'):choose(key)
    check('h.count()===0');capture('02-synthetic-candidates')
    done('normal index; 16/17/28 selectable, conflicting 1348/1420 absent, selection sends nothing')
    evaluate('()=>{__t232.assetsBefore=JSON.stringify([petReviveUI.world.player,petReviveUI.world.pets,petReviveUI.world.inventory])}')
    page.locator('#pet-revive-open').click(click_count=2,delay=30)
    check("h.count()===1 && h.post(0).body.npc_key==='5:7' && h.post(0).body.expected_resource===28 && h.ui.busy")
    evaluate("async()=>{const h=__t232;await h.emit(h.pending(h.post(0).body.request_id));h.settle(0,'received')}");settled()
    check("document.getElementById('pet-revive-window').hidden && h.ui.busy")
    capture('03-synthetic-pending')
    evaluate('()=>{const h=__t232;return h.emit(h.service(h.post(0).body.request_id))}')
    check("!document.getElementById('pet-revive-window').hidden && document.getElementById('pet-revive-tax').textContent==='服务费率：125%（100% 为基础费用）'")
    capture('04-synthetic-4b-tax')
    page.locator('#pet-revive-close').click()
    check("document.getElementById('pet-revive-window').hidden && h.count()===2 && h.post(1).path==='/api/pets/revive/close' && h.post(1).body.request_id===h.post(0).body.request_id")
    evaluate("async()=>{await __t232.emit(__t232.empty());__t232.settle(1,'closed')}");settled()
    check('JSON.stringify([h.ui.world.player,h.ui.world.pets,h.ui.world.inventory])===h.assetsBefore')
    capture('05-synthetic-closed');done('double click one open POST; HTTP alone cannot show tax; codec 4B projection displays 125%; close preserves assets')

    seed();choose();click()
    evaluate('()=>__t232.emit(__t232.pending(__t232.post(2).body.request_id))')
    page.locator('#pet-revive-close').click()
    evaluate('()=>__t232.emit(__t232.pending(__t232.post(2).body.request_id,true))')
    check("h.ui.busy && document.getElementById('pet-revive-open').disabled")
    evaluate("async()=>{const h=__t232;await h.emit(h.service(h.post(2).body.request_id));h.settle(2);h.settle(3,'closed')}");settled()
    check("document.getElementById('pet-revive-window').hidden && h.count()===4 && document.getElementById('pet-revive-status').textContent==='窗口已关闭；先前查询已结束。'")
    capture('06-synthetic-pending-close-late');done('pending close remains locked until reply; synthetic late reply stays hidden with closed/completed status')

    seed();choose();click()
    evaluate("async()=>{const h=__t232;await h.emit(h.service(h.post(4).body.request_id));h.settle(4,'error')}");settled()
    check("!document.getElementById('pet-revive-window').hidden && h.refreshes===0")
    done('current service SSE outranks late HTTP error')

    seed();choose();click()
    evaluate("()=>{const h=__t232;h.refreshState=h.state();h.refreshState.pet_revive_service={...h.empty(),uncertain:true};h.settle(5,'error')}")
    page.wait_for_function('__t232.refreshComplete && !petReviveUI.flight')
    check("h.count()===6 && h.refreshes===1 && h.requests.filter(r=>r.method==='GET').length===1 && h.ui.busy && document.getElementById('pet-revive-open').disabled && !h.refreshError")
    capture('07-synthetic-unknown-get-only');done('unknown HTTP triggers one state GET through production refresh and no repeat POST')

    seed();choose();click();evaluate('()=>{__t232.oldStream=__t232.live.generation}')
    evaluate("()=>__t232.seed(233,__t232.service('new-epoch',130))")
    evaluate("async()=>{const h=__t232;await h.emit({...h.empty(),uncertain:true},232);await h.emit(h.service('old-stream',99),233,h.oldStream);h.settle(6,'error')}");settled()
    check("h.ui.flow.service.request_id==='new-epoch' && h.ui.flow.service.tax_ratio_raw===130 && h.refreshes===1 && h.count()===7")
    capture('08-synthetic-epoch-isolation');done('old epoch HTTP and old epoch/stream SSE cannot change replacement service')

    seed(234);choose();click()
    evaluate("async()=>{const h=__t232;h.refreshComplete=false;h.refreshState=h.state(234);h.live.refresh()}")
    page.wait_for_function('__t232.refreshComplete && __t232.live.ready')
    check("h.ui.flight && document.getElementById('pet-revive-list').disabled && document.getElementById('pet-revive-open').disabled")
    evaluate('()=>petReviveUI.open()');check('h.count()===8')
    capture('09-synthetic-same-epoch-flight-lock')
    evaluate("()=>{__t232.refreshComplete=false;__t232.settle(7,'pending')}")
    page.wait_for_function('__t232.refreshComplete && !petReviveUI.flight && __t232.live.ready')
    check("h.refreshes===3 && h.count()===8 && h.requests.filter(r=>r.method==='GET').length===3")
    done('same epoch production refresh retains in-flight HTTP lock and performs final GET without resend')

    evaluate("()=>__t232.seed(235,__t232.service('old-close'))")
    page.locator('#pet-revive-close').click()
    evaluate("async()=>{const h=__t232;await h.emit(h.service('replacement',140));h.settle(8,'rejected')}");settled()
    check("h.ui.flow.service.request_id==='replacement' && !document.getElementById('pet-revive-window').hidden")
    done('late close rejection cannot reopen or hide replacement service')

    # Exercise actual shared component flags and world state, then restore each.
    locks=[("w.skill_operation={request_id:'synthetic-lock',status:'pending'}","delete w.skill_operation"),
           ("w.shop_operation={request_id:'synthetic-lock',status:'pending'}","delete w.shop_operation"),
           ("w.inventory_operation={request_id:'synthetic-lock',status:'conflict'}","delete w.inventory_operation"),
           ("w.pet_operation={status:'pending'}","delete w.pet_operation"),
           ("h.live.pending.add(0)","h.live.pending.clear()"),
           ("w.combat.target='3:1'","w.combat.target=null"),
           ("w.pickup_pending={'0':true}","w.pickup_pending={}"),
           ("shopUI.flow.pending={}","shopUI.flow.pending=null"),
           ("shopUI.flow.uncertain=true","shopUI.flow.uncertain=false"),
           ("shopUI.openFlight={}","shopUI.openFlight=null"),
           ("shopUI.buyFlight={}","shopUI.buyFlight=null"),
           ("shopUI.buyUncertain=true","shopUI.buyUncertain=false"),
           ("npcUI.flow.pending={}","npcUI.flow.pending=null"),
           ("npcUI.flow.uncertain=true","npcUI.flow.uncertain=false")]
    seed(236);choose()
    for start,stop in locks:
        evaluate('async()=>{const h=__t232,w=h.ui.world;h.currentLock='+json.dumps(start)+';'+start+";h.ui.paint();h.check(document.getElementById('pet-revive-open').disabled,'external lock');await h.ui.open();h.check(h.count()===9,'lock no POST');"+stop+';h.ui.paint()}')
    check("!document.getElementById('pet-revive-open').disabled")
    done('14 external operation locks reject open without any POST')
    seed(237)
    evaluate("async()=>{const h=__t232,s=h.state(237);s.pet_revive_capabilities={};await h.snapshot(s);h.check(document.getElementById('pet-revive-list').options.length===1,'capability absent')}")
    evaluate("async()=>{const h=__t232,s=h.state(237);s.world.map='130';await h.snapshot(s);h.check(document.getElementById('pet-revive-list').options.length===1,'wrong map')}")
    for tax in (-1,256,'100',True):
        page.evaluate('async tax=>{const h=__t232;await h.seed(237);await h.emit(h.service("bad-tax",tax));h.check(document.getElementById("pet-revive-window").hidden&&h.ui.busy,"invalid tax")}',tax)
    capture('10-synthetic-invalid-tax');done('missing capabilities, wrong map and malformed tax fail closed')
    report['synthetic_results']=evaluate("()=>({checks:__t232.checks,requests:__t232.requests,events:__t232.events,refreshes:__t232.refreshes,forbidden_transports:__t232Forbidden,all_mock_posts_settled:__t232.settlers.every(s=>s.done),synthetic:true,actual_game_server:false})")
    assert len(report['synthetic_results']['checks'])==10
    assert report['synthetic_results']['all_mock_posts_settled']
    assert report['synthetic_results']['forbidden_transports']==[]
    assert all(r['path'] in ('/api/pets/revive/open','/api/pets/revive/close','/api/state') for r in report['synthetic_results']['requests'])


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True)
    args=parser.parse_args(argv)
    try:out=fresh_output(args.output)
    except ValueError:parser.error('--output must be fresh var/t232-pet-revive-browser-*')
    out.mkdir(parents=True)
    report=dict(tool='T232',status='running',synthetic=True,actual_game_server=False,
                actual_browser=False,started_utc=datetime.now(timezone.utc).isoformat(),
                screenshots=[],static_requests=[],blocked_requests=[],websockets=0,
                page_errors=[],console_errors=0,response_errors=0,
                cleanup=dict(browser_closed=False,server_closed=False),limits=[
                    'Only UI synthetic acceptance; no real API, game packets, owner evidence or SQL.',
                    'SSE payloads and HTTP receipts are fabricated in memory; production reducers run unchanged.',
                    'Screenshot wrapper relocates the actual revive panel; not a full-page layout audit.',
                    'Page route guards do not audit all operating-system network traffic.'])
    server=thread=browser=pw=page=None;stage='preflight';started=time.monotonic()
    web=(ROOT/'web').resolve()
    try:
        report['environment']={'os':platform.platform(),'python':platform.python_version(),'chrome_executable':CHROME,'assigned_baseline':'378ff24 (assignment; no Git command)'}
        report['synthetic_4b_fixture']=service_projection()
        report['source_sha256_start']=hashes()
        allowed={'/'+str(p.relative_to(web)) for p in _guard.static_files()}|{'/'}
        report['static_whitelist_sha256']=hashlib.sha256('\n'.join(sorted(allowed)).encode()).hexdigest()
        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_GET(self):
                if request_kind('GET',origin+self.path,origin,allowed)!='static' or not Path(self.translate_path(self.path)).resolve().is_relative_to(web):
                    report['blocked_requests'].append({'layer':'server','method':'GET'});self.send_error(403);return
                super().do_GET()
            def do_POST(self):
                report['blocked_requests'].append({'layer':'server','method':self.command});self.send_error(403)
            do_HEAD=do_PUT=do_DELETE=do_OPTIONS=do_PATCH=do_CONNECT=do_POST
        stage='static_server'
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(web)))
        if server.server_port==18800:raise ValueError('Gateway port forbidden')
        origin=f'http://127.0.0.1:{server.server_port}';report['static_origin']=origin
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        from playwright.sync_api import sync_playwright
        pw=sync_playwright().start();stage='launch_chrome'
        browser=pw.chromium.launch(executable_path=CHROME,headless=True,args=['--disable-background-networking','--disable-component-update','--no-first-run'])
        report.update(actual_browser=True,browser_version=browser.version)
        context=browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        def route(r):
            method,url=r.request.method,r.request.url
            if len(report['static_requests'])<MAX_REQUESTS and time.monotonic()-started<MAX_SECONDS and request_kind(method,url,origin,allowed)=='static':
                report['static_requests'].append(urlsplit(url).path);r.continue_()
            else:
                report['blocked_requests'].append({'layer':'browser','method':method,'api':urlsplit(url).path.startswith('/api')});r.abort()
        def block_ws(ws):report['websockets']+=1;ws.close()
        context.route('**/*',route);context.route_web_socket('**/*',block_ws)
        context.add_init_script(GUARD_JS)
        page=context.new_page();page.set_default_timeout(15000)
        page.on('pageerror',lambda e:report['page_errors'].append(type(e).__name__))
        page.on('console',lambda m:report.update(console_errors=report['console_errors']+1) if m.type=='error' else None)
        page.on('response',lambda r:report.update(response_errors=report['response_errors']+1) if r.status>=400 else None)
        stage='normal_index';page.goto(origin+'/',wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.petReviveUI && !!window.gameplay')
        page.evaluate('worldPreview.setPaused(true)')
        report['normal_script_paths']=page.evaluate('Array.from(document.scripts,s=>new URL(s.src).pathname)')
        assert '/pet-revive-ui.js' in report['normal_script_paths'] and '/world-player.js' in report['normal_script_paths']
        assert all(path in report['static_requests'] for path in report['normal_script_paths'])
        report['setup']=page.evaluate(SETUP_JS,{'tax':report['synthetic_4b_fixture']['projection']['tax_ratio_raw']})
        stage='synthetic_ui_scenarios';scenarios(page,out,report)
        report['cache_sha256']={path:sha(web/path.lstrip('/')) for path in sorted(set(report['static_requests'])) if path!='/' and (web/path.lstrip('/')).is_file()}
        stage='final_checks'
        assert not any(report[k] for k in ('blocked_requests','websockets','page_errors','console_errors','response_errors'))
        assert time.monotonic()-started<MAX_SECONDS
        report['status']='passed'
    except BaseException as error:
        report.update(status='failed',failed_stage=stage,error_type=type(error).__name__,error_message=str(error)[:2000],error_frames=[dict(file=Path(f.filename).name,line=f.lineno) for f in traceback.extract_tb(error.__traceback__)])
    finally:
        if page and 'synthetic_results' not in report:
            try:report['synthetic_results']=page.evaluate("()=>window.__t232?({checks:__t232.checks,requests:__t232.requests,events:__t232.events,refreshes:__t232.refreshes,forbidden_transports:__t232Forbidden,synthetic:true,actual_game_server:false}):({forbidden_transports:window.__t232Forbidden||[]})")
            except Exception:report['synthetic_results_unavailable']=True
        if browser:
            try:browser.close();report['cleanup']['browser_closed']=not browser.is_connected()
            except Exception:report.update(status='failed',failed_stage='browser_cleanup')
        if pw:
            try:pw.stop()
            except Exception:report.update(status='failed',failed_stage='playwright_cleanup')
        if server:
            if thread:server.shutdown()
            server.server_close()
            if thread:thread.join(timeout=5)
            report['cleanup']['server_closed']=thread is None or not thread.is_alive()
        try:report['source_sha256_end']=hashes()
        except Exception:report['source_sha256_end']=None
        report['source_hashes_stable']=report.get('source_sha256_start')==report['source_sha256_end']
        if not report['source_hashes_stable']:report.update(status='failed',failed_stage='source_stability')
        if report['status']=='passed' and not all(report['cleanup'].values()):report.update(status='failed',failed_stage='cleanup')
        report['screenshot_sha256']={name:sha(out/name) for name in report['screenshots']}
        report['finished_utc']=datetime.now(timezone.utc).isoformat()
        encoded=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
        if len(encoded.encode())>2*1024*1024:encoded=json.dumps(dict(status='failed',failed_stage='report_budget',cleanup=report['cleanup']))+'\n';report['status']='failed'
        (out/'report.json').write_text(encoded)
    print(json.dumps({k:report.get(k) for k in ('status','failed_stage','source_hashes_stable','cleanup')}))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
