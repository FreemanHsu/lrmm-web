"""Normal Chrome pet equipment entry; synthetic transactions, no game access.

Reuse the bounded T342 static harness. Receipt fixtures come from the actual
pure model and PetLifecycle, not separately invented success dictionaries.
"""
from copy import copy, deepcopy
import json
import hashlib
from pathlib import Path
import struct
import sys
import test_pet_revive_payment_offline as harness

ROOT=harness.ROOT
sys.path.insert(0,str(ROOT/'gateway'))


def fixture():
    from owner_pet_session import _rows
    from pet_lifecycle import PetLifecycle
    from pet_equipment_intent import PetEquipmentIntent
    from pet_equipment_profiles import PROFILE
    # Received785 source is historical evidence; all equipment packets below
    # are explicit synthetic transactions. Never a live source selection.
    source=json.loads((ROOT/'docs/evidence/t1126-pet-equipment-projection/t1126-real-pocket-source.json').read_text())
    # Keep origin extraction tied to the committed narrow projection fixture.
    sys.path.insert(0,str(ROOT/'tests/unit'))
    from test_pet_equipment_projection import ORIGIN, EQUIP, pocket_stats
    assert source['record_hex']==ORIGIN.hex() and source['raw_hash']==hashlib.sha256(ORIGIN).hexdigest()
    life=PetLifecycle(1133);life.apply(b'\x67'+ORIGIN,1133,1)
    rows=_rows(life.snapshot()['records'])
    item=dict(slot=23,item=3709,count=1,option=0,option_level=0,duration=36000,synergy=0,synergy_level=0)
    inv={'pocket':{'23':item},'equipment':{}}
    pure=PetEquipmentIntent('browser-template',0,0,23,life,expected_pet=rows['1:0'],
        expected_item=item,inventory=inv,gold=5000,sequence=1,entry_generation=1,profile_id=PROFILE)
    initial=pure.public();stages=[]
    for seq,body in enumerate((b'\x85\x17\0',EQUIP,pocket_stats()),2):
        before=copy(life);inventory_before=deepcopy(inv)
        if body[0]==0x85:inv['pocket'].pop('23')
        else:life.apply(body,1133,seq)
        pure.observe(body,before,life,1133,seq,inventory_before=inventory_before,
            inventory_after=inv,gold_before=5000,gold_after=5000)
        stages.append({'operation':pure.public(),'pets':_rows(life.snapshot()['records']),
            'revision':life.snapshot()['revision'],'sequence':seq,'opcode':body[0]})
    assert stages[-1]['operation']['status']=='confirmed'
    return {'pets':rows,'item':item,'profile':PROFILE,'initial':initial,'stages':stages}


def setup_script():
    return '()=>{const setup=('+harness.SETUP+')();const fixture='+json.dumps(fixture(),ensure_ascii=False)+r''';
 const h=__t342,base=h.state,copy=x=>structuredClone(x),live=h.live;
 h.ui=window.petEquipmentUI;h.check(h.ui instanceof PetEquipmentUI,'production equipment instance');
 document.getElementById('t342-banner').textContent='OFFLINE / SYNTHETIC · 口袋宠物穿装 · NO ACTUAL GAME';
 h.state=(epoch=1133,mode='ready',history=null)=>{
  const s=base(epoch,'quoted');s.entry_generation=1;s.world.pets=copy(fixture.pets);s.world.pet_roster_revision=1;
  s.world.inventory={pocket:{23:copy(fixture.item)},equipment:{}};
  s.pet_equipment_capabilities={items:mode==='unsupported'?{}:{3709:{item:3709,profile_id:fixture.profile,required_level:0,source_count:1,duration_type:1}}};
  s.pet_equipment_operation=history;s.pet_equipment_operations=[];
  s.pet_revive_service={service:null,pending:null,uncertain:false,quotes:[],bulk_quote:null};return s;
 };
 h.seed=async(epoch,mode='ready',history=null)=>{live.close();await live.sync(h.state(epoch,mode,history),live.generation);
  worldPreview.setPaused(true);h.check(h.ui.world===worldPreview.liveWorld,'normal equipment hydration')};
 h.receipt=(index,stage=-1)=>{
  const b=h.posts[index].body,op=copy(stage<0?fixture.initial:fixture.stages[stage].operation);
  return {...op,request_id:b.request_id,epoch:b.epoch,entry_generation:b.entry_generation,
   expected_pet:copy(b.expected_pet),expected_item:copy(b.expected_item)};
 };
 h.emit=async(event,epoch=live.epoch,stream=live.generation)=>{
  const e={...copy(event),id:++h.eventId,epoch};h.events.push({...e,stream,synthetic:true});await live.event(e,stream);
 };
 h.stage=async(index,n)=>{
  const f=fixture.stages[n];
  if(n===0)await h.emit({type:'inventory_delta',slot:23,item:null});
  else await h.emit({type:'owner_pets',pets:copy(f.pets),revision:f.revision,opcode:f.opcode,
   sequence:f.sequence,received_ms:performance.now(),actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
  await h.emit({type:'pet_equipment_operation',operation:h.receipt(index,n)});
 };
 h.settle=(index,kind='pending')=>{const s=h.settlers[index];h.check(s&&!s.done,'one HTTP settlement');s.done=true;
  kind==='error'?s.reject(Error('synthetic transport loss')):s.resolve(h.receipt(index));
 };
 live.post=(path,body)=>{h.check(path==='/api/pets/equipment/equip','only expected equipment mock POST');
  h.posts.push({path,body:copy(body),synthetic:true,actual_network:false});
  return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}));
 };
 return {...setup,pet_equipment_component:true,model_generated_receipts:true};
}'''


