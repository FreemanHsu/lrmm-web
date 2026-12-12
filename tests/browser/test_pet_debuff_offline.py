"""Normal current-family UI with synthetic authoritative packets, no game connection."""
import argparse,json,copy
from offline_page import ROOT,run_page
from experience_controls import front,close,SOURCE
from test_pet_target_offline import SETUP,profile
HISTORY='docs/evidence/t899-pet20-root/actual02/report.json'
ACTIVE_HISTORY='docs/evidence/t881-area-damage-actual03/report.json'

def verify(page,out,r):
    original=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='before_cast')
    r['limits']=['Current owned identities from historical evidence, synthetic revived state0/active placement/results/MP only; historical pocket state1 was dormant.','Synthetic normal-page original visuals; no new live result, consumption or Windows verification.']
    def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
    page.evaluate(r"""()=>{
      window.__familyDraws=[];window.__familyOrder=[];
      const ctx=document.getElementById('world').getContext('2d'),draw=ctx.drawImage;
      ctx.drawImage=function(...args){const src=args[0]?.src||'';if(src.endsWith('/gameplay/'+window.__familyResource+'.png'))__familyDraws.push(args.slice(1));if(src.endsWith('/gameplay/1.png'))__familyOrder.push('target');return draw.apply(this,args)};
      window.__familyBinding=()=>{const i=petFamilyPresentation.instances[0];return i?{...i.actors,logicTick:Math.floor(worldPreview.sim.time/25),casterAction:0,targetAction:0,casterDead:false,targetDead:false}:null};
      window.__familyLayers=()=>petFamilyPresentation.instances.flatMap(i=>i.effects.filter(e=>!e.removed).map(e=>({resource:e.spec.resource,visible:e.resource.steps[e.step].visible,step:e.step})));
      window.__familyPoseDrawn=()=>{__familyDraws=[];worldPreview.render();const pose=petFamilyPresentation.casterPose(__familyBinding());if(!pose)return false;const pack=gameplay.actorAssets[__familyResource],f=pack.textures[pack.clips['3:'+pose.direction].steps[pose.step].texture];return __familyDraws.some(v=>JSON.stringify(v.slice(0,4))===JSON.stringify([f.sx,f.sy,f.w,f.h]))};
    }""")
    check('!window.PET_FAMILY_ASSETS && !window.petFamilyPresentation','no four-family pack on the login page')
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
        if resource==341:
            page.evaluate(SETUP,{**state,'pet_target_capabilities':{'casters':[]}})
            check('!window.petFamilyPresentation','no current capability keeps the pack unloaded on entry')
            page.evaluate('caps=>__petEvent({type:"pet_target_state",capabilities:caps,operation:null})',state['pet_target_capabilities'])
            page.wait_for_function('!!window.petFamilyPresentation?.pack',timeout=6000)
            check('petFamilyPresentation.instances.length===0 && __calls.length===0','live capability change loads frames without replay or commands')
        else:
            page.evaluate(SETUP,state)
        if resource in (341,327):
            check('PetFamilyPresentation.validPack(petFamilyPresentation.pack) && !window.PET_FAMILY_ASSETS','capability loads and validates four-family pack')
            page.evaluate("""()=>{
      const fx=petFamilyPresentation.drawTargetAfterBody.bind(petFamilyPresentation);
      petFamilyPresentation.drawTargetAfterBody=(...args)=>{const result=fx(...args);__familyOrder.push(result?'family':'empty');return result};
            }""")
        page.evaluate('r=>window.__familyResource=String(r)',resource)
        page.wait_for_function('gameplay.images[__familyResource]?.complete && gameplay.images[__familyResource].naturalWidth>0')
        page.evaluate('''skill=>{document.querySelectorAll('#pet-target-panel>p').forEach(p=>{if(p.textContent.startsWith('OFFLINE'))p.textContent='OFFLINE / SYNTHETIC · 宠技'+skill+' · 无实服施放'})}''',skill)
        if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
        page.locator('#pet-target-caster').select_option(str(slot));page.locator('#pet-target-select').click()
        check(f'petTargetUI.preview?.profile.skill==={skill} && document.getElementById("pet-target-preview").textContent.includes("{cost} MP") && document.getElementById("pet-target-preview").textContent.includes("{name}") && __calls.length===0',f'{skill}/lv{level}/slot{slot} normal preview uses exact pet/name/{cost}MP')
        page.locator('#pet-target-cancel').click()
        front(page,'system-panel')
        page.locator('#quickbar-source').select_option(f'pet-skill:{skill}:{slot}');page.locator('#quickbar-target').select_option('10');page.locator('#quickbar-bind').click();close(page,'system-panel');page.locator('#world').focus();page.keyboard.press('F1')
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
        check('petFamilyPresentation.instances.length===1 && __familyPoseDrawn()',f'{skill}/lv{level} original pet action3 atlas is used by normal renderer')
        page.evaluate('__familyOrder=[];worldPreview.render()')
        check('__familyOrder.indexOf("family")===__familyOrder.indexOf("target")+1',f'{skill}/lv{level} original effect follows target body')
        if skill==21:
            check('__familyLayers().length===2 && !__familyLayers()[1].visible','21 base and one frozen random extra start together; extra hidden')
            page.evaluate('worldPreview.advance(975)')
            check('!__familyLayers()[1].visible','21 extra hidden through39 phases')
            page.evaluate('worldPreview.advance(25)')
            check('__familyLayers()[1].visible && petFamilyPresentation.instances[0].tick===40','21 random extra first visible at40 phases')
        else:
            page.evaluate(f'worldPreview.advance({850 if level==3 else 1250})')
            check(f'petFamilyPresentation.instances[0].successorCreated && __familyLayers().at(-1).resource==="ef{161 if level==3 else 171}" && !__familyLayers().at(-1).visible',f'15/lv{level} completed base creates original hidden successor')
            page.evaluate(f'worldPreview.advance({550 if level==3 else 750})')
            check('__familyLayers().at(-1).visible','15 successor becomes visible at original phase')
        page.locator('#world').screenshot(path=str(out/f'pet{skill}-lv{level}-effect.png'))
        page.evaluate('__petEvent({type:"pet_target_operation",operation:{...__familyReceipt,status:"confirmed",mp_observed:true,result_observed:true,raw_result:1}})')
        check('petFamilyPresentation.instances.length===1 && __familyStats===JSON.stringify(worldPreview.liveWorld.pets["0:"+__familyReceipt.caster.slot].stats)','duplicate receipt neither recreates visual nor writes authority')
        page.locator('#pet-target-panel').screenshot(path=str(out/f'pet{skill}-lv{level}-normal.png'))
        page.evaluate("()=>{window.__beforeEntry=petFamilyPresentation}")
        page.evaluate('''async()=>{const s=structuredClone(__petSeed);s.epoch=worldPreview.live.epoch+1;s.pet_target_operation={...__familyReceipt,status:'confirmed',mp_observed:true,result_observed:true,raw_result:1,prior_session:true};await __petSync(s)}''')
        if resource==341:
            check('!window.petFamilyPresentation && __beforeEntry.destroyed && !__beforeEntry.context','entry with no capability releases previous pet controller')
        else:
            check('petFamilyPresentation===__beforeEntry','same family entry retains validated frame table')
        check('__calls.length===1 && !petTargetUI.busy && petTargetPresentation.instances.length===0 && __beforeEntry.instances.length===0',f'{skill} replacement entry history never replays request or visual')
        page.evaluate('delete window.__beforeEntry')
    page.evaluate("window.dispatchEvent(new Event('pagehide'))")
    check('!window.petFamilyPresentation && !window.PET_FAMILY_ASSETS','release loaded family on pagehide')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t912-pet-debuff-browser-',(__file__,SOURCE,'tests/browser/test_pet_target_offline.py',HISTORY,ACTIVE_HISTORY,'gateway/pet_target_skill.py'),verify))
