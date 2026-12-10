"""Normal I owner2/pet target with real pure receipts; isolated synthetic events."""
import argparse,gzip,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from offline_page import run_page
from test_world_map_offline import SYNC
from owner_pet_positive_intent import OwnerPetPositive,PROFILE,SHIELD_PROFILE
from functools import partial
HISTORY='docs/evidence/t1418-remaining-two-actual01/report.json.gz'
def verify(page,out,report,*,skill=2,level=7):
 profile=PROFILE if (skill,level)==(2,7) else SHIELD_PROFILE
 assert (skill,level) in ((2,7),(7,5))
 cost=profile['mp_cost']
 report.update(synthetic_events=True,actual_server_receipts=False,pure_production_receipts=True,
  limits=['Historical866 state shape only; no new login/cast/SQL.','No pet effect lifetime, benefit, Windows or persistence claim.'])
 source=json.loads(gzip.decompress((ROOT/HISTORY).read_bytes()))
 seed=next(x['state']for x in source['steps']if x['step']=='before_normal_close')
 seed=json.loads(json.dumps(seed));seed['world']['player']['name']='OFFLINE OWNER'+str(skill)
 seed['owner_pet_positive_capability']=PROFILE
 seed['owner_pet_positive_capabilities']=[PROFILE,SHIELD_PROFILE]
 seed['world']['skill_operation']=None
 page.evaluate(SYNC,seed)
 page.evaluate('''()=>{window.__oppCalls=[];window.__oppReply=null;window.__oppBeforePets=JSON.stringify(worldPreview.liveWorld.pets);const l=worldPreview.live;
 l.post=(path,body)=>{l.beforePost?.(path);__oppCalls.push({path,body:structuredClone(body)});if(path!=='/api/skill/owner-pet-positive')throw Error('unexpected operation');return new Promise(resolve=>{__oppReply=resolve})};
 window.__oppEvent=async op=>{const l=worldPreview.live;await l.event({type:'skill_operation',id:Math.max(l.lastId,ownerPetPositiveUI.eventId)+1,epoch:l.epoch,operation:op})};
 window.__oppMp=async value=>{const l=worldPreview.live;await l.event({type:'vitals',id:Math.max(l.lastId,ownerPetPositiveUI.eventId)+1,epoch:l.epoch,actor_kind:3,index:11,value})};}''')
 def check(js,label):
  assert page.evaluate(js),label;report['checks'].append(label)
 check('ownerPetPositiveUI.constructor.validCapability(ownerPetPositiveUI.capability) && ownerPetPositiveUI.available().length===3','normal hydrate exposes fixed capability and three historical active pets')
 page.keyboard.press('i')
 page.locator('#owner-pet-positive-target').select_option('0')
 if skill==7:
  page.locator('#owner-pet-positive-select').click()
  page.locator('#owner-pet-positive-skill').select_option('7')
  check('!ownerPetPositiveUI.preview && __oppCalls.length===0 && ownerPetPositiveUI.capability.skill===7','normal skill switch clears old2 preview with zero requests')
 page.locator('#owner-pet-positive-select').click()
 check('!!ownerPetPositiveUI.preview && __oppCalls.length===0 && ownerPetPositiveUI.preview.target.resource===543','normal I selects existing543; preview sends nothing')
 check('!!worldPreview.selfEvasionGate() && !!worldPreview.petHealGate() && !!worldPreview.growthGate()','new preview blocks self skill, pet heal and growth without self-recursion')
 page.locator('#owner-pet-positive-panel').screenshot(path=str(out/f'owner{skill}-pet-preview-offline.png'))
 page.locator('#owner-pet-positive-cancel').click()
 check('!ownerPetPositiveUI.busy && __oppCalls.length===0','cancel releases preview with zero requests')
 # Existing skill2 shortcut/selection remains the independent self path.
 page.locator('#self-evasion-choice').select_option('2:7')
 page.locator('#self-evasion-select').click()
 check('!!selfEvasionUI.preview && !!worldPreview.ownerPetPositiveGate() && !ownerPetPositiveUI.preview','old self2 preview remains separate and blocks the new target entry')
 page.locator('#self-evasion-cancel').click()
 page.locator('#owner-pet-positive-select').click()
 page.locator('#owner-pet-positive-confirm').click()
 call=page.evaluate('__oppCalls[0]');body=call['body']
 assert call['path']=='/api/skill/owner-pet-positive'
 assert set(body)=={'epoch','request_id','expected','target'}
 assert body['expected']=={'skill':skill,'level':level,'mp':seed['world']['player']['stats'][11]}
 assert set(body['target'])=={'kind','id','entry_generation','generation','resource','level'} and body['target']['kind']==0 and body['target']['resource']==543
 report['checks'].append('one exact owner-pet request; no private identity/caster/profile fields')
 pure=OwnerPetPositive(body['request_id'],body['target'],0,mp=body['expected']['mp'],max_mp=seed['world']['player']['stats'][13],skill=skill,level=level)
 def public():return dict(pure.public(),epoch=body['epoch'],started_ms=1000)
 pending=public();page.evaluate('__oppEvent',pending)
 if skill==7:
  other=OwnerPetPositive(body['request_id'],body['target'],0,mp=body['expected']['mp'],max_mp=seed['world']['player']['stats'][13])
  other.observe_stats({11:body['expected']['mp']-60},1);other.observe_alarm(dict(caster_kind=3,target_kind=0,target_id=body['target']['id'],skill=2,raw_result=1),2)
  page.evaluate('__oppEvent',dict(other.public(),epoch=body['epoch'],started_ms=1000))
  check('ownerPetPositiveUI.operation.skill===7 && ownerPetPositiveUI.operation.status==="pending" && document.querySelector("#owner-pet-positive-skill").disabled && document.querySelector("#owner-pet-positive-target").disabled','real pure other-skill receipt cannot complete pending7; both selectors locked')
 check('ownerPetPositiveUI.busy && !ownerPetPositiveUI.operation.mp_observed && worldPreview.liveWorld.player.stats[11]===915','pending receipt never predicts MP or pet effects')
 pure.observe_stats({11:body['expected']['mp']-cost},1)
 page.evaluate('__oppMp',body['expected']['mp']-cost);page.evaluate('__oppEvent',public())
 check('ownerPetPositiveUI.operation.status==="pending" && ownerPetPositiveUI.operation.mp_observed && ownerPetPositiveUI.busy','actual owner MP event alone remains pending')
 pure.observe_alarm(dict(caster_kind=3,target_kind=0,target_id=body['target']['id'],skill=skill,raw_result=1),2)
 result=public();page.evaluate('__oppEvent',result)
 check('!ownerPetPositiveUI.busy && ownerPetPositiveUI.operation.status==="result_observed" && ownerPetPositiveUI.operation.effect_observed===false && ownerPetPositiveUI.$("results").textContent.includes("增益状态暂不可确认")','real pure two-proof result releases lock while keeping effect unknown')
 page.evaluate('(op)=>__oppReply(op)',pending)
 check('ownerPetPositiveUI.operation.status==="result_observed" && __oppCalls.length===1','late pending HTTP cannot downgrade SSE terminal or resend')
 page.locator('#owner-pet-positive-panel').screenshot(path=str(out/f'owner{skill}-pet-result-offline.png'))
 check('JSON.stringify(worldPreview.liveWorld.pets)===__oppBeforePets','no target or other pet stats/effect fields invented by UI')
 # Normal hydrate of the completed snapshot does not repeat the operation.
 completed=json.loads(json.dumps(seed));completed['world']['skill_operation']=result
 completed['world']['player']['stats'][11]-=cost
 completed['last_event_id']=page.evaluate('worldPreview.live.lastId')
 page.evaluate(SYNC,completed)
 check('__oppCalls.length===1 && ownerPetPositiveUI.operation.status==="result_observed" && !ownerPetPositiveUI.busy','same-entry refresh displays terminal without replay')
 page.locator('#owner-pet-positive-select').click()
 page.evaluate('''()=>{const w=worldPreview.liveWorld;w.pets['0:0']={...w.pets['0:0'],generation:w.pets['0:0'].generation+1};ownerPetPositiveUI.paint()}''')
 check('!ownerPetPositiveUI.preview && document.querySelector("#owner-pet-positive-confirm").disabled && __oppCalls.length===1','same-slot replacement invalidates selection before any send')
 page.evaluate('window.dispatchEvent(new Event("pagehide"))')
 check('ownerPetPositiveUI.world===null && !ownerPetPositiveUI.preview && __oppCalls.length===1','pagehide clears current target; no automatic retry')
 report['synthetic_calls']=page.evaluate('__oppCalls')
 report['public_receipts']=[pending,result]
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--owner-pet-shield',action='store_true');a=p.parse_args()
 raise SystemExit(run_page(a.output,'t1472-owner-pet-browser-',('tests/browser/test_owner_pet_positive_offline.py','tests/browser/test_world_map_offline.py','gateway/owner_pet_positive_intent.py',HISTORY),partial(verify,skill=7,level=5) if a.owner_pet_shield else verify))
