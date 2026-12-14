"""T661 OFFLINE/SYNTHETIC synthesis DOM acceptance; only root runs Chrome.

Reuse the T342 static runner. Its fresh-output prefix remains
var/t342-pet-revive-browser-t661-*. No game/RNG/assets/save evidence is produced.
"""
import importlib.util
from pathlib import Path

HARNESS = Path(__file__).with_name('test_pet_revive_payment_offline.py').resolve()
_spec = importlib.util.spec_from_file_location('_t661_static_harness', HARNESS)
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)
HARNESS_SHA = _base.sha(HARNESS)
_BASE_SETUP = (_base.SETUP.replace('petReviveUI', 'petSynthesisUI')
               .replace('PetReviveUI', 'PetSynthesisUI')
               .replace('pet-revive-panel', 'pet-synthesis-panel'))
SETUP = """()=>{
 const setup=(""" + _BASE_SETUP + """)();
 const h=window.__t342,clone=x=>structuredClone(x),baseState=h.state;
 window.__t661=h;
 document.getElementById('t342-banner').textContent='OFFLINE / SYNTHETIC · T661 合成执行 DOM 验收 · NO ACTUAL GAME';
 h.state=(epoch=661,mode='quoted',history=null)=>{
  const s=baseState(epoch,mode,null),w=s.world;
  delete s.pet_revive_capabilities;delete s.pet_revive_service;delete s.pet_revive_operation;
  w.player.name='OFFLINE SYNTHETIC T661';
  w.pets=Object.fromEntries([0,1].map(slot=>['1:'+slot,{storage:1,slot,generation:slot+7,
   variant:0,stats_current:true,stats:Array(14).fill(10),level:16,sex:slot,
   equipment_slots:0,equipment_items:[0,0,0],equipment_durations:[0,0,0],resource:208,
   name:'SYNTHETIC 宠物 '+slot,hp:10,max_hp:10,status:0,projection_revision:0,
   provenance:'packet',origin:{synthetic:true,storage:1,slot,record_hex:'00'.repeat(120),raw_hash:'synthetic'}}]));
  w.synthesis_techniques=[7,13,...Array(8).fill(0)];w.synthesis_techniques_complete=true;
  s.pet_synthesis_capabilities={28:{open:true,query:true,execute:true,read_only:false,map:w.map,name:'SYNTHETIC 合成服务'}};
  s.pet_synthesis_service={service:{service:'pet_synthesis',npc:7,resource:28,mode:1,tax_ratio_raw:100,
   request_id:'synthetic-service-'+epoch,revision:1},pending:null,uncertain:false,revision:1,
   result:{request_id:'synthetic-query-'+epoch,main_slot:0,sub_slot:1,main_generation:7,sub_generation:8,
    service_revision:1,effective_rate:50,skill_level:2,base_rate:5,min_loss:3,loss_span:4},
   candidate:{query_request_id:'synthetic-query-'+epoch,main_slot:0,sub_slot:1,main_generation:7,sub_generation:8,
    fee:3210,gold:5000,affordable:true,price_profile:'synthetic-only',profile_id:'synthetic-only'}};
  s.pet_synthesis_operation=history;return s;
 };
 h.receipt=(index,status='pending',outcome='success')=>{
  const b=h.posts[index].body;h.check(h.posts[index].path.endsWith('/execute'),'receipt belongs to execute');
  return {kind:'pet_synthesis',epoch:b.epoch,request_id:b.request_id,main_slot:b.main_slot,sub_slot:b.sub_slot,
   fee:b.expected_fee,gold_before:b.expected_gold,status,...(status==='confirmed'?{outcome}:{})};
 };
 h.emit=async(operation,epoch=h.live.epoch,stream=h.live.generation)=>{
  const e={type:'pet_synthesis_operation',id:++h.eventId,epoch,operation:clone(operation)};
  h.events.push({...e,stream,synthetic:true});await h.live.event(e,stream);
 };
 h.flow=async()=>{const e={type:'pet_synthesis_service',id:++h.eventId,epoch:h.live.epoch,
  state:{service:null,pending:null,result:null,candidate:null,uncertain:false,revision:2}};
  h.events.push({...e,synthetic:true});await h.live.event(e,h.live.generation)};
 h.assets=()=>JSON.stringify({pets:h.ui.world.pets,player:h.ui.world.player,inventory:h.ui.world.inventory,
  skills:h.ui.world.skills,techniques:h.ui.world.synthesis_techniques});
 h.live.post=async(path,body)=>{
  h.live.beforePost?.(path,body);
  h.check(['/api/pets/synthesis/execute','/api/pets/synthesis/close'].includes(path),'only mock execute/close');
  h.posts.push({path,body:clone(body),synthetic:true,actual_network:false});
  return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}));
 };
 h.settle=(index,result='pending')=>{const s=h.settlers[index];h.check(s&&!s.done,'single settlement');s.done=true;
  if(result==='error')s.reject(Error('SYNTHETIC transport failure'));
  else s.resolve(h.posts[index].path.endsWith('/close')?{status:'closed'}:h.receipt(index,result));
 };
 return {...setup,task:'T661',real_44:false,real_C2:false,real_A0:false,real_A3:false};
}"""


