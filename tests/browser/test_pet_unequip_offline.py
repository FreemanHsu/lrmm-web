"""Normal page four-stage pet unequip; isolated synthetic transactions only.

Reuse the existing static Chrome harness. Historical original67/68 supplies
fixture bytes; production lifecycle/model generate all synthetic receipts.
"""
from copy import copy,deepcopy
import gzip,json,struct,sys
from pathlib import Path
import test_pet_revive_payment_offline as harness
ROOT=harness.ROOT
sys.path.insert(0,str(ROOT/'gateway'))

def fixture():
    from owner_pet_session import _rows
    from pet_lifecycle import PetLifecycle
    from pet_unequip_intent import PetUnequipIntent
    from pet_equipment_profiles import PROFILE
    from gameplay import inventory_delta
    from pet_revive_scroll import _put
    archive=ROOT/'docs/evidence/t1137-equipment-actual01/actual/report.json.gz'
    report=json.loads(gzip.decompress(archive.read_bytes()))
    original=next(s['state'] for s in report['steps'] if s['step']=='pet_equipment_recovered')
    life=PetLifecycle(1146)
    for seq,(key,pet) in enumerate(sorted(original['world']['pets'].items()),1):
        life.apply(b'\x67'+bytes.fromhex(pet['record_hex']),1146,seq)
    pets=_rows(life.snapshot()['records']);inv=deepcopy(original['world']['inventory'])
    bag=next(i for i in range(80) if str(i) not in inv['pocket'])
    pure=PetUnequipIntent('browser-unequip',5,0,life,expected_pet=pets['1:5'],expected_bag_slot=bag,
        inventory=inv,gold=5000,sequence=8,entry_generation=1,profile_id=PROFILE)
    initial=pure.public();before_inv=deepcopy(inv);stages=[]
    # Nonzero auxiliary fields are actual synthetic return values, never inferred from67.
    item=dict(slot=bag,item=3709,count=1,option=3,option_level=5,duration=36000,synergy=7,synergy_level=2)
    body85=bytes((0x85,bag,1))+struct.pack('<HHBBIBB',3709,1,3,5,36000,7,2)
    stats=pets['1:5']['stats'];bc=struct.pack('<BB14HB',0xbc,15,*stats,pets['1:5']['synergy'])
    for seq,body in enumerate((body85,bc,bytes((0x4c,1,5,0,0)),bc),9):
        before=copy(life);oldinv=deepcopy(inv)
        if body[0]==0x85:
            slot,value=inventory_delta(body);_put(inv,'pocket',slot,value)
        else:life.apply(body,1146,seq)
        pure.observe(body,before,life,1146,seq,inventory_before=oldinv,inventory_after=inv,gold_before=5000,gold_after=5000)
        stages.append(dict(operation=pure.public(),pets=_rows(life.snapshot()['records']),revision=life.snapshot()['revision'],sequence=seq,opcode=body[0]))
    assert stages[-1]['operation']['status']=='confirmed'
    return dict(pets=pets,inventory=before_inv,bag=bag,item=item,profile=PROFILE,initial=initial,stages=stages)

def setup_script():
    return '()=>{const setup=('+harness.SETUP+')();const fixture='+json.dumps(fixture(),ensure_ascii=False)+r''';
 const h=__t342,base=h.state,copy=x=>structuredClone(x),live=h.live;
 h.ui=window.petUnequipUI;h.check(h.ui instanceof PetUnequipUI,'production unequip instance');
 document.getElementById('t342-banner').textContent='OFFLINE / SYNTHETIC · 宠物装备脱下 · NO ACTUAL GAME';
 h.state=(epoch=1146,mode='ready',history=null)=>{
  const s=base(epoch,'quoted');s.entry_generation=1;s.world.pets=copy(fixture.pets);s.world.pet_roster_revision=8;s.world.inventory=copy(fixture.inventory);
  s.pet_unequip_capabilities={items:mode==='unsupported'?{}:{3709:{item:3709,profile_id:fixture.profile,source_count:1,duration_type:1}}};
  s.pet_unequip_operation=history;s.pet_unequip_operations=[];
  s.pet_equipment_capabilities={items:{}};s.pet_equipment_operation=null;s.pet_equipment_operations=[];
  s.pet_revive_service={service:null,pending:null,uncertain:false,quotes:[],bulk_quote:null};return s;
 };
 h.seed=async(epoch,mode='ready',history=null)=>{live.close();await live.sync(h.state(epoch,mode,history),live.generation);worldPreview.setPaused(true);h.check(h.ui.world===worldPreview.liveWorld,'normal unequip hydration')};
 h.receipt=(index,stage=-1)=>{const b=h.posts[index].body,op=copy(stage<0?fixture.initial:fixture.stages[stage].operation);return {...op,request_id:b.request_id,epoch:b.epoch,entry_generation:b.entry_generation,expected_pet:copy(b.expected_pet)}};
 h.emit=async(event,epoch=live.epoch,stream=live.generation)=>{const e={...copy(event),id:++h.eventId,epoch};h.events.push({...e,stream,synthetic:true});await live.event(e,stream)};
 h.stage=async(index,n)=>{const f=fixture.stages[n];
  if(n===0)await h.emit({type:'inventory_delta',slot:fixture.bag,item:copy(fixture.item)});
  else await h.emit({type:'owner_pets',pets:copy(f.pets),revision:f.revision,opcode:f.opcode,sequence:f.sequence,received_ms:performance.now(),actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
  await h.emit({type:'pet_equipment_operation',operation:h.receipt(index,n)});
 };
 h.settle=(index,kind='pending')=>{const s=h.settlers[index];h.check(s&&!s.done,'one HTTP settlement');s.done=true;kind==='error'?s.reject(Error('synthetic transport loss')):s.resolve(h.receipt(index))};
 live.post=(path,body)=>{h.check(path==='/api/pets/equipment/unequip','only expected unequip mock POST');h.posts.push({path,body:copy(body),synthetic:true,actual_network:false});return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}))};
 h.expectedBag=fixture.bag;return {...setup,pet_unequip_component:true,model_generated_receipts:true};
}'''

