"""T417 actual Chrome + normal page + synthetic skill-allocation events only.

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
import subprocess
from pathlib import Path
import threading
import time
import traceback
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
GUARD = """(()=>{
 window.__t417Forbidden=[];
 const deny=kind=>{__t417Forbidden.push(kind);throw Error('T417 forbidden '+kind)};
 window.fetch=()=>deny('fetch');
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 window.EventSource=class{constructor(){deny('unconfigured EventSource')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
})()"""
SETUP = """()=>{
 const live=worldPreview.live,ui=skillAllocationUI,clone=x=>structuredClone(x);
 const check=(ok,label)=>{if(!ok)throw Error('T417 '+label)};
 check(live instanceof LiveConnection&&ui instanceof SkillAllocationUI,'production instances');
 const banner=document.createElement('p');banner.id='t417-banner';banner.style='background:#8b1616;color:white;padding:12px;font-weight:bold';
 banner.textContent='OFFLINE / SYNTHETIC · 合成技能、SP 与收据 · NO ACTUAL ALLOCATION';
 document.getElementById('skills-panel').prepend(banner);
 const h=window.__t417={live,ui,posts:[],events:[],settlers:[],reads:0,refreshes:0,eventId:0,checks:[],check,
  item(slot,item=9004){return {slot,item,count:1,option:item===9004?8:0,option_level:item===9004?10:0,duration:0,synergy:item===9004?194:0,synergy_level:item===9004?24:0}},
  profile(item,required_level){return {item,required_level,allowed_slots:[6],ordinary:true,can_equip_type:true}},
  state(epoch=405,variant="normal"){
   const cell=[...worldPreview.data.spawn],map=worldPreview.data.map;check(map==='057','normal map 057');
   const s={epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
    latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now()}],
    world:{map,map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,profile:MapCollision.PROFILE,map_sha256:worldPreview.data.region_metadata.source_sha256['map/'+map+'.xmp'],width:256,height:256,flags_b64:worldPreview.data.flags_b64,metadata_b64:worldPreview.data.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE},clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},player:{entity_id:9,name:'SYNTHETIC T417',type:0,color:8569,level:7,free_points:2,stats:[999,21,32,43,54,65,76,87,98,109,16,8,20,12],hp:16,max_hp:20,mp:8,max_mp:12,gold:1000,appearance:0,budget:4,experience:'9007199254740993'},
     pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[{skill:1,level:1,allocated_sp:3},{skill:6,level:5,allocated_sp:70}],skill_points:90,pet_roster_revision:1,pets:{},
     inventory:{pocket:{3:h.item(3)},equipment:{}},
     entities:{'5:7':{key:'5:7',kind:5,id:7,resource:90,cell,budget:0}},drops:{},pickup_pending:{},combat:{target:null}},
    shop_capabilities:{90:{open:true,map:'057',name:'合成普通道具商人90'}},
    equipment_capabilities:{items:{5910:h.profile(5910,5),6162:h.profile(6162,102),9004:h.profile(9004,140)}},equipment_operation:null,equipment_operations:[]};
   s.skill_allocation_operation=null;s.skill_allocation_operations=[];
   s.skill_allocation_capabilities={skills:{1:{skill:1,max_level:4,thresholds:[3,8,16,24]},6:{skill:6,max_level:5,thresholds:[4,13,27,46,70]}}};
   if(variant==='zero')s.world.skill_points=0;
   if(variant==='empty')s.world.skills=[];
   if(variant==='max')s.world.skills=[{skill:6,level:5,allocated_sp:70}];
   return s;
  },
  async seed(epoch,variant='normal'){live.close();await live.sync(h.state(epoch,variant),live.generation);worldPreview.setPaused(true);check(ui.world===worldPreview.liveWorld,'normal hydration')},
  receipt(index,status='pending'){
   const b=h.posts[index].body;return {kind:'allocate_skill_sp',...clone(b),status,
    observed:status==='confirmed'?{skill_points:89,result:{status:0,success:[{skill:1,level:1,allocated_sp:4}],failure:[]}}:null};
  },
  async event(e,stream=live.generation){e={...clone(e),id:++h.eventId,epoch:e.epoch??live.epoch};h.events.push({...e,stream,synthetic:true});await live.event(e,stream)},
  async emit(operation,epoch=live.epoch,stream=live.generation){await h.event({type:'skill_allocation_operation',epoch,operation},stream)},
  async projection(points,allocated,epoch=live.epoch,stream=live.generation){await h.event({type:'skills_state',epoch,complete:true,skill_points:points,skills:[{skill:1,level:1,allocated_sp:allocated},{skill:6,level:5,allocated_sp:70}]},stream)},
  settle(index,result){const s=h.settlers[index];check(s&&!s.done,'one HTTP settlement');s.done=true;result==='error'?s.reject(Error('synthetic late HTTP error')):s.resolve(result)},
  done(name){h.checks.push({name,passed:true,synthetic:true})}
 };
 live.post=(path,body)=>{check(path==='/api/skills/allocate','only expected mock POST');h.posts.push({path,body:clone(body),synthetic:true,actual_network:false});return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}))};
 live.get=async path=>{check(path==='/api/state','only mock state read');h.reads++;return clone(h.refreshState)};
 window.EventSource=class{constructor(path){check(path==='/api/events','mock events only');h.refreshes++;queueMicrotask(async()=>{try{await this.onopen();h.refreshed=true}catch(e){h.refreshError=String(e)}})}close(){this.closed=true}};
 return {normal_index:true,production_ui:true,production_live_connection:true,production_dispatcher:true,transport:'in_memory_only',synthetic:true};
}"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scenarios(page, out, report):
    def check(expression):
        page.evaluate('()=>__t417.check(' + expression + ',' + json.dumps(expression) + ')')

    def done(name):
        page.evaluate('(name)=>__t417.done(name)', name)

    def seed(epoch, variant='normal'):
        page.evaluate('([e,v])=>__t417.seed(e,v)', [epoch, variant])

    def choose(points=1):
        page.locator('#skill-allocation-select').select_option('1')
        page.locator('#skill-allocation-points').fill(str(points))

    def capture(name):
        page.locator('#skills-panel').scroll_into_view_if_needed()
        assert page.locator('#t417-banner').is_visible()
        page.locator('#skills-panel').screenshot(path=str(out / name))
        report['screenshots'].append(name)

    def actual(points, allocated):
        assert page.locator('#skills-points').inner_text()==f'可用技能点 {points}'
        assert f'等级 1 · 已投入 {allocated} 点' in page.locator('#skills-list [data-skill="1"] summary').inner_text()
        check(f'__t417.ui.world.skill_points==={points} && __t417.ui.world.skills[0].allocated_sp==={allocated}')

    panel=page.locator('#skills-panel')
    toolbar=page.locator('#skills-toggle')
    # In the 1707 layout the field menu is unavailable at the login screen.
    # Preserve the original pre-entry exercise on the archived layout.
    field=page.locator('.native-menu').count()>0
    if field:
        seed(416)
        assert toolbar.is_visible()
    assert panel.is_hidden()
    toolbar.click()
    assert panel.is_visible()
    page.keyboard.press('i')
    assert panel.is_hidden()
    page.keyboard.press('Shift+I')
    assert panel.is_visible()
    check('__t417.posts.length===0')
    done('normal skills toolbar and I/Shift+I open and close production panel; zero transport')

    for epoch,variant,reason in [(417,'zero','没有可分配'),(418,'empty','没有已学技能'),(419,'max','满级')]:
        seed(epoch,variant)
        assert page.locator('#skill-allocation-confirm').is_disabled()
        if variant=='max':
            assert page.locator('#skill-allocation-select option[value="6"]').is_disabled()
            assert reason in page.locator('#skill-allocation-select option[value="6"]').inner_text()
        else:
            assert page.locator('#skill-allocation-select').is_disabled()
            assert reason in page.locator('#skill-allocation-status').inner_text()
        check('__t417.posts.length===0 && !__t417.ui.busy')
    done('zero SP, no learned skills and full-level option are visibly unavailable; capability never invents learned skill')

    seed(420)
    page.locator('[data-panel-target="role-panel"]').click()
    page.locator('[data-panel-target="shop-panel"]').click()
    page.locator('#shop-list').select_option('5:7')
    assert page.locator('#shop-open').is_enabled()
    if field:
        # The toolbar brings an existing obscured skill panel to the front.
        toolbar.click()
        assert panel.is_visible() and panel.get_attribute('data-front') is not None
    for points,expected in [(1,{'level':1,'allocated_sp':4,'spent':1,'remaining':89}),(13,{'level':3,'allocated_sp':16,'spent':13,'remaining':77}),(90,{'level':4,'allocated_sp':24,'spent':21,'remaining':69})]:
        choose(points)
        check('JSON.stringify(__t417.ui.choice.preview)===JSON.stringify('+json.dumps(expected)+')')
        preview=page.locator('#skill-allocation-preview').inner_text()
        assert '当前等级 1，累计投入 3 SP，可用 90 SP' in preview
        assert f'预计实际消费 {expected["spent"]} SP' in preview
        assert ('等级不变（1）' if points==1 else f'等级 1 → {expected["level"]}') in preview
        if points==90:assert '封顶少耗 69 SP' in preview
        actual(90,3)
        assert page.locator('#skill-allocation-confirm').is_enabled()
        assert page.locator('#shop-open').is_disabled()
        assert page.locator('#growth-power').is_disabled()
        check('shopUI.locked() && inventoryTransferUI.locked() && equipmentUI.gate()!==""')
        page.locator('#skill-allocation-cancel').click()
        assert page.locator('#shop-open').is_enabled()
        assert page.locator('#growth-power').is_enabled()
        check('__t417.posts.length===0 && !__t417.ui.busy')
    choose()
    page.locator('#skill-allocation-points').focus()
    page.keyboard.press('i')
    assert panel.is_visible()
    toolbar.focus()
    page.keyboard.press('i')
    assert panel.is_hidden()
    check('__t417.ui.choice===null && !__t417.ui.busy && __t417.posts.length===0')
    assert page.locator('#shop-open').is_enabled()
    toolbar.click()
    if field:
        page.locator('[data-panel-target="role-panel"]').click()
    page.locator('#growth-power').click()
    assert page.locator('#skill-allocation-select').is_disabled()
    page.locator('#growth-cancel').click()
    assert page.locator('#skill-allocation-select').is_enabled()
    if field:
        page.locator('[data-panel-close="role-panel"]').click()
        page.locator('[data-panel-target="shop-panel"]').click()
        page.locator('[data-panel-close="shop-panel"]').click()
    done('unchanged-level, multi-level and capped lower-spend previews preserve actual values; cancel and I-close send nothing; shared locks repaint both ways')

    choose()
    capture('01-desktop-skill-preview.png')
    page.locator('#skill-allocation-confirm').click(click_count=2,delay=30)
    check('__t417.posts.length===1 && __t417.posts[0].path==="/api/skills/allocate"')
    check('JSON.stringify(Object.keys(__t417.posts[0].body).sort())===JSON.stringify(["epoch","expected","points","request_id","skill"])')
    check('__t417.posts[0].body.epoch===420 && __t417.posts[0].body.skill===1 && __t417.posts[0].body.points===1 && /^[A-Za-z0-9_-]{1,80}$/.test(__t417.posts[0].body.request_id) && JSON.stringify(__t417.posts[0].body.expected)===JSON.stringify({level:1,allocated_sp:3,skill_points:90})')
    actual(90,3)
    toolbar.click()
    assert panel.is_hidden()
    check('__t417.ui.busy && __t417.posts.length===1')
    toolbar.click()
    page.evaluate('()=>__t417.emit(__t417.receipt(0))')
    page.evaluate('()=>__t417.projection(89,3)')
    actual(89,3)
    check('__t417.ui.operation.status==="pending" && __t417.ui.busy')
    capture('02-46-projection-still-pending.png')
    page.evaluate('()=>__t417.projection(89,4)')
    actual(89,4)
    check('__t417.ui.operation.status==="pending" && __t417.ui.busy')
    page.evaluate('()=>__t417.emit({...__t417.receipt(0,"confirmed"),request_id:"synthetic-wrong-request"})')
    check('__t417.ui.operation.status==="pending" && __t417.ui.busy')
    page.evaluate('async()=>{await __t417.emit(__t417.receipt(0,"confirmed"));__t417.settle(0,"error")}')
    page.wait_for_function('!skillAllocationUI.busy')
    actual(89,4)
    check('__t417.ui.operation.status==="confirmed" && __t417.refreshes===0 && !shopUI.locked() && !inventoryTransferUI.locked()')
    assert page.locator('#shop-open').is_enabled()
    assert page.locator('#growth-power').is_enabled()
    assert '分配成功，等级未变；实际消费 1 SP' in page.locator('#skill-allocation-status').inner_text()
    capture('03-sse-confirmed-before-http.png')
    done('double confirm emits one exact POST; fold preserves flight; 46/47 public projections alone stay pending and never predict each other; matching SSE terminal beats late HTTP error and unlocks siblings')

    seed(421)
    choose()
    page.locator('#skill-allocation-confirm').click()
    old_stream=page.evaluate('worldPreview.live.generation')
    seed(422)
    page.evaluate("""async oldStream=>{const h=__t417;h.settle(1,'error');await h.emit(h.receipt(1,'confirmed'),421);await h.emit({...h.receipt(1,'confirmed'),epoch:422},422,oldStream);await h.projection(89,4,421);await h.projection(89,4,422,oldStream)}""",old_stream)
    actual(90,3)
    check('__t417.ui.operation===null && !__t417.ui.busy && __t417.live.epoch===422 && __t417.refreshes===0 && __t417.posts.length===2')
    done('new epoch rejects old HTTP, old-epoch and old-stream receipts and skill projections without replay or refresh')

    page.set_viewport_size({'width':390,'height':844})
    choose(90)
    report['narrow_layout']=page.evaluate('()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')
    report['narrow_overflow']=page.evaluate('()=>[...document.querySelectorAll("#skills-panel *")].map(e=>({id:e.id,tag:e.tagName,x:e.getBoundingClientRect().x,width:e.getBoundingClientRect().width,right:e.getBoundingClientRect().right})).filter(e=>e.right>innerWidth)')
    report['narrow_controls']={}
    for selector in ['#skill-allocation-select','#skill-allocation-points','#skill-allocation-confirm','#skill-allocation-cancel']:
        node=page.locator(selector)
        node.scroll_into_view_if_needed()
        assert node.is_visible()
        box=node.bounding_box()
        assert box
        report['narrow_controls'][selector]=box
    capture('04-narrow-capped-preview.png')
    page.locator('#skill-allocation-cancel').click()

    choose()
    page.locator('#skill-allocation-confirm').click()
    page.evaluate("""()=>{const h=__t417;h.refreshState=h.state(422);h.refreshState.skill_allocation_operations=[h.receipt(2,'unconfirmed')];h.refreshState.skill_allocation_operation={...h.receipt(2,'confirmed'),request_id:'synthetic-other-tab'};h.settle(2,'error')}""")
    page.wait_for_function('__t417.refreshed')
    check('__t417.reads===1 && __t417.refreshes===1 && __t417.posts.length===3 && __t417.ui.operation.request_id===__t417.posts[2].body.request_id && __t417.ui.operation.status==="unconfirmed" && __t417.ui.busy && !__t417.refreshError')
    page.evaluate('async()=>{await __t417.emit(__t417.receipt(2,"unconfirmed"));await __t417.emit(__t417.receipt(2,"confirmed"))}')
    actual(90,3)
    check('__t417.reads===1 && __t417.refreshes===1 && __t417.posts.length===3 && __t417.ui.operation.status==="unconfirmed" && __t417.ui.busy')
    assert page.locator('#skill-allocation-confirm').is_disabled()
    capture('05-narrow-unknown-readonly.png')
    done('unknown HTTP uses one production LiveConnection read-only refresh; own history precedes unrelated latest receipt; unknown stays locked without resubmission')

    prior=page.evaluate('()=>({...__t417.receipt(2,"unconfirmed"),prior_session:true})')
    page.evaluate("""async prior=>{const h=__t417;h.live.close();const s=h.state(423);s.skill_allocation_operation=prior;await h.live.sync(s,h.live.generation);worldPreview.setPaused(true)}""",prior)
    assert '上次操作记录' in page.locator('#skill-allocation-status').inner_text()
    check('__t417.ui.previousOperation.prior_session && !__t417.ui.busy && __t417.posts.length===3')
    assert page.locator('#skill-allocation-select').is_enabled()
    actual(90,3)
    done('prior-session receipt is read-only history in new entry, with no inherited lock, current confirmation or resend')
    assert report['narrow_layout']['scrollWidth']<=391, report['narrow_layout']
    for box in report['narrow_controls'].values():
        assert box['x']>=0 and box['x']+box['width']<=391 and box['y']>=0 and box['y']+box['height']<=845, box
    done('390px panel has no horizontal overflow; selector, SP input, confirm and cancel are visible within viewport after normal scrolling')
    report['synthetic_results']=page.evaluate('()=>({checks:__t417.checks,posts:__t417.posts,events:__t417.events,reads:__t417.reads,refreshes:__t417.refreshes,all_http_settled:__t417.settlers.every(s=>s.done),forbidden:__t417Forbidden})')
    assert len(report['synthetic_results']['checks'])==8
    assert report['synthetic_results']['all_http_settled']
    assert not report['synthetic_results']['forbidden']


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', default='51d480d', help='Reviewed production web source commit')
    parser.add_argument('--output', required=True, help='Fresh var/t417-skill-allocation-browser-* directory')
    args=parser.parse_args(argv)
    out=(ROOT/args.output).resolve()
    if out.parent!=ROOT/'var' or not out.name.startswith('t417-skill-allocation-browser-') or out.exists():
        parser.error('output must be a fresh var/t417-skill-allocation-browser-* directory')
    web=Path(os.environ.get('LRMM_WEB_ROOT',str(ROOT/'web'))).resolve()
    if not (web/'index.html').is_file():parser.error('LRMM_WEB_ROOT must contain normal web/index.html')
    out.mkdir(parents=True)
    (out/'test-source.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'running','synthetic':True,'actual_game_server':False,'actual_browser':False,
            'started_utc':datetime.now(timezone.utc).isoformat(),'web_root':str(web),
            'screenshots':[],'static_requests':[],'static_response_sha256':{},'blocked_requests':[],'errors':[],
            'source_sha256':{str(Path(__file__).resolve()):sha(Path(__file__))},'cleanup':{},
            'boundaries':['Synthetic skills/SP/snapshots/SSE/HTTP only; 46/47 names denote public projections, not parsed packets. No real allocation or persistence evidence.',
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
        def response(res):
            target=static_path(res.request.method,res.url)
            if target and res.status==200:
                digest=hashlib.sha256(res.body()).hexdigest()
                report['static_response_sha256'][urlsplit(res.url).path]=digest
                assert digest==report['source_sha256'][str(target)]
        page.on('response',response)
        page.goto(origin+'/',wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.skillAllocationUI')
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
                report['synthetic_results']=page.evaluate('()=>window.__t417?({checks:__t417.checks,posts:__t417.posts,events:__t417.events,reads:__t417.reads,refreshes:__t417.refreshes,all_http_settled:__t417.settlers.every(s=>s.done),forbidden:__t417Forbidden}):null')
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
