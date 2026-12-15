"""Replay just the four motion rows and three sets of vitals. No private page data."""
from argparse import ArgumentParser
import sys

from experience_controls import front, close, SOURCE
from offline_page import ROOT, run_page
from test_chase_frames_offline import ENTER, SAMPLE
from test_pet_entry_frames_offline import state
from test_world_shell_offline import VIEWPORTS

sys.path.insert(0, str(ROOT/'tools'))
from review_client_saves import snapshot
from review_guild_walk import RUN, VERSION, TAGS, inspect
from review_moving_peer import MEET, STEP, interrupt, read, rows, pet_vitals


def traces():
    pages, logs = read('7ap-01')
    interrupt(pages, logs)
    partial = [e for e in rows(logs['A'], 'update') if e['epoch'] == 2098]
    pages, logs = read(RUN, source=(VERSION, {'A': (3298333819,2109,2113)}))
    inspect(pages, logs['A'], {tag:snapshot(f'{RUN}/A-{tag}') for tag in TAGS})
    complete = rows(logs['A'], 'update')
    fields = ('cell', 'target', 'slot', 'generation', 'position_source', 'motion_revision',
              'position_valid', 'position_requires_resync', 'budget')
    for events in (partial, complete):
        yield [{k:r[k] for k in fields if k in r} for r in events]


def synthetic(tag, epoch):
    reference = snapshot(tag)
    pet_vitals(reference)
    cell = STEP if tag.endswith('10ax-01/A-final') else MEET
    assert reference['world']['player']['cell'] == cell
    s = state(1,'057',cell,epoch+10,epoch)
    w = s['world']
    w['pet_roster_revision'] = 23
    for m in s['latest']:
        m.update(generation=m['slot'], motion_revision=0, position_valid=True)
    for i in range(3):
        key = '0:'+str(i)
        pet = w['pets'][key]
        p = reference['world']['pets'][key]
        pet.update(generation=i+1, resource=p['resource'], level=p['level'], variant=0, stats_current=True,
                   hp=p['hp'], max_hp=p['max_hp'], projection_revision=p['projection_revision'])
        pet['stats'][10:14] = p['stats'][10:14]
    return s


PLAY = """async moves=>{
 const v=worldPreview,l=v.live,w=v.liveWorld,all=q=>[...document.querySelectorAll(q)];
 const frame=()=>new Promise(r=>requestAnimationFrame(r));
 const check=(ok,label)=>{if(!ok)throw Error(label)};
 const request=101;
 const position=()=>document.querySelector('#battle-position');
 const actors=[1,2,3].map(s=>gameplay.petActor(s));
 function inspect(count){
   const slots=all('[data-summon-slot]'),faces=all('.native-face'),cards=all('.party-card');
   check(slots.length===3&&cards.length===4&&faces.length===4,'layout');
   for(let i=0;i<3;i++){
     const p=w.pets['0:'+i],[hp,mp,max,limit]=p.stats.slice(10,14);
     const reading=PetUI.petStatus(p,gameplay);
     check(actors[i]===gameplay.petActor(i+1)&&actors[i].generation===p.generation,'identity');
     check(reading?.positionPending===(i<count-1),'position '+count+' '+i);
     check(slots[i].textContent.includes('HP '+hp+'/'+max+' · MP '+mp+'/'+limit),'values');
     check(slots[i].textContent.includes('位置待确认')===(i<count-1),'pending slot '+i);
     for(const [key,n,cap] of [['hp',hp,max],['mp',mp,limit]]){
       const text=key.toUpperCase()+' '+n+' / '+cap;
       check(faces[i+1].title.includes(text)&&cards[i+1].querySelector('.'+key).textContent===text,'bar');
     }
   }
 }
 inspect(0);
 const epoch=l.epoch,entry_generation=l.entryGeneration;
 l.pending=new Set([0,1,2,3]);
 const sequence=[];
 for(const row of moves){
   const update={...row,type:'update',epoch,entry_generation,request_id:request,
     received_ms:performance.now(),delay_ms:0,deadline:l.serverNow()+1000,id:l.lastId+1};
   await l.event(update);
   const actor=l.motion.get(row.slot);
   await l.event({...update,id:l.lastId+1});
   check(l.motion.get(row.slot)===actor,'duplicate');
   await frame();
   sequence.push([...l.pending]);
   inspect(row.slot+1);
 }
 if(moves.length===1){
   await l.event({type:'phase',epoch,phase:'reconnecting',id:l.lastId+1});
   await frame();
   check(!l.ready&&all('.native-face').every(f=>f.disabled&&!/HP [0-9]/.test(f.title)),'old faces');
   check(all('[data-summon-slot]').every(n=>!n.textContent.includes('HP ')),'old values');
 }else{
   l.movementUncertain={epoch};
   await frame();await frame();
   check(!position().hidden&&position().disabled&&position().textContent.includes('重新登录'),'relogin gate');
   check(BattleHUD.positionGate(gameplay).includes('重新登录'),'relogin note');
   inspect(4);
 }
 return {sequence,epoch,entry_generation};
}"""


