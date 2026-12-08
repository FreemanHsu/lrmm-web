"""T450 actual Chrome + normal index + synthetic self-evasion authority only.

Uses T391's independent loopback static-server and browser transport guards.
Tracked source comes from this checkout; missing generated assets use read-only fallback.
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
 window.__t450Forbidden=[];
 const deny=kind=>{__t450Forbidden.push(kind);throw Error('T450 forbidden '+kind)};
 window.fetch=()=>deny('fetch');
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 window.EventSource=class{constructor(){deny('unconfigured EventSource')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
})()"""
SETUP = """()=>{
 const live=worldPreview.live,ui=selfEvasionUI,clone=x=>structuredClone(x);
 const check=(ok,label)=>{if(!ok)throw Error('T450 '+label)};
 check(live instanceof LiveConnection&&ui instanceof SelfEvasionUI,'production instances');
 const banner=document.createElement('p');banner.id='t450-banner';banner.style='background:#8b1616;color:white;padding:12px;font-weight:bold';
 banner.textContent='OFFLINE / SYNTHETIC · 合成 MP、99、45 收据与效果 · 无实服施放';
 document.getElementById('skills-panel').prepend(banner);
 const h=window.__t450={live,ui,posts:[],events:[],settlers:[],reads:0,refreshes:0,eventId:0,checks:[],check,
  effect(epoch,active=false){return {epoch,kind:3,entity:9,complete:true,effects:active?[{skill:1,effect:1}]:[],known_absent:[]}},
  state(epoch=450,mp=80){
   const cell=[...worldPreview.data.spawn],map=worldPreview.data.map;check(map==='057','normal map 057');
   return {epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
    latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now()}],
    evasion_capability:{skill:1,level:1,target:'self',mp_cost:7,cooldown_ms:5000},
    skill_allocation_operation:null,skill_allocation_operations:[],
    skill_allocation_capabilities:{skills:{1:{skill:1,max_level:4,thresholds:[3,8,16,24]},6:{skill:6,max_level:5,thresholds:[4,13,27,46,70]}}},
    world:{map,map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,profile:MapCollision.PROFILE,map_sha256:worldPreview.data.region_metadata.source_sha256['map/'+map+'.xmp'],width:256,height:256,flags_b64:worldPreview.data.flags_b64,metadata_b64:worldPreview.data.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE},clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},player:{entity_id:9,name:'SYNTHETIC T450',type:0,color:8569,level:7,free_points:2,stats:[999,21,32,43,54,65,76,87,98,109,16,mp,20,100],hp:16,max_hp:20,gold:12000,appearance:0,budget:4,experience:'9007199254740993',effects:[]},
     pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[{skill:1,level:1,allocated_sp:4},{skill:6,level:5,allocated_sp:70}],skill_points:5,pet_roster_revision:1,pets:{},
     skill_effects:h.effect(epoch),skill_operation:null,inventory:{pocket:{},equipment:{}},entities:{},drops:{},pickup_pending:{},combat:{target:null}}};
  },
  async seed(epoch,mp=80,prior=null){live.close();const s=h.state(epoch,mp);s.world.skill_operation=prior;await live.sync(s,live.generation);worldPreview.setPaused(true);check(ui.world===worldPreview.liveWorld,'normal hydration')},
  receipt(index,status='pending',bits={}){const b=h.posts[index].body;return {kind:'self_evasion',request_id:b.request_id,epoch:b.epoch,skill:1,level:1,target:'self',status,expected:{mp:b.expected.mp,cost:7,effect:1},mp_observed:status==='confirmed',success_observed:status==='confirmed',effect_observed:status==='confirmed',raw_result:status==='confirmed'?1:0,started_ms:1234.567,...bits}},
  async event(e,stream=live.generation){e={...clone(e),id:++h.eventId,epoch:e.epoch??live.epoch};h.events.push({...e,stream,synthetic:true});await live.event(e,stream)},
  async emit(operation,epoch=live.epoch,stream=live.generation){await h.event({type:'skill_operation',epoch,operation},stream)},
  async effectEvent(active,epoch=live.epoch,stream=live.generation){await h.event({type:'skill_effects',epoch,state:h.effect(epoch,active)},stream)},
  async mp(mp,epoch=live.epoch,stream=live.generation){const p=worldPreview.liveWorld.player,stats=[...p.stats];stats[11]=mp;await h.event({type:'player_stats',epoch,actor_kind:3,stats,free_points:p.free_points,budget:p.budget,hp:p.hp,max_hp:p.max_hp},stream)},
  settle(index,result){const s=h.settlers[index];check(s&&!s.done,'one HTTP settlement');s.done=true;result==='error'?s.reject(Error('synthetic late HTTP error')):s.resolve(result)},
  done(name){h.checks.push({name,passed:true,synthetic:true})}
 };
 live.post=(path,body)=>{check(path==='/api/skill/self-evasion','only mock evasion POST');h.posts.push({path,body:clone(body),synthetic:true,actual_network:false});return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}))};
 live.get=async path=>{check(path==='/api/state','only mock state read');h.reads++;return clone(h.refreshState)};
 window.EventSource=class{constructor(path){check(path==='/api/events','mock events only');h.refreshes++;queueMicrotask(async()=>{try{await this.onopen();h.refreshed=true}catch(e){h.refreshError=String(e)}})}close(){this.closed=true}};
 return {normal_index:true,production_ui:true,production_live_connection:true,production_dispatcher:true,transport:'in_memory_only',synthetic:true};
}
"""