def scenarios(page,out,report):
    def check(expression):page.evaluate('()=>__t342.check('+expression+",'unequip browser assertion')")
    def done(name):page.evaluate('(n)=>__t342.done(n)',name)
    def seed(epoch,mode='ready'):page.evaluate('([e,m])=>__t342.seed(e,m)',[epoch,mode])
    def choose():page.locator('#pet-unequip-source').select_option('5:0')
    def click(name):page.locator('#pet-unequip-'+name).click()
    def capture(name):
        page.locator('#pet-unequip-panel').scroll_into_view_if_needed();page.screenshot(path=str(out/name));report['screenshots'].append(name)
    seed(1146,'unsupported')
    page.locator('[data-panel-target="bag-panel"]').click()
    assert page.get_by_role('button',name='确认宠物脱下1件',exact=True).count()==1
    assert page.locator('#pet-unequip-confirm').is_disabled();check('__t342.posts.length===0');done('unknown profile cannot submit')
    seed(1147);choose();assert page.locator('#pet-unequip-confirm').is_enabled();capture('01-preview.png');click('cancel');check('__t342.posts.length===0');done('current worn item and server first-empty preview, cancel zero POST')
    choose();click('confirm');page.wait_for_function('__t342.posts.length===1');page.evaluate('()=>__t342.ui.confirm()')
    check('__t342.posts.length===1 && __t342.posts[0].body.expected_bag_slot===__t342.expectedBag && __t342.posts[0].body.pocket_slot===5 && __t342.posts[0].body.equipment_slot===0')
    check('inventoryTransferUI.locked() && shopUI.locked() && !!petEquipmentUI.gate()');done('single exact guarded POST and sibling gates')
    page.evaluate('()=>__t342.stage(0,0)');check('__t342.ui.operation.inventory_observed && !__t342.ui.operation.removal_observed')
    page.evaluate('()=>__t342.stage(0,1)');check('__t342.ui.operation.stats_before_observed && __t342.ui.operation.status==="pending" && worldPreview.liveWorld.pets["1:5"].equipment_items[0]===3709')
    page.evaluate('()=>__t342.stage(0,2)');check('__t342.ui.operation.removal_observed && !__t342.ui.operation.stats_after_observed && __t342.ui.operation.status==="pending" && worldPreview.liveWorld.pets["1:5"].equipment_items[0]===0')
    page.evaluate('()=>__t342.stage(0,3)');check('__t342.ui.operation.status==="confirmed" && __t342.ui.operation.observations.inventory.item.option===3 && !__t342.ui.operation.hidden_source_fields_verified')
    page.evaluate('()=>__t342.settle(0)');page.wait_for_function('!__t342.ui.flight');check('__t342.ui.operation.status==="confirmed" && !__t342.ui.busy && __t342.posts.length===1');capture('02-confirmed.png');done('production SSE four stages retain both equal BC values and late HTTP cannot downgrade')
    seed(1148);choose();page.evaluate('()=>{worldPreview.liveWorld.inventory.pocket[__t342.expectedBag]={slot:__t342.expectedBag,item:3709,count:1,option:0,option_level:0,duration:36000,synergy:0,synergy_level:0};__t342.ui.confirm()}');check('__t342.posts.length===1');done('first-empty race rejects without POST')
    seed(1149);choose();page.evaluate('()=>{worldPreview.liveWorld.pets["1:5"].equipment_durations[0]--;__t342.ui.confirm()}');check('__t342.posts.length===1');done('worn source changed rejects without POST')
    seed(1150);choose();click('confirm');page.wait_for_function('__t342.posts.length===2');page.evaluate('()=>__t342.settle(1,"error")');page.wait_for_function('__t342.ui.busy');page.evaluate('()=>__t342.ui.confirm()');check('__t342.posts.length===2');done('unknown remains locked with no resend')
    seed(1151);choose();page.set_viewport_size({'width':430,'height':932});bounds=page.locator('#pet-unequip-source').evaluate('(n)=>({left:n.getBoundingClientRect().left,right:n.getBoundingClientRect().right})');assert bounds['left']>=0 and bounds['right']<=430,bounds;capture('03-narrow.png');done('normal source selector fits430px')
    report['synthetic_results']=page.evaluate('()=>({checks:__t342.checks,posts:__t342.posts,events:__t342.events,reads:__t342.reads,refreshes:__t342.refreshes,all_http_settled:__t342.settlers.every(s=>s.done),forbidden:__t342Forbidden})')

def main(argv=None):
    return harness.main(argv,setup=setup_script(),scenario=scenarios,output_prefix='t1142-pet-unequip-browser-',evidence_sources=(Path(__file__),ROOT/'gateway/pet_unequip_intent.py',ROOT/'gateway/pet_equipment_profiles.py'))
if __name__=='__main__':raise SystemExit(main())
