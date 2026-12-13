"""T391 actual Chrome + normal page + synthetic equipment events only.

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
import traceback
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
GUARD = """(()=>{
 window.__t391Forbidden=[];
 const deny=kind=>{__t391Forbidden.push(kind);throw Error('T391 forbidden '+kind)};
 window.fetch=()=>deny('fetch');
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 window.EventSource=class{constructor(){deny('unconfigured EventSource')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
})()"""
SETUP = """()=>{
 const live=worldPreview.live,ui=equipmentUI,clone=x=>structuredClone(x);
 const check=(ok,label)=>{if(!ok)throw Error('T391 '+label)};
 check(live instanceof LiveConnection&&ui instanceof EquipmentUI,'production instances');
 const banner=document.createElement('p');banner.id='t391-banner';banner.style='background:#8b1616;color:white;padding:12px;font-weight:bold';
 banner.textContent='OFFLINE / SYNTHETIC · 合成装备、角色与收据 · NO ACTUAL EQUIPMENT OPERATION';
 document.getElementById('equipment-panel').prepend(banner);
 const h=window.__t391={live,ui,posts:[],events:[],settlers:[],reads:0,refreshes:0,eventId:0,checks:[],check,
  item(slot,item=9004){return {slot,item,count:1,option:item===9004?8:0,option_level:item===9004?10:0,duration:0,synergy:item===9004?194:0,synergy_level:item===9004?24:0}},
  profile(item,required_level){return {item,required_level,allowed_slots:[6],ordinary:true,can_equip_type:true}},
  state(epoch=391,variant="normal"){
   const cell=[...worldPreview.data.spawn],map=worldPreview.data.map;check(map==='057','normal map 057');
   const s={epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
    latest:[{slot:0,generation:0,motion_revision:0,position_valid:true,cell,target:variant==='walking'?[cell[0]+1,cell[1]]:cell,budget:4,deadline:0,received_ms:performance.now()}],
    world:{map,map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,profile:MapCollision.PROFILE,map_sha256:worldPreview.data.region_metadata.source_sha256['map/'+map+'.xmp'],width:256,height:256,flags_b64:worldPreview.data.flags_b64,metadata_b64:worldPreview.data.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE},clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},player:{entity_id:9,name:'SYNTHETIC T391',type:0,color:8569,level:200,hp:16,max_hp:16,mp:0,max_mp:0,gold:1000,appearance:0},
     pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[],skill_points:0,pet_roster_revision:1,pets:{},
     inventory:{pocket:{3:h.item(3)},equipment:{}},
     entities:{'5:7':{key:'5:7',kind:5,id:7,resource:90,cell,budget:0}},drops:{},pickup_pending:{},combat:{target:null}},
    shop_capabilities:{90:{open:true,map:'057',name:'合成普通道具商人90'}},
    equipment_capabilities:{items:{5910:h.profile(5910,5),6162:h.profile(6162,102),9004:h.profile(9004,140)}},equipment_operation:null,equipment_operations:[]};
   if(variant==='level'){s.world.player.level=1;s.world.inventory.pocket[3]=h.item(3,5910)}
   if(variant==='type')s.equipment_capabilities.items[9004].can_equip_type=false;
   if(['occupied','fullbag','worn'].includes(variant))s.world.inventory.equipment[6]=h.item(6);
   if(['fullbag','full-equip'].includes(variant))s.world.inventory.pocket=Object.fromEntries(Array.from({length:80},(_,slot)=>[slot,h.item(slot)]));
   if(variant==='worn'){s.world.inventory.pocket={};s.world.player.level=1;s.equipment_capabilities.items[9004].can_equip_type=false}
   return s;
  },
  async seed(epoch,variant='normal'){live.close();await live.sync(h.state(epoch,variant),live.generation);worldPreview.setPaused(true);check(ui.world===worldPreview.liveWorld,'normal hydration')},
  receipt(index,status='pending',pocket=0){const b=h.posts[index].body,kind=h.posts[index].path.endsWith('/unequip')?'unequip':'equip';return {kind,epoch:b.epoch,request_id:b.request_id,actor:9,pocket_slot:kind==='equip'?b.pocket_slot:pocket,equipment_slot:b.equipment_slot,item:clone(b.expected_item),status,assets_status:status==='confirmed'?'assets_confirmed':status,inventory_observed:status==='confirmed',equipment_observed:status==='confirmed',assets_confirmed:status==='confirmed',stats_observed:status==='confirmed'}},
  async event(e,stream=live.generation){e={...clone(e),id:++h.eventId,epoch:e.epoch??live.epoch};h.events.push({...e,stream,synthetic:true});await live.event(e,stream)},
  async emit(operation,epoch=live.epoch,stream=live.generation){await h.event({type:'equipment_operation',epoch,operation},stream)},
  async assets(index){const b=h.posts[index].body,equip=h.posts[index].path.endsWith('/equip');
   await h.event({type:'inventory_delta',slot:equip?b.pocket_slot:0,item:equip?null:{...b.expected_item,slot:0}});
   await h.event({type:'equipment_delta',scope:'own',actor:9,key:null,slot:6,item:equip?{...b.expected_item,slot:6}:null,appearance:equip?18:0,opcode:equip?138:139,reason:null});
   await h.event({type:'player_stats',actor_kind:3,stats:Array.from({length:14},(_,n)=>n+20),free_points:123,budget:5,hp:18,max_hp:20});
  },
  settle(index,result){const s=h.settlers[index];check(s&&!s.done,'one HTTP settlement');s.done=true;result==='error'?s.reject(Error('synthetic late HTTP error')):s.resolve(result)},
  done(name){h.checks.push({name,passed:true,synthetic:true})}
 };
 live.post=(path,body)=>{check(['/api/equipment/equip','/api/equipment/unequip','/api/npc/close'].includes(path),'only expected mock POST');h.posts.push({path,body:clone(body),synthetic:true,actual_network:false});return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}))};
 live.get=async path=>{check(path==='/api/state','only mock state read');h.reads++;return clone(h.refreshState)};
 window.EventSource=class{constructor(path){check(path==='/api/events','mock events only');h.refreshes++;queueMicrotask(async()=>{try{await this.onopen();h.refreshed=true}catch(e){h.refreshError=String(e)}})}close(){this.closed=true}};
 return {normal_index:true,production_ui:true,production_live_connection:true,production_dispatcher:true,transport:'in_memory_only',synthetic:true};
}"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scenarios(page, out, report):
    def check(expression):
        page.evaluate('()=>__t391.check(' + expression + ',' + json.dumps(expression) + ')')

    def done(name):
        page.evaluate('(name)=>__t391.done(name)', name)

    def seed(epoch, variant='normal'):
        page.evaluate('([e,v])=>__t391.seed(e,v)', [epoch, variant])

    def choose(kind='source', slot='3', allowed=True):
        page.locator('#equipment-'+kind).select_option(slot)
        assert page.locator('#equipment-confirm').is_enabled() == allowed
        label = '确认角色穿上1件' if kind == 'source' else '确认角色脱下1件'
        assert page.get_by_role('button', name=label, exact=True).count() == 1

    def capture(name):
        page.locator('#equipment-panel').scroll_into_view_if_needed()
        assert page.locator('#t391-banner').is_visible()
        page.screenshot(path=str(out / name))
        report['screenshots'].append(name)

    seed(389)
    page.locator('[data-panel-target="bag-panel"]').click()
    for epoch, variant, kind, slot, reason in [
        (390, 'walking', 'source', '3', '重新入图核对位置'),
        (391, 'level', 'source', '3', '需要 5 级，当前 1 级'),
        (392, 'type', 'source', '3', '角色类型不能'),
        (393, 'occupied', 'source', '3', '装备槽已占用'),
        (394, 'fullbag', 'worn', '6', '背包已满'),
    ]:
        seed(epoch, variant)
        choose(kind, slot, False)
        assert reason in page.locator('#equipment-preview').inner_text()
        page.locator('#equipment-cancel').click()
        check('__t391.posts.length===0 && __t391.ui.choice===null')
    seed(395, 'full-equip')
    choose()
    page.locator('#equipment-cancel').click()
    check('__t391.posts.length===0')
    done('normal bag controls enforce reported position, level, type, occupied slot and full-bag unequip; full-bag equip preview allowed; all cancels zero POST')

    seed(396)
    page.locator('[data-panel-target="shop-panel"]').click()
    page.locator('#shop-list').select_option('5:7')
    assert page.locator('#shop-open').is_enabled()
    if page.locator('#bag-panel').is_hidden():
        page.locator('[data-panel-target="bag-panel"]').click()
    choose()
    preview=page.locator('#equipment-preview').inner_text()
    assert '附加 8/10' in preview and '协同 194/24' in preview and '装备槽 6' in preview
    capture('01-desktop-equip-preview.png')
    page.locator('#equipment-confirm').click(click_count=2, delay=30)
    check('__t391.posts.length===1 && __t391.posts[0].path==="/api/equipment/equip"')
    check('JSON.stringify(Object.keys(__t391.posts[0].body).sort())===JSON.stringify(["epoch","equipment_slot","expected_item","pocket_slot","request_id"])')
    check('JSON.stringify(__t391.posts[0].body.expected_item)===JSON.stringify(__t391.item(3)) && __t391.posts[0].body.equipment_slot===6')
    check('__t391.ui.world.inventory.pocket[3].item===9004 && !__t391.ui.world.inventory.equipment[6] && shopUI.locked() && inventoryTransferUI.locked()')
    assert page.locator('#equipment-source').is_disabled()
    assert page.locator('#shop-open').is_disabled()
    page.locator('[data-panel-close="bag-panel"]').click()
    check('__t391.ui.busy && __t391.posts.length===1')
    page.locator('[data-panel-target="bag-panel"]').click()
    done('actual 9004 equip double click emits one exact complete request; nonzero option/synergy retained; shared lock and folded panel preserve pending action')

    page.evaluate('()=>__t391.assets(0)')
    check('!__t391.ui.world.inventory.pocket[3] && __t391.ui.world.inventory.equipment[6].synergy===194 && __t391.ui.world.player.stats[13]===33 && __t391.ui.world.player.hp===18 && __t391.ui.world.player.appearance===18')
    check('__t391.ui.operation===null && __t391.ui.busy && __t391.refreshes===0')
    assert '服务器已确认装备' not in page.locator('#equipment-status').inner_text()
    capture('02-assets-bc-no-receipt-pending.png')
    page.evaluate('()=>__t391.emit({...__t391.receipt(0,"confirmed"),request_id:"synthetic-wrong-request"})')
    check('__t391.ui.operation===null && __t391.ui.busy')
    page.evaluate('async()=>{await __t391.emit(__t391.receipt(0,"confirmed"));__t391.settle(0,"error")}')
    page.wait_for_function('!equipmentUI.busy')
    check('__t391.ui.operation.status==="confirmed" && !shopUI.locked() && !inventoryTransferUI.locked() && __t391.refreshes===0')
    assert page.locator('#shop-open').is_enabled()
    assert '服务器已确认装备资产与角色状态同步' in page.locator('#equipment-status').inner_text()
    capture('03-matching-receipt-confirmed.png')
    done('actual reducer projects synthetic 85/8A/BC03; no receipt and wrong identity never confirm; matching receipt wins late HTTP error and releases shared buttons')

    seed(397, 'worn')
    page.set_viewport_size({'width':390,'height':844})
    choose('worn', '6')
    assert '由服务器选择首个空背包格' in page.locator('#equipment-preview').inner_text()
    report['narrow_layout']=page.evaluate('()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')
    assert report['narrow_layout']['scrollWidth']<=391
    for selector in ['#equipment-source','#equipment-worn','#equipment-confirm','#equipment-cancel']:
        page.locator(selector).scroll_into_view_if_needed()
        box=page.locator(selector).bounding_box()
        assert box and box['x']>=0 and box['x']+box['width']<=391
    capture('04-narrow-unequip-preview.png')
    page.locator('#equipment-confirm').click(click_count=2, delay=30)
    check('__t391.posts.length===2 && __t391.posts[1].path==="/api/equipment/unequip"')
    check('JSON.stringify(Object.keys(__t391.posts[1].body).sort())===JSON.stringify(["epoch","equipment_slot","expected_item","request_id"]) && JSON.stringify(__t391.posts[1].body.expected_item)===JSON.stringify(__t391.item(6))')
    page.evaluate('''async()=>{const h=__t391;await h.emit({...h.receipt(1),assets_status:'assets_confirmed',inventory_observed:true,equipment_observed:true,assets_confirmed:true});await h.assets(1);h.settle(1,{status:'confirmed'})}''')
    page.wait_for_function('!equipmentUI.flight')
    check('__t391.ui.operation.status==="pending" && __t391.ui.busy && __t391.ui.world.inventory.pocket[0].option===8 && !__t391.ui.world.inventory.equipment[6] && __t391.ui.world.player.appearance===0 && __t391.refreshes===0')
    page.evaluate('()=>__t391.emit(__t391.receipt(1,"confirmed"))')
    page.wait_for_function('!equipmentUI.busy')
    check('__t391.ui.operation.pocket_slot===0 && !inventoryTransferUI.locked()')
    done('390px normal unequip ignores lower current level/type; one request excludes destination; server slot 0 projects through reducer; assets-only receipt plus HTTP/BC stays pending until complete receipt')

    seed(398)
    choose()
    page.locator('#equipment-confirm').click()
    old_stream=page.evaluate('worldPreview.live.generation')
    seed(399)
    page.evaluate('''async oldStream=>{const h=__t391;h.settle(2,'error');await h.emit(h.receipt(2,'confirmed'),398);await h.emit({...h.receipt(2,'confirmed'),epoch:399},399,oldStream);await h.event({type:'equipment_delta',epoch:398,scope:'own',actor:9,slot:6,item:h.item(6),appearance:77})}''',old_stream)
    check('__t391.ui.operation===null && !__t391.ui.busy && __t391.live.epoch===399 && __t391.refreshes===0 && !__t391.ui.world.inventory.equipment[6] && __t391.ui.world.inventory.pocket[3].item===9004')
    done('new entry isolates old HTTP, old-epoch receipt/assets and old-generation receipt without refresh or replay')

    choose()
    page.locator('#equipment-confirm').click()
    page.evaluate('''()=>{const h=__t391;h.refreshState=h.state(399);const own=h.receipt(3,'unconfirmed');h.refreshState.equipment_operations=[own];h.refreshState.equipment_operation={...h.receipt(3,'confirmed'),request_id:'synthetic-other-tab'};h.settle(3,'error')}''')
    page.wait_for_function('__t391.refreshed')
    check('__t391.reads===1 && __t391.refreshes===1 && __t391.posts.length===4 && __t391.ui.operation.request_id===__t391.posts[3].body.request_id && __t391.ui.operation.status==="unconfirmed" && __t391.ui.busy && !__t391.refreshError')
    page.evaluate('async()=>{await __t391.emit(__t391.receipt(3,"unconfirmed"));await __t391.emit(__t391.receipt(3,"confirmed"))}')
    check('__t391.reads===1 && __t391.refreshes===1 && __t391.posts.length===4 && __t391.ui.operation.status==="unconfirmed" && __t391.ui.busy')
    assert page.locator('#equipment-confirm').is_disabled()
    capture('05-narrow-unconfirmed-readonly.png')
    done('unknown HTTP performs one production read-only refresh; same-epoch history finds own receipt before latest other-tab; unconfirmed stays locked despite contradictory terminal; zero replay')

    seed(400)
    page.evaluate("""()=>__t391.event({type:'npc_session',state:{pending:null,uncertain:false,dialog:{npc:7,resource:90,revision:1,request_id:'synthetic-npc-close',text:'SYNTHETIC close timing',text_encoding_valid:true,options:[]}},result:{request_id:'synthetic-npc-close',status:'received'}})""")
    page.locator('#npc-close').click()
    page.evaluate("""()=>__t391.event({type:'npc_session',state:{pending:null,dialog:null,uncertain:false},result:{request_id:'synthetic-npc-close',status:'closed'}})""")
    if page.locator('#bag-panel').is_hidden():
        page.locator('[data-panel-target="bag-panel"]').click()
    assert page.locator('#equipment-source').is_disabled()
    page.evaluate('()=>__t391.settle(4,{closed:true})')
    page.wait_for_function('!npcUI.busy')
    assert page.locator('#equipment-source').is_enabled()
    check('__t391.ui.gate()==="" && __t391.posts.length===5')
    done('sibling NPC close SSE before HTTP holds equipment selector; production finally releases without extra event or manual paint')
    report['synthetic_results']=page.evaluate('()=>({checks:__t391.checks,posts:__t391.posts,events:__t391.events,reads:__t391.reads,refreshes:__t391.refreshes,all_http_settled:__t391.settlers.every(s=>s.done),forbidden:__t391Forbidden})')
    assert len(report['synthetic_results']['checks'])==7
    assert report['synthetic_results']['all_http_settled']
    assert not report['synthetic_results']['forbidden']


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, help='Fresh var/t391-equipment-browser-* directory')
    args=parser.parse_args(argv)
    out=(ROOT/args.output).resolve()
    if out.parent!=ROOT/'var' or not out.name.startswith('t391-equipment-browser-') or out.exists():
        parser.error('output must be a fresh var/t391-equipment-browser-* directory')
    web=Path(os.environ.get('LRMM_WEB_ROOT',str(ROOT/'web'))).resolve()
    if not (web/'index.html').is_file():parser.error('LRMM_WEB_ROOT must contain normal web/index.html')
    out.mkdir(parents=True)
    report={'status':'running','synthetic':True,'actual_game_server':False,'actual_browser':False,
            'started_utc':datetime.now(timezone.utc).isoformat(),'web_root':str(web),
            'screenshots':[],'static_requests':[],'blocked_requests':[],'errors':[],
            'source_sha256':{str(Path(__file__).resolve()):sha(Path(__file__))},'cleanup':{},
            'boundaries':['Synthetic equipment/inventory/player stats/snapshots/SSE/HTTP only; no real equip, packets or persistence evidence.',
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
        page.on('console',lambda m:report['errors'].append('console: '+m.text) if m.type=='error' else None)
        page.goto(origin+'/',wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.equipmentUI')
        report['setup']=page.evaluate(SETUP)
        scenarios(page,out,report)
        assert not report['errors'] and not report['blocked_requests'], report['errors']+report['blocked_requests']
        assert time.monotonic()-started<180
        browser.close();report['cleanup']['browser_closed']=not browser.is_connected();browser=None
        report['status']='passed'
    except Exception as e:
        report.update(status='failed',failure_type=type(e).__name__,failure=str(e),traceback=traceback.format_exc())
        if browser:
            try:
                page.screenshot(path=str(out/'failure.png'));report['screenshots'].append('failure.png')
                report['synthetic_results']=page.evaluate('()=>window.__t391?({checks:__t391.checks,posts:__t391.posts,events:__t391.events,forbidden:__t391Forbidden}):null')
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
