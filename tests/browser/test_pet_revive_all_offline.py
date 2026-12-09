"""T1110 normal Chrome bulk revival using the existing isolated T342 harness.
Historical sanitized pocket sources; synthetic fees/events only, never game I/O.
"""
from pathlib import Path
import gzip
import hashlib
import json
import test_pet_revive_payment_offline as harness

ROOT = harness.ROOT
HISTORY = ROOT/'docs/evidence/t1103-delayed-f-actual01/actual/report.json.gz'


def setup_script():
    raw = gzip.decompress(HISTORY.read_bytes())
    assert hashlib.sha256(raw).hexdigest() == 'b8b2228c235e571184912a37fd6b1195d16a3a468d3b8f8a7a8c4db9c1868714'
    report = json.loads(raw)
    state = next(r['state'] for r in report['steps'] if r['step']=='quick_item_before_close')
    pockets = state['world']['pets']
    assert len(pockets)==6 and [p['slot'] for p in pockets.values() if p['variant']==1]==[3,4]
    # Reuse the reviewed production LiveConnection/normal page setup and its
    # isolated fake transport. Only this explicit scenario state is synthetic.
    return '()=>{const setup=('+harness.SETUP+')();const historical='+json.dumps(pockets,ensure_ascii=False)+r''';
 const h=__t342,base=h.state,copy=x=>structuredClone(x),live=h.live;
 h.ui=window.petReviveAllUI;h.check(h.ui instanceof PetReviveAllUI,'production bulk instance');
 document.getElementById('t342-banner').textContent='OFFLINE / SYNTHETIC · 全体复活整链验收 · NO ACTUAL GAME';
 document.getElementById('t342-banner').style='position:fixed;top:0;right:0;z-index:99999;background:#8b1616;color:white;padding:5px;font-size:12px;max-width:100%;box-sizing:border-box';
 h.state=(epoch=1110,mode='quoted',history=null)=>{
  const s=base(epoch,'quoted');s.entry_generation=1;s.world.pets=copy(historical);
  s.world.player.gold=mode==='poor'?100:50000;s.world.pet_roster_revision=1;
  const targets=[3,4].map(slot=>({pocket_slot:slot,source_generation:s.world.pets['1:'+slot].generation,
   level:38,fee:8901,maximum_fee:22698,price_profile:'t343-original-libm-levels-16-35-38-tax-u8-v1'}));
  s.pet_revive_capabilities['28'].all_revive=true;s.pet_revive_capabilities['28'].single_revive=true;
  s.pet_revive_capabilities['28'].read_only=false;s.pet_revive_service.service.tax_ratio_raw=100;
  s.pet_revive_service.quotes=targets.map(({maximum_fee,...q})=>({...q,affordable:q.fee<=s.world.player.gold}));
  s.pet_revive_service.bulk_quote={profile_id:'pet-revive-all-verified-v1',targets,quoted_total:17802,
   maximum_total_fee:45396,gold_before:s.world.player.gold,affordable:mode!=='poor'};
  if(mode==='unknown')s.pet_revive_service.bulk_quote=null;
  s.pet_revive_all_operation=history;s.pet_revive_all_operations=[];return s;
 };
 h.seed=async(epoch,mode='quoted',history=null)=>{live.close();await live.sync(h.state(epoch,mode,history),live.generation);
  worldPreview.setPaused(true);h.check(h.ui.world===worldPreview.liveWorld,'normal bulk hydration')};
 h.receipt=(index,count=0,status='pending')=>{
  const b=h.posts[index].body,s=b.expected_service,targets=b.expected_quotes.map((q,i)=>({...copy(q),
   status:i<count?'confirmed':'not_observed',be_sequence:i<count?100+2*i:null,a4_sequence:i<count?101+2*i:null,
   gold_before:i<count?b.expected_gold-8901*i:null,gold_after:i<count?b.expected_gold-8901*(i+1):null,observed_debit:i<count?8901:null}));
  return {kind:'pet_revive_all',request_id:b.request_id,epoch:b.epoch,npc:s.npc,resource:s.resource,
   tax_ratio_raw:s.tax_ratio_raw,service_request_id:s.request_id,service_revision:s.revision,
   quoted_total:17802,maximum_total_fee:b.maximum_total_fee,gold_before:b.expected_gold,status,targets,
   observed_gold:b.expected_gold-8901*count,confirmed_total_fee:8901*count,pending_gold:null,partial_observed:count>0&&count<2};
 };
 h.emit=async(operation,epoch=live.epoch,stream=live.generation)=>{
  const e={type:'pet_revive_all_operation',id:++h.eventId,epoch,operation:copy(operation)};
  h.events.push({...e,stream,synthetic:true});await live.event(e,stream);
 };
 h.settle=(index,result='pending')=>{const s=h.settlers[index];h.check(s&&!s.done,'single HTTP settlement');s.done=true;
  result==='error'?s.reject(Error('synthetic late HTTP error')):s.resolve(h.receipt(index,0,result))};
 live.post=(path,body)=>{h.check(path==='/api/pets/revive/all','only bulk mock POST');
  h.posts.push({path,body:copy(body),synthetic:true,actual_network:false});
  return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}))};
 return {...setup,bulk_component:true,historical_sources_only:true};
}'''


