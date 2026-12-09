"""Normal pet18 panel and shared dispatcher; synthetic authority, no game API."""
import argparse,gzip,json
from offline_page import ROOT,run_page
HISTORY='docs/evidence/t995-snatcher-observe01/report.json.gz'
SETUP=r'''async state=>{
 const live=worldPreview.live;window.__positiveState=structuredClone(state);
 const s=__positiveState,w=s.world;s.entry_generation=900;s.epoch=1827;w.map_collision.epoch=s.epoch;w.skill_effects.epoch=s.epoch;
 w.player.name='OFFLINE PET18';w.skill_operation=null;w.combat.target=null;w.entities={};w.drops={};w.skill_effects.effects=[];w.skill_effects.known_absent=[];w.player.effects=[];
 const pet=w.pets['0:0'];Object.assign(pet,{resource:278,level:35,name:'离线遮蔽术宠',variant:0});pet.stats[11]=60;
 const c={slot:0,generation:pet.generation,resource:278,level:35};
 s.pet_positive_capabilities={casters:[{caster:c,profile:{profile_id:'own-pet18-level3-self-v1',skill:18,level:3,resource:278,pet_level:35,pet_generation:c.generation,mp_cost:16,max_distance:8,cooldown_ms:5000,effect:5,target:'owner'},cooldown_until:0}]};s.pet_positive_operation=null;
 window.__seedPositive=async()=>{w.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();live.close();await live.sync(structuredClone(s),live.generation);worldPreview.setPaused(true);gameplay.paint()};
 await __seedPositive();window.__calls=[];window.__reads=0;
 live.post=(path,body)=>{live.beforePost(path);return new Promise((resolve,reject)=>__calls.push({path,body:structuredClone(body),resolve,reject}))};
 live.refresh=()=>{__reads++;return Promise.resolve()};
 window.__positiveEvent=e=>live.event({...e,epoch:live.epoch,id:Math.max(live.lastId,petPositiveUI.eventId||0)+1});
 const banner=document.createElement('div');banner.textContent='OFFLINE / SYNTHETIC · 宠18 · 无实服请求';banner.style='background:#8b1616;color:white;padding:8px';document.getElementById('skills-panel').prepend(banner);
}'''
def verify(page,out,report):
 report.update(historical_state_replay=True,synthetic_caster_and_receipts=True,limits=['No live pet18, growth, random result, recovery or save acceptance.','No original animation/audio/Windows verification.'])
 r=json.loads(gzip.decompress((ROOT/HISTORY).read_bytes()));s=next(x['state'] for x in r['steps'] if x['step']=='fresh_entry')
 def check(expr,label):
  assert page.evaluate(expr),label
  report['checks'].append(label)
 page.evaluate(SETUP,s);page.wait_for_load_state('networkidle');page.locator('#skills-toggle').click()
 report['gate']=page.evaluate('petPositiveUI.gate()');assert report['gate']=='',report['gate']
 page.locator('#pet-positive-select').click()
 check('petPositiveUI.preview?.target.entry_generation===900 && __calls.length===0','normal preview uses current top-level entry and no POST')
 check('!!worldPreview.petTargetGate() && !!worldPreview.ownerSnatcherGate() && !!worldPreview.fireballGate()','positive preview locks sibling skill UI')
 check("()=>['/api/move','/api/move-actor','/api/attack','/api/skill/pet-target','/api/skill/owner-cleanse'].every(path=>{try{worldPreview.live.beforePost(path);return false}catch(e){return e.serverRejected===true}})",'shared transport blocks sibling move attack and skill during preview')
 page.locator('#skills-toggle').click();check('!petPositiveUI.busy && __calls.length===0','closing panel cancels without sending')
 page.locator('#skills-toggle').click();page.locator('#pet-positive-select').click();page.locator('#pet-positive-cancel').click();check('!petPositiveUI.busy && __calls.length===0','explicit cancel sends nothing')
 page.locator('#pet-positive-select').click();page.locator('#pet-positive-confirm').click()
 check("__calls.length===1 && __calls[0].path==='/api/skill/pet-positive' && JSON.stringify(Object.keys(__calls[0].body).sort())===JSON.stringify(['caster','epoch','expected','request_id','target'])",'normal own request crosses shared lock once, no private fields')
 page.evaluate("""()=>{const b=__calls[0].body,t=worldPreview.live.bridgeNow();window.__op={kind:'pet_positive',request_id:b.request_id,epoch:b.epoch,skill:18,level:3,caster:b.caster,target:b.target,expected:{mp:60,cost:16,effect:5},status:'pending',mp_observed:false,result_observed:false,effect_observed:false,raw_result:null,started_ms:t,write_started_ms:t,cooldown_until:t+5000};__positiveEvent({type:'pet_positive_operation',operation:structuredClone(__op)});__op.result_observed=true;__op.raw_result=1;__positiveEvent({type:'pet_positive_operation',operation:structuredClone(__op)})}""")
 check('petPositiveUI.operation.status==="pending" && petPositiveUI.busy','99 alone leaves submitted intent pending')
 page.evaluate("()=>{__op.effect_observed=true;__positiveEvent({type:'pet_positive_operation',operation:structuredClone(__op)})}")
 check('petPositiveUI.operation.status==="pending" && worldPreview.liveWorld.skill_effects.effects.length===0','receipt does not synthesize current owner effect')
 page.evaluate("()=>{__positiveEvent({type:'skill_effects',state:{...worldPreview.liveWorld.skill_effects,effects:[{skill:18,effect:5}],known_absent:[]}});__op.mp_observed=true;__op.status='confirmed';__positiveEvent({type:'pet_positive_operation',operation:structuredClone(__op)})}")
 check('petPositiveUI.operation.status==="confirmed" && !petPositiveUI.busy && worldPreview.liveWorld.pets["0:0"].stats[11]===60','three-proof receipt confirmed without changing projected pet MP')
 page.evaluate('async()=>{__calls[0].resolve({status:"pending"});await Promise.resolve();await Promise.resolve()}')
 check('petPositiveUI.operation.status==="confirmed" && __calls.length===1','late HTTP response cannot undo confirmed SSE or resend')
 page.locator('#pet-positive-panel').screenshot(path=str(out/'pet-positive-confirmed-offline.png'))
 page.evaluate("()=>__positiveEvent({type:'skill_effects',state:{...worldPreview.liveWorld.skill_effects,effects:[],known_absent:[5]}})")
 check('!worldPreview.liveWorld.skill_effects.effects.length && petPositiveUI.operation.status==="confirmed"','current effect end keeps historical confirmed receipt')
 page.set_viewport_size({'width':430,'height':932});page.locator('#pet-positive-panel').screenshot(path=str(out/'pet-positive-mobile-offline.png'))
 check('document.documentElement.scrollWidth<=430','mobile page has no horizontal overflow')
 report['submissions']=page.evaluate('__calls.map(x=>({path:x.path,body:x.body}))')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1015-positive-browser-',(__file__,HISTORY),verify))