def scenarios(page,out,report):
    def check(expression):page.evaluate('()=>__t342.check('+expression+",'equipment browser assertion')")
    def done(name):page.evaluate('(n)=>__t342.done(n)',name)
    def seed(epoch,mode='ready'):page.evaluate('([e,m])=>__t342.seed(e,m)',[epoch,mode])
    def choose():
        page.locator('#pet-equipment-source').select_option('23')
        page.locator('#pet-equipment-target').select_option('0')
    def click(name):page.locator('#pet-equipment-'+name).click()
    def capture(name):
        page.locator('#pet-equipment-panel').scroll_into_view_if_needed()
        page.screenshot(path=str(out/name));report['screenshots'].append(name)
    seed(1133,'unsupported')
    page.locator('[data-panel-target="bag-panel"]').click()
    assert page.get_by_role('button',name='确认宠物穿上1件',exact=True).count()==1
    assert page.locator('#pet-equipment-confirm').is_disabled()
    check('__t342.posts.length===0');done('unknown capability cannot submit')
    seed(1134);choose();assert page.locator('#pet-equipment-confirm').is_enabled()
    capture('01-preview.png');click('cancel');check('__t342.posts.length===0')
    done('ordinary source and first open pet slot preview, cancel zero POST')
    choose();click('confirm');page.wait_for_function('__t342.posts.length===1')
    check('__t342.posts[0].body.bag_slot===23 && __t342.posts[0].body.equipment_slot===0 && __t342.posts[0].body.expected_item.duration===36000')
    page.evaluate('()=>__t342.ui.confirm()');check('__t342.posts.length===1')
    check('inventoryTransferUI.locked() && shopUI.locked()')
    done('single normal POST and shared sibling lock without own deadlock')
    page.evaluate('()=>__t342.stage(0,0)');check('__t342.ui.operation.inventory_observed && !__t342.ui.operation.equipment_observed')
    page.evaluate('()=>__t342.stage(0,1)');check('__t342.ui.operation.equipment_observed && !__t342.ui.operation.stats_observed')
    page.evaluate('()=>__t342.stage(0,2)');check('__t342.ui.operation.status==="confirmed" && worldPreview.liveWorld.pets["1:0"].equipment_items[0]===3709')
    page.evaluate('()=>__t342.settle(0)');page.wait_for_function('!__t342.ui.flight')
    check('__t342.ui.operation.status==="confirmed" && !__t342.ui.busy && __t342.posts.length===1')
    capture('02-confirmed.png');done('real model three-stage receipts through production SSE, late HTTP cannot downgrade')
    seed(1135);choose();page.evaluate('()=>{worldPreview.liveWorld.inventory.pocket[23].duration--;__t342.ui.confirm()}')
    check('__t342.posts.length===1');done('source changed before final callback rejects without POST')
    seed(1136);choose();click('confirm');page.wait_for_function('__t342.posts.length===2')
    page.evaluate('()=>__t342.settle(1,"error")');page.wait_for_function('__t342.ui.busy')
    page.evaluate('()=>__t342.ui.confirm()');check('__t342.posts.length===2');done('unknown HTTP remains locked and never automatically resends')
    seed(1137);choose()
    page.set_viewport_size({'width':430,'height':932})
    bounds=page.locator('#pet-equipment-panel select').evaluate_all('(nodes)=>nodes.map(n=>({left:n.getBoundingClientRect().left,right:n.getBoundingClientRect().right}))')
    assert len(bounds)==2 and all(b['left']>=0 and b['right']<=430 for b in bounds),bounds
    capture('03-narrow.png');done('two normal selectors fit 430px viewport')
    report['synthetic_results']=page.evaluate('()=>({checks:__t342.checks,posts:__t342.posts,events:__t342.events,reads:__t342.reads,refreshes:__t342.refreshes,all_http_settled:__t342.settlers.every(s=>s.done),forbidden:__t342Forbidden})')


def main(argv=None):
    return harness.main(argv,setup=setup_script(),scenario=scenarios,
        output_prefix='t1129-pet-equipment-browser-',evidence_sources=(Path(__file__),
            ROOT/'gateway/pet_equipment_intent.py',ROOT/'gateway/pet_equipment_profiles.py',
            ROOT/'tests/unit/test_pet_equipment_projection.py'))

if __name__=='__main__':raise SystemExit(main())
