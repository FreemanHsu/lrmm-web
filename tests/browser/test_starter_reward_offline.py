"""T246 actual Chrome + normal index + production StarterRewardUI/NpcUI, SYNTHETIC transport only.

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
_spec = importlib.util.spec_from_file_location('t246_static_guard', Path(__file__).with_name('test_hair_avatar_offline.py'))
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
    if out.parent != ROOT/'var' or not out.name.startswith('t246-starter-reward-browser-') or out.exists():
        raise ValueError('Fresh dedicated output required')
    return out


def hashes():
    files = _guard.static_files()
    sources = [ROOT/'tests/js/test_starter_reward_ui.js', ROOT/'tests/js/test_starter_reward_transport.js', Path(__file__), Path(__file__).with_name('test_hair_avatar_offline.py'),
               ROOT/'tests/unit/test_starter_reward_browser_harness.py']
    return {str(p.relative_to(ROOT)):sha(p) for p in files+sources}


# The browser still loads every production script through the normal index.
# Only transport is replaced; no PetUI/LiveConnection state machine is copied.
GUARD_JS = """(()=>{
 window.__t246Forbidden=[];
 const deny=kind=>{window.__t246Forbidden.push(kind);throw Error('T246 forbidden transport: '+kind)};
 window.fetch=()=>deny('fetch');
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 window.EventSource=class{constructor(){deny('unconfigured EventSource')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
})()"""

SETUP_JS = """()=>{
 const live=worldPreview.live,ui=window.starterRewardUI,clone=x=>structuredClone(x),PROFILE='starter383-first-grant-v1';
 const check=(value,label)=>{if(!value)throw Error('T246 '+label)};
 check(ui instanceof StarterRewardUI&&npcUI instanceof NpcUI&&live instanceof LiveConnection,'production instances');
 const section=document.createElement('section');section.id='t246-offline';
 section.style='border:5px solid #db2222;background:#14272c;color:#fff;padding:16px;max-width:950px;margin:20px auto';
 const banner=document.createElement('h2');banner.id='t246-banner';
 banner.style='background:#a00000;color:white;padding:14px;margin:0 0 16px;font:bold 20px sans-serif';
 banner.textContent='OFFLINE / SYNTHETIC — 合成 UI 验收 — NO ACTUAL GAME';
 const note=document.createElement('p');note.textContent='正常 index / 生产组件。NPC菜单、收据、物品、宠物与资产全部合成；没有实际领取、复活、保存或游戏 API。';
 section.append(banner,note,document.getElementById('npc-list').closest('section'),document.getElementById('starter-reward-panel'));document.body.append(section);
 const h=window.__t246={live,ui,requests:[],attemptedPosts:[],events:[],streams:[],checks:[],settlers:[],refreshes:0,eventId:0,check,
  candidate(epoch){return {epoch,profile:PROFILE,npc_key:'5:7',expected_resource:383,revision:2,baseline_digest:'a'.repeat(64)}},
  summary(epoch){return {profile:PROFILE,available:true,reason:null,candidate:h.candidate(epoch),operations:[],storage_fault:false,revision:1}},
  dialog(){return {npc:7,resource:383,revision:2,request_id:'synthetic-menu',text:'[OFFLINE SYNTHETIC] 新手原菜单投影@领取前请核对',text_encoding_valid:true,options:[{id:2,text:'领取新手奖励（合成）',text_encoding_valid:true}]}},
  receipt(id,epoch=246,result=null){return {request_id:id,profile:PROFILE,original_epoch:epoch,operation_revision:1,journal_revision:1,delivery:{state:'may_have_sent',reason:null},storage_fault:false,blocks_actions:result!=='visible_targets_match',prevents_profile_repeat:true,persistence:{state:'unverified'},postcondition:{destination_entry:result?{stage:'destination_entry',state:result,checks:[],differences:result==='mismatch'?[{path:'pocket.<img onerror=synthetic>'}]:[],revive:'unknown',persistence:'unverified'}:null,reentry:null}}},
  observed(r){return {profile:PROFILE,available:false,reason:'profile_already_attempted',candidate:null,operations:[r],storage_fault:false,revision:1}},
  state(epoch=246,map='130'){const cell=map==='130'?[134,157]:[119,108];return {
   epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
   npc_capabilities:{383:{open:true,choices:[]}},npc_session:{dialog:h.dialog(),pending:null,uncertain:false},starter_reward:h.summary(epoch),
   shop_capabilities:{66:{open:true,map}},shop_session:{},
   pet_revive_capabilities:{28:{open:true,read_only:true,map,name:'合成服务'}},pet_revive_service:{service:null,pending:null,uncertain:false},
   latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now()}],
   world:{map,clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},
    player:{entity_id:9,name:'OFFLINE SYNTHETIC',type:0,color:8569,level:1,hp:10,max_hp:10,mp:100,max_mp:100,gold:1000,appearance:0,stats:[0,0,0,0,0,0,0,0,0,0,10,100,10,100]},
    pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[{skill:6,level:5}],skill_points:0,pet_roster_revision:1,pets:{},
    inventory:{pocket:{},equipment:{}},entities:{'5:7':{key:'5:7',id:7,kind:5,resource:383,cell:[134,151]},'5:8':{key:'5:8',id:8,kind:5,resource:66,cell},'5:9':{key:'5:9',id:9,kind:5,resource:28,cell},'4:1':{key:'4:1',id:1,kind:4,resource:543,cell,hp:10,max_hp:10,status:0,level:1}},drops:{'1':{id:1,kind:0,item:3704,count:1,cell}},pickup_pending:{},combat:{target:null}}}},
  async seed(epoch=246,map='130',reward=null){live.close();const s=h.state(epoch,map);if(reward)s.starter_reward=reward;await h.snapshot(s)},
  async snapshot(s){await live.sync(s,live.generation);worldPreview.setPaused(true);check(!s.ready||ui.world===worldPreview.liveWorld,'normal hydration');ui.paint()},
  async emit(state,epoch=live.epoch,stream=live.generation,type='starter_reward'){const e={id:++h.eventId,epoch,type,state:clone(state)};h.events.push({synthetic:true,...clone(e),stream});await live.event(e,stream)},
  settle(index,status='received'){const s=h.settlers[index];check(s&&!s.done,'one settlement');s.done=true;if(status==='error')s.reject(Error('synthetic unknown transport error'));else if(status==='rejected')s.reject(Object.assign(Error('<b>synthetic rejected</b>'),{serverRejected:true}));else s.resolve({status})},
  post(index){return h.requests.filter(r=>r.method==='POST')[index]},count(){return h.requests.filter(r=>r.method==='POST').length},
  done(name){h.checks.push({name,passed:true,synthetic:true})},assets(){return JSON.stringify([worldPreview.liveWorld.player,worldPreview.liveWorld.inventory,worldPreview.liveWorld.pets])}
 };
 live.post=(path,body)=>{
  h.attemptedPosts.push({path,synthetic:true,actual_network:false});
  check(path==='/api/npc/starter-reward','unexpected mock POST '+path);
  check(Object.keys(body).sort().join(',')==='baseline_digest,epoch,expected_resource,npc_key,profile,request_id,revision','strict mock body');
  check(JSON.stringify({...body,request_id:undefined})===JSON.stringify(h.candidate(body.epoch)),'candidate body');
  check(/^[0-9a-f-]{36}$/.test(body.request_id),'UUID');
  h.requests.push({method:'POST',path,body:clone(body),synthetic:true,actual_network:false});
  return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}));
 };
 live.get=async path=>{check(path==='/api/state','unexpected mock GET');h.requests.push({method:'GET',path,synthetic:true,actual_network:false});return clone(h.refreshState)};
 window.EventSource=class {
  constructor(path){check(path==='/api/events','unexpected mock EventSource');h.refreshes++;h.streams.push(this);queueMicrotask(async()=>{try{await this.onopen();worldPreview.setPaused(true);ui.paint();h.refreshComplete=true}catch(e){h.refreshError=true}})}close(){this.closed=true}
 };
 return {production_instances:true,normal_index:true,transport:'IN_MEMORY_ONLY',synthetic:true,actual_game_server:false};
}"""


def scenarios(page,out,report):
    def evaluate(js):return page.evaluate(js)
    def check(js):evaluate('()=>{const h=__t246;h.check('+js+",'browser scenario assertion')}")
    def seed(epoch=246,map='130'):page.evaluate('([e,m])=>__t246.seed(e,m)',[epoch,map])
    def preview():
        page.locator('#npc-options [data-choice="2"]').click()
        page.wait_for_function('!!starterRewardUI.draft && !npcUI.busy')
        assert page.locator('#starter-reward-confirm').is_enabled()
    def confirm():page.locator('#starter-reward-confirm').click(click_count=2,delay=30)
    def settled():page.wait_for_function('!starterRewardUI.flight && !starterRewardUI.refreshFlight')
    def capture(name):
        target=page.locator('#t246-offline');assert target.locator('#t246-banner').is_visible()
        filename=name+'.png';target.screenshot(path=str(out/filename))
        assert (out/filename).stat().st_size<4*1024*1024
        report['screenshots'].append(filename)
    def done(name):page.evaluate('(name)=>__t246.done(name)',name)

    check("!h.live.ready && document.getElementById('starter-reward-confirm').disabled && h.count()===0")
    capture('01-offline-disabled');seed();preview()
    check("h.ui.busy && h.count()===0 && document.getElementById('starter-reward-details').textContent.includes('六只口袋宠物')")
    capture('02-normal-menu-local-preview')
    page.locator('#starter-reward-cancel').click()
    check("!h.ui.busy && h.count()===0 && document.getElementById('starter-reward-preview').hidden")
    done('normal index and production NPC choice2 preview/cancel generate zero POST')

    preview();evaluate('()=>{__t246.assetsBefore=__t246.assets()}');confirm()
    check("h.count()===1 && h.ui.flight && h.ui.busy && h.post(0).body.expected_resource===383")
    evaluate("async()=>{const h=__t246;await h.emit(h.observed(h.receipt(h.post(0).body.request_id)));h.settle(0,'error')}");settled()
    check("h.refreshes===0 && h.ui.busy && h.assets()===h.assetsBefore && document.getElementById('starter-reward-history').textContent.includes('可能已发送，不代表奖励成功')")
    capture('03-one-post-sse-outranks-http');done('double click generates one strict dedicated POST; SSE outranks late HTTP error; assets unchanged')

    seed(247);preview();confirm()
    evaluate("()=>{const h=__t246;h.refreshComplete=false;h.refreshState=h.state(247);h.refreshState.starter_reward=h.observed(h.receipt(h.post(1).body.request_id,247));h.settle(1,'error')}")
    page.wait_for_function('__t246.refreshComplete && !starterRewardUI.flight');settled()
    check("h.count()===2 && h.refreshes===1 && h.requests.filter(r=>r.method==='GET').length===1 && h.ui.busy && !h.refreshError")
    capture('04-unknown-get-only');done('unknown HTTP runs production refresh/EventSource/state GET and never resends')

    seed(248);preview();confirm()
    evaluate("()=>{const h=__t246;h.refreshComplete=false;h.refreshState=h.state(248);h.live.refresh()}")
    page.wait_for_function('__t246.refreshComplete && __t246.live.ready')
    check("h.ui.flight && h.ui.busy && !h.ui.canPreview(npcUI.flow.dialog)")
    evaluate('()=>starterRewardUI.confirm()');check('h.count()===3')
    assert page.locator('#starter-reward-status').text_content()=='首次奖励请求仍在处理中；等待状态核对，不会重复提交。'
    capture('05-same-epoch-flight-lock')
    evaluate("()=>{const h=__t246;h.refreshComplete=false;h.refreshState.starter_reward=h.observed(h.receipt(h.post(2).body.request_id,248));h.settle(2)}")
    page.wait_for_function('__t246.refreshComplete && !starterRewardUI.flight');settled()
    check('h.count()===3 && h.refreshes===3');done('same epoch refresh preserves flight; completion performs GET only')

    seed(249);preview();confirm();evaluate('()=>{__t246.oldStream=__t246.live.generation}')
    evaluate("()=>{const h=__t246;return h.seed(250,'130',h.observed(h.receipt('replacement',248,'visible_targets_match')))}")
    evaluate("async()=>{const h=__t246;h.historyBefore=document.getElementById('starter-reward-history').textContent;await h.emit(h.summary(249),249);await h.emit(h.summary(250),250,h.oldStream);h.settle(3,'error')}");settled()
    check("h.count()===4 && h.refreshes===3 && document.getElementById('starter-reward-history').textContent===h.historyBefore && !h.ui.busy")
    capture('06-old-epoch-stream-isolation');done('old HTTP/epoch/stream cannot replace new history or trigger GET')

    for phase in ('transitioning','offline'):
        page.evaluate("async phase=>{const h=__t246,s=h.state(251);s.phase=phase;s.ready=false;s.starter_reward=h.observed(h.receipt('historical',248,'mismatch'));await h.snapshot(s);h.check(!h.live.ready&&document.getElementById('starter-reward-history').textContent.includes('历史记录'),'phase history');h.check(document.querySelectorAll('#starter-reward-history img').length===0,'literal text')}",phase)
        capture('07-'+phase+'-history')
    check('h.count()===4 && h.refreshes===3');done('transition/offline snapshots show historical independent axes and escaped differences without resend')

    for result in ('visible_targets_match','mismatch','incomplete'):
        page.evaluate("async result=>{const h=__t246;await h.seed(252);const before=h.assets();await h.emit(h.observed(h.receipt('axis-'+result,246,result)));const t=document.getElementById('starter-reward-history').textContent;h.check(t.includes('存档未核；复活点未知')&&!/已保存|已召唤|领取成功/.test(t),'independent axes');h.check(h.assets()===before,'no optimistic reward assets')}",result)
    done('match/mismatch/incomplete receipts keep persistence/revive unknown and never create items or pets')

    # Outbound reward lock: shared controls have valid synthetic choices beforehand.
    seed(253,'057')
    evaluate("async()=>{const h=__t246,s=h.state(253,'057');s.world.inventory.pocket['0']={slot:0,item:3704,count:3,option:0,option_level:0,duration:0,synergy:0,synergy_level:0};s.world.pets['1:0']={storage:1,slot:0,generation:1,variant:0,equipment_slots:3,hp:10,max_hp:10,resource:543,level:1,status:0};await h.snapshot(s)}")
    for id,value in [('npc-list','5:7'),('shop-list','5:8'),('pet-revive-list','5:9'),('monster-list','4:1'),('drop-list','1'),('pet-summon-source','0'),('pet-summon-target','0'),('inventory-transfer-source','0'),('inventory-transfer-target','1')]:
        page.locator('#'+id).select_option(value)
    page.locator('#inventory-transfer-count').fill('1')
    page.locator('#bag-grid [data-slot="0"]').click();page.locator('#bag-grid [data-slot="1"]').click()
    page.locator('#skills-toggle').click();page.locator('#skill-self-select').click()
    enabled=['npc-open','shop-open','pet-revive-open','battle-attack','battle-stop','drop-pickup','inventory-use-hp','inventory-move','inventory-transfer-confirm','pet-summon-confirm','skill-self-cast','live-talk','live-travel']
    for id in enabled:assert page.locator('#'+id).is_enabled(),id+' baseline enabled'
    preview();evaluate('()=>{__t246.assetsBefore=__t246.assets();worldPreview.render()}')
    states=page.evaluate('ids=>Object.fromEntries(ids.map(id=>[id,document.getElementById(id).disabled]))',enabled)
    report['shared_button_states_during_preview']=states
    page.evaluate("states=>{const p=document.createElement('p');p.id='t246-lock-observation';p.textContent='实际 DOM disabled 观测（合成状态）：'+Object.entries(states).map(([k,v])=>k+'='+v).join(' · ');document.getElementById('t246-offline').append(p)}",states)
    capture('08-shared-lock-preview')
    page.locator('#t246-lock-observation').evaluate('el=>el.remove()')
    assert all(states.values()),'Reward lock missing on shared controls: '+','.join(k for k,v in states.items() if not v)
    for id in enabled:page.locator('#'+id).evaluate('el=>el.click()')
    for id,status in [('live-talk','network-status'),('live-travel','travel-status')]:
        page.locator('#'+id).evaluate('el=>el.onclick()')
        assert page.locator('#'+status).text_content()=='请先取消奖励预览或等待奖励状态同步'
    check('h.attemptedPosts.length===4')
    evaluate("()=>{const h=__t246;h.check(worldPreview.command({x:120,y:108}).status==='pending','movement gate');h.check(h.assets()===h.assetsBefore&&h.count()===4,'shared controls no change or POST')}")
    done('valid shared NPC/shop/revive/combat/pickup/inventory/transfer/pet/skill/travel controls all lock; movement rejects')
    page.locator('#starter-reward-cancel').click()
    seed(254,'111')
    evaluate("async()=>{const h=__t246,s=h.state(254,'111');s.shop_capabilities['66'].buy_one={item:806,quantity:1,base_price:100,tax_ratio:100,total:100};s.shop_session={catalog:{npc:8,resource:66,revision:1,request_id:'synthetic-catalog',tax_ratio:100,items:[{slot:0,kind:2,resource:806,base_price:100}]}};await h.snapshot(s)}")
    page.locator('#shop-items button').click()
    assert page.locator('#shop-buy-confirm').is_enabled()
    preview();evaluate('()=>worldPreview.render()')
    assert page.locator('#shop-buy-confirm').is_disabled(),'Reward lock missing on shop-buy-confirm'
    page.locator('#shop-buy-confirm').evaluate('el=>el.click()')
    assert page.locator('#live-coast').is_disabled(),'Reward lock missing on live-coast'
    page.locator('#live-coast').evaluate('el=>el.click()')
    page.locator('#live-coast').evaluate('el=>el.onclick()')
    assert page.locator('#travel-status').text_content()=='请先取消奖励预览或等待奖励状态同步'
    check('h.count()===4 && h.attemptedPosts.length===4')
    capture('09-shop-coast-handler-lock')
    page.locator('#starter-reward-cancel').click()
    done('coast travel and valid shop purchase confirmation disabled under reward preview')

    # Incoming locks use real component fields; no alternate implementations.
    locks=[('gameplay.busy=true','gameplay.busy=false'),('petUI.sending=true','petUI.sending=false'),
      ('petReviveUI.flight={}','petReviveUI.flight=null'),('shopUI.flow.pending={}','shopUI.flow.pending=null'),
      ('shopUI.flow.uncertain=true','shopUI.flow.uncertain=false'),('shopUI.openFlight={}','shopUI.openFlight=null'),
      ('shopUI.buyFlight={}','shopUI.buyFlight=null'),('shopUI.buyUncertain=true','shopUI.buyUncertain=false'),
      ('inventoryTransferUI.uncertain=true','inventoryTransferUI.uncertain=false'),
      ("w.skill_operation={request_id:'lock',status:'pending'}",'delete w.skill_operation'),
      ("w.shop_operation={request_id:'lock',status:'pending'}",'delete w.shop_operation'),
      ("w.inventory_operation={request_id:'lock',status:'conflict'}",'delete w.inventory_operation'),
      ('h.live.pending.add(0)','h.live.pending.clear()'),("w.combat.target='4:1'",'w.combat.target=null'),
      ("w.pickup_pending={'1':true}",'w.pickup_pending={}'),('npcUI.flow.pending={}','npcUI.flow.pending=null'),
      ('npcUI.flow.uncertain=true','npcUI.flow.uncertain=false')]
    seed(255)
    for start,stop in locks:
        evaluate('()=>{const h=__t246,w=h.ui.world;'+start+";h.ui.paint();h.check(document.querySelector('#npc-options [data-choice=\"2\"]').disabled,"+json.dumps("incoming shared lock "+start)+");document.querySelector('#npc-options [data-choice=\"2\"]').click();h.check(!h.ui.draft&&h.count()===4,'incoming lock zero POST');"+stop+';h.ui.paint()}')
    done('17 shared flags reject menu preview; NPC uncertain+dialog is defensive inconsistent-flow coverage')

    seed(256);preview()
    evaluate("()=>{const h=__t246,s=h.summary(256);s.candidate.baseline_digest='b'.repeat(64);return h.emit(s)}")
    check("!h.ui.draft && h.count()===4")
    for malformed in ('null','{...h.summary(256),storage_fault:true}'):
        evaluate('()=>{const h=__t246;return h.emit('+malformed+')}')
        check("h.ui.busy && document.querySelector('#npc-options [data-choice=\"2\"]').disabled")
    capture('10-malformed-storage-fail-closed');done('same-revision candidate invalidates draft; malformed state/storage fault fail closed')
    report['synthetic_results']=evaluate("()=>({checks:__t246.checks,attempted_posts:__t246.attemptedPosts,requests:__t246.requests,events:__t246.events,refreshes:__t246.refreshes,forbidden_transports:__t246Forbidden,all_mock_posts_settled:__t246.settlers.every(s=>s.done),synthetic:true,actual_game_server:false})")
    assert len(report['synthetic_results']['checks'])==11
    assert report['synthetic_results']['all_mock_posts_settled']
    assert report['synthetic_results']['forbidden_transports']==[]
    assert len(report['synthetic_results']['attempted_posts'])==4



def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',required=True)
    args=parser.parse_args(argv)
    try:out=fresh_output(args.output)
    except ValueError:parser.error('--output must be fresh var/t246-starter-reward-browser-*')
    out.mkdir(parents=True)
    report=dict(tool='T246',status='running',synthetic=True,actual_game_server=False,
                actual_browser=False,started_utc=datetime.now(timezone.utc).isoformat(),
                screenshots=[],static_requests=[],blocked_requests=[],websockets=0,
                page_errors=[],console_errors=0,response_errors=0,
                cleanup=dict(browser_closed=False,server_closed=False),limits=[
                    'Only UI synthetic acceptance; no real API, game packets, owner evidence or SQL.',
                    'SSE payloads and HTTP receipts are fabricated in memory; production reducers run unchanged.',
                    'Screenshot wrapper relocates the actual NPC/reward panels; not a full-page layout audit.',
                    'Page route guards do not audit all operating-system network traffic.'])
    server=thread=browser=pw=page=None;stage='preflight';started=time.monotonic()
    web=(ROOT/'web').resolve()
    try:
        report['environment']={'os':platform.platform(),'python':platform.python_version(),'chrome_executable':CHROME,'assigned_baseline':'a2f5466 (assignment; no Git command)'}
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
        page.wait_for_function('!!window.worldPreview && !!window.starterRewardUI && !!window.gameplay')
        page.evaluate('worldPreview.setPaused(true)')
        report['normal_script_paths']=page.evaluate('Array.from(document.scripts,s=>new URL(s.src).pathname)')
        assert '/starter-reward-ui.js' in report['normal_script_paths'] and '/world-player.js' in report['normal_script_paths']
        assert all(path in report['static_requests'] for path in report['normal_script_paths'])
        report['setup']=page.evaluate(SETUP_JS)
        stage='synthetic_ui_scenarios';scenarios(page,out,report)
        stage='final_checks'
        assert not any(report[k] for k in ('blocked_requests','websockets','page_errors','console_errors','response_errors'))
        assert time.monotonic()-started<MAX_SECONDS
        report['status']='passed'
    except BaseException as error:
        report.update(status='failed',failed_stage=stage,error_type=type(error).__name__,error_message=str(error)[:2000],error_frames=[dict(file=Path(f.filename).name,line=f.lineno) for f in traceback.extract_tb(error.__traceback__)])
    finally:
        if page and 'synthetic_results' not in report:
            try:report['synthetic_results']=page.evaluate("()=>window.__t246?({checks:__t246.checks,attempted_posts:__t246.attemptedPosts,requests:__t246.requests,events:__t246.events,refreshes:__t246.refreshes,forbidden_transports:__t246Forbidden,synthetic:true,actual_game_server:false}):({forbidden_transports:window.__t246Forbidden||[]})")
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
        report['cache_sha256']={path:sha(web/path.lstrip('/')) for path in sorted(set(report['static_requests'])) if path!='/' and (web/path.lstrip('/')).is_file()}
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