def scenarios(page, out, report):
    report['source_sha256'][str(HARNESS)] = HARNESS_SHA
    report['boundaries'].append('T661 synthetic complete-44 projection/C2/receipts only; no recipe, RNG, server asset or persistence claim.')
    def ev(js, arg=None):
        return page.evaluate(js, arg)
    def check(expression):
        ev('()=>__t661.check(' + expression + ", "+_base.json.dumps("T661 "+expression)+")")
    def seed(epoch, history=None):
        ev('([e,h])=>__t661.seed(e,"quoted",h)', [epoch, history])
    def preview():
        assert page.locator('#pet-synthesis-execute').is_enabled()
        page.locator('#pet-synthesis-execute').click()
        assert page.locator('#pet-synthesis-confirm').is_enabled()
    def capture(name):
        assert page.locator('#t342-banner').is_visible()
        page.locator('#pet-synthesis-panel').scroll_into_view_if_needed()
        page.screenshot(path=str(out / name), full_page=True)
        report['screenshots'].append(name)
    def done(name):
        ev('(name)=>__t661.done(name)', name)
    def confirm(count):
        page.locator('#pet-synthesis-confirm').click()
        page.wait_for_function('__t661.posts.length==='+str(count))

    from experience_controls import front
    seed(661)
    front(page, 'pet-synthesis-panel')
    assert '该阶技巧经验：13' in page.locator('#pet-synthesis-result').inner_text()
    assert '3210 GP' in page.locator('#pet-synthesis-cost').inner_text()
    preview()
    assert '5000 GP' in page.locator('#pet-synthesis-execution-preview').inner_text()
    assert '失败仍扣费' in page.locator('#pet-synthesis-execution-preview').inner_text()
    capture('01-desktop-preview.png')
    page.locator('#pet-synthesis-cancel-execution').click()
    check('__t661.posts.length===0 && __t661.ui.executionChoice===null')
    done('synthetic complete-44 experience and fee preview; actual cancel emits zero POST')

    preview()
    ev('()=>{__t661.before=__t661.assets()}')
    page.locator('#pet-synthesis-confirm').click(click_count=2, delay=30)
    page.wait_for_function('__t661.posts.length===1')
    assert page.locator('#pet-synthesis-confirm').is_disabled()
    assert page.locator('#pet-synthesis-cancel-execution').is_disabled()
    check('inventoryTransferUI.locked() && shopUI.locked() && petUI.gate()!==""')
    ev('async()=>{let blocked=false;try{await __t661.live.post("/api/move",{})}catch(e){blocked=e.serverRejected===true}__t661.check(blocked,"shared production transport gate")}')
    check('Object.keys(__t661.posts[0].body).sort().join() === ["epoch","request_id","expected_service","expected_query","main_slot","sub_slot","expected_main","expected_sub","expected_fee","expected_gold","expected_profile"].sort().join()')
    check('__t661.posts[0].body.expected_fee===3210 && __t661.posts[0].body.expected_gold===5000 && __t661.posts[0].body.expected_profile==="synthetic-only" && JSON.stringify(__t661.posts[0].body.expected_main)===JSON.stringify(__t661.ui.world.pets["1:0"]) && JSON.stringify(__t661.posts[0].body.expected_sub)===JSON.stringify(__t661.ui.world.pets["1:1"])')
    ev('()=>__t661.emit(__t661.receipt(0))')
    page.locator('#pet-synthesis-close').click()
    page.wait_for_function('__t661.posts.length===2')
    assert not page.locator('#pet-synthesis-window').is_visible()
    ev('async()=>{await __t661.flow();__t661.settle(1);__t661.settle(0)}')
    page.wait_for_function('!petSynthesisUI.executionFlight && !petSynthesisUI.closeFlight')
    check('__t661.ui.busy && __t661.posts.filter(p=>p.path.endsWith("/execute")).length===1 && __t661.assets()===__t661.before')
    capture('02-closed-pending.png')
    done('double click issues one strict execution; shared locks survive service close without replay')

    ev('()=>__t661.emit(__t661.receipt(0,"confirmed","success"))')
    assert '确认合成成功' in page.locator('#pet-synthesis-execution-status').inner_text()
    check('!__t661.ui.busy && __t661.assets()===__t661.before')
    capture('03-synthetic-success.png')
    seed(662)
    preview()
    ev('()=>{__t661.before=__t661.assets()}')
    confirm(3)
    ev('async()=>{await __t661.emit(__t661.receipt(2,"confirmed","failure"));__t661.settle(2,"error")}')
    page.wait_for_function('!petSynthesisUI.busy')
    assert '随机合成失败，仍扣除 3210 GP' in page.locator('#pet-synthesis-execution-status').inner_text()
    check('__t661.ui.operation.outcome==="failure" && __t661.assets()===__t661.before && __t661.refreshes===0')
    capture('04-synthetic-random-failure.png')
    done('synthetic receipt success/failure labels; no local asset change; late HTTP cannot overturn terminal')

    seed(663)
    preview()
    confirm(4)
    ev('()=>{const h=__t661;h.refreshState=h.state(663);h.refreshState.pet_synthesis_operation=h.receipt(3,"unconfirmed");h.settle(3,"error")}')
    page.wait_for_function('__t661.refreshed')
    check('__t661.refreshes===1 && __t661.reads===1 && __t661.posts.length===4 && __t661.ui.operation.status==="unconfirmed" && __t661.ui.busy && !__t661.refreshError')
    assert page.locator('#pet-synthesis-confirm').is_disabled()
    capture('05-unconfirmed.png')
    history = ev('()=>({...__t661.receipt(3,"unconfirmed"),prior_session:true})')
    seed(664, history)
    assert '上次操作记录' in page.locator('#pet-synthesis-execution-status').inner_text()
    check('__t661.ui.operation===null && !__t661.ui.busy')
    preview()
    confirm(5)
    old_stream = ev('worldPreview.live.generation')
    ev('()=>__t661.emit({...__t661.receipt(4,"confirmed"),prior_session:true})')
    check('__t661.ui.operation===null && __t661.ui.busy')
    seed(665, history)
    ev('async(oldStream)=>{const h=__t661;h.settle(4,"error");await h.emit(h.receipt(4,"confirmed"),664);await h.emit({...h.receipt(4,"confirmed"),epoch:665},665,oldStream)}', old_stream)
    check('__t661.ui.operation===null && !__t661.ui.busy && __t661.live.epoch===665 && __t661.posts.length===5 && __t661.refreshes===1')
    done('unknown reads once without replay; history, late HTTP, old epoch/stream cannot ACK replacement')

    page.set_viewport_size({'width':390,'height':844})
    assert ev('document.documentElement.scrollWidth<=innerWidth+1'), 'Narrow page overflow'
    preview()
    for selector in ['#pet-synthesis-confirm', '#pet-synthesis-cancel-execution']:
        button=page.locator(selector)
        button.scroll_into_view_if_needed()
        box=button.bounding_box()
        assert button.is_visible() and button.is_enabled() and box['x']>=0 and box['x']+box['width']<=391
    capture('06-narrow-preview.png')
    page.locator('#pet-synthesis-cancel-execution').click()
    check('__t661.posts.length===5')
    preview()
    confirm(6)
    ev('async()=>{await __t661.emit(__t661.receipt(5,"confirmed"));__t661.settle(5)}')
    page.wait_for_function('!petSynthesisUI.busy')
    capture('07-narrow-synthetic-success.png')
    done('390px preview/cancel/confirm are visible, in bounds and actually clickable')
    for width, height in ((1280,720), (1366,768), (1440,900), (1920,1080)):
        page.set_viewport_size(dict(width=width, height=height))
        seed(666)
        ev("""()=>{
          const h=__t661,s=h.state(666);
          s.pet_synthesis_service.recovery={status:'unknown',main_slot:0,sub_slot:1,fee:3210,gold_before:8210};
          h.ui.sync(s);
        }""")
        check('__t661.ui.busy && __t661.posts.length===6 && inventoryTransferUI.locked()')
        assert page.locator('#pet-synthesis-open').is_disabled()
        assert page.locator('#pet-synthesis-window').is_hidden()
        note=page.locator('#pet-synthesis-execution-status')
        assert '暂停资产操作' in page.locator('#pet-synthesis-status').inner_text()
        assert '提交前 8210 GP，报价 3210 GP，当前 5000 GP' in note.inner_text()
        note.hover()
        assert note.evaluate('n=>n.scrollWidth<=n.clientWidth+1 && n.getBoundingClientRect().right<=innerWidth')
        capture(f'08-{width}-restart.png')
    done('Recovery checkpoint locks the panel and other inventory writes at four desktop sizes')
    report['synthetic_results']=ev('()=>({checks:__t661.checks,posts:__t661.posts,events:__t661.events,reads:__t661.reads,refreshes:__t661.refreshes,all_http_settled:__t661.settlers.every(s=>s.done),forbidden:__t342Forbidden})')
    assert len(report['synthetic_results']['checks'])==6
    assert report['synthetic_results']['all_http_settled']
    assert not report['synthetic_results']['forbidden']


def main(argv=None):
    return _base.main(argv, setup=SETUP, scenario=scenarios,
                      output_prefix='t342-pet-revive-browser-t661-',
                      evidence_sources=(Path(__file__),))


if __name__ == '__main__':
    raise SystemExit(main())
