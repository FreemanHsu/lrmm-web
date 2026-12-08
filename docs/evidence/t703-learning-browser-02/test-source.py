"""T435 actual Chrome + normal page + synthetic skill-learning events only.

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
 window.__t435Forbidden=[];
 const deny=kind=>{__t435Forbidden.push(kind);throw Error('T435 forbidden '+kind)};
 window.fetch=()=>deny('fetch');
 window.XMLHttpRequest=class{constructor(){deny('XHR')}};
 window.WebSocket=class{constructor(){deny('WebSocket')}};
 window.EventSource=class{constructor(){deny('unconfigured EventSource')}};
 navigator.sendBeacon=()=>deny('sendBeacon');
})()"""
SETUP = """()=>{
 const live=worldPreview.live,ui=skillLearningUI,clone=x=>structuredClone(x);
 const check=(ok,label)=>{if(!ok)throw Error('T435 '+label)};
 check(live instanceof LiveConnection&&ui instanceof SkillLearningUI,'production instances');
 const banner=document.createElement('p');banner.id='t435-banner';banner.style='background:#8b1616;color:white;padding:12px;font-weight:bold';
 banner.textContent='OFFLINE / SYNTHETIC · 合成NPC、GP、SP、技能与收据 · NO REAL LEARNING';
 document.getElementById('skill-learning-panel').prepend(banner);
 const h=window.__t435={live,ui,posts:[],events:[],settlers:[],reads:0,refreshes:0,eventId:0,checks:[],check,
  item(slot,item=9004){return {slot,item,count:1,option:item===9004?8:0,option_level:item===9004?10:0,duration:0,synergy:item===9004?194:0,synergy_level:item===9004?24:0}},
  profile(item,required_level){return {item,required_level,allowed_slots:[6],ordinary:true,can_equip_type:true}},
  state(epoch=405,variant="normal"){
   const cell=[...worldPreview.data.spawn],map=worldPreview.data.map;check(map==='057','normal map 057');
   const s={epoch,ready:true,phase:'online',mode:'standalone',map,delay_ms:0,last_event_id:h.eventId,metrics:[],
    latest:[{slot:0,generation:0,motion_revision:0,cell,target:cell,budget:4,deadline:0,received_ms:performance.now()}],
    world:{map,map_collision:{schema:1,status:'active',map,epoch,entry_generation:1,revision:0,profile:MapCollision.PROFILE,map_sha256:worldPreview.data.region_metadata.source_sha256['map/'+map+'.xmp'],width:256,height:256,flags_b64:worldPreview.data.flags_b64,metadata_b64:worldPreview.data.metadata_b64,initial_list_observed:false,complete:false,scope:MapCollision.SCOPE},clock:{server_tick:1,received_ms:performance.now(),source:'map_entry'},player:{entity_id:9,name:'SYNTHETIC T435',type:0,color:8569,level:7,free_points:2,stats:[999,21,32,43,54,65,76,87,98,109,16,8,20,12],hp:16,max_hp:20,mp:8,max_mp:12,gold:12000,appearance:0,budget:4,experience:'9007199254740993'},
     pets_snapshot_complete:true,skills_snapshot_complete:true,skills:[{skill:6,level:0,allocated_sp:0}],skill_points:5,pet_roster_revision:1,pets:{},
     inventory:{pocket:{3:h.item(3)},equipment:{}},
     entities:{'5:7':{key:'5:7',kind:5,id:7,resource:267,cell:[cell[0]+2,cell[1]],budget:0},'5:8':{key:'5:8',kind:5,id:8,resource:90,cell,budget:0}},drops:{},pickup_pending:{},combat:{target:null}},
    shop_capabilities:{90:{open:true,map:'057',name:'合成普通道具商人90'}},
    equipment_capabilities:{items:{5910:h.profile(5910,5),6162:h.profile(6162,102),9004:h.profile(9004,140)}},equipment_operation:null,equipment_operations:[]};
   s.skill_allocation_operation=null;s.skill_allocation_operations=[];
   s.skill_allocation_capabilities={skills:{1:{skill:1,max_level:4,thresholds:[3,8,16,24]},6:{skill:6,max_level:5,thresholds:[4,13,27,46,70]}}};
   s.npc_capabilities={267:{open:true,choices:[53,72,82,121,202]}};
   s.npc_session={dialog:{npc:7,resource:267,revision:6,request_id:'synthetic-menu',text:'SYNTHETIC T435 · 是否学习回避术？',text_encoding_valid:true,options:[{id:201,text:'是，学习回避术'},{id:202,text:'否'}]},pending:null,uncertain:false};
   s.skill_learning={candidate:{epoch,npc_key:'5:7',expected_resource:267,revision:6,skill:1,expected:{gold:12000,skill_points:5,skills:clone(s.world.skills)},cost:{gold:3000,skill_points:0}},operation:null};
   return s;
  },
  async seed(epoch,variant='normal'){live.close();await live.sync(h.state(epoch,variant),live.generation);worldPreview.setPaused(true);check(ui.world===worldPreview.liveWorld,'normal hydration')},
  receipt(index,status='pending'){
   const {expected_resource,...b}=clone(h.posts[index].body);return {kind:'learn_skill',...b,status,
    observed:status==='confirmed'?{gold:9000,skill_points:5,skill:{skill:1,level:0,allocated_sp:0}}:null};
  },
  async event(e,stream=live.generation){e={...clone(e),id:++h.eventId,epoch:e.epoch??live.epoch};h.events.push({...e,stream,synthetic:true});await live.event(e,stream)},
  async emit(operation,epoch=live.epoch,stream=live.generation){await h.event({type:'skill_learning',epoch,state:{candidate:null,operation}},stream)},
  async projection(epoch=live.epoch,stream=live.generation){await h.event({type:'gold',epoch,gold:9000},stream);await h.event({type:'skills_state',epoch,complete:true,skill_points:5,skills:[{skill:6,level:0,allocated_sp:0},{skill:1,level:0,allocated_sp:0}]},stream)},
  settle(index,result){const s=h.settlers[index];check(s&&!s.done,'one HTTP settlement');s.done=true;result==='error'?s.reject(Error('synthetic late HTTP error')):s.resolve(result)},
  done(name){h.checks.push({name,passed:true,synthetic:true})}
 };
 live.post=(path,body)=>{check(['/api/skills/learn','/api/npc/select'].includes(path),'only expected mock POST');h.posts.push({path,body:clone(body),synthetic:true,actual_network:false});if(path==='/api/npc/select'){h.settlers.push({done:true});return Promise.resolve({status:'received'})}return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}))};
 live.get=async path=>{check(path==='/api/state','only mock state read');h.reads++;return clone(h.refreshState)};
 window.EventSource=class{constructor(path){check(path==='/api/events','mock events only');h.refreshes++;queueMicrotask(async()=>{try{await this.onopen();h.refreshed=true}catch(e){h.refreshError=String(e)}})}close(){this.closed=true}};
 return {normal_index:true,production_ui:true,production_live_connection:true,production_dispatcher:true,transport:'in_memory_only',synthetic:true};
}"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def scenarios(page, out, report):
    def check(expression):
        page.evaluate('()=>__t435.check(' + expression + ',' + json.dumps(expression) + ')')

    def done(name):
        page.evaluate('(name)=>__t435.done(name)', name)

    def seed(epoch):
        page.evaluate('(e)=>__t435.seed(e)', epoch)

    def open_panel(name):
        if page.locator('#'+name).is_hidden():
            page.locator('[aria-controls="'+name+'"]').first.click()

    def preview():
        open_panel('npc-panel')
        page.locator('#npc-options [data-choice="201"]').click()
        assert page.locator('#skill-learning-panel').is_visible()
        assert page.locator('#skill-learning-preview').is_visible()
        assert page.locator('#skill-learning-confirm').is_enabled()

    def capture(name):
        page.locator('#skill-learning-panel').scroll_into_view_if_needed()
        assert page.locator('#t435-banner').is_visible()
        page.locator('#skill-learning-panel').screenshot(path=str(out/name))
        report['screenshots'].append(name)

    def actual(gold=12000, learned=False):
        check(f'worldPreview.liveWorld.player.gold==={gold} && worldPreview.liveWorld.skill_points===5 && worldPreview.liveWorld.skills.some(r=>r.skill===1)==={str(learned).lower()}')
        assert page.locator('#gold-balance').inner_text()==f'金币 {gold:,} GP'
        assert page.locator('#skills-points').inner_text()=='可用技能点 5'
        assert page.locator('#skills-list [data-skill="1"]').count()==int(learned)

    seed(435)
    assert page.locator('#skill-learning-panel').is_hidden()
    preview()
    details=page.locator('#skill-learning-details').inner_text()
    assert '费用 3000 GP、0 SP' in details and '12000 → 9000 GP' in details and '5 → 5 SP' in details
    assert '0 级' in details and '分配技能点' in details
    actual()
    check('__t435.posts.length===0 && __t435.ui.busy && !npcUI.busy && worldPreview.skillLearningGate()===""')
    capture('01-normal-npc-preview.png')
    page.locator('#skill-learning-cancel').click()
    check('__t435.posts.length===0 && !__t435.ui.busy')
    preview()
    page.locator('[data-panel-close="skill-learning-panel"]').click()
    check('__t435.posts.length===0 && __t435.ui.busy && __t435.ui.draft!==null')
    open_panel('skill-learning-panel')
    page.locator('#skill-learning-cancel').click()
    check('__t435.posts.length===0 && !__t435.ui.busy')
    page.locator('#npc-options [data-choice="202"]').click()
    page.wait_for_function('!npcUI.busy')
    check('__t435.posts.length===1 && __t435.posts[0].path==="/api/npc/select" && __t435.posts[0].body.choice===202 && __t435.posts[0].body.npc_key==="5:7" && __t435.posts[0].body.revision===6 && __t435.posts[0].body.expected_resource===267')
    done('normal NPC201 opens production panel without self-lock; cancel/fold sends no learning POST; original202 uses normal NPC selection')

    open_panel('role-panel');open_panel('shop-panel');open_panel('skills-panel')
    page.locator('#shop-list').select_option('5:8')
    preview()
    assert page.locator('#shop-open').is_disabled()
    assert page.locator('#growth-power').is_disabled()
    assert page.locator('#skill-allocation-select').is_disabled()
    check('shopUI.locked() && inventoryTransferUI.locked() && equipmentUI.gate()!==""')
    page.locator('#world').click(position={'x':15,'y':15})
    assert '请等待属性或技能点分配结果同步' in page.locator('#status').inner_text()
    check('__t435.posts.length===1')
    page.locator('#skill-learning-cancel').click()
    assert page.locator('#shop-open').is_enabled()
    assert page.locator('#growth-power').is_enabled()
    page.locator('#growth-power').click()
    assert page.locator('#npc-options [data-choice="201"]').is_disabled()
    page.locator('#growth-cancel').click()
    page.locator('#skill-allocation-select').select_option('6')
    page.locator('#skill-allocation-points').fill('1')
    assert page.locator('#npc-options [data-choice="201"]').is_disabled()
    page.locator('#skill-allocation-cancel').click()
    # Transport owners are synthetic, production shared gate and repaint remain real.
    for busy in ['shopUI.openFlight','gameplay.busy']:
        page.evaluate('(key)=>{const [owner,field]=key.split(".");window[owner][field]=true;skillLearningUI.paint()}',busy)
        assert page.locator('#npc-options [data-choice="201"]').is_disabled()
        page.evaluate('(key)=>{const [owner,field]=key.split(".");window[owner][field]=false;skillLearningUI.paint()}',busy)
    check('__t435.posts.length===1 && !__t435.ui.busy')
    done('learning locks shop/item/equipment/growth/allocation and real canvas movement; sibling growth/allocation/shop/item busy blocks learning without recursion')

    preview()
    page.evaluate('()=>__t435.event({type:"gold",gold:11999})')
    assert page.locator('#skill-learning-confirm').is_disabled()
    check('__t435.ui.draft===null && __t435.posts.length===1')
    seed(436);preview()
    page.evaluate('()=>__t435.event({type:"npc_session",state:{dialog:{...npcUI.flow.dialog,revision:7},pending:null,uncertain:false}})')
    check('__t435.ui.draft===null && __t435.posts.length===1')
    seed(437);preview()
    page.evaluate('()=>__t435.event({type:"skill_learning",state:{candidate:{...__t435.ui.candidate,cost:{gold:3001,skill_points:0}},operation:null}})')
    check('__t435.ui.draft===null && __t435.posts.length===1')
    done('authoritative balance, original-menu revision and candidate-cost changes invalidate draft without sending')

    seed(438);preview()
    page.locator('#skill-learning-confirm').click(click_count=2,delay=30)
    check('__t435.posts.length===2 && __t435.posts[1].path==="/api/skills/learn"')
    check('JSON.stringify(Object.keys(__t435.posts[1].body).sort())===JSON.stringify(["epoch","expected","expected_resource","npc_key","request_id","revision","skill"])')
    check('JSON.stringify(__t435.posts[1].body.expected)===JSON.stringify({gold:12000,skill_points:5,skills:[{skill:6,level:0,allocated_sp:0}]}) && __t435.posts[1].body.epoch===438 && __t435.posts[1].body.expected_resource===267 && __t435.posts[1].body.npc_key==="5:7" && __t435.posts[1].body.revision===6 && __t435.posts[1].body.skill===1 && /^[A-Za-z0-9_-]{1,80}$/.test(__t435.posts[1].body.request_id)')
    actual()
    page.locator('[data-panel-close="skill-learning-panel"]').click()
    check('__t435.ui.busy && __t435.posts.length===2')
    open_panel('skill-learning-panel')
    page.evaluate('()=>__t435.emit(__t435.receipt(1))')
    page.evaluate('()=>__t435.emit({...__t435.receipt(1,"confirmed"),request_id:"synthetic-other"})')
    check('__t435.ui.operation.status==="pending" && __t435.ui.busy')
    page.evaluate('async()=>{await __t435.emit(__t435.receipt(1,"confirmed"));__t435.settle(1,"error")}')
    page.wait_for_function('!skillLearningUI.busy')
    actual()
    check('__t435.ui.operation.status==="confirmed" && __t435.refreshes===0')
    page.evaluate('()=>__t435.projection()')
    actual(9000,True)
    assert '服务器已确认学会回避术，等级 0' in page.locator('#skill-learning-status').inner_text()
    page.locator('#shop-list').select_option('5:8')
    assert page.locator('#shop-open').is_enabled()
    capture('02-sse-confirmed-authority.png')
    done('double confirm sends exactly one strict learning body; folding preserves flight; matching SSE beats late HTTP error; receipt never mutates actual GP/SP/skills, public authority projection does')

    seed(439);preview();page.locator('#skill-learning-confirm').click()
    old_stream=page.evaluate('worldPreview.live.generation')
    seed(440)
    page.evaluate('async stream=>{const h=__t435;h.settle(2,"error");await h.emit(h.receipt(2,"confirmed"),439);await h.emit({...h.receipt(2,"confirmed"),epoch:440},440,stream);await h.projection(439);await h.projection(440,stream)}',old_stream)
    actual()
    check('__t435.ui.operation===null && !__t435.ui.busy && __t435.refreshes===0 && __t435.posts.length===3')
    done('new epoch rejects old HTTP, old-epoch and old-stream receipt/projections without replay or refresh')

    preview();page.locator('#skill-learning-confirm').click()
    page.evaluate('()=>{const h=__t435;h.refreshState=h.state(440);h.refreshState.skill_learning={candidate:null,operation:h.receipt(3,"unconfirmed")};h.settle(3,"error")}')
    page.wait_for_function('__t435.refreshed')
    check('__t435.reads===1 && __t435.refreshes===1 && __t435.posts.length===4 && __t435.ui.operation.status==="unconfirmed" && __t435.ui.busy && !__t435.refreshError')
    page.evaluate('async()=>{await __t435.emit(__t435.receipt(3,"unconfirmed"));await __t435.emit(__t435.receipt(3,"confirmed"))}')
    check('__t435.ui.operation.status==="unconfirmed" && __t435.ui.busy && __t435.posts.length===4 && __t435.reads===1')
    actual()
    capture('03-unknown-readonly-recovery.png')
    done('unknown uses one real LiveConnection read-only refresh; unconfirmed remains locked, late terminal cannot overwrite it, no retry or speculative asset changes')

    prior=page.evaluate('()=>({...__t435.receipt(3,"unconfirmed"),prior_session:true})')
    page.evaluate('async prior=>{const h=__t435;h.live.close();const s=h.state(441);s.skill_learning.operation=prior;await h.live.sync(s,h.live.generation);worldPreview.setPaused(true)}',prior)
    assert '上次学习记录' in page.locator('#skill-learning-status').inner_text()
    check('__t435.ui.previousOperation.prior_session && !__t435.ui.busy && __t435.posts.length===4')
    actual()
    done('new-entry prior-session history remains display-only and cannot confirm, resend or inherit current lock')

    page.set_viewport_size({'width':390,'height':844})
    preview()
    report['narrow_layout']=page.evaluate('()=>({width:innerWidth,scrollWidth:document.documentElement.scrollWidth})')
    report['narrow_controls']={}
    for selector in ['#skill-learning-confirm','#skill-learning-cancel']:
        node=page.locator(selector);node.scroll_into_view_if_needed()
        assert node.is_visible() and node.is_enabled()
        box=node.bounding_box();assert box
        assert box['x']>=0 and box['x']+box['width']<=391 and box['y']>=0 and box['y']+box['height']<=845,box
        report['narrow_controls'][selector]=box
    assert report['narrow_layout']['scrollWidth']<=391,report['narrow_layout']
    capture('04-narrow-learning-preview.png')
    page.locator('#skill-learning-cancel').click()
    check('__t435.posts.length===4 && !__t435.ui.busy')
    done('390px production panel has no horizontal overflow; cost/zero-level note and normal confirm/cancel controls remain usable')

    # Observe the normal animation loop drawing the original atlas, preserving its call.
    page.set_viewport_size({'width':1440,'height':1000})
    page.evaluate('()=>{const h=__t435,ctx=gameplay.ctx;h.atlas=gameplay.images["npc:267"];h.drawOriginal=ctx.drawImage;h.npcDraws=0;ctx.drawImage=function(im,...args){if(im===h.atlas)h.npcDraws++;return h.drawOriginal.call(this,im,...args)};const b=document.createElement("p");b.textContent="SYNTHETIC T435 ENTITY · 原NPC267 atlas · 非实服";b.style="position:absolute;top:0;right:8px;background:#8b1616;color:white;padding:8px";document.querySelector(".stage").append(b)}')
    page.wait_for_function('__t435.atlas?.complete && __t435.atlas.naturalWidth>0 && __t435.npcDraws>0')
    report['npc_atlas']=page.evaluate('()=>({src:__t435.atlas.getAttribute("src"),width:__t435.atlas.naturalWidth,height:__t435.atlas.naturalHeight,normal_loop_draws:__t435.npcDraws,synthetic_entity:true})')
    page.locator('.stage').screenshot(path=str(out/'05-npc267-original-atlas.png'))
    report['screenshots'].append('05-npc267-original-atlas.png')
    page.evaluate('()=>{gameplay.ctx.drawImage=__t435.drawOriginal}')
    done('normal map render loop loads and draws original NPC267 atlas for clearly marked synthetic entity; no original Windows comparison claimed')
    report['synthetic_results']=page.evaluate('()=>({checks:__t435.checks,posts:__t435.posts,events:__t435.events,reads:__t435.reads,refreshes:__t435.refreshes,all_http_settled:__t435.settlers.every(s=>s.done),forbidden:__t435Forbidden})')
    assert len(report['synthetic_results']['checks'])==9
    assert report['synthetic_results']['all_http_settled']
    assert not report['synthetic_results']['forbidden']


def family_scenarios(page, out, report):
    """Normal NPC201 dispatch for the three newly supported learning candidates."""
    page.wait_for_load_state('networkidle')
    for index, (skill, name, fee) in enumerate(((2,'强击术',5000),(3,'反击术',4000),(7,'遮蔽术',4000))):
        page.evaluate("async ({epoch,skill,name,fee})=>{\n          const h=__t435;h.live.close();const s=h.state(epoch);\n          s.last_event_id=Math.max(h.eventId,h.live.lastId||0)+1;h.eventId=s.last_event_id;\n          s.world.skills=[{skill:1,level:2,allocated_sp:8}];\n          s.skill_learning.candidate.skill=skill;s.skill_learning.candidate.expected.skills=structuredClone(s.world.skills);\n          s.skill_learning.candidate.cost.gold=fee;\n          s.npc_session.dialog.text='SYNTHETIC FAMILY · 学习'+name+'（非实服）';\n          s.npc_session.dialog.options[0].text='是，学习'+name;\n          await h.live.sync(s,h.live.generation);worldPreview.setPaused(true);\n        }",dict(epoch=1000+index,skill=skill,name=name,fee=fee))
        page.wait_for_load_state('networkidle')
        if page.locator('#npc-panel').is_hidden():
            page.locator('[data-panel-target="npc-panel"]').click()
        page.locator('#npc-options [data-choice="201"]').click()
        assert name in page.locator('#skill-learning-details').inner_text()
        page.locator('#skill-learning-cancel').click()
        assert page.evaluate('__t435.posts.length')==index
        page.locator('#npc-options [data-choice="201"]').click()
        page.locator('#skill-learning-confirm').click()
        page.evaluate("async ({index,skill,fee})=>{\n          const h=__t435,{expected_resource,...b}=structuredClone(h.posts[index].body);\n          h.check(b.skill===skill,'selected skill request');\n          const row={skill,level:0,allocated_sp:0},gold=b.expected.gold-fee;\n          await h.event({type:'gold',gold});\n          await h.event({type:'skills_state',complete:true,skill_points:5,skills:[...b.expected.skills,row]});\n          await h.emit({kind:'learn_skill',...b,status:'confirmed',observed:{gold,skill_points:5,skill:row}});\n          h.settle(index,{status:'pending'});\n          h.check(!h.ui.busy,'confirmed releases busy');\n        }",dict(index=index,skill=skill,fee=fee))
        assert '学会'+name in page.locator('#skill-learning-status').inner_text()
        page.locator('#skill-learning-panel').screenshot(path=str(out/f'family-{skill}-confirmed.png'))
        report['screenshots'].append(f'family-{skill}-confirmed.png')
    report['family_results']=page.evaluate('()=>({posts:__t435.posts,events:__t435.events,all_http_settled:__t435.settlers.every(s=>s.done),forbidden:__t435Forbidden})')
    assert len(report['family_results']['posts'])==3 and report['family_results']['all_http_settled'] and not report['family_results']['forbidden']


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--family-only', action='store_true', help='Only new learning-family normal UI checks, synthetic authority')
    parser.add_argument('--baseline', default='3c88ca046938494e1c9d078291ad8d153d0e220a', help='Reviewed production web source commit')
    parser.add_argument('--output', required=True, help='Fresh var/t435-skill-learning-browser-* directory')
    args=parser.parse_args(argv)
    out=(ROOT/args.output).resolve()
    if out.parent!=ROOT/'var' or not out.name.startswith('t435-skill-learning-browser-') or out.exists():
        parser.error('output must be a fresh var/t435-skill-learning-browser-* directory')
    web=Path(os.environ.get('LRMM_WEB_ROOT',str(ROOT/'web'))).resolve()
    if not (web/'index.html').is_file():parser.error('LRMM_WEB_ROOT must contain normal web/index.html')
    out.mkdir(parents=True)
    (out/'test-source.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'running','synthetic':True,'actual_game_server':False,'actual_browser':False,
            'started_utc':datetime.now(timezone.utc).isoformat(),'web_root':str(web),
            'screenshots':[],'static_requests':[],'static_response_sha256':{},'blocked_requests':[],'errors':[],'console':[],
            'source_sha256':{str(Path(__file__).resolve()):sha(Path(__file__))},'cleanup':{},
            'boundaries':['Synthetic NPC/GP/SP/skills/snapshots/SSE/HTTP only; no parsed packets, real learning or persistence evidence.',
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
        page.on('console',lambda m:(report['console'].append({'type':m.type,'text':m.text}),report['errors'].append('console: '+m.text) if m.type=='error' else None))
        def response(res):
            target=static_path(res.request.method,res.url)
            if target and res.status==200:
                digest=hashlib.sha256(res.body()).hexdigest()
                report['static_response_sha256'][urlsplit(res.url).path]=digest
                assert digest==report['source_sha256'][str(target)]
        page.on('response',response)
        page.goto(origin+'/',wait_until='networkidle')
        page.wait_for_function('!!window.worldPreview && !!window.skillLearningUI')
        report['setup']=page.evaluate(SETUP)
        (family_scenarios if args.family_only else scenarios)(page,out,report)
        assert not report['errors'] and not report['blocked_requests'], report['errors']+report['blocked_requests']
        assert time.monotonic()-started<180
        browser.close();report['cleanup']['browser_closed']=not browser.is_connected();browser=None
        report['status']='passed'
    except Exception as e:
        report.update(status='failed',failure_type=type(e).__name__,failure=str(e),traceback=traceback.format_exc())
        if browser:
            try:
                page.screenshot(path=str(out/'failure.png'));report['screenshots'].append('failure.png')
                report['synthetic_results']=page.evaluate('()=>window.__t435?({checks:__t435.checks,posts:__t435.posts,events:__t435.events,reads:__t435.reads,refreshes:__t435.refreshes,all_http_settled:__t435.settlers.every(s=>s.done),forbidden:__t435Forbidden}):null')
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