def scenarios(page,out,report):
    def seed(epoch,mode='quoted'):
        page.evaluate('([e,m])=>__t342.seed(e,m)',[epoch,mode])
    def check(expression):
        page.evaluate('()=>__t342.check('+expression+",'bulk scenario assertion')")
    def done(name):page.evaluate('(n)=>__t342.done(n)',name)
    def click(name):page.locator('#pet-revive-all-'+name).click()
    def capture(name):
        page.locator('#pet-revive-all-summary').scroll_into_view_if_needed()
        page.screenshot(path=str(out/name));report['screenshots'].append(name)
    page.locator('[data-panel-target="pet-revive-panel"]').click()
    seed(1110,'unknown')
    assert page.locator('#pet-revive-all-preview').is_disabled()
    check('__t342.posts.length===0')
    done('unknown complete bulk price disables submission without partial subset')
    seed(1111,'poor')
    assert page.locator('#pet-revive-all-confirm').is_disabled()
    check('__t342.posts.length===0')
    done('maximum-fee balance gate prevents submission')
    seed(1112);click('preview')
    assert page.locator('#pet-revive-all-confirm').is_enabled()
    assert '45396' in page.locator('#pet-revive-all-summary').inner_text()
    assert '17802' in page.locator('#pet-revive-all-summary').inner_text()
    capture('01-full-preview.png');click('cancel')
    check('__t342.posts.length===0 && __t342.ui.choice===null')
    done('normal preview lists estimate and maximum, cancel has zero POST')
    click('preview');page.evaluate('()=>{__t342.before=JSON.stringify(worldPreview.liveWorld)}');click('confirm')
    page.wait_for_function('__t342.posts.length===1')
    check('__t342.posts[0].body.expected_pockets.length===20 && __t342.posts[0].body.expected_pockets.filter(Boolean).length===6 && __t342.posts[0].body.expected_quotes.length===2')
    check('petReviveUI.busy && inventoryTransferUI.locked() && shopUI.locked() && petUI.gate()!==""')
    check('JSON.stringify(worldPreview.liveWorld)===__t342.before')
    page.evaluate('async()=>{await __t342.ui.confirm();await __t342.ui.cancel()}')
    check('__t342.posts.length===1')
    done('single complete-body submission, shared lock and no optimistic asset change')
    page.evaluate('()=>__t342.emit(__t342.receipt(0,1))')
    check('__t342.ui.operation.status==="pending" && __t342.ui.operation.targets[0].status==="confirmed" && __t342.ui.operation.targets[1].status==="not_observed" && petReviveUI.busy')
    capture('02-partial-result.png')
    done('first actual-shaped receipt leaves second target unresolved and lock held')
    page.evaluate('async()=>{await __t342.emit(__t342.receipt(0,2,"confirmed"));__t342.settle(0,"error")}')
    page.wait_for_function('!petReviveUI.busy')
    check('__t342.ui.operation.status==="confirmed" && __t342.posts.length===1 && __t342.refreshes===0')
    done('complete per-target SSE beats late failed HTTP without retry')
    seed(1113);click('preview');click('confirm');page.wait_for_function('__t342.posts.length===2')
    page.evaluate('async()=>{await __t342.emit(__t342.receipt(1,1,"unconfirmed"));__t342.settle(1)}')
    check('petReviveUI.busy && __t342.ui.operation.partial_observed && __t342.ui.operation.targets[1].status==="not_observed"')
    done('partial timeout retains observation and blocks automatic continuation')
    # New completed entry only retains the former operation as history.
    page.evaluate('async()=>{const previous={...__t342.receipt(1,1,"unconfirmed"),prior_session:true};await __t342.seed(1114,"quoted",previous)}')
    check('!petReviveUI.busy && __t342.posts.length===2')
    click('preview');page.evaluate('()=>{worldPreview.liveWorld.pets["1:0"].hp--}');page.evaluate('()=>__t342.ui.confirm()')
    check('__t342.posts.length===2')
    done('all 20 sources include non-target pets, changed preimage prevents sending')
    seed(1115);click('preview')
    old_stream=page.evaluate('worldPreview.live.generation')
    page.evaluate('()=>__t342.seed(1116)')
    page.evaluate('([e,g])=>__t342.emit(__t342.receipt(0,2,"confirmed"),e,g)',[1112,old_stream])
    check('__t342.ui.operation===null && __t342.posts.length===2')
    done('old entry and stream receipt cannot populate new operation')
    page.set_viewport_size({'width':430,'height':932});click('preview')
    box=page.locator('#pet-revive-all-summary').bounding_box();assert box and 0<=box['x'] and box['x']+box['width']<=430
    capture('03-narrow-preview.png');click('cancel')
    done('normal narrow panel remains within viewport with zero extra requests')
    report['synthetic_results']=page.evaluate('()=>({checks:__t342.checks,posts:__t342.posts,events:__t342.events,reads:__t342.reads,refreshes:__t342.refreshes,all_http_settled:__t342.settlers.every(s=>s.done),forbidden:__t342Forbidden})')
    assert report['synthetic_results']['all_http_settled'] and not report['synthetic_results']['forbidden']


def main(argv=None):
    return harness.main(argv,setup=setup_script(),scenario=scenarios,
        output_prefix='t1110-bulk-revive-browser-',evidence_sources=(Path(__file__),HISTORY))

if __name__=='__main__':raise SystemExit(main())
