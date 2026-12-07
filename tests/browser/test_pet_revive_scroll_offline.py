"""T353 actual Chrome + normal page + synthetic revive scroll events only.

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
 window.__t353Forbidden=[];
 const deny=kind=>{__t353Forbidden.push(kind);throw Error('T353 forbidden '+kind)};
 window.fetch=()=>deny('fetch');
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 window.EventSource=class{constructor(){deny('unconfigured EventSource')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
})()"""
SETUP = """()=>{
 const live=worldPreview.live,ui=petReviveScrollUI,clone=x=>structuredClone(x);
 const check=(ok,label)=>{if(!ok)throw Error('T353 '+label)};
 check(live instanceof LiveConnection&&ui instanceof PetReviveScrollUI,'production instances');
 const banner=document.createElement('p');banner.id='t353-banner';banner.style='background:#8b1616;color:white;padding:12px;font-weight:bold';
 banner.textContent='OFFLINE / SYNTHETIC · 合成卷轴与事件 · NO ACTUAL GAME';
 document.getElementById('pet-revive-scroll-panel').prepend(banner);
 const h=window.__t353={live,ui,posts:[],npcPosts:[],events:[],settlers:[],reads:0,refreshes:0,eventId:0,checks:[],check,
  state(epoch=353){
   const cell=[...worldPreview.data.spawn],map=worldPreview.data.map;
   return {epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
    latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now()}],
    world:{map,map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,profile:MapCollision.PROFILE,map_sha256:worldPreview.data.region_metadata.source_sha256['map/'+map+'.xmp'],width:256,height:256,flags_b64:worldPreview.data.flags_b64,metadata_b64:worldPreview.data.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE},clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},player:{entity_id:9,name:'SYNTHETIC T353',type:0,color:8569,level:1,hp:16,max_hp:16,mp:0,max_mp:0,gold:0,appearance:0},
     pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[],skill_points:0,pet_roster_revision:1,
     pets:{'1:1':{storage:1,slot:1,generation:7,variant:1,stats_current:true,equipment_slots:0,level:16,resource:208,name:'合成卷轴目标宠物',hp:136,max_hp:136,mp:24,max_mp:24,status:1,projection_revision:0,origin:{synthetic:true,record_hex:'00'.repeat(120),raw_hash:'synthetic'}}},
     inventory:{pocket:{23:{slot:23,item:8115,count:10,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}},equipment:{}},entities:{},drops:{},pickup_pending:{},combat:{target:null}},
    pet_revive_scroll_operation:null,pet_revive_scroll_operations:[]};
  },
  async seed(epoch){live.close();await live.sync(h.state(epoch),live.generation);worldPreview.setPaused(true);check(ui.world===worldPreview.liveWorld,'normal hydration')},
  receipt(index,status='pending'){const b=h.posts[index].body;return {kind:'pet_revive_scroll',epoch:b.epoch,request_id:b.request_id,item_slot:b.item_slot,pocket_slot:b.pocket_slot,source_generation:b.expected_source.generation,item_count_before:b.expected_item.count,gold_before:b.expected_gold,status}},
  async event(e,stream=live.generation){e={...clone(e),id:++h.eventId,epoch:e.epoch??live.epoch};h.events.push({...e,stream,synthetic:true});await live.event(e,stream)},
  async emit(operation,epoch=live.epoch,stream=live.generation){await h.event({type:'pet_revive_scroll_operation',epoch,operation},stream)},
  settle(index,result='pending'){const s=h.settlers[index];check(s&&!s.done,'one HTTP settlement');s.done=true;result==='error'?s.reject(Error('synthetic late HTTP error')):s.resolve(h.receipt(index,result))},
  done(name){h.checks.push({name,passed:true,synthetic:true})}
 };
 live.post=(path,body)=>{if(path==='/api/npc/close'){h.npcPosts.push({path,body:clone(body),synthetic:true,actual_network:false});return new Promise(resolve=>h.npcCloseResolve=resolve)}check(path==='/api/pets/revive/scroll','only expected mock POST');h.posts.push({path,body:clone(body),synthetic:true,actual_network:false});return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}))};
 live.get=async path=>{check(path==='/api/state','only mock state read');h.reads++;return clone(h.refreshState)};
 window.EventSource=class{constructor(path){check(path==='/api/events','mock events only');h.refreshes++;queueMicrotask(async()=>{try{await this.onopen();h.refreshed=true}catch(e){h.refreshError=String(e)}})}close(){this.closed=true}};
 return {normal_index:true,production_ui:true,production_live_connection:true,production_dispatcher:true,transport:'in_memory_only',synthetic:true};
}"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scenarios(page, out, report):
    def check(expression):
        page.evaluate('()=>__t353.check(' + expression + ",'scenario assertion')")

    def done(name):
        page.evaluate('(name)=>__t353.done(name)', name)

    def seed(epoch):
        page.evaluate('(e)=>__t353.seed(e)', epoch)

    def choose():
        page.locator('#pet-revive-scroll-item').select_option('23')
        page.locator('#pet-revive-scroll-source').select_option('1')
        assert page.locator('#pet-revive-scroll-confirm').is_enabled()

    def capture(name):
        page.locator('#pet-revive-scroll-panel').scroll_into_view_if_needed()
        assert page.locator('#t353-banner').is_visible()
        page.screenshot(path=str(out / name))
        report['screenshots'].append(name)

    page.locator('[data-panel-target="pets-panel"]').click()
    seed(353)
    page.evaluate("""()=>__t353.event({type:'npc_session',state:{pending:null,uncertain:false,dialog:{npc:7,resource:28,revision:1,request_id:'synthetic-npc-close',text:'SYNTHETIC close timing',text_encoding_valid:true,options:[]}},result:{request_id:'synthetic-npc-close',status:'received'}})""")
    page.locator('#npc-close').click()
    check('npcUI.busy && __t353.npcPosts.length===1')
    page.evaluate("""()=>__t353.event({type:'npc_session',state:{pending:null,dialog:null,uncertain:false},result:{request_id:'synthetic-npc-close',status:'closed'}})""")
    if page.locator('#pets-panel').is_hidden():
        page.locator('[data-panel-target="pets-panel"]').click()
    assert page.locator('#pet-revive-scroll-item').is_disabled()
    page.evaluate('()=>__t353.npcCloseResolve({closed:true})')
    page.wait_for_function('!npcUI.busy')
    assert page.locator('#pet-revive-scroll-item').is_enabled()
    check('__t353.posts.length===0 && __t353.ui.gate()===""')
    done('NPC close SSE before late HTTP keeps lock until finally then enables scroll selector without extra event or paint')
    choose()
    text=page.locator('#pet-revive-scroll-preview').inner_text()
    assert '10 → 9' in text and '无需金币（当前 0 GP）' in text and '满HP' in text
    capture('01-desktop-preview.png')
    page.locator('#pet-revive-scroll-cancel').click()
    check('__t353.posts.length===0 && __t353.ui.choice===null')
    done('normal pets panel item and pet selection, full-HP zero-gold preview, cancellation has zero POST')

    choose()
    page.evaluate('()=>{__t353.before=structuredClone(__t353.ui.world)}')
    page.locator('#pet-revive-scroll-confirm').click(click_count=2, delay=30)
    page.wait_for_function('__t353.posts.length===1')
    check('JSON.stringify(Object.keys(__t353.posts[0].body).sort())===JSON.stringify(["epoch","expected_gold","expected_item","expected_source","item_slot","pocket_slot","request_id"])')
    check('JSON.stringify(__t353.posts[0].body.expected_item)===JSON.stringify(__t353.before.inventory.pocket[23]) && JSON.stringify(__t353.posts[0].body.expected_source)===JSON.stringify(__t353.before.pets["1:1"]) && __t353.posts[0].body.expected_gold===0')
    check('JSON.stringify(__t353.ui.world.pets)===JSON.stringify(__t353.before.pets) && JSON.stringify(__t353.ui.world.inventory)===JSON.stringify(__t353.before.inventory)')
    check('petReviveUI.busy && inventoryTransferUI.locked() && shopUI.locked() && petUI.gate()!==""')
    assert page.locator('#pet-revive-scroll-confirm').is_disabled()
    page.evaluate('()=>__t353.emit(__t353.receipt(0))')
    page.locator('[data-panel-close="pets-panel"]').click()
    assert page.locator('#pets-panel').is_hidden()
    check('__t353.ui.busy && __t353.posts.length===1')
    page.locator('[data-panel-target="pets-panel"]').click()
    done('double click sends one complete request, shared locks hold, fold never cancels pending operation')

    page.evaluate('''async()=>{const h=__t353,pets=structuredClone(h.ui.world.pets);pets['1:1']={...pets['1:1'],variant:0,status:0,projection_revision:1};
     await h.event({type:'owner_pets',revision:2,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
     h.check(h.ui.world.pets['1:1'].variant===0&&h.ui.operation.status==='pending','synthetic A4 projection alone not ACK');
     await h.event({type:'inventory_delta',slot:23,item:{...h.ui.world.inventory.pocket[23],count:9}});
     h.check(h.ui.world.inventory.pocket[23].count===9&&h.ui.operation.status==='pending'&&h.ui.world.player.gold===0,'synthetic 85 projection not ACK');
    }''')
    assert page.locator('#pet-revive-scroll-confirm').is_disabled()
    capture('02-desktop-assets-still-pending.png')
    done('actual production owner_pets and inventory_delta dispatcher applies synthetic A4/85 projections without inferring success')
    page.evaluate('async()=>{await __t353.emit(__t353.receipt(0,"confirmed"));__t353.settle(0,"pending")}')
    page.wait_for_function('!petReviveScrollUI.busy')
    check('__t353.ui.operation.status==="confirmed" && __t353.posts.length===1 && __t353.refreshes===0 && !petReviveUI.busy && !inventoryTransferUI.locked() && !shopUI.locked()')
    assert page.locator('#pet-summon-source option[value="1"]').count()==1
    capture('03-desktop-confirmed.png')
    done('exact authoritative receipt unlocks and enables revived pet selection; late pending HTTP cannot downgrade')

    seed(354)
    page.set_viewport_size({'width':390,'height':844})
    choose()
    report['narrow_layout']=page.evaluate("""()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,overflow:[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().width&&e.getBoundingClientRect().right>innerWidth+1).map(e=>({tag:e.tagName,id:e.id,width:e.getBoundingClientRect().width,right:e.getBoundingClientRect().right,text:e.textContent.slice(0,100)}))})""")
    capture('04-narrow-before-check.png')
    assert report['narrow_layout']['scrollWidth']<=report['narrow_layout']['width']+1, 'Narrow page overflow' 
    assert page.locator('#pet-revive-scroll-panel').bounding_box()['width']<=390
    page.locator('#pet-revive-scroll-confirm').click()
    page.wait_for_function('__t353.posts.length===2')
    page.evaluate('async()=>{await __t353.emit(__t353.receipt(1,"confirmed"));__t353.settle(1,"error")}')
    page.wait_for_function('!petReviveScrollUI.busy')
    check('__t353.refreshes===0 && __t353.posts.length===2')
    done('390px normal layout stays within viewport and confirmed SSE wins late HTTP error')

    seed(355)
    choose()
    page.locator('#pet-revive-scroll-confirm').click()
    page.wait_for_function('__t353.posts.length===3')
    page.evaluate('()=>{const h=__t353;h.refreshState=h.state(355);h.refreshState.pet_revive_scroll_operation=h.receipt(2,"unconfirmed");h.refreshState.pet_revive_scroll_operations=[h.receipt(2,"unconfirmed")];h.settle(2,"error")}')
    page.wait_for_function('__t353.refreshed')
    check('__t353.refreshes===1 && __t353.reads===1 && __t353.posts.length===3 && __t353.ui.operation.status==="unconfirmed" && __t353.ui.busy && !__t353.refreshError')
    assert page.locator('#pet-revive-scroll-confirm').is_disabled()
    capture('05-narrow-unconfirmed.png')
    done('unknown transport uses one read-only refresh, authoritative unconfirmed remains locked, no resend')

    seed(356)
    choose()
    page.locator('#pet-revive-scroll-confirm').click()
    page.wait_for_function('__t353.posts.length===4')
    old_stream=page.evaluate('worldPreview.live.generation')
    seed(357)
    page.evaluate('async(oldStream)=>{const h=__t353;h.settle(3,"error");await h.emit(h.receipt(3,"confirmed"),356);await h.emit({...h.receipt(3,"confirmed"),epoch:357},357,oldStream)}', old_stream)
    check('__t353.ui.operation===null && !__t353.ui.busy && __t353.live.epoch===357 && __t353.refreshes===1 && __t353.posts.length===4')
    done('old epoch HTTP and SSE plus old stream SSE cannot modify a replacement entry')

    seed(358)
    choose()
    page.locator('#pet-revive-scroll-confirm').click()
    page.wait_for_function('__t353.posts.length===5')
    page.evaluate('async()=>{await __t353.emit(__t353.receipt(4));__t353.settle(4,"pending")}')
    page.wait_for_function('!petReviveScrollUI.flight')
    page.evaluate('''async()=>{const h=__t353,s=h.state(358),a=h.receipt(4,'confirmed'),b={...a,request_id:'synthetic-other-tab-b',status:'pending',item_count_before:9};
     s.pet_revive_scroll_operations=[a,b];s.pet_revive_scroll_operation=b;s.world.inventory.pocket[23].count=9;
     h.recoverySnapshot={synthetic:true,epoch:s.epoch,pet_revive_scroll_operations:structuredClone(s.pet_revive_scroll_operations),pet_revive_scroll_operation:structuredClone(b)};
     h.otherReceipt=b;h.live.close();await h.live.sync(s,h.live.generation);worldPreview.setPaused(true)}''')
    check('__t353.ui.request===null && __t353.ui.operation.request_id==="synthetic-other-tab-b" && __t353.ui.busy && __t353.posts.length===5')
    capture('06-narrow-other-tab-pending.png')
    page.evaluate('()=>__t353.emit({...__t353.otherReceipt,status:"confirmed"})')
    page.wait_for_function('!petReviveScrollUI.busy')
    check('__t353.ui.operation.request_id==="synthetic-other-tab-b" && __t353.posts.length===5 && __t353.refreshes===1')
    done('normal snapshot hydration recovers missed own A receipt before other-tab B, then exact B confirmation unlocks')
    report['synthetic_results']=page.evaluate('()=>({checks:__t353.checks,posts:__t353.posts,npc_posts:__t353.npcPosts,events:__t353.events,reads:__t353.reads,refreshes:__t353.refreshes,all_http_settled:__t353.settlers.every(s=>s.done),recovery_snapshot:__t353.recoverySnapshot,forbidden:__t353Forbidden})')
    assert len(report['synthetic_results']['checks'])==9
    assert report['synthetic_results']['all_http_settled']
    assert not report['synthetic_results']['forbidden']


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, help='Fresh var/t353-pet-revive-browser-* directory')
    args=parser.parse_args(argv)
    out=(ROOT/args.output).resolve()
    if out.parent!=ROOT/'var' or not out.name.startswith('t353-pet-revive-browser-') or out.exists():
        parser.error('output must be a fresh var/t353-pet-revive-browser-* directory')
    web=Path(os.environ.get('LRMM_WEB_ROOT',str(ROOT/'web'))).resolve()
    if not (web/'index.html').is_file():parser.error('LRMM_WEB_ROOT must contain normal web/index.html')
    out.mkdir(parents=True)
    report={'status':'running','synthetic':True,'actual_game_server':False,'actual_browser':False,
            'started_utc':datetime.now(timezone.utc).isoformat(),'web_root':str(web),
            'screenshots':[],'static_requests':[],'blocked_requests':[],'errors':[],
            'source_sha256':{str(Path(__file__).resolve()):sha(Path(__file__))},'cleanup':{},
            'boundaries':['Synthetic scroll inventory/pets/snapshots/SSE/HTTP only; no real consumption, packets or persistence evidence.',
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
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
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
        page.wait_for_function('!!window.worldPreview && !!window.petReviveScrollUI')
        report['setup']=page.evaluate(SETUP)
        scenarios(page,out,report)
        assert not report['errors'] and not report['blocked_requests'], report['errors']+report['blocked_requests']
        assert time.monotonic()-started<180
        browser.close();report['cleanup']['browser_closed']=not browser.is_connected();browser=None
        report['status']='passed'
    except Exception as e:
        report.update(status='failed',failure_type=type(e).__name__,failure=str(e))
        if browser:
            try:
                page.screenshot(path=str(out/'failure.png'));report['screenshots'].append('failure.png')
                report['synthetic_results']=page.evaluate('()=>window.__t353?({checks:__t353.checks,posts:__t353.posts,npc_posts:__t353.npcPosts,events:__t353.events,forbidden:__t353Forbidden}):null')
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
