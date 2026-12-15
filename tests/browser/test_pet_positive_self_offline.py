"""T1078 normal I panel; synthetic authority only, to run after root integration.

Uses the existing isolated static-page harness. Never accesses a game API.
"""
import argparse
import gzip
import json
from offline_page import ROOT, run_page
from experience_controls import SOURCE, close, front
from test_pet_positive_offline import HISTORY, SETUP
from test_world_shell_offline import VIEWPORTS


def verify(page, out, report, template=0):
    report.update(historical_state_replay=True, synthetic_caster_and_receipts=True,
                  limits=['No live self cast, effect, save, audio or Windows acceptance.'])
    raw = json.loads(gzip.decompress((ROOT / HISTORY).read_bytes()))
    state = next(x['state'] for x in raw['steps'] if x['step'] == 'fresh_entry')

    def check(expression, label):
        assert page.evaluate(expression), label
        report['checks'].append(label)

    report['synthetic_owner_type'] = template
    state['world']['player']['type'] = template
    page.evaluate(SETUP, state)
    page.evaluate("""async()=>{
      const s=__positiveState,row=s.pet_positive_capabilities.casters[0];
      s.pet_positive_capabilities.self_casters=[{...structuredClone(row),profile:{...row.profile,profile_id:'own-pet18-level3-self-pet-v1',target:'self_pet'}}];
      await __seedPositive();
    }""")
    page.locator('#skills-toggle').click()
    page.locator('#pet-positive-select').click()
    page.locator('#pet-positive-target').select_option('self_pet')
    check('!petPositiveUI.hasPreview() && __calls.length===0', 'target switch cancels old owner preview without POST')
    page.locator('#pet-positive-select').click()
    check("petPositiveUI.preview.target.kind===petPositiveUI.preview.caster.slot && petPositiveUI.preview.target.generation===petPositiveUI.preview.caster.generation && petPositiveUI.preview.target.id===worldPreview.liveWorld.player.entity_id && petPositiveUI.preview.target.entry_generation===900", 'self preview freezes same pet slot, generation and owner identity')
    check("!!worldPreview.petTargetGate() && !!worldPreview.ownerSnatcherGate() && !!worldPreview.fireballGate()", 'self preview shares sibling skill lock')
    page.locator('#pet-positive-cancel').click()
    check('!petPositiveUI.busy && __calls.length===0', 'self cancel sends nothing')
    page.locator('#pet-positive-select').click()
    page.locator('#pet-positive-confirm').click()
    check("__calls.length===1 && __calls[0].path==='/api/skill/pet-positive' && document.getElementById('pet-positive-target').disabled", 'normal confirmation sends once and locks target')
    page.evaluate("""()=>{
      const b=__calls[0].body,t=worldPreview.live.bridgeNow();
      window.__selfOp={kind:'pet_positive_self',request_id:b.request_id,epoch:b.epoch,skill:18,level:3,caster:b.caster,target:b.target,expected:{mp:60,cost:16,effect:5},status:'pending',mp_observed:false,result_observed:true,effect_observed:false,raw_result:1,started_ms:t,write_started_ms:t,cooldown_until:t+5000};
      __positiveEvent({type:'pet_positive_operation',operation:structuredClone(__selfOp)});
    }""")
    check("petPositiveUI.operation.status==='pending' && petPositiveUI.busy && !petPositivePresentation.instances.length", 'success response alone remains pending without playback')
    page.evaluate("""()=>{
      __selfOp.mp_observed=true;__selfOp.status='result_observed';
      __positiveEvent({type:'pet_positive_operation',operation:structuredClone(__selfOp)});
    }""")
    check("petPositiveUI.operation.status==='result_observed' && !petPositiveUI.busy && petPositiveUI.operation.effect_observed===false", 'MP plus result completes only result_observed')
    check("worldPreview.liveWorld.pets['0:0'].stats[11]===60 && !worldPreview.liveWorld.skill_effects.effects.length", 'receipt does not mutate world MP or owner effects')
    check("petPositivePresentation.instances.length===1 && /效果状态未知/.test(document.getElementById('pet-positive-status').textContent)", 'self result plays a single cast and leaves effect unknown')
    page.wait_for_function('()=>gameplay.images[278]?.naturalWidth')
    page.evaluate("""async()=>{
      const v=worldPreview,p=petPositivePresentation,caster=v.sim.pets.find(a=>a.serverSlot===1);
      const [i]=p.instances;
      await __positiveEvent({type:'pet_positive_operation',operation:structuredClone(__selfOp)});
      if(!caster||i.actors.casterActor!==caster||i.actors.targetActor!==caster||
         i.direction!==caster.direction||p.instances.length!==1||i!==p.instances[0])
        throw Error('Self cast changed actor or replayed');
      const pet=gameplay.pet,draw=p.drawTargetAfterBody;
      window.__selfDraws=[];
      gameplay.pet=function(a,index,pose){
        const ok=pet.apply(this,arguments);
        if(ok&&pose?.pet_skill18)__selfDraws.push(a===caster?'self':'wrong');
        return ok;
      };
      p.drawTargetAfterBody=function(ctx,b){
        const ok=draw.apply(this,arguments);
        if(ok)__selfDraws.push(b.targetActor===caster&&!p.targetPose(b)?'effect':'wrong');
        return ok;
      };
    }""")
    page.evaluate("""async()=>{
      window.__end={type:'pet_effect_end',entry_generation:900,owner_id:worldPreview.liveWorld.player.entity_id,
        slot:0,pet_generation:__selfOp.caster.generation,skill:18,effect:5};
      await __positiveEvent({...__end,entry_generation:899});
      await __positiveEvent({...__end,pet_generation:__end.pet_generation+1});
      await __positiveEvent({...__end,owner_id:__end.owner_id+1});
    }""")
    check("!document.getElementById('pet-positive-status').textContent.includes('结束通知')",
          'no end notice from a different entry, owner or occupant')
    page.evaluate("""async()=>{await __positiveEvent(__end);await __positiveEvent(__end)}""")
    check("""()=>{
      const label=document.getElementById('pet-positive-status').textContent;
      return label.split('收到出战槽 1 的遮蔽术结束通知').length===2&&label.includes('效果状态未知')&&
        petPositiveUI.operation.effect_observed===false&&petPositiveUI.operation.cooldown_until===__selfOp.cooldown_until&&
        !worldPreview.liveWorld.skill_effects.effects.length&&petPositivePresentation.instances.length===1;
    }""",'one notice with no additional playback, current effect, receipt change or cooldown reset')
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        check("""()=>{__selfDraws.length=0;worldPreview.render();
          return __selfDraws.join(',')==='self,effect'&&__calls.length===1&&!scrollY}""",
              f'{width} one caster and attached effect, no hero pose or repeat')
        notice = page.locator('#pet-positive-status')
        notice.scroll_into_view_if_needed()
        assert notice.evaluate('n=>n.scrollWidth<=n.clientWidth+1&&!scrollY')
        page.screenshot(path=out/f'{width}-self.png')
    page.evaluate("async()=>{__calls[0].resolve({status:'pending'});await Promise.resolve();await Promise.resolve()}")
    check("petPositiveUI.operation.status==='result_observed' && __calls.length===1", 'late HTTP cannot undo result or resend')
    page.locator('#pet-positive-panel').screenshot(path=str(out / 'self-result-desktop.png'))
    page.set_viewport_size({'width': 430, 'height': 932})
    page.locator('#pet-positive-panel').screenshot(path=str(out / 'self-result-mobile.png'))
    check('document.documentElement.scrollWidth<=430', 'mobile panel has no horizontal overflow')
    report['submissions'] = page.evaluate('__calls.map(x=>({path:x.path,body:x.body}))')


