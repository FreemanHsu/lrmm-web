"""T342 actual Chrome + normal page + synthetic revival quotes/events only.

Run with LRMM_WEB_ROOT pointing to a read-only populated web cache. The only
HTTP server is an isolated random loopback static server; all API transport is
replaced in memory and independently blocked at the browser/server boundaries.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import http.server
import json
import os
from pathlib import Path
import threading
import time
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
GUARD = """(()=>{
 window.__t342Forbidden=[];
 const deny=kind=>{__t342Forbidden.push(kind);throw Error('T342 forbidden '+kind)};
 window.fetch=()=>deny('fetch');
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 window.EventSource=class{constructor(){deny('unconfigured EventSource')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
})()"""
SETUP = """()=>{
 const live=worldPreview.live,ui=petReviveUI,clone=x=>structuredClone(x);
 const check=(ok,label)=>{if(!ok)throw Error('T342 '+label)};
 check(live instanceof LiveConnection&&ui instanceof PetReviveUI,'production instances');
 const banner=document.createElement('p');banner.id='t342-banner';banner.style='background:#8b1616;color:white;padding:12px;font-weight:bold';
 banner.textContent='OFFLINE / SYNTHETIC · 合成报价与事件验收 · NO ACTUAL GAME';
 document.getElementById('pet-revive-panel').prepend(banner);
 const h=window.__t342={live,ui,posts:[],events:[],settlers:[],reads:0,refreshes:0,eventId:0,checks:[],check,
  state(epoch=342,mode='quoted',history=null){
   const cell=[...worldPreview.data.spawn],map=worldPreview.data.map;
   return {epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
    latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now()}],
    world:{map,map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,profile:MapCollision.PROFILE,map_sha256:worldPreview.data.region_metadata.source_sha256['map/'+map+'.xmp'],width:256,height:256,flags_b64:worldPreview.data.flags_b64,metadata_b64:worldPreview.data.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE},clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},player:{entity_id:9,name:'SYNTHETIC T342',type:0,color:8569,level:1,hp:16,max_hp:16,mp:0,max_mp:0,gold:mode==='poor'?0:5000,appearance:0},
     pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[],skill_points:0,pet_roster_revision:1,
     pets:{'1:1':{storage:1,slot:1,generation:7,variant:1,stats_current:true,equipment_slots:0,level:16,resource:208,name:'合成测试宠物',hp:136,max_hp:136,status:1,projection_revision:0,origin:{synthetic:true,record_hex:'00'.repeat(120),raw_hash:'synthetic'}}},
     inventory:{pocket:{},equipment:{}},entities:{'5:7':{key:'5:7',id:7,kind:5,resource:28,cell,target:cell,budget:0,deadline:0}},drops:{},pickup_pending:{},combat:{target:null}},
    pet_revive_capabilities:{28:{open:true,map,name:'合成复活服务'}},
    pet_revive_service:{service:{service:'pet_revive',npc:7,resource:28,mode:0,tax_ratio_raw:125,request_id:'synthetic-service-'+epoch,revision:1},pending:null,uncertain:false,
     ...(mode==='unquoted'?{}:{quotes:[{pocket_slot:1,source_generation:7,level:16,fee:1024,price_profile:'synthetic-offline-only',affordable:mode!=='poor'}]})},
    pet_revive_operation:history};
  },
  async seed(epoch,mode='quoted',history=null){live.close();await live.sync(h.state(epoch,mode,history),live.generation);worldPreview.setPaused(true);check(ui.world===worldPreview.liveWorld,'normal hydration')},
  receipt(index,status='pending'){const b=h.posts[index].body,s=b.expected_service;return {kind:'pet_revive',epoch:b.epoch,request_id:b.request_id,pocket_slot:b.pocket_slot,source_generation:b.expected_source.generation,npc:s.npc,resource:s.resource,tax_ratio_raw:s.tax_ratio_raw,service_request_id:s.request_id,service_revision:s.revision,fee:b.expected_fee,gold_before:b.expected_gold,status}},
  async emit(operation,epoch=live.epoch,stream=live.generation){const e={type:'pet_revive_operation',id:++h.eventId,epoch,operation:clone(operation)};h.events.push({...e,stream,synthetic:true});await live.event(e,stream)},
  settle(index,result='pending'){const s=h.settlers[index];check(s&&!s.done,'one HTTP settlement');s.done=true;result==='error'?s.reject(Error('synthetic late HTTP error')):s.resolve(h.receipt(index,result))},
  done(name){h.checks.push({name,passed:true,synthetic:true})}
 };
 live.post=(path,body)=>{check(path==='/api/pets/revive/one','only expected mock POST');h.posts.push({path,body:clone(body),synthetic:true,actual_network:false});return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}))};
 live.get=async path=>{check(path==='/api/state','only mock state read');h.reads++;return clone(h.refreshState)};
 window.EventSource=class{constructor(path){check(path==='/api/events','mock events only');h.refreshes++;queueMicrotask(async()=>{try{await this.onopen();h.refreshed=true}catch(e){h.refreshError=String(e)}})}close(){this.closed=true}};
 return {normal_index:true,production_ui:true,production_live_connection:true,production_dispatcher:true,transport:'in_memory_only',synthetic:true};
}"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scenarios(page, out, report):
    def seed(epoch, mode='quoted', history=None):
        page.evaluate('([e,m,h])=>__t342.seed(e,m,h)', [epoch, mode, history])

    def check(expression):
        page.evaluate('()=>__t342.check(' + expression + ",'scenario assertion')")

    def done(name):
        page.evaluate('(name)=>__t342.done(name)', name)

    def choose():
        page.locator('#pet-revive-source').select_option('1')
        assert page.locator('#pet-revive-confirm').is_enabled()

    def capture(name):
        assert page.locator('#t342-banner').is_visible()
        page.locator('#pet-revive-panel').scroll_into_view_if_needed()
        page.screenshot(path=str(out / name))
        report['screenshots'].append(name)

    seed(342, 'unquoted')
    page.locator('#play-tools [data-panel-target="system-panel"]').click()
    page.locator('#service-actions [data-panel-target="pet-revive-panel"]').click()
    assert page.locator('#pet-revive-panel').is_visible()
    assert page.locator('#pet-revive-panel[data-front]').is_visible()
    assert page.locator('#pet-revive-window').is_visible()
    assert page.locator('#pet-revive-source').is_disabled()
    assert page.locator('#pet-revive-confirm').is_disabled()
    assert '无可支付报价' in page.locator('#pet-revive-payment-status').inner_text()
    check('__t342.posts.length===0')
    done('unquoted service remains visible, payment unavailable with zero POST')
    seed(343, 'poor')
    assert page.locator('#pet-revive-source').is_disabled()
    assert page.locator('#pet-revive-confirm').is_disabled()
    assert '余额不足' in page.locator('#pet-revive-source option[value="1"]').inner_text()
    check('__t342.posts.length===0')
    done('insufficient balance explicitly disables source and confirmation')
    assert '当前金币：0 GP' in page.locator('#pet-revive-balance').inner_text()
    assert page.locator('#pet-revive-costs li').count() == 1
    assert '费用 1024 GP · 余额不足' in page.locator('#pet-revive-costs li').inner_text()
    assert page.locator('#pet-revive-costs').is_visible()
    capture('00-insufficient-balance-cost.png')
    done('cost and current balance remain visible outside the disabled selector')

    seed(344)
    choose()
    assert '1024 GP' in page.locator('#pet-revive-preview').inner_text()
    assert '5000 GP' in page.locator('#pet-revive-preview').inner_text()
    capture('01-desktop-preview.png')
    page.locator('#pet-revive-cancel').click()
    check('__t342.posts.length===0 && __t342.ui.choice===null')
    done('actual source select and cancel preview issue zero POST')
    choose()
    page.evaluate('()=>{__t342.assetsBefore=JSON.stringify(petReviveUI.world.pets);__t342.sourceBefore=structuredClone(petReviveUI.world.pets["1:1"])}')
    page.locator('#pet-revive-confirm').click(click_count=2, delay=30)
    page.wait_for_function('__t342.posts.length===1')
    assert page.locator('#pet-revive-confirm').is_disabled()
    assert page.locator('#pet-revive-cancel').is_disabled()
    check('JSON.stringify(Object.keys(__t342.posts[0].body).sort())===JSON.stringify(["epoch","expected_fee","expected_gold","expected_service","expected_source","pocket_slot","request_id"])')
    check('JSON.stringify(__t342.posts[0].body.expected_source)===JSON.stringify(__t342.sourceBefore) && __t342.posts[0].body.expected_fee===1024 && __t342.posts[0].body.expected_gold===5000')
    check('inventoryTransferUI.locked() && shopUI.locked() && petUI.gate()!==""')
    page.evaluate('()=>__t342.emit(__t342.receipt(0))')
    assert '等待服务器完整确认' in page.locator('#pet-revive-payment-status').inner_text()
    check('__t342.ui.operation.status==="pending" && __t342.posts.length===1 && JSON.stringify(__t342.ui.world.pets)===__t342.assetsBefore')
    done('actual double click produces one strict POST and shared asset lock, no local asset mutation')
    page.evaluate('async()=>{await __t342.emit(__t342.receipt(0,"confirmed"));__t342.settle(0,"pending")}')
    page.wait_for_function('!petReviveUI.busy')
    check('__t342.ui.operation.status==="confirmed" && __t342.posts.length===1 && __t342.refreshes===0')
    capture('02-desktop-confirmed.png')
    done('production SSE dispatcher terminal outranks late pending HTTP receipt')

    seed(345)
    choose()
    page.locator('#pet-revive-confirm').click()
    page.wait_for_function('__t342.posts.length===2')
    page.evaluate('async()=>{await __t342.emit(__t342.receipt(1,"confirmed"));__t342.settle(1,"error")}')
    page.wait_for_function('!petReviveUI.busy')
    check('__t342.ui.operation.status==="confirmed" && __t342.refreshes===0')
    done('confirmed SSE outranks a late HTTP transport error without refresh or resend')

    seed(346)
    choose()
    page.locator('#pet-revive-confirm').click()
    page.wait_for_function('__t342.posts.length===3')
    old_stream=page.evaluate('worldPreview.live.generation')
    seed(347)
    page.evaluate('async(oldStream)=>{const h=__t342;h.settle(2,"error");await h.emit(h.receipt(2,"confirmed"),346);await h.emit({...h.receipt(2,"confirmed"),epoch:347},347,oldStream)}', old_stream)
    check('__t342.ui.operation===null && !__t342.ui.busy && __t342.live.epoch===347 && __t342.refreshes===0 && __t342.posts.length===3')
    done('old epoch HTTP/SSE and old stream SSE cannot alter the replacement world')

    history=page.evaluate('()=>({...__t342.receipt(2,"unconfirmed"),prior_session:true})')
    seed(348, history=history)
    assert '上次操作记录' in page.locator('#pet-revive-payment-status').inner_text()
    check('__t342.ui.operation===null && !__t342.ui.busy')
    choose()
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), 'Narrow page overflow'
    assert page.locator('#pet-revive-panel').bounding_box()['width']<=390
    capture('03-narrow-history-preview.png')
    page.locator('#pet-revive-confirm').click()
    page.wait_for_function('__t342.posts.length===4')
    page.evaluate('async()=>{const h=__t342,s=h.state(348,"quoted",{...h.receipt(2,"unconfirmed"),prior_session:true});h.live.close();await h.live.sync(s,h.live.generation);worldPreview.setPaused(true)}')
    check('__t342.ui.operation===null && __t342.ui.busy && __t342.ui.paymentRequest.request_id===__t342.posts[3].body.request_id')
    page.evaluate('async()=>{await __t342.emit(__t342.receipt(3,"confirmed"));__t342.settle(3,"error")}')
    page.wait_for_function('!petReviveUI.busy')
    check('__t342.posts.length===4 && __t342.ui.operation.status==="confirmed" && __t342.refreshes===0')
    capture('04-narrow-confirmed.png')
    done('prior-session history is read-only, permits new selection and cannot ACK same-epoch flight')

    seed(349)
    choose()
    page.locator('#pet-revive-confirm').click()
    page.wait_for_function('__t342.posts.length===5')
    page.evaluate('()=>{const h=__t342;h.refreshState=h.state(349);h.refreshState.pet_revive_operation=h.receipt(4,"unconfirmed");h.settle(4,"error")}')
    page.wait_for_function('__t342.refreshed')
    check('__t342.refreshes===1 && __t342.reads===1 && __t342.posts.length===5 && __t342.ui.operation.status==="unconfirmed" && __t342.ui.busy && !__t342.refreshError')
    assert page.locator('#pet-revive-confirm').is_disabled()
    capture('05-narrow-unconfirmed.png')
    done('unknown transport restores authoritative synthetic receipt using one read and never repeats POST')
    seed(350)
    choose()
    page.locator('#pet-revive-confirm').click()
    page.wait_for_function('__t342.posts.length===6')
    page.evaluate('async()=>{await __t342.emit(__t342.receipt(5));__t342.settle(5,"pending")}')
    page.wait_for_function('!petReviveUI.paymentFlight')
    check('__t342.ui.paymentRequest!==null && __t342.ui.operation.status==="pending"')
    page.evaluate('''async()=>{const h=__t342,s=h.state(350),a=h.receipt(5,"confirmed");
      const b={...a,request_id:'synthetic-other-tab-b',pocket_slot:2,source_generation:8,gold_before:3976,status:'pending'};
      s.world.pets['1:2']={...s.world.pets['1:1'],slot:2,generation:8,name:'合成另一只宠物'};
      s.world.pets['1:1'].variant=0;s.world.player.gold=3976;
      s.pet_revive_operations=[a,b];s.pet_revive_operation=b;
      h.recoverySnapshot={synthetic:true,epoch:s.epoch,pet_revive_operations:structuredClone(s.pet_revive_operations),pet_revive_operation:structuredClone(b)};
      h.otherReceipt=b;h.live.close();await h.live.sync(s,h.live.generation);worldPreview.setPaused(true)}''')
    check('__t342.ui.paymentRequest===null && __t342.ui.paymentFlight===null && __t342.ui.operation.request_id==="synthetic-other-tab-b" && __t342.ui.operation.status==="pending" && __t342.ui.busy && __t342.posts.length===6')
    capture('06-narrow-other-tab-pending.png')
    page.evaluate('async()=>__t342.emit({...__t342.otherReceipt,status:"confirmed"})')
    page.wait_for_function('!petReviveUI.busy')
    check('__t342.ui.operation.request_id==="synthetic-other-tab-b" && __t342.ui.operation.status==="confirmed" && __t342.posts.length===6 && __t342.refreshes===1')
    capture('07-narrow-other-tab-confirmed.png')
    done('missed A terminal recovered by exact receipt list before showing B pending and B confirmed; no repeat POST')
    report['synthetic_results']=page.evaluate('()=>({checks:__t342.checks,posts:__t342.posts,events:__t342.events,reads:__t342.reads,refreshes:__t342.refreshes,all_http_settled:__t342.settlers.every(s=>s.done),recovery_snapshot:__t342.recoverySnapshot,forbidden:__t342Forbidden})')
    assert len(report['synthetic_results']['checks'])==11
    assert report['synthetic_results']['all_http_settled']
    assert not report['synthetic_results']['forbidden']


