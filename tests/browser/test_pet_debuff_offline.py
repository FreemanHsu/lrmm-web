"""Normal current-family UI with synthetic authoritative packets, no game connection."""
import argparse,json,copy
from offline_page import ROOT,run_page
from test_pet_target_offline import SETUP,profile
HISTORY='docs/evidence/t899-pet20-root/actual02/report.json'
ACTIVE_HISTORY='docs/evidence/t881-area-damage-actual03/report.json'

def verify(page,out,r):
    original=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='before_cast')
    r['limits']=['Current owned identities from historical evidence, synthetic revived state0/active placement/results/MP only; historical pocket state1 was dormant.','No real cast/random/effect/consumption or Windows verification.']
    def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
    for resource,skill,name,slot in ((341,21,'大地之力',0),(327,15,'昏迷术',0),(2034,21,'大地之力',2),(2035,15,'昏迷术',1)):
        state=copy.deepcopy(original) if slot==0 else next(x['state'] for x in json.loads((ROOT/ACTIVE_HISTORY).read_text())['steps'] if x['step']=='before_cast')
        pets=state['world']['pets'];key=next(k for k,v in pets.items()if v['resource']==resource)
        if slot==0:
            chosen=pets.pop(key);old=pets.pop('0:0');old.update(storage=1,slot=1);pets['1:1']=old
            chosen.update(storage=0,slot=0,variant=0,generation=10000+skill);pets['0:0']=chosen
            next(m for m in state['latest']if m['slot']==1)['generation']=chosen['generation']
        else: chosen=pets[key]
        caster={k:chosen[k]for k in ('slot','generation','resource','level')};p=profile(caster)
        assert p['skill']==skill and p['mp_cost']==(50 if slot else 16)
        level,cost,cooldown=p['level'],p['mp_cost'],p['cooldown_ms']
        state['pet_target_capabilities']={'casters':[]}
        for row in pets.values():
            c={k:row[k]for k in ('slot','generation','resource','level')};cap=profile(c)
            if row['storage']==0 and cap:state['pet_target_capabilities']['casters'].append(dict(caster=c,profile=cap,cooldown_until=0))
        page.evaluate(SETUP,state)
        page.evaluate('''skill=>{document.querySelectorAll('#pet-target-panel>p').forEach(p=>{if(p.textContent.startsWith('OFFLINE'))p.textContent='OFFLINE / SYNTHETIC · 宠技'+skill+' · 无实服施放'})}''',skill)
        if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
        page.locator('#pet-target-caster').select_option(str(slot));page.locator('#pet-target-select').click()
        check(f'petTargetUI.preview?.profile.skill==={skill} && document.getElementById("pet-target-preview").textContent.includes("{cost} MP") && document.getElementById("pet-target-preview").textContent.includes("{name}") && __calls.length===0',f'{skill}/lv{level}/slot{slot} normal preview uses exact pet/name/{cost}MP')
        page.locator('#pet-target-cancel').click()
        page.locator('#quickbar-source').select_option(f'pet-skill:{skill}:{slot}');page.locator('#quickbar-target').select_option('10');page.locator('#quickbar-bind').click();page.keyboard.press('F1')
        check(f'petTargetUI.preview?.profile.skill==={skill} && __calls.length===0',f'{skill} second-page F1 only previews current family')
        page.locator('#pet-target-confirm').click()
        check(f'__calls.length===1 && __calls[0].body.expected.skill==={skill} && __calls[0].body.expected.level==={level} && __calls[0].body.expected.mp_cost==={cost} && __calls[0].body.caster.resource==={resource}',f'{skill}/lv{level}/slot{slot} one exact normal request')
        page.evaluate('''cooldown=>{const b=__calls[0].body;window.__familyReceipt={kind:'pet_target',request_id:b.request_id,epoch:b.epoch,skill:b.expected.skill,level:b.expected.level,caster:b.caster,target:b.target,expected:{mp:worldPreview.liveWorld.pets['0:'+b.caster.slot].stats[11],cost:b.expected.mp_cost},status:'pending',mp_observed:false,result_observed:false,raw_result:null,started_ms:worldPreview.live.bridgeNow(),cooldown_until:worldPreview.live.bridgeNow()+cooldown};window.__familyStats=JSON.stringify(worldPreview.liveWorld.pets['0:'+b.caster.slot].stats)}''',cooldown)
        page.evaluate('__petEvent({type:"pet_target_operation",operation:__familyReceipt})')
        if skill==15:
            page.evaluate('''async()=>{const e=structuredClone(worldPreview.liveWorld.entities['4:23']);e.pet_skill_observations={epoch:worldPreview.live.epoch,target:{key:e.key,resource:e.resource,entry_generation:e.entry_generation},complete:false,active_skills:[15],ended_skills:[],sequence:500};window.__oldTargetActor=worldPreview.remoteActors.get(e.key).player;await __petEvent({type:'entity',entity:e})}''')
            check('petTargetUI.busy && document.getElementById("pet-target-status").textContent.includes("昏迷活动") && __oldTargetActor===worldPreview.remoteActors.get("4:23").player', '15 observation paints through real entity route without ACK or actor replacement')
            page.evaluate('''async()=>{const e=structuredClone(worldPreview.liveWorld.entities['4:23']);e.skill_observations={active_skills:[4]};e.pet_skill_observations.active_skills=[];e.pet_skill_observations.ended_skills=[15];e.pet_skill_observations.sequence++;await __petEvent({type:'entity',entity:e})}''')
            check('petTargetUI.busy && document.getElementById("pet-target-status").textContent.includes("昏迷结束")','15 exact independent end is visible before late MP acknowledgement')
        page.evaluate('__petEvent({type:"pet_target_operation",operation:{...__familyReceipt,status:"confirmed",mp_observed:true,result_observed:true,raw_result:1}})')
        check('!petTargetUI.busy && petTargetPresentation.instances.length===0 && __familyStats===JSON.stringify(worldPreview.liveWorld.pets["0:"+__familyReceipt.caster.slot].stats)',f'{skill} confirmed receipt never borrows20 effects or writes MP')
        if skill==15:check('document.getElementById("pet-target-status").textContent.includes("昏迷结束")','late terminal confirmation never reopens15 observation')
        page.locator('#pet-target-panel').screenshot(path=str(out/f'pet{skill}-lv{level}-normal.png'))
        page.evaluate('''async()=>{const s=structuredClone(__petSeed);s.epoch=worldPreview.live.epoch+1;s.pet_target_operation={...__familyReceipt,status:'confirmed',mp_observed:true,result_observed:true,raw_result:1,prior_session:true};await __petSync(s)}''')
        check('__calls.length===1 && !petTargetUI.busy && petTargetPresentation.instances.length===0',f'{skill} replacement entry history never replays request or visual')
    page.evaluate("window.dispatchEvent(new Event('pagehide'))")

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t912-pet-debuff-browser-',(__file__,'tests/browser/test_pet_target_offline.py',HISTORY,ACTIVE_HISTORY,'gateway/pet_target_skill.py'),verify))