def verify_other(page, out, report, template=0):
    report.update(historical_state_replay=True, synthetic_caster_and_receipts=True,
                  mode='other-pet', limits=[
                      'Synthetic second pet, positions, capabilities, roster deltas and receipts.',
                      'No live cast, effect, save, audio or Windows acceptance.'])
    raw = json.loads(gzip.decompress((ROOT / HISTORY).read_bytes()))
    state = next(x['state'] for x in raw['steps'] if x['step'] == 'fresh_entry')

    def check(expression, label):
        assert page.evaluate(expression), label
        report['checks'].append(label)

    report['synthetic_owner_type'] = template
    state['world']['player']['type'] = template
    page.evaluate(SETUP, state)
    page.evaluate("""async()=>{
      const s=__positiveState,w=s.world,row=s.pet_positive_capabilities.casters[0];
      const recipient=w.pets['0:1'];
      Object.assign(recipient,{resource:208,level:20,name:'合成目标宠208',variant:0,stats_current:true});
      recipient.stats[11]=60;
      const target={kind:1,id:w.player.entity_id,entry_generation:s.entry_generation,generation:recipient.generation,resource:208,level:20};
      s.pet_positive_capabilities.self_casters=[{...structuredClone(row),profile:{...row.profile,profile_id:'own-pet18-level3-self-pet-v1',target:'self_pet'}}];
      s.pet_positive_capabilities.other_pet_casters=[{...structuredClone(row),profile:{...row.profile,profile_id:'own-pet18-level3-other-pet-v1',target:'other_pet'},targets:[target]}];
      window.__otherExpectedTarget=structuredClone(target);
      const [x,y]=s.latest.find(m=>m.slot===0).cell;
      for(const [slot,cell] of [[1,[x-3,y]],[2,[x+3,y]],[3,[x,y-4]]]){
        const actor=s.latest.find(m=>m.slot===slot);
        if(actor)Object.assign(actor,{cell,target:[...cell],position_valid:true,position_requires_resync:false});
      }
      await __seedPositive();
      const marker=document.createElement('p');marker.id='other-pet-synthetic-marker';
      marker.textContent='OFFLINE / SYNTHETIC · 另一自宠目标 · 合成宠物、位置和回复 · 无实服请求';
      marker.style='background:#8b1616;color:white;padding:8px';document.getElementById('pet-positive-panel').prepend(marker);
      window.__otherMP=async(slot,mp)=>{
        const live=worldPreview.live,pets=structuredClone(live.ownerPets);
        pets['0:'+slot].stats[11]=mp;
        await __positiveEvent({type:'owner_pets',revision:live.ownerRevision+1,pets,actors_added:[],actors_removed:[],pending_cancelled_slots:[]});
      };
    }""")
    page.locator('#skills-toggle').click()
    page.locator('#pet-positive-select').click()
    page.locator('#pet-positive-target').select_option('self_pet')
    check('!petPositiveUI.hasPreview() && __calls.length===0', 'owner to self switch cancels without POST')
    page.locator('#pet-positive-select').click()
    page.locator('#pet-positive-target').select_option('owner')
    check('!petPositiveUI.hasPreview() && __calls.length===0', 'self to owner switch cancels without POST')
    page.locator('#pet-positive-select').click()
    page.locator('#pet-positive-target').select_option('other_pet')
    check('!petPositiveUI.hasPreview() && __calls.length===0', 'owner to other switch cancels without POST')
    page.locator('#pet-positive-other-target').select_option('1')
    page.locator('#pet-positive-select').click()
    check("JSON.stringify(petPositiveUI.preview.target)===JSON.stringify(__otherExpectedTarget) && petPositiveUI.preview.caster.slot===0 && petPositiveUI.preview.target.kind===1", 'normal other selector freezes exact six-field recipient distinct from caster')
    check("/合成目标宠208/.test(document.getElementById('pet-positive-preview').textContent) && !document.getElementById('pet-positive-other-target-label').hidden", 'visible preview names selected second pet')
    page.locator('#pet-positive-cancel').click()
    check('!petPositiveUI.busy && __calls.length===0', 'other target explicit cancel sends nothing')

    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        page.locator('#pet-positive-select').click()
        close(page,'skills-panel')
        check("!petPositiveUI.busy && __calls.length===0", f'{width} fold cancels preview')
        front(page,'skills-panel')
        for actor,label in ((1,'施法宠'),(2,'目标宠')):
            page.evaluate("""slot=>{
                worldPreview.live.motion.get(slot).position_valid=false;
                petPositiveUI.paint();
            }""",actor)
            reason = page.locator('#pet-positive-status').inner_text()
            assert label+'的位置尚未同步' in reason and '重新登录' in reason
            check("document.getElementById('pet-positive-select').disabled && !petPositiveUI.busy && __calls.length===0",
                  f'{width} unresolved position of actor {actor} blocks preview without submission')
            page.evaluate("""slot=>{
                worldPreview.live.motion.get(slot).position_valid=true;
                petPositiveUI.paint();
            }""",actor)
        check("!document.getElementById('pet-positive-select').disabled && !petPositiveUI.hasPreview() && __calls.length===0",
              f'{width} position recovery requires explicit new preview')
    page.set_viewport_size(dict(width=1440,height=1100))
    for slot in (0, 1):
        page.locator('#pet-positive-select').click()
        page.evaluate("""slot=>{
          worldPreview.liveWorld.pets['0:'+slot].generation++;petPositiveUI.paint();
        }""", slot)
        check("!petPositiveUI.hasPreview() && document.getElementById('pet-positive-confirm').disabled && __calls.length===0", f'pet slot {slot} generation change revokes preview')
        page.evaluate("slot=>{worldPreview.liveWorld.pets['0:'+slot].generation--;petPositiveUI.paint()}", slot)

    page.evaluate("""()=>{
      const live=worldPreview.live;window.__otherMotionBefore=structuredClone([...live.motion]);
      const source=live.motion.get(1).cell.slice();
      Object.assign(live.motion.get(0),{cell:[source[0]-12,source[1]],target:[source[0]-12,source[1]]});
      Object.assign(live.motion.get(2),{cell:[source[0]+8,source[1]],target:[source[0]+8,source[1]]});
      petPositiveUI.paint();
    }""")
    page.locator('#pet-positive-select').click()
    check('petPositiveUI.hasPreview()', 'eight-cell caster-to-target range works with owner farther away')
    page.evaluate("""()=>{
      const live=worldPreview.live,source=live.motion.get(1).cell;
      Object.assign(live.motion.get(2),{cell:[source[0]+9,source[1]],target:[source[0]+9,source[1]]});
      Object.assign(live.motion.get(0),{cell:[source[0]+9,source[1]],target:[source[0]+9,source[1]]});
      petPositiveUI.paint();
    }""")
    check("!petPositiveUI.hasPreview() && /目标宠距离/.test(petPositiveUI.gate()) && __calls.length===0", 'nine-cell range rejects even with owner adjacent to recipient')
    page.evaluate("()=>{for(const [slot,motion] of __otherMotionBefore)Object.assign(worldPreview.live.motion.get(slot),motion);petPositiveUI.paint()}")
    page.locator('#pet-positive-select').click()
    check('!!worldPreview.petTargetGate() && !!worldPreview.ownerSnatcherGate() && !!worldPreview.fireballGate()', 'other preview blocks sibling skills through shared gate')
    page.locator('#pet-positive-confirm').click()
    check("__calls.length===1 && __calls[0].path==='/api/skill/pet-positive' && JSON.stringify(Object.keys(__calls[0].body).sort())===JSON.stringify(['caster','epoch','expected','request_id','target']) && JSON.stringify(__calls[0].body.target)===JSON.stringify(__otherExpectedTarget)", 'normal confirmation submits exact other request once')
    check("['caster','target','other-target','confirm'].every(x=>document.getElementById('pet-positive-'+x).disabled) && !!worldPreview.petTargetGate()", 'pending locks both selectors and sibling operations')
    check("()=>['/api/move','/api/move-actor','/api/attack','/api/skill/pet-target'].every(path=>{try{worldPreview.live.beforePost(path);return false}catch(e){return e.serverRejected===true}})", 'pending shared transport rejects movement attack and sibling skill')
    page.evaluate("""()=>{
      const b=__calls[0].body,t=worldPreview.live.bridgeNow();
      window.__otherOp={kind:'pet_positive_other',request_id:b.request_id,epoch:b.epoch,skill:18,level:3,caster:b.caster,target:b.target,expected:{mp:60,cost:16,effect:5},status:'pending',mp_observed:false,result_observed:true,effect_observed:false,raw_result:1,started_ms:t,write_started_ms:t,cooldown_until:t+5000};
      return __positiveEvent({type:'pet_positive_operation',operation:structuredClone(__otherOp)});
    }""")
    check("petPositiveUI.operation.status==='pending' && petPositiveUI.busy", 'matching success response alone remains pending')
    page.evaluate('()=>__otherMP(1,44)')
    check("worldPreview.liveWorld.pets['0:1'].stats[11]===44 && worldPreview.liveWorld.pets['0:0'].stats[11]===60 && !petPositiveUI.operation.mp_observed && petPositiveUI.operation.status==='pending'", 'target MP debit through owner-pet dispatcher cannot satisfy caster consumption')
    page.evaluate("""async()=>{
      const live=worldPreview.live,complete={...structuredClone(__otherOp),status:'result_observed',mp_observed:true};
      const event={type:'pet_positive_operation',epoch:live.epoch,id:Math.max(live.lastId,petPositiveUI.eventId)+1,operation:complete};
      await live.event(event,live.generation-1);
      await live.event(event,live.generation,()=>false);
    }""")
    check("petPositiveUI.operation.status==='pending' && !petPositiveUI.operation.mp_observed && __calls.length===1", 'old generation and invalidated stream cannot complete current receipt')
    page.evaluate('()=>__otherMP(0,44)')
    check("petPositiveUI.operation.status==='pending' && !petPositiveUI.operation.mp_observed", 'world caster MP projection alone does not fabricate receipt evidence')
    page.evaluate("""()=>{
      __otherOp.mp_observed=true;__otherOp.status='result_observed';
      return __positiveEvent({type:'pet_positive_operation',operation:structuredClone(__otherOp)});
    }""")
    check("petPositiveUI.operation.status==='result_observed' && petPositiveUI.operation.effect_observed===false && !petPositiveUI.busy", 'two explicit receipt proofs complete result_observed without effect claim')
    check("petPositivePresentation.instances.length===1 && !worldPreview.liveWorld.skill_effects.effects.length && /目标宠当前效果状态未知/.test(document.getElementById('pet-positive-status').textContent)", 'other result has no owner animation or invented current effect')
    page.evaluate("""async()=>{
      await __positiveEvent({type:'pet_positive_operation',operation:{...__otherOp,status:'pending',mp_observed:false}});
      __calls[0].resolve({status:'pending'});await Promise.resolve();await Promise.resolve();
      document.getElementById('pet-positive-confirm').click();
    }""")
    check("petPositiveUI.operation.status==='result_observed' && __calls.length===1 && __reads===0", 'late pending event and HTTP cannot regress result or resend')
    page.wait_for_function('()=>[208,278].every(r=>gameplay.images[r]?.naturalWidth)')
    page.evaluate("""()=>{
      const v=worldPreview,p=petPositivePresentation,instance=p.instances[0],sim=v.sim;
      const caster=sim.pets.find(a=>a.serverSlot===1),target=sim.pets.find(a=>a.serverSlot===2);
      if(!caster||!target||instance.actors.casterActor!==caster||instance.actors.targetActor!==target)
        throw Error('Wrong pair');
      const log=[],pet=gameplay.pet,draw=p.drawTargetAfterBody,avatar=liveAvatar.draw;
      gameplay.pet=function(a,index,pose){
        const ok=pet.apply(this,arguments);
        if(ok)log.push(a===target?'recipient':a===caster&&pose?.pet_skill18?'caster':'other');
        return ok;
      };
      liveAvatar.draw=function(){log.push('avatar');return avatar.apply(this,arguments)};
      p.drawTargetAfterBody=function(ctx,b){
        const ok=draw.apply(this,arguments);
        if(b.targetActor!==target||this.targetPose(b))throw Error('Wrong target posture');
        if(ok)log.push('effect');
        return ok;
      };
      window.checkPair=()=>{
        log.length=0;v.render();
        return log.includes('caster')&&log.filter(x=>x==='effect').length===1&&
          log[log.indexOf('effect')-1]==='recipient'&&p.instances.length===1&&p.instances[0]===instance;
      };
    }""")
    page.locator('#pet-positive-panel').screenshot(path=str(out / 'other-result-desktop-synthetic.png'))
    page.locator('#skills-toggle').click()
    for width,height in VIEWPORTS:
        page.set_viewport_size(dict(width=width,height=height))
        page.evaluate('worldPreview.advance(100)')
        check('checkPair()', f'{width} one cast and one effect after the recipient')
        page.screenshot(path=out/f'{width}-pair.png')
    page.evaluate("""async()=>{
      await __positiveEvent({type:'pet_positive_operation',operation:structuredClone(__otherOp)});
      worldPreview.render();
    }""")
    check('checkPair() && __calls.length===1', 'duplicate terminal preserves original instance')
    page.evaluate("""()=>{
      worldPreview.liveWorld.pets['0:1'].generation++;
      worldPreview.render();
    }""")
    check('!petPositivePresentation.instances.length', 'recipient replaced without transferring effect')
    page.locator('#skills-toggle').click()
    page.set_viewport_size({'width': 430, 'height': 932})
    page.locator('#pet-positive-panel').screenshot(path=str(out / 'other-result-mobile-synthetic.png'))
    check("document.documentElement.scrollWidth<=430 && !!document.getElementById('other-pet-synthetic-marker')", '430px page fits and screenshots contain synthetic marker')
    report['submissions'] = page.evaluate('__calls.map(x=>({path:x.path,body:x.body}))')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    parser.add_argument('--other-pet', action='store_true', help='Run the explicit synthetic other-owned-pet UI checks')
    parser.add_argument('--template', type=int, choices=range(4), default=0)
    args = parser.parse_args()
    check = verify_other if args.other_pet else verify
    raise SystemExit(run_page(args.output, 't1089-other-browser-' if args.other_pet else 't1078-self-browser-',
                             (__file__, SOURCE, 'tests/browser/test_pet_positive_offline.py', HISTORY), lambda page, out, report: check(page, out, report, args.template)))