def main(argv=None, *, setup=SETUP, scenario=scenarios,
         output_prefix='t342-pet-revive-browser-', evidence_sources=()):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, help='Fresh var/t342-pet-revive-browser-* directory')
    args=parser.parse_args(argv)
    out=(ROOT/args.output).resolve()
    if out.parent!=ROOT/'var' or not out.name.startswith(output_prefix) or out.exists():
        parser.error(f'output must be a fresh var/{output_prefix}* directory')
    web=Path(os.environ.get('LRMM_WEB_ROOT',str(ROOT/'web'))).resolve()
    if not (web/'index.html').is_file():parser.error('LRMM_WEB_ROOT must contain normal web/index.html')
    out.mkdir(parents=True)
    report={'status':'running','synthetic':True,'actual_game_server':False,'actual_browser':False,
            'started_utc':datetime.now(timezone.utc).isoformat(),'web_root':str(web),
            'screenshots':[],'static_requests':[],'blocked_requests':[],'errors':[],
            'source_sha256':{str(p.resolve()):sha(p) for p in (Path(__file__), *map(Path,evidence_sources))},'cleanup':{},
            'boundaries':['Synthetic quotes/snapshots/SSE/HTTP only; no real payment, packets, funds or persistence evidence.',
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
        target=(web/(path.lstrip('/') or 'index.html')).resolve()
        return target if target.is_relative_to(web) and target.is_file() else None

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self,*a,**kw):super().__init__(*a,directory=str(web),**kw)
        def log_message(self,*a):pass
        def do_GET(self):
            target=static_path('GET',origin+self.path)
            if not target:
                report['blocked_requests'].append({'layer':'server','path':self.path});self.send_error(403);return
            report['source_sha256'].setdefault(str(target),sha(target))
            super().do_GET()
        def do_POST(self):
            report['blocked_requests'].append({'layer':'server','method':self.command});self.send_error(403)
        do_HEAD=do_PUT=do_PATCH=do_DELETE=do_OPTIONS=do_CONNECT=do_POST

    try:
        # The map scripts load in a burst. Match the shared offline page harness.
        class StaticServer(http.server.ThreadingHTTPServer):
            request_queue_size = 128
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
        page.goto(origin+'/',wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.petReviveUI')
        report['setup']=page.evaluate(setup)
        scenario(page,out,report)
        assert not report['errors'] and not report['blocked_requests'], report['errors']+report['blocked_requests']
        assert time.monotonic()-started<180
        browser.close();report['cleanup']['browser_closed']=not browser.is_connected();browser=None
        report['status']='passed'
    except Exception as e:
        report.update(status='failed',failure_type=type(e).__name__,failure=str(e))
        if browser:
            try:
                page.screenshot(path=str(out/'failure.png'));report['screenshots'].append('failure.png')
                report['synthetic_results']=page.evaluate('()=>window.__t342?({checks:__t342.checks,posts:__t342.posts,events:__t342.events,forbidden:__t342Forbidden}):null')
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
