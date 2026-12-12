"""Normal pet19 UI with explicitly synthetic swap/results; no live session."""
import argparse,json
from offline_page import ROOT,run_page
from experience_controls import front,close,SOURCE
from test_pet_target_offline import SETUP,profile
HISTORY='docs/evidence/t919-pet15-actual01/report.json'
def verify(page,out,r):
 s=next(z['state']for z in json.loads((ROOT/HISTORY).read_text())['steps']if z['step']=='final_assets')
 pets=s['world']['pets'];chosen=pets.pop('1:0');old=pets.pop('0:0');old.update(storage=1,slot=0);pets['1:0']=old
 chosen.update(storage=0,slot=0,generation=92701);pets['0:0']=chosen
 next(m for m in s['latest']if m['slot']==1)['generation']=chosen['generation']
 c={k:chosen[k]for k in ('slot','generation','resource','level')};cap=profile(c);assert cap['skill']==19
 s['pet_target_capabilities']={'casters':[dict(caster=c,profile=cap,cooldown_until=0)]}
 r['limits']=['Historical actual roster with synthetic normal swap, target and19 receipts; no actual recall/summon/cast.','No19 original animation implemented; old family and owner visuals must stay absent.']
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 page.evaluate(SETUP,s)
 page.evaluate("document.querySelector('#pet-target-panel>p').textContent='OFFLINE / SYNTHETIC · 宠物火球19 · 无实服施放'")
 front(page,'system-panel')
 page.locator('#quickbar-source').select_option('pet-skill:19:0');page.locator('#quickbar-target').select_option('0');page.locator('#quickbar-bind').click();close(page,'system-panel');page.locator('#world').focus();page.keyboard.press('F1')
 check('petTargetUI.preview?.profile.skill===19 && __calls.length===0','normal F1 opens exact19 preview without POST')
 check('document.getElementById("pet-target-preview").textContent.includes("50 MP") && document.getElementById("pet-target-preview").textContent.includes("火球术")','visible exact19 cost and name')
 page.locator('#pet-target-cancel').click();check('__calls.length===0 && !petTargetUI.busy','cancel19 sends no request')
 page.locator('#pet-target-select').click();page.locator('#pet-target-confirm').click()
 check('__calls.length===1 && __calls[0].body.expected.skill===19 && __calls[0].body.expected.level===7 && __calls[0].body.caster.resource===543','normal confirm sends one exact caster/family intent')
 page.evaluate('''async()=>{const b=__calls[0].body;window.__before19=JSON.stringify([worldPreview.liveWorld.player.stats,worldPreview.liveWorld.pets['0:0'].stats,worldPreview.liveWorld.entities['4:23'].hp]);window.__op19={kind:'pet_target',request_id:b.request_id,epoch:b.epoch,skill:19,level:7,caster:b.caster,target:b.target,expected:{mp:worldPreview.liveWorld.pets['0:0'].stats[11],cost:50},status:'pending',mp_observed:false,result_observed:false,raw_result:null,started_ms:worldPreview.live.bridgeNow(),cooldown_until:worldPreview.live.bridgeNow()+5000};await __petEvent({type:'pet_target_operation',operation:__op19})}''')
 check('petTargetUI.busy && petTargetPresentation.instances.length===0 && !window.petFamilyPresentation','pending19 waits for authority without old effects')
 page.evaluate("__petEvent({type:'pet_target_operation',operation:{...__op19,status:'confirmed',raw_result:1,mp_observed:true,result_observed:true}})")
 check('!petTargetUI.busy && __before19===JSON.stringify([worldPreview.liveWorld.player.stats,worldPreview.liveWorld.pets["0:0"].stats,worldPreview.liveWorld.entities["4:23"].hp])','confirmed19 text releases pending without invented MP/HP')
 check('petTargetPresentation.instances.length===0 && !window.petFamilyPresentation && !fireballPresentation.casterPose() && !lowFireballPresentation.casterPose()','19 borrows neither20/15/21 effects nor owner8 pose')
 page.locator('#pet-target-panel').screenshot(path=str(out/'pet19-confirmed.png'))
 page.evaluate("async()=>{const s=structuredClone(__petSeed);s.epoch++;s.pet_target_operation={...__op19,status:'confirmed',raw_result:1,mp_observed:true,result_observed:true,prior_session:true};await __petSync(s)}")
 check('__calls.length===1 && !petTargetUI.busy && !window.petFamilyPresentation','new epoch keeps history without replay')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t926-pet19-browser-',(__file__,SOURCE,HISTORY,'tests/browser/test_pet_target_offline.py'),verify))
