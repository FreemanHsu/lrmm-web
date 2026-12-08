"""Root normal-renderer fireball check: real original assets, synthetic receipt."""
import argparse,json
from offline_page import ROOT,run_page
from test_fireball_offline import SETUP,HISTORY

def verify(page,out,r):
    r.update(historical_state_replay=True,synthetic_receipt=True,original_generated_assets=True,limits=['No game API or real skill operation.','Controlled visual clock tests web phases, not measured Windows phase parity.','Audio factory observes requests; this does not verify audible output.'])
    state=next(x['state'] for x in json.loads((ROOT/HISTORY).read_text())['steps'] if x['step']=='recovered')
    page.evaluate(SETUP.replace("resource:1,entry_generation", "resource:419,entry_generation").replace('hp:100,max_hp:100','hp:7227,max_hp:7227').replace('火球术 · 无实服请求','原火球表现 · 无实服请求'),state);page.wait_for_load_state('networkidle')
    def check(js,label):
        assert page.evaluate(js),label;r['checks'].append(label)
    page.evaluate('''()=>{window.__visualMs=0;fireballPresentation.now=()=>__visualMs;window.__sounds=[];fireballPresentation.audioFactory=url=>{const a={url,play(){this.plays=(this.plays||0)+1;return Promise.resolve()},pause(){this.stopped=true},currentTime:0};__sounds.push(a);return a};window.__drawOrder=[];const draw=fireballPresentation.draw.bind(fireballPresentation);fireballPresentation.draw=(pass,...args)=>{__drawOrder.push('pass'+pass);return draw(pass,...args)};const entity=gameplay.drawEntity.bind(gameplay);gameplay.drawEntity=(e,pose)=>{__drawOrder.push('body:'+e.key);return entity(e,pose)}}''')
    page.locator('#sound-enabled').check();page.locator('#skills-toggle').click();page.locator('#fireball-select').click();page.locator('#fireball-confirm').click()
    page.evaluate('''()=>{__fireEvent({type:'skill_operation',operation:__receipt()});__fireEvent({type:'vitals',actor_kind:3,index:11,value:65});const op={...__receipt('confirmed'),death_observed:false,damage:2450};window.__confirmed=op;__fireEvent({type:'skill_operation',operation:op})}''')
    check('!!fireballPresentation.pack && fireballPresentation.current?.target.resource===419 && fireballPresentation.current.targetSteps===13 && fireballPresentation.casterPose()?.action===3','normal event starts exact target assets and known caster/monster poses')
    page.locator('#skills-toggle').click()
    async_tick='''async ms=>{__visualMs=ms;__drawOrder=[];await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))}'''
    page.evaluate(async_tick,200)
    check('__drawOrder.indexOf("pass4")<__drawOrder.indexOf("body:4:23") && __drawOrder.indexOf("body:4:23")<__drawOrder.indexOf("pass1")','original background pass precedes target body and attached pass follows body')
    page.locator('#world').screenshot(path=str(out/'fireball-dual-200ms.png'))
    check('__sounds.length===1 && __sounds[0].url==="fireball/0094.wav" && __sounds[0].plays===1','one original WAV94 creation under user sound preference')
    page.evaluate('''()=>{window.__actor=worldPreview.remoteActors.get('4:23').player;const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,direction:5,hp:4777}});__fireEvent({type:'skill_operation',operation:__confirmed})}''')
    page.evaluate(async_tick,300)
    check('worldPreview.remoteActors.get("4:23").player===__actor && fireballPresentation.current?.target.actor===__actor && __sounds.length===1 && __calls.length===1','same-generation authority update preserves attachment; duplicate result never replays')
    page.evaluate(async_tick,375)
    check('fireballPresentation.current.effects.find(e=>e.pack.pass===4).completed && !fireballPresentation.current.effects.find(e=>e.pack.pass===4).removed','background completion retains its observed target stage')
    page.evaluate(async_tick,400);page.locator('#world').screenshot(path=str(out/'fireball-main-400ms.png'))
    check('fireballPresentation.current.effects.find(e=>e.pack.pass===4).removed===true && fireballPresentation.current.effects.find(e=>e.pack.pass===1).removed===false','background completion cleans independently of main effect')
    page.evaluate(async_tick,850);check('fireballPresentation.current?.effects[0].completed && fireballPresentation.current.effects[0].step===0 && !fireballPresentation.casterPose()','main completion returns first frame while caster already ends')
    page.evaluate(async_tick,875);check('fireballPresentation.current===null && !__sounds[0].stopped','next observed target stage clears effects without truncating playing sound')
    page.evaluate('''()=>{const e=worldPreview.liveWorld.entities['4:23'];__fireEvent({type:'entity',entity:{...e,entry_generation:e.entry_generation+1}})}''')
    page.evaluate(async_tick,900);check('__sounds[0].stopped && __calls.length===1','target replacement releases old audio and never sends')
    page.evaluate('''async()=>{__fireState.world.skill_operation=__confirmed;await __seedFire();__fireEvent({type:'skill_operation',operation:__confirmed})}''')
    check('!fireballPresentation.current && __sounds.length===1','normal refresh snapshot and duplicate terminal SSE do not replay visuals')
    page.evaluate('''()=>window.dispatchEvent(new Event('pagehide'))''');check('fireballPresentation.context===null && fireballPresentation.sounds.size===0','pagehide releases visual and sound state')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t741-fireball-browser-',(__file__,HISTORY,'tests/browser/test_fireball_offline.py','tests/browser/test_fireball_live.py','tests/browser/live_owned_session.py','tests/browser/test_pet_heal_live.py'),verify))