def verify(page, out, report):
    report.update(synthetic=True, actual_accounts=0, player_time_seconds=0)
    samples = list(traces())
    for n, (width,height) in enumerate(VIEWPORTS):
        page.set_viewport_size(dict(width=width,height=height))
        for i, moves in enumerate(samples):
            epoch = 300+n*10+i*2
            label = 'partial' if not i else 'complete'
            origin = '7ap-01/A-before' if not i else '10ax-01/A-initial'
            assert page.evaluate(ENTER, synthetic(origin,epoch))['ready']
            front(page, 'pets-panel')
            result = page.evaluate(PLAY, moves)
            assert result['sequence'] == [[1,2,3],[2,3],[3],[]][:len(moves)]
            page.screenshot(path=out/f'{width}-{label}.png')
            if i:
                front(page, 'command-panel')
                button = page.locator('#battle-position')
                button.scroll_into_view_if_needed()
                assert button.is_visible() and button.is_disabled() and '正常退出' in button.get_attribute('title')
                assert button.evaluate("""n=>{
                  const b=n.getBoundingClientRect();
                  return !scrollY&&n.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
                }""")
                page.screenshot(path=out/f'{width}-recovery.png')
                close(page, 'command-panel')
                front(page, 'bag-panel')
                shortcut = page.locator('#equipment-position')
                assert shortcut.is_visible() and shortcut.is_disabled() and '重新登录' in shortcut.inner_text()
                assert page.evaluate("()=>equipmentUI.gate().includes('重新登录')&&!scrollY")
                close(page, 'bag-panel')
            saved = '7ap-01/A-after' if not i else '10ax-01/A-final'
            assert page.evaluate(ENTER, synthetic(saved,epoch+1))['ready']
            assert page.evaluate("""()=>{
              const l=worldPreview.live;
              return !l.movementUncertain&&!l.pending.size&&document.querySelector('#battle-position').hidden&&
                [...l.motion.values()].every(m=>m.position_valid&&m.motion_revision===0)&&
                [0,1,2].every(i=>PetUI.petStatus(worldPreview.liveWorld.pets['0:'+i],gameplay)?.positionPending===false)&&!scrollY;
            }""")
            close(page, 'pets-panel')
            report['checks'].append(dict(width=width,height=height,mode=label,**result))


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--output',required=True)
    sources = (__file__, SAMPLE, SOURCE, 'tests/browser/test_pet_entry_frames_offline.py',
               'tests/browser/test_chase_frames_offline.py','tests/browser/test_world_shell_offline.py',
               'tools/review_guild_walk.py','tools/review_moving_peer.py')
    raise SystemExit(run_page(parser.parse_args().output,'pet-loss-',sources,verify))
