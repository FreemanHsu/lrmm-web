"""T382 actual Chrome + normal page + synthetic shop sale events only.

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
 window.__t382Forbidden=[];
 const deny=kind=>{__t382Forbidden.push(kind);throw Error('T382 forbidden '+kind)};
 window.fetch=()=>deny('fetch');
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 window.EventSource=class{constructor(){deny('unconfigured EventSource')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
})()"""
SETUP = """()=>{
 const live=worldPreview.live,ui=shopSaleUI,clone=x=>structuredClone(x);
 const check=(ok,label)=>{if(!ok)throw Error('T382 '+label)};
 check(live instanceof LiveConnection&&ui instanceof ShopSaleUI,'production instances');
 const banner=document.createElement('p');banner.id='t382-banner';banner.style='background:#8b1616;color:white;padding:12px;font-weight:bold';
 banner.textContent='OFFLINE / SYNTHETIC · 合成出售报价及收据 · NO ACTUAL SALE';
 document.getElementById('shop-sale-panel').prepend(banner);
 const h=window.__t382={live,ui,posts:[],npcPosts:[],events:[],settlers:[],reads:0,refreshes:0,eventId:0,checks:[],check,
  quote:{item:5904,quantity:1,base_price:550,sell_ratio:50,revenue:275},
  offer(id){return {request_id:id,npc:7,resource:90,revision:1,mode:1,sell_type:2,sell_ratio:50,quotes:[clone(h.quote)]}},
  state(epoch=382,offer=false){
   const cell=[...worldPreview.data.spawn],map=worldPreview.data.map;check(map==='057','normal map 057');
   return {epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
    latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now()}],
    world:{map,map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,profile:MapCollision.PROFILE,map_sha256:worldPreview.data.region_metadata.source_sha256['map/'+map+'.xmp'],width:256,height:256,flags_b64:worldPreview.data.flags_b64,metadata_b64:worldPreview.data.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE},clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},player:{entity_id:9,name:'SYNTHETIC T382',type:0,color:8569,level:1,hp:16,max_hp:16,mp:0,max_mp:0,gold:1000,appearance:0},
     pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[],skill_points:0,pet_roster_revision:1,pets:{},
     inventory:{pocket:{3:{slot:3,item:5904,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}},equipment:{}},
     entities:{'5:7':{key:'5:7',kind:5,id:7,resource:90,cell,budget:0}},drops:{},pickup_pending:{},combat:{target:null}},
    shop_capabilities:{90:{open:true,map:'057',name:'合成普通道具商人90'}},
    shop_sale_session:{pending:null,offer:offer?h.offer('synthetic-snapshot-'+epoch):null,uncertain:false},shop_sale_operation:null,shop_sale_operations:[]};
  },
  async seed(epoch,offer=false){live.close();await live.sync(h.state(epoch,offer),live.generation);worldPreview.setPaused(true);check(ui.world===worldPreview.liveWorld,'normal hydration')},
  receipt(index,status='pending'){const b=h.posts[index].body,q=b.expected_quote;return {kind:'shop_sell_one',epoch:b.epoch,request_id:b.request_id,item_slot:b.item_slot,item:b.expected_item.item,quantity:1,item_count_before:1,offer:{npc:7,mode:1,sell_type:2,sell_ratio:q.sell_ratio},base_price:q.base_price,revenue:q.revenue,gold_before:b.expected_gold,expected_gold_after:b.expected_gold+q.revenue,npc_key:b.npc_key,npc_resource:b.expected_resource,service_request_id:b.service_request_id,service_revision:b.revision,status,inventory_observed:status==='confirmed',gold_received:status==='confirmed'}},
  async event(e,stream=live.generation){e={...clone(e),id:++h.eventId,epoch:e.epoch??live.epoch};h.events.push({...e,stream,synthetic:true});await live.event(e,stream)},
  async emit(operation,epoch=live.epoch,stream=live.generation){await h.event({type:'shop_sale_operation',epoch,operation},stream)},
  async service(offer,result=null){await h.event({type:'shop_sale_session',state:{pending:null,offer,uncertain:false},result})},
  settle(index,result){const s=h.settlers[index];check(s&&!s.done,'one HTTP settlement');s.done=true;result==='error'?s.reject(Error('synthetic late HTTP error')):s.resolve(result)},
  done(name){h.checks.push({name,passed:true,synthetic:true})}
 };
 live.post=(path,body)=>{check(['/api/shop/sell/open','/api/shop/sell/close','/api/shop/sell/one','/api/npc/close'].includes(path),'only expected mock POST');h.posts.push({path,body:clone(body),synthetic:true,actual_network:false});return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}))};
 live.get=async path=>{check(path==='/api/state','only mock state read');h.reads++;return clone(h.refreshState)};
 window.EventSource=class{constructor(path){check(path==='/api/events','mock events only');h.refreshes++;queueMicrotask(async()=>{try{await this.onopen();h.refreshed=true}catch(e){h.refreshError=String(e)}})}close(){this.closed=true}};
 return {normal_index:true,production_ui:true,production_live_connection:true,production_dispatcher:true,transport:'in_memory_only',synthetic:true};
}"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scenarios(page, out, report):
    def check(expression):
        page.evaluate('()=>__t382.check(' + expression + ",'scenario assertion')")

    def done(name):
        page.evaluate('(name)=>__t382.done(name)', name)

    def seed(epoch, offer=False):
        page.evaluate('([e,o])=>__t382.seed(e,o)', [epoch, offer])

    def choose():
        page.locator('#shop-sale-source').select_option('3')
        assert page.locator('#shop-sale-confirm').is_enabled()

    def capture(name):
        page.locator('#shop-sale-panel').scroll_into_view_if_needed()
        assert page.locator('#t382-banner').is_visible()
        page.screenshot(path=str(out / name))
        report['screenshots'].append(name)

    seed(382)
    page.locator('[data-panel-target="shop-panel"]').click()
    page.locator('#shop-list').select_option('5:7')
    assert page.locator('#shop-sale-open').is_enabled()
    page.locator('#shop-sale-open').click()
    check('__t382.posts.length===1 && __t382.posts[0].path==="/api/shop/sell/open" && __t382.ui.busy')
    page.evaluate('''async()=>{const h=__t382,id=h.posts[0].body.request_id;
      await h.service(h.offer(id),{request_id:id,status:'received'});h.settle(0,{status:'received'})}''')
    page.wait_for_function('!shopSaleUI.busy')
    choose()
    text=page.locator('#shop-sale-preview').inner_text()
    assert '物品槽 3' in text and '数量 1' in text and '275 GP' in text
    capture('01-desktop-preview.png')
    page.locator('#shop-sale-cancel').click()
    check('__t382.posts.length===1 && __t382.ui.choice===null')
    done('normal merchant 90 selection, synthetic 9C event quotation, slot 3 preview, cancel causes zero additional POST')

    choose()
    page.locator('#shop-sale-close').click()
    check('__t382.posts.length===2 && __t382.posts[1].path==="/api/shop/sell/close" && !__t382.ui.choice')
    page.evaluate('''async()=>{const h=__t382,id=h.posts[1].body.request_id;await h.service(null,{request_id:id,status:'closed'});h.settle(1,{closed:true})}''')
    page.wait_for_function('!shopSaleUI.busy')
    page.locator('#shop-sale-open').click()
    page.evaluate('''async()=>{const h=__t382,id=h.posts[2].body.request_id;await h.service(h.offer(id),{request_id:id,status:'received'});h.settle(2,{status:'received'})}''')
    page.wait_for_function('!shopSaleUI.busy')
    check('__t382.posts[0].body.request_id!==__t382.posts[2].body.request_id && __t382.ui.serviceReady()')
    done('service close clears selection, close HTTP finally releases lock, reopen uses distinct service identity')

    choose()
    page.evaluate('()=>{__t382.before=structuredClone(__t382.ui.world)}')
    page.locator('#shop-sale-confirm').click(click_count=2, delay=30)
    check('__t382.posts.length===4 && __t382.posts[3].path==="/api/shop/sell/one"')
    check('JSON.stringify(Object.keys(__t382.posts[3].body).sort())===JSON.stringify(["epoch","expected_gold","expected_item","expected_quote","expected_resource","item_slot","npc_key","request_id","revision","service_request_id"])')
    check('JSON.stringify(__t382.posts[3].body.expected_item)===JSON.stringify(__t382.before.inventory.pocket[3]) && JSON.stringify(__t382.posts[3].body.expected_quote)===JSON.stringify(__t382.quote) && __t382.posts[3].body.expected_gold===1000')
    check('JSON.stringify(__t382.ui.world.inventory)===JSON.stringify(__t382.before.inventory) && __t382.ui.world.player.gold===1000 && shopUI.locked() && inventoryTransferUI.locked()')
    assert page.locator('#shop-open').is_disabled()
    assert page.locator('#shop-list').is_disabled()
    page.evaluate('()=>__t382.emit(__t382.receipt(3))')
    page.locator('[data-panel-close="shop-panel"]').click()
    assert page.locator('#shop-panel').is_hidden()
    check('__t382.ui.busy && __t382.posts.length===4')
    page.locator('[data-panel-target="shop-panel"]').click()
    done('double click produces exactly one complete sale request; shared buttons lock; folding does not cancel or POST')

    page.evaluate('''async()=>{const h=__t382;await h.event({type:'inventory_delta',slot:3,item:null});await h.event({type:'gold',gold:1275});h.settle(3,{status:'confirmed'})}''')
    page.wait_for_function('!shopSaleUI.flight')
    check('!__t382.ui.world.inventory.pocket[3] && __t382.ui.world.player.gold===1275 && __t382.ui.operation.status==="pending" && __t382.ui.busy && __t382.refreshes===0')
    assert '服务器已确认出售' not in page.locator('#shop-sale-status').inner_text()
    capture('02-assets-http-still-pending.png')
    page.evaluate('()=>__t382.emit({...__t382.receipt(3,"confirmed"),request_id:"synthetic-wrong-request"})')
    check('__t382.ui.operation.status==="pending"')
    page.evaluate('()=>__t382.emit(__t382.receipt(3,"confirmed"))')
    page.wait_for_function('!shopSaleUI.busy')
    check('!shopUI.locked() && !inventoryTransferUI.locked() && __t382.ui.operation.status==="confirmed"')
    assert page.locator('#shop-open').is_enabled()
    assert page.locator('#shop-list').is_enabled()
    assert '服务器已确认出售' in page.locator('#shop-sale-status').inner_text()
    capture('03-authoritative-receipt-confirmed.png')
    done('synthetic 85/BE assets and HTTP confirmed never infer success; wrong receipt ignored; exact operation receipt unlocks actual shared buttons')

    seed(383, True)
    page.locator('#shop-list').select_option('5:7')
    page.set_viewport_size({'width':390,'height':844})
    choose()
    report['narrow_layout']=page.evaluate('()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')
    assert report['narrow_layout']['scrollWidth']<=391
    for selector in ['#shop-sale-source','#shop-sale-confirm','#shop-sale-cancel','#shop-sale-close']:
        page.locator(selector).scroll_into_view_if_needed()
        box=page.locator(selector).bounding_box()
        assert box and box['x']>=0 and box['x']+box['width']<=391
    capture('04-narrow-snapshot-preview.png')
    page.locator('#shop-sale-confirm').click()
    page.evaluate('async()=>{await __t382.emit(__t382.receipt(4,"confirmed"));__t382.settle(4,"error")}')
    page.wait_for_function('!shopSaleUI.busy')
    check('__t382.posts.length===5 && __t382.refreshes===0 && __t382.ui.world.player.gold===1000 && !!__t382.ui.world.inventory.pocket[3]')
    done('snapshot offer hydrates normal UI at 390px; controls reachable; terminal receipt wins late HTTP error and never invents asset changes')

    seed(384, True)
    choose()
    page.locator('#shop-sale-confirm').click()
    old_stream=page.evaluate('worldPreview.live.generation')
    seed(385, True)
    page.evaluate('''async oldStream=>{const h=__t382;h.settle(5,'error');await h.emit(h.receipt(5,'confirmed'),384);await h.emit({...h.receipt(5,'confirmed'),epoch:385},385,oldStream);await h.event({type:'shop_sale_session',epoch:384,state:{pending:null,offer:h.offer('old-service'),uncertain:false}})}''',old_stream)
    check('__t382.ui.operation===null && !__t382.ui.busy && __t382.live.epoch===385 && __t382.refreshes===0 && __t382.ui.flow.offer.request_id==="synthetic-snapshot-385"')
    done('old epoch HTTP/session/operation and old stream operation cannot alter replacement entry')

    choose()
    page.locator('#shop-sale-confirm').click()
    page.evaluate('''()=>{const h=__t382;h.refreshState=h.state(385,true);h.refreshState.shop_sale_operation=h.receipt(6,'unconfirmed');h.refreshState.shop_sale_operations=[h.receipt(6,'unconfirmed')];h.settle(6,'error')}''')
    page.wait_for_function('__t382.refreshed')
    check('__t382.refreshes===1 && __t382.reads===1 && __t382.posts.length===7 && __t382.ui.operation.status==="unconfirmed" && __t382.ui.busy && !__t382.refreshError')
    assert page.locator('#shop-sale-confirm').is_disabled()
    capture('05-narrow-unconfirmed.png')
    done('unknown transport performs one read-only snapshot refresh, remains locked, and never resends sale')

    seed(386, True)
    page.evaluate("""()=>__t382.event({type:'npc_session',state:{pending:null,uncertain:false,dialog:{npc:7,resource:90,revision:1,request_id:'synthetic-npc-close',text:'SYNTHETIC close timing',text_encoding_valid:true,options:[]}},result:{request_id:'synthetic-npc-close',status:'received'}})""")
    page.locator('#npc-close').click()
    page.evaluate("""()=>__t382.event({type:'npc_session',state:{pending:null,dialog:null,uncertain:false},result:{request_id:'synthetic-npc-close',status:'closed'}})""")
    if page.locator('#shop-panel').is_hidden():
        page.locator('[data-panel-target="shop-panel"]').click()
    assert page.locator('#shop-sale-source').is_disabled()
    page.evaluate('()=>__t382.settle(7,{closed:true})')
    page.wait_for_function('!npcUI.busy')
    assert page.locator('#shop-sale-source').is_enabled()
    check('__t382.ui.gate()==="" && __t382.posts.length===8')
    done('sibling NPC close SSE before late HTTP holds sale selector then actual finally releases without extra event or manual paint')
    report['synthetic_results']=page.evaluate('()=>({checks:__t382.checks,posts:__t382.posts,events:__t382.events,reads:__t382.reads,refreshes:__t382.refreshes,all_http_settled:__t382.settlers.every(s=>s.done),forbidden:__t382Forbidden})')
    assert len(report['synthetic_results']['checks'])==8
    assert report['synthetic_results']['all_http_settled']
    assert not report['synthetic_results']['forbidden']
def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, help='Fresh var/t382-sale-browser-* directory')
    args=parser.parse_args(argv)
    out=(ROOT/args.output).resolve()
    if out.parent!=ROOT/'var' or not out.name.startswith('t382-sale-browser-') or out.exists():
        parser.error('output must be a fresh var/t382-sale-browser-* directory')
    web=Path(os.environ.get('LRMM_WEB_ROOT',str(ROOT/'web'))).resolve()
    if not (web/'index.html').is_file():parser.error('LRMM_WEB_ROOT must contain normal web/index.html')
    out.mkdir(parents=True)
    report={'status':'running','synthetic':True,'actual_game_server':False,'actual_browser':False,
            'started_utc':datetime.now(timezone.utc).isoformat(),'web_root':str(web),
            'screenshots':[],'static_requests':[],'blocked_requests':[],'errors':[],
            'source_sha256':{str(Path(__file__).resolve()):sha(Path(__file__))},'cleanup':{},
            'boundaries':['Synthetic sale inventory/gold/snapshots/SSE/HTTP only; no real sale, packets or persistence evidence.',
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
        class StaticServer(http.server.ThreadingHTTPServer):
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
        page.on('console',lambda m:report['errors'].append('console: '+m.text) if m.type=='error' else None)
        page.goto(origin+'/',wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.shopSaleUI')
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
                report['synthetic_results']=page.evaluate('()=>window.__t382?({checks:__t382.checks,posts:__t382.posts,npc_posts:__t382.npcPosts,events:__t382.events,forbidden:__t382Forbidden}):null')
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