def scenarios(page, out, report):
    def check(expression):
        page.evaluate('()=>__t450.check(' + expression + ',' + json.dumps(expression) + ')')
    def done(name):
        page.evaluate('(name)=>__t450.done(name)', name)
    def seed(epoch, mp=80):
        page.evaluate('([e,mp])=>__t450.seed(e,mp)', [epoch,mp])
    def open_skills():
        if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
    def select():
        open_skills();page.locator('#self-evasion-select').click()
        assert page.locator('#self-evasion-cast').is_enabled()
    def capture(name):
        page.locator('#skills-panel').scroll_into_view_if_needed()
        assert page.locator('#t450-banner').is_visible()
        page.locator('#skills-panel').screenshot(path=str(out/name));report['screenshots'].append(name)
    def actual(mp):
        check(f'worldPreview.liveWorld.player.stats[11]==={mp} && worldPreview.liveWorld.player.hp===16')
        assert page.locator('#skills-mp').inner_text()==f'角色 MP {mp}'
        assert page.locator('#skill-operation-status').inner_text()==''

    seed(450,15)
    page.keyboard.press('i');assert page.locator('#skills-panel').is_visible()
    select();assert '15 → 8' in page.locator('#self-evasion-status').inner_text();actual(15)
    capture('01-normal-i-preview.png')
    page.locator('#self-evasion-cancel').click();check('__t450.posts.length===0 && !selfEvasionUI.busy')
    select();page.keyboard.press('i');assert page.locator('#skills-panel').is_hidden()
    check('__t450.posts.length===0 && !selfEvasionUI.busy && selfEvasionUI.preview===null')
    page.keyboard.press('i');assert page.locator('#skills-panel').is_visible()
    done('normal keyboard I and button entry; 7MP preview; cancel and panel close send zero POST')

    seed(451)
    page.locator('[aria-controls="role-panel"]').first.click()
    assert page.locator('#skill-self-select').is_enabled()
    select()
    for selector in ['#growth-power','#skill-allocation-select','#skill-self-select']:
        assert page.locator(selector).is_disabled(),selector
    page.locator('#world').click(position={'x':15,'y':15})
    assert '请先结束当前角色或技能操作' in page.locator('#status').inner_text()
    check('__t450.posts.length===0 && worldPreview.live.pending.size===0')
    page.locator('#self-evasion-cancel').click()
    for selector in ['#growth-power','#skill-allocation-select','#skill-self-select']:
        assert page.locator(selector).is_enabled(),selector
    page.locator('#growth-power').click();assert page.locator('#self-evasion-select').is_disabled()
    page.locator('#growth-cancel').click();assert page.locator('#self-evasion-select').is_enabled()
    page.locator('#skill-allocation-select').select_option('1');page.locator('#skill-allocation-points').fill('1')
    assert page.locator('#self-evasion-select').is_disabled()
    page.locator('#skill-allocation-cancel').click();assert page.locator('#self-evasion-select').is_enabled()
    page.locator('#skill-self-select').click();assert page.locator('#self-evasion-select').is_disabled()
    page.locator('#skill-self-cancel').click();assert page.locator('#self-evasion-select').is_enabled()
    page.locator('#skill-self-select').click();page.keyboard.press('i')
    assert page.locator('#skills-panel').is_hidden()
    check('!gameplay.skillPanel.selected && __t450.posts.length===0')
    page.keyboard.press('i');assert page.locator('#self-evasion-select').is_enabled()
    page.evaluate('()=>{worldPreview.live.pending.add(0);gameplay.paint()}')
    assert page.locator('#self-evasion-select').is_disabled()
    page.evaluate('()=>{worldPreview.live.pending.clear();gameplay.paint()}')
    assert page.locator('#self-evasion-select').is_enabled()
    check('__t450.posts.length===0')
    done('real canvas movement and growth/SP/heal controls mutually exclude evasion; cancellation and pending-movement release restore entry')

    select();page.locator('#self-evasion-cast').click(click_count=2,delay=30)
    check('__t450.posts.length===1 && selfEvasionUI.busy')
    check('JSON.stringify(Object.keys(__t450.posts[0].body).sort())===JSON.stringify(["epoch","expected","request_id"]) && JSON.stringify(__t450.posts[0].body.expected)===JSON.stringify({skill:1,level:1,mp:80}) && __t450.posts[0].body.epoch===451 && /^[A-Za-z0-9_-]{1,80}$/.test(__t450.posts[0].body.request_id)')
    actual(80)
    page.evaluate('()=>__t450.emit(__t450.receipt(0))')
    page.evaluate('async()=>{await __t450.mp(73);await __t450.emit(__t450.receipt(0,"pending",{mp_observed:true}))}')
    actual(73);check('selfEvasionUI.busy && selfEvasionUI.operation.status==="pending"')
    page.evaluate('()=>__t450.emit(__t450.receipt(0,"pending",{mp_observed:true,success_observed:true,raw_result:1}))')
    check('selfEvasionUI.busy && selfEvasionUI.operation.effect_observed===false')
    page.evaluate('()=>__t450.effectEvent(true)')
    assert '效果生效中' in page.locator('#self-evasion-status').inner_text()
    check('selfEvasionUI.busy')
    page.evaluate('()=>{const p=selfEvasionPresentation,draw=p.draw.bind(p);__t450.draws=0;p.draw=(...args)=>{if(p.current)__t450.draws++;return draw(...args)}}')
    presentation=page.evaluate('async()=>{await __t450.emit(__t450.receipt(0,"confirmed"));__t450.settle(0,"error");return {active:!!selfEvasionPresentation.current,pose:selfEvasionPresentation.pose(),seen:selfEvasionPresentation.seen.has(__t450.posts[0].body.request_id)}}')
    assert presentation['active'] and presentation['seen'] and presentation['pose']['action']==3, presentation
    page.wait_for_timeout(100)
    report['presentation']={**presentation,'normal_canvas_draw_calls':page.evaluate('__t450.draws'),'synthetic_authority':True}
    assert report['presentation']['normal_canvas_draw_calls']>0
    page.locator('#world').screenshot(path=str(out/'07-synthetic-normal-map-cast.png'));report['screenshots'].append('07-synthetic-normal-map-cast.png')
    page.wait_for_function('!selfEvasionUI.busy')
    check('selfEvasionUI.operation.status==="confirmed" && __t450.reads===0 && __t450.refreshes===0')
    actual(73);assert 'MP、施放回复与效果开始均已观察' in page.locator('#self-evasion-status').inner_text()
    capture('02-three-observations-active.png')
    page.wait_for_timeout(3200)
    check('selfEvasionPresentation.current===null && selfEvasionPresentation.pose()===null')
    report['presentation']['animation_ended_without_ending_authoritative_effect']=True
    assert '效果生效中' in page.locator('#self-evasion-status').inner_text()
    page.evaluate('()=>__t450.effectEvent(false)')
    assert '效果未生效或已结束' in page.locator('#self-evasion-status').inner_text()
    assert page.locator('#growth-power').is_enabled() and page.locator('#skill-self-select').is_enabled()
    capture('03-authoritative-effect-ended.png')
    done('double confirm sends one strict body; actual MP changes only with authority; MP/99/45 three-bit receipt confirms; late HTTP cannot roll back; no local three-second expiry; effect end and heal text remain independent')

    seed(452);select();page.locator('#self-evasion-cast').click()
    old_stream=page.evaluate('worldPreview.live.generation')
    seed(453)
    page.evaluate('async stream=>{const h=__t450;h.settle(1,"error");await h.emit(h.receipt(1,"confirmed"),452);await h.effectEvent(true,452);await h.mp(1,452);await h.emit({...h.receipt(1,"confirmed"),epoch:453},453,stream);await h.effectEvent(true,453,stream);await h.mp(1,453,stream)}',old_stream)
    check('selfEvasionPresentation.current===null')
    actual(80);check('selfEvasionUI.operation===null && !selfEvasionUI.busy && __t450.posts.length===2 && __t450.reads===0')
    assert '效果未生效或已结束' in page.locator('#self-evasion-status').inner_text()
    done('new epoch rejects old HTTP and old epoch/stream receipt, MP and effect projections without replay')

    select();page.locator('#self-evasion-cast').click()
    page.evaluate('()=>{const h=__t450;h.refreshState=h.state(453);h.refreshState.world.skill_operation=h.receipt(2,"unconfirmed");h.settle(2,"error")}')
    page.wait_for_function('__t450.refreshed')
    check('__t450.reads===1 && __t450.refreshes===1 && __t450.posts.length===3 && selfEvasionUI.busy && selfEvasionUI.operation.status==="unconfirmed" && !__t450.refreshError')
    page.evaluate('async()=>{await __t450.emit(__t450.receipt(2,"unconfirmed"));await __t450.emit(__t450.receipt(2,"confirmed"))}')
    check('selfEvasionUI.busy && selfEvasionUI.operation.status==="unconfirmed" && __t450.reads===1 && __t450.posts.length===3')
    for selector in ['#self-evasion-select','#growth-power','#skill-allocation-select','#skill-self-select']:
        assert page.locator(selector).is_disabled(),selector
    actual(80);capture('04-unknown-locked-readonly-refresh.png')
    page.evaluate('async()=>{const h=__t450;await h.seed(454,80,{...h.receipt(2,"unconfirmed"),prior_session:true})}')
    assert '上次回避术记录' in page.locator('#self-evasion-status').inner_text()
    check('selfEvasionUI.operation===null && selfEvasionUI.previousOperation.prior_session && !selfEvasionUI.busy && __t450.posts.length===3 && __t450.reads===1')
    check('selfEvasionPresentation.current===null && selfEvasionPresentation.pose()===null')
    actual(80)
    for selector in ['#self-evasion-select','#growth-power','#skill-allocation-select','#skill-self-select']:
        assert page.locator(selector).is_enabled(),selector
    capture('05-new-entry-history-only.png')
    done('unknown performs one production read-only refresh and keeps siblings locked; new entry only displays prior history and releases lock without resending')

    page.set_viewport_size({'width':390,'height':844});select()
    report['narrow_layout']=page.evaluate('()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')
    assert report['narrow_layout']['scrollWidth']<=391,report['narrow_layout']
    report['narrow_controls']={}
    for selector in ['#self-evasion-cast','#self-evasion-cancel']:
        node=page.locator(selector);node.scroll_into_view_if_needed();box=node.bounding_box()
        assert node.is_visible() and node.is_enabled() and box and box['x']>=0 and box['x']+box['width']<=391
        report['narrow_controls'][selector]=box
    capture('06-narrow-normal-preview.png');page.locator('#self-evasion-cancel').click()
    done('390px normal panel retains visible usable confirm/cancel with no horizontal overflow')
    report['synthetic_results']=page.evaluate('()=>({checks:__t450.checks,posts:__t450.posts,events:__t450.events,reads:__t450.reads,refreshes:__t450.refreshes,all_http_settled:__t450.settlers.every(s=>s.done),forbidden:__t450Forbidden})')
    assert len(report['synthetic_results']['checks'])==6
    assert report['synthetic_results']['all_http_settled'] and not report['synthetic_results']['forbidden']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def receipt_replay(page, out, report):
    """Render an archived real receipt in a synthetic world, never game authority."""
    source=ROOT/'docs/evidence/t699-self-effect-actual01/report.json'
    archive=json.loads(source.read_bytes());operation=archive['cast_receipt']
    assert operation['kind']=='self_effect' and operation['skill']==1 and operation['level']==2
    report['historical_receipt_source']={'path':str(source.relative_to(ROOT)),'sha256':sha(source),'original_epoch':operation['epoch']}
    page.evaluate("async operation=>{\n      const h=__t450,s=h.state(1701,15);s.world.skills=[{skill:1,level:2,allocated_sp:8}];\n      s.self_effect_capabilities={profiles:[{skill:1,level:2,target:'self',mp_cost:12,effect:1,cooldown_ms:4500,duration_ms:3000}]};\n      h.live.close();await h.live.sync(s,h.live.generation);worldPreview.setPaused(true);\n      window.replayClock=10000;selfEvasionPresentation.now=()=>replayClock;\n      h.replayEffectBefore=JSON.stringify(worldPreview.liveWorld.skill_effects);\n      const banner=document.createElement('p');banner.textContent='HISTORICAL RECEIPT REPLAY · 回避2级原表现 · 非实服';\n      banner.style='position:absolute;left:8px;top:8px;background:#8b1616;color:white;padding:8px';document.querySelector('.stage').append(banner);\n      const ctx=document.getElementById('world').getContext('2d');h.putCount=0;h.originalPut=ctx.putImageData;\n      ctx.putImageData=function(...args){h.putCount++;return h.originalPut.apply(this,args)};\n      await h.emit({...operation,epoch:h.live.epoch});\n      h.check(selfEvasionPresentation.current!==null,'level2 archived receipt accepted');\n      replayClock+=50;worldPreview.render();h.check(h.putCount>0,'normal world writes original effect pixels');\n      h.check(JSON.stringify(worldPreview.liveWorld.skill_effects)===h.replayEffectBefore,'visual cannot mutate effects');\n    }",operation)
    page.wait_for_load_state('networkidle')
    page.evaluate('worldPreview.render()')
    page.locator('.stage').screenshot(path=str(out/'level2-receipt-replay.png'));report['screenshots'].append('level2-receipt-replay.png')
    result=page.evaluate("async()=>{\n      const h=__t450;replayClock=11025;worldPreview.render();h.check(selfEvasionPresentation.current===null,'visual completed');\n      h.check(JSON.stringify(worldPreview.liveWorld.skill_effects)===h.replayEffectBefore,'completion does not expire authority');\n      const s=h.state(1701,15);s.world.skill_operation={...selfEvasionUI.operation};s.world.skills=[{skill:1,level:2,allocated_sp:8}];\n      h.live.close();await h.live.sync(s,h.live.generation);worldPreview.render();h.check(selfEvasionPresentation.current===null,'restored terminal history no replay');\n      return {normal_world_pixel_writes:h.putCount,post_count:h.posts.length,historical_receipt_replay:true,actual_game_server:false,synthetic_world:true,forbidden:__t450Forbidden};\n    }")
    assert result['post_count']==0 and not result['forbidden'];report['replay_result']=result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt-replay',action='store_true',help='Replay archivedT699 level2 receipt visually, no gameplay')
    parser.add_argument('--baseline', default='0f53d71', help='Reviewed production web source commit')
    parser.add_argument('--output', required=True, help='Fresh var/t450-offline-* directory')
    args=parser.parse_args(argv)
    out=(ROOT/args.output).resolve()
    if out.parent!=ROOT/'var' or not out.name.startswith('t450-offline-') or out.exists():
        parser.error('output must be a fresh var/t450-offline-* directory')
    web=(ROOT/'web').resolve()
    fallback=Path(os.environ.get('LRMM_WEB_CACHE','/Users/jun/Repos/lrmm-web/web')).resolve()
    if not (web/'index.html').is_file():parser.error('LRMM_WEB_ROOT must contain normal web/index.html')
    out.mkdir(parents=True)
    (out/'test-source.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'running','synthetic':True,'actual_game_server':False,'actual_browser':False,
            'started_utc':datetime.now(timezone.utc).isoformat(),'web_root':str(web),'readonly_generated_fallback':str(fallback),
            'screenshots':[],'static_requests':[],'static_response_sha256':{},'blocked_requests':[],'errors':[],'console':[],
            'source_sha256':{str(Path(__file__).resolve()):sha(Path(__file__))},'cleanup':{},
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
        if any(part.startswith('.') for part in relative.parts) or relative.suffix not in {'.html','.js','.png','.webp','.json','.css','.ico'} or any(word in str(relative).lower() for word in ('config','credential','token','journal')):return None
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
            self.send_response(200);self.send_header('Content-Type',self.guess_type(str(target)));self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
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
        report['setup']=page.evaluate(SETUP)
        (receipt_replay if args.receipt_replay else scenarios)(page,out,report)
        assert not report['errors'] and not report['blocked_requests'], report['errors']+report['blocked_requests']
        assert time.monotonic()-started<180
        browser.close();report['cleanup']['browser_closed']=not browser.is_connected();browser=None
        report['status']='passed'
    except Exception as e:
        report.update(status='failed',failure_type=type(e).__name__,failure=str(e),traceback=traceback.format_exc())
        if browser:
            try:
                page.screenshot(path=str(out/'failure.png'));report['screenshots'].append('failure.png')
                report['synthetic_results']=page.evaluate('()=>window.__t450?({checks:__t450.checks,posts:__t450.posts,events:__t450.events,reads:__t450.reads,refreshes:__t450.refreshes,all_http_settled:__t450.settlers.every(s=>s.done),forbidden:__t450Forbidden}):null')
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
