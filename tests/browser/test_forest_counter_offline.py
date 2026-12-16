"""Normal map rendering of historical T841 cast and T810 forest entries, no live IO."""
import argparse
import json
from offline_page import ROOT, run_page
from experience_controls import front, close

CAST = 'docs/evidence/t841-self-effect-actual01/report.json'
FOREST = 'docs/evidence/t810-map114-actual03/report.json'

def verify(page, out, report):
    steps = json.loads((ROOT/CAST).read_text())['steps']
    before = next(x['state'] for x in steps if x['step'] == 'before_cast_3')
    confirmed = next(x['state'] for x in steps if x['step'] == 'cast_3')
    report.update(historical_snapshot_and_receipt_replay=True, controlled_visual_clock=True,
                  limits=['No new live cast, combat or Windows comparison.',
                          'Synthetic movement/death/phase probes only test presentation cleanup.',
                          'Forest base sprites only; resource422 extra effect810 remains absent.',
                          'Audio uses a recording factory; no audible playback claim.'])
    page.evaluate('''()=>{
      window.__seed=async s=>{s=structuredClone(s);s.world.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();const l=worldPreview.live;l.close();await l.sync(s,l.generation);worldPreview.setPaused(true)};
      window.__emit=e=>{const l=worldPreview.live;return l.event({id:l.lastId+1,epoch:l.epoch,...e},l.generation)};
      const badge=document.createElement('div');badge.textContent='OFFLINE / 历史实服快照与回执回放 · 原资源 · 零实服请求';badge.style='background:#8b1616;color:white;padding:8px';document.querySelector('.map-area').prepend(badge);
      window.__visualMs=0;counterPresentation.now=()=>__visualMs;
      window.__sounds=[];counterPresentation.audioFactory=url=>{const a={url,volume:1,currentTime:0,play(){this.plays=(this.plays||0)+1;return Promise.resolve()},pause(){this.stopped=true}};__sounds.push(a);return a};
      window.__order=[];const body=liveAvatar.draw.bind(liveAvatar);liveAvatar.draw=(...args)=>{__order.push('body');return body(...args)};
      const draw=counterPresentation.draw.bind(counterPresentation);counterPresentation.draw=(...args)=>{__order.push('counter');return draw(...args)};
    }''')
    def check(js, label):
        assert page.evaluate(js), label
        report['checks'].append(label)
    page.evaluate('__seed', before)
    page.wait_for_load_state('networkidle')
    page.evaluate('s=>{window.__cast=s.world.skill_operation;window.__effect=s.world.skill_effects;window.__authority=JSON.stringify({player:worldPreview.liveWorld.player,inventory:worldPreview.liveWorld.inventory,pets:worldPreview.liveWorld.pets})}', confirmed)
    front(page,'system-panel')
    page.locator('#sound-enabled').check()
    close(page,'system-panel')
    page.evaluate('''async()=>{await __emit({type:'skill_effects',state:__effect});window.__authority=JSON.stringify({player:worldPreview.liveWorld.player,inventory:worldPreview.liveWorld.inventory,pets:worldPreview.liveWorld.pets});await __emit({type:'skill_operation',operation:__cast});__order=[];worldPreview.render()}''')
    check('!!counterPresentation.pack && counterPresentation.pose()?.action===3 && counterPresentation.pose()?.direction===0', 'Actual skill3lv5 receipt starts original effect and type0 action3')
    check('__order.indexOf("body")>=0 && __order.indexOf("body")<__order.indexOf("counter")', 'Counter pass1 draws after original equipped player body')
    check('__sounds.length===1 && __sounds[0].url==="counter/0091.wav" && __sounds[0].plays===1', 'One original sound91 request follows opt-in')
    page.locator('#world').screenshot(path=str(out/'counter-ef270-start.png'))
    page.evaluate('''async()=>{__visualMs=750;worldPreview.render();await __emit({type:'skill_operation',operation:__cast})}''')
    check('counterPresentation.current && counterPresentation.pose()===null && __sounds.length===1', '750ms caster pose ends; attached effect remains; duplicate receipt does not replay')
    page.locator('#world').screenshot(path=str(out/'counter-ef270-750ms.png'))
    page.evaluate('__visualMs=1650;worldPreview.render()')
    check('counterPresentation.current?.tick===66', 'Original completion tick retains nonempty frame0')
    page.evaluate('__visualMs=1675;worldPreview.render()')
    check('counterPresentation.current===null && JSON.stringify(worldPreview.liveWorld.skill_effects)===JSON.stringify(__effect)', '1675ms visual cleanup preserves server effect lifetime')
    check('JSON.stringify({player:worldPreview.liveWorld.player,inventory:worldPreview.liveWorld.inventory,pets:worldPreview.liveWorld.pets})===__authority', 'Presentation never changes MP, inventory or pet state')
    page.evaluate('__seed', confirmed)
    page.evaluate('__emit({type:"skill_operation",operation:__cast})')
    check('counterPresentation.current===null && __sounds.length===1', 'Terminal synchronized receipt cannot replay')
    page.evaluate('__seed', before)
    page.evaluate('__emit({type:"skill_operation",epoch:worldPreview.live.epoch-1,operation:__cast})')
    check('counterPresentation.current===null', 'Old epoch receipt ignored at transport boundary')
    page.evaluate('''async()=>{await __emit({type:'skill_operation',operation:__cast});const u={...worldPreview.live.motion.get(0),type:'update',slot:0,motion_revision:(worldPreview.live.motion.get(0).motion_revision??0)+1,received_ms:performance.now(),delay_ms:0};await __emit(u)}''')
    check('counterPresentation.current && counterPresentation.pose()===null', 'Authoritative movement cancels caster pose and retains attached effect')
    page.evaluate('''async()=>{await __emit({type:'vitals',actor_kind:3,index:10,value:0});window.__deathImmediate=!counterPresentation.current&&counterPresentation.sounds.size===0&&__sounds.at(-1).stopped}''')
    check('__deathImmediate', 'Death event releases visual and sound before another animation frame')
    page.evaluate('__seed', before)
    page.evaluate('''async()=>{await __emit({type:'skill_operation',operation:__cast});await __emit({type:'phase',phase:'reconnecting'})}''')
    check('counterPresentation.current===null && counterPresentation.context===null && counterPresentation.sounds.size===0', 'Connection invalidation releases presentation context')
    forest = next(x['state'] for x in json.loads((ROOT/FOREST).read_text())['steps'] if x['step']=='fresh_assets')
    page.evaluate('__seed', forest)
    page.wait_for_load_state('networkidle')
    page.evaluate('''()=>{window.__draws=[];const sprite=gameplay.sprite.bind(gameplay);gameplay.sprite=(resource,a,status,key,kind,...rest)=>{const result=sprite(resource,a,status,key,kind,...rest);if(kind===4)__draws.push({resource,key,result});return result}}''')
    for resource in (381,421,422):
        page.wait_for_function('r=>gameplay.images[r]?.complete && gameplay.images[r].naturalWidth>0', arg=resource)
        entity=next(e for e in forest['world']['entities'].values() if e['kind']==4 and e['resource']==resource)
        page.locator('#world').scroll_into_view_if_needed();box=page.locator('#world').bounding_box()
        point=page.evaluate('c=>worldPreview.screen({x:c[0],y:c[1]})',entity['cell'])
        x=box['x']+box['width']/2;y=box['y']+box['height']/2
        page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+(640-point['x'])*box['width']/1280,y+(410-point['y'])*box['height']/820,steps=8);page.mouse.up()
        page.evaluate('__draws=[];worldPreview.render()')
        assert page.evaluate('e=>__draws.some(d=>d.resource===e.resource&&d.key===e.key&&d.result)',entity)
        page.locator('#world').screenshot(path=str(out/f'forest-{resource}-original.png'))
        report['checks'].append(f'Actual forest resource{resource}: original atlas and same entity rendered through normal map')
    actual=page.evaluate('Object.values(worldPreview.liveWorld.entities).map(e=>[e.key,e.resource,e.cell])')
    assert actual==[[e['key'],e['resource'],e['cell']] for e in forest['world']['entities'].values()]
    report['checks'].append('Camera inspection preserves actual entity identities and positions')
    page.evaluate("window.dispatchEvent(new Event('pagehide'))")
    check('counterPresentation.context===null && counterPresentation.sounds.size===0', 'Pagehide clears counter resources')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    raise SystemExit(run_page(a.output,'t842-forest-counter-browser-',(__file__,CAST,FOREST),verify))
