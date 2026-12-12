"""T405 actual Chrome + normal page + synthetic growth events only.

Uses T391's independent loopback static-server and browser transport guards.
Run with LRMM_WEB_ROOT pointing to a read-only populated production web cache.
No game packets, gateway API, credentials, SQL or shared cache writes are used.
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
 window.__t405Forbidden=[];
 const deny=kind=>{__t405Forbidden.push(kind);throw Error('T405 forbidden '+kind)};
 window.fetch=()=>deny('fetch');
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 window.EventSource=class{constructor(){deny('unconfigured EventSource')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
})()"""
SETUP = """()=>{
 const live=worldPreview.live,ui=growthUI,clone=x=>structuredClone(x);
 const check=(ok,label)=>{if(!ok)throw Error('T405 '+label)};
 check(live instanceof LiveConnection&&ui instanceof GrowthUI,'production instances');
 const banner=document.createElement('p');banner.id='t405-banner';banner.style='background:#8b1616;color:white;padding:12px;font-weight:bold';
 banner.textContent='OFFLINE / SYNTHETIC · 合成角色、属性与收据 · NO ACTUAL GROWTH OPERATION';
 document.getElementById('role-panel').prepend(banner);
 const h=window.__t405={live,ui,posts:[],events:[],settlers:[],reads:0,refreshes:0,eventId:0,checks:[],check,
  item(slot,item=9004){return {slot,item,count:1,option:item===9004?8:0,option_level:item===9004?10:0,duration:0,synergy:item===9004?194:0,synergy_level:item===9004?24:0}},
  profile(item,required_level){return {item,required_level,allowed_slots:[6],ordinary:true,can_equip_type:true}},
  state(epoch=405,variant="normal"){
   const cell=[...worldPreview.data.spawn],map=worldPreview.data.map;check(map==='057','normal map 057');
   const s={epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
    latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now()}],
    world:{map,map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,profile:MapCollision.PROFILE,map_sha256:worldPreview.data.region_metadata.source_sha256['map/'+map+'.xmp'],width:256,height:256,flags_b64:worldPreview.data.flags_b64,metadata_b64:worldPreview.data.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE},clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},player:{entity_id:9,name:'SYNTHETIC T405',type:0,color:8569,level:7,free_points:2,stats:[999,21,32,43,54,65,76,87,98,109,16,8,20,12],hp:16,max_hp:20,mp:8,max_mp:12,gold:1000,appearance:0,budget:4,experience:'9007199254740993'},
     pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[],skill_points:0,pet_roster_revision:1,pets:{},
     inventory:{pocket:{3:h.item(3)},equipment:{}},
     entities:{'5:7':{key:'5:7',kind:5,id:7,resource:90,cell,budget:0}},drops:{},pickup_pending:{},combat:{target:null}},
    shop_capabilities:{90:{open:true,map:'057',name:'合成普通道具商人90'}},
    equipment_capabilities:{items:{5910:h.profile(5910,5),6162:h.profile(6162,102),9004:h.profile(9004,140)}},equipment_operation:null,equipment_operations:[]};
   s.growth_operation=null;s.growth_operations=[];
   if(variant==='zero')s.world.player.free_points=0;
   if(variant==='missing')delete s.world.player.free_points;
   return s;
  },
  async seed(epoch,variant='normal'){live.close();await live.sync(h.state(epoch,variant),live.generation);worldPreview.setPaused(true);check(ui.world===worldPreview.liveWorld,'normal hydration')},
  receipt(index,status='pending'){
   const b=h.posts[index].body;return {kind:'allocate_stat',...clone(b),status,
    observed:status==='confirmed'?{stats:[999,29,37,47,59,65,76,87,98,109,17,9,23,15],free_points:b.expected.free_points-1,budget:5}:null};
  },
  async event(e,stream=live.generation){e={...clone(e),id:++h.eventId,epoch:e.epoch??live.epoch};h.events.push({...e,stream,synthetic:true});await live.event(e,stream)},
  async emit(operation,epoch=live.epoch,stream=live.generation){await h.event({type:'growth_operation',epoch,operation},stream)},
  async bc(index){const o=h.receipt(index,'confirmed').observed;await h.event({type:'player_stats',actor_kind:3,...o,hp:o.stats[10],max_hp:o.stats[12]})},
  settle(index,result){const s=h.settlers[index];check(s&&!s.done,'one HTTP settlement');s.done=true;result==='error'?s.reject(Error('synthetic late HTTP error')):s.resolve(result)},
  done(name){h.checks.push({name,passed:true,synthetic:true})}
 };
 live.post=(path,body)=>{check(['/api/player/allocate','/api/npc/close'].includes(path),'only expected mock POST');h.posts.push({path,body:clone(body),synthetic:true,actual_network:false});return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}))};
 live.get=async path=>{check(path==='/api/state','only mock state read');h.reads++;return clone(h.refreshState)};
 window.EventSource=class{constructor(path){check(path==='/api/events','mock events only');h.refreshes++;queueMicrotask(async()=>{try{await this.onopen();h.refreshed=true}catch(e){h.refreshError=String(e)}})}close(){this.closed=true}};
 return {normal_index:true,production_ui:true,production_live_connection:true,production_dispatcher:true,transport:'in_memory_only',synthetic:true};
}"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scenarios(page, out, report):
    def check(expression):
        page.evaluate('()=>__t405.check(' + expression + ',' + json.dumps(expression) + ')')

    def done(name):
        page.evaluate('(name)=>__t405.done(name)', name)

    def seed(epoch, variant='normal'):
        page.evaluate('([e,v])=>__t405.seed(e,v)', [epoch, variant])

    def capture(name):
        page.locator('#role-panel').scroll_into_view_if_needed()
        assert page.locator('#t405-banner').is_visible()
        page.screenshot(path=str(out / name))
        report['screenshots'].append(name)

    def values(expected):
        for attribute, value in zip(['power','quick','accuracy','luck'], expected):
            assert page.locator('#role-'+attribute).inner_text()==str(value)

    def combat(attack, hit, evasion):
        for key,value in [('attack',attack),('hit-rate',hit),('evasion',evasion)]:
            assert page.locator('#role-'+key).inner_text()==str(value)

    role=page.locator('#role-panel')
    toolbar=page.locator('[data-panel-target="role-panel"]')
    assert role.is_hidden()
    toolbar.click()
    assert role.is_visible()
    check('document.activeElement.id==="role-panel"')
    page.keyboard.press('y')
    assert role.is_hidden()
    check('document.activeElement===document.querySelector(\'[data-panel-target="role-panel"]\')')
    # The legacy pet checkbox is hidden when the party selector is mounted.
    page.locator('#bgm-enabled').focus()
    check('document.activeElement.id==="bgm-enabled"')
    page.keyboard.press('y')
    assert role.is_hidden()
    toolbar.focus()
    page.keyboard.press('Shift+Y')
    assert role.is_visible()
    check('document.activeElement.id==="role-panel" && __t405.posts.length===0')
    done('normal role toolbar and Y toggle/focus; focused input retains Y; zero transport')

    for epoch, variant, shown in [(405,'zero','0'),(406,'missing','待同步')]:
        seed(epoch,variant)
        values([21,32,43,54])
        combat('99~110',108,108)
        assert page.locator('#role-free-points').inner_text()==shown
        assert page.locator('#role-vitals').inner_text()=='HP 16/20 · MP 8/12'
        for attribute in ['power','quick','accuracy','luck']:
            assert page.locator('#growth-'+attribute).is_disabled()
        assert page.locator('#growth-confirm').is_disabled()
        check('__t405.posts.length===0')
    done('four original labels use actual stats indices 1..4, not index 0; zero and missing free points lock all allocations')

    seed(407)
    page.locator('[data-panel-target="shop-panel"]').click()
    page.locator('#shop-list').select_option('5:7')
    assert page.locator('#shop-open').is_enabled()
    for attribute,label,value in [('power','力量',21),('quick','敏捷',32),('accuracy','准确',43),('luck','幸运',54)]:
        assert page.locator('#growth-'+attribute).inner_text()==label+' +1'
        page.locator('#growth-'+attribute).click()
        preview=page.locator('#growth-preview').inner_text()
        assert f'为{label}分配 1 点' in preview and f'当前实际值 {value}' in preview
        assert page.locator('#growth-confirm').is_enabled()
        assert page.locator('#shop-open').is_disabled()
        check('shopUI.locked() && inventoryTransferUI.locked() && equipmentUI.gate()!==""')
        page.locator('#growth-cancel').click()
        assert page.locator('#shop-open').is_enabled()
        check('__t405.posts.length===0 && !__t405.ui.busy')
    done('each actual attribute button previews correct value and one-point cost; cancel emits zero POST and repaints shared locks')

    page.locator('#growth-power').click()
    capture('01-desktop-growth-preview.png')
    page.locator('#growth-confirm').click(click_count=2,delay=30)
    check('__t405.posts.length===1 && __t405.posts[0].path==="/api/player/allocate"')
    check('JSON.stringify(Object.keys(__t405.posts[0].body).sort())===JSON.stringify(["attribute","epoch","expected","request_id"])')
    check('__t405.posts[0].body.attribute==="power" && JSON.stringify(__t405.posts[0].body.expected)===JSON.stringify({level:7,free_points:2,stats:__t405.state(407).world.player.stats})')
    values([21,32,43,54])
    check('__t405.ui.world.player.free_points===2 && __t405.ui.busy && shopUI.locked()')
    page.locator('[data-panel-close="role-panel"]').click()
    check('__t405.ui.busy && __t405.posts.length===1')
    toolbar.click()
    page.evaluate('()=>__t405.bc(0)')
    values([29,37,47,59])
    combat('103~114',112,113)
    assert page.locator('#role-free-points').inner_text()=='1'
    check('__t405.ui.operation===null && __t405.ui.busy && __t405.refreshes===0')
    assert '服务器已确认消耗' not in page.locator('#growth-status').inner_text()
    capture('02-bc-before-receipt-pending.png')
    page.evaluate('()=>__t405.emit({...__t405.receipt(0,"confirmed"),request_id:"synthetic-wrong-request"})')
    check('__t405.ui.operation===null && __t405.ui.busy')
    page.evaluate('async()=>{await __t405.emit(__t405.receipt(0,"confirmed"));__t405.settle(0,"error")}')
    page.wait_for_function('!growthUI.busy')
    check('__t405.ui.operation.status==="confirmed" && !shopUI.locked() && !inventoryTransferUI.locked() && __t405.refreshes===0')
    assert page.locator('#shop-open').is_enabled()
    assert '服务器已确认消耗 1 自由属性点' in page.locator('#growth-status').inner_text()
    capture('03-matching-receipt-confirmed.png')
    done('double confirm sends one exact allocation; no predicted values; fold preserves flight; BC actual non-plus-one values alone stay pending; matching SSE wins late HTTP error and releases shared controls')

    seed(408)
    page.evaluate("""()=>__t405.event({type:'player_growth',actor_kind:3,experience:'18446744073709551615'})""")
    page.evaluate("""()=>__t405.event({type:'player_growth',actor_kind:3,level:8,free_points:5,base_experience:'9007199254740993',next_experience:'9007199254741993',stats:[600,101,202,303,404,65,76,87,98,109,31,17,41,27],hp:31,max_hp:41})""")
    values([101,202,303,404])
    combat('157~168',368,278)
    assert page.locator('#role-level').inner_text()=='8'
    assert page.locator('#role-free-points').inner_text()=='5'
    assert page.locator('#role-vitals').inner_text()=='HP 31/41 · MP 17/27'
    check('__t405.ui.world.player.budget===4 && __t405.ui.world.player.experience==="18446744073709551615" && __t405.ui.world.player.base_experience==="9007199254740993" && __t405.posts.length===1')
    page.set_viewport_size({'width':390,'height':844})
    page.locator('#growth-luck').click()
    check('__t405.ui.choice.expected.level===8 && __t405.ui.choice.expected.free_points===5 && __t405.ui.choice.expected.stats[4]===404')
    report['narrow_layout']=page.evaluate('()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')
    assert report['narrow_layout']['scrollWidth']<=391
    for selector in ['#growth-power','#growth-quick','#growth-accuracy','#growth-luck','#growth-confirm','#growth-cancel']:
        page.locator(selector).scroll_into_view_if_needed()
        box=page.locator(selector).bounding_box()
        assert box and box['x']>=0 and box['x']+box['width']<=391
    capture('04-narrow-b8-next-preview.png')
    page.locator('#growth-cancel').click()
    done('authoritative synthetic B6/B8 uses normal dispatcher: level/free-points/stats/vitals replace without BC, u64 strings and budget retained; next preview uses new values; 390px controls fit')

    page.locator('#growth-quick').click()
    page.locator('#growth-confirm').click()
    old_stream=page.evaluate('worldPreview.live.generation')
    seed(409)
    page.evaluate("""async oldStream=>{const h=__t405;h.settle(1,'error');await h.emit(h.receipt(1,'confirmed'),408);await h.emit({...h.receipt(1,'confirmed'),epoch:409},409,oldStream);await h.event({type:'player_stats',epoch:408,actor_kind:3,stats:h.receipt(1,'confirmed').observed.stats,free_points:4,budget:5,hp:17,max_hp:23})}""",old_stream)
    check('__t405.ui.operation===null && !__t405.ui.busy && __t405.live.epoch===409 && __t405.refreshes===0 && __t405.ui.world.player.free_points===2')
    values([21,32,43,54])
    combat('99~110',108,108)
    done('new epoch isolates late HTTP, old-epoch receipt and BC, and old-stream receipt; no refresh or replay')

    page.locator('#growth-accuracy').click()
    page.locator('#growth-confirm').click()
    page.evaluate("""()=>{const h=__t405;h.refreshState=h.state(409);h.refreshState.growth_operations=[h.receipt(2,'unconfirmed')];h.refreshState.growth_operation={...h.receipt(2,'confirmed'),request_id:'synthetic-other-tab'};h.settle(2,'error')}""")
    page.wait_for_function('__t405.refreshed')
    check('__t405.reads===1 && __t405.refreshes===1 && __t405.posts.length===3 && __t405.ui.operation.request_id===__t405.posts[2].body.request_id && __t405.ui.operation.status==="unconfirmed" && __t405.ui.busy && !__t405.refreshError')
    page.evaluate('async()=>{await __t405.emit(__t405.receipt(2,"unconfirmed"));await __t405.emit(__t405.receipt(2,"confirmed"))}')
    check('__t405.reads===1 && __t405.refreshes===1 && __t405.posts.length===3 && __t405.ui.operation.status==="unconfirmed" && __t405.ui.busy')
    assert page.locator('#growth-confirm').is_disabled()
    capture('05-narrow-unconfirmed-readonly.png')
    done('unknown HTTP performs one production read-only refresh; same-epoch history finds own receipt before latest other-tab; unconfirmed remains locked despite contradictory terminal; zero replay')

    prior=page.evaluate('()=>({...__t405.receipt(2,"unconfirmed"),prior_session:true})')
    page.evaluate("""async prior=>{const h=__t405;h.live.close();const s=h.state(410);s.growth_operation=prior;await h.live.sync(s,h.live.generation);worldPreview.setPaused(true)}""",prior)
    assert '上次操作记录' in page.locator('#growth-status').inner_text()
    check('__t405.ui.previousOperation.prior_session && !__t405.ui.busy && __t405.posts.length===3')
    assert page.locator('#growth-power').is_enabled()
    done('prior-session receipt appears as read-only history in new entry without confirming current action, inheriting locks or resubmitting')

    page.evaluate("""()=>__t405.event({type:'npc_session',state:{pending:null,uncertain:false,dialog:{npc:7,resource:90,revision:1,request_id:'synthetic-npc-close',text:'SYNTHETIC close timing',text_encoding_valid:true,options:[]}},result:{request_id:'synthetic-npc-close',status:'received'}})""")
    page.locator('#npc-close').click()
    page.evaluate("""()=>__t405.event({type:'npc_session',state:{pending:null,dialog:null,uncertain:false},result:{request_id:'synthetic-npc-close',status:'closed'}})""")
    assert page.locator('#growth-power').is_disabled()
    page.evaluate('()=>__t405.settle(3,{closed:true})')
    page.wait_for_function('!npcUI.busy')
    assert page.locator('#growth-power').is_enabled()
    check('__t405.ui.gate()==="" && __t405.posts.length===4')
    done('sibling NPC close SSE before HTTP holds growth button; production finally repaints and releases without extra event or manual paint')
    page.evaluate('()=>growthUI.clear()')
    combat('待同步','待同步','待同步')
    check('__t405.posts.length===4')
    done('original combat display formulas follow snapshot/BC/B8, preserve epoch isolation and clear without new requests')
    report['synthetic_results']=page.evaluate('()=>({checks:__t405.checks,posts:__t405.posts,events:__t405.events,reads:__t405.reads,refreshes:__t405.refreshes,all_http_settled:__t405.settlers.every(s=>s.done),forbidden:__t405Forbidden})')
    assert len(report['synthetic_results']['checks'])==10
    assert report['synthetic_results']['all_http_settled']
    assert not report['synthetic_results']['forbidden']


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, help='Fresh var/t405-growth-browser-* directory')
    args=parser.parse_args(argv)
    out=(ROOT/args.output).resolve()
    if out.parent!=ROOT/'var' or not out.name.startswith('t405-growth-browser-') or out.exists():
        parser.error('output must be a fresh var/t405-growth-browser-* directory')
    web=Path(os.environ.get('LRMM_WEB_ROOT',str(ROOT/'web'))).resolve()
    if not (web/'index.html').is_file():parser.error('LRMM_WEB_ROOT must contain normal web/index.html')
    out.mkdir(parents=True)
    report={'status':'running','synthetic':True,'actual_game_server':False,'actual_browser':False,
            'started_utc':datetime.now(timezone.utc).isoformat(),'web_root':str(web),
            'screenshots':[],'static_requests':[],'static_response_sha256':{},'blocked_requests':[],'errors':[],
            'source_sha256':{str(Path(__file__).resolve()):sha(Path(__file__))},'cleanup':{},
            'boundaries':['Synthetic growth/player stats/snapshots/SSE/HTTP only; no real allocation, packets or persistence evidence.',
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
        page.on('console',lambda m:report['errors'].append('console: '+m.text) if m.type=='error' else None)
        def response(res):
            target=static_path(res.request.method,res.url)
            if target and res.status==200:
                digest=hashlib.sha256(res.body()).hexdigest()
                report['static_response_sha256'][urlsplit(res.url).path]=digest
                assert digest==report['source_sha256'][str(target)]
        page.on('response',response)
        page.goto(origin+'/',wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.growthUI')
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
                report['synthetic_results']=page.evaluate('()=>window.__t405?({checks:__t405.checks,posts:__t405.posts,events:__t405.events,forbidden:__t405Forbidden}):null')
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
