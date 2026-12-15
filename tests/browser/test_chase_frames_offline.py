"""Offline 052 -> 050 -> 052. Synthetic camera path between two observed positions."""
import argparse
import json

from offline_page import ROOT, run_page

SAMPLE = 'docs/evidence/t716-pet-heal-actual02/report.json'
ROUTE = [('052', [155,231]), ('050', [83,229]), ('052', [158,23])]
# Public monster resources and initial positions observed at the 9k plain entry.
MOBS = [(73,77,210,35,363), (73,78,218,35,470), (266,75,223,46,830),
        (73,103,221,35,389), (77,101,219,38,478), (327,68,225,38,635), (73,70,208,35,479)]


def entry(seq, key, cell):
    data = json.loads((ROOT / SAMPLE).read_text())
    seed = next(row['state'] for row in data['steps'] if row['step'] == 'recovered')
    s = {k: seed[k] for k in ('world','latest','epoch','phase','ready','bridge_ms','delay_ms')}
    s.update(map=key, epoch=s['epoch']+seq, entry_generation=seq, synthetic=True, mode='standalone',
             offline=True, last_event_id=0, metrics=[])
    w = s['world']
    w.update(map=key, entities={}, drops={}, inventory_operation=None, skill_operation=None,
             combat={'target':None, 'events':[]})
    w['player'].update(name='Plain', cell=cell)
    for pet in w['pets'].values():
        pet['name'] = ''
        if pet['storage'] == 0:
            # Deliberately reuse generation numbers. All four vitals differ per map and slot.
            delta = 10*seq + pet['slot']
            pet['stats'][10:14] = [362-delta, 87-delta, 420+delta, 120+delta]
            pet.update(hp=pet['stats'][10], max_hp=pet['stats'][12])
    for motion in s['latest']:
        motion.update(cell=cell, target=cell)
    directory = ROOT/'web' if key=='057' else ROOT/'web/maps'/key
    meta = json.loads((directory/'world.json').read_text())
    w['map_collision'].update(map=key, epoch=s['epoch'], entry_generation=seq, revision=0,
        map_sha256=meta['region_metadata']['source_sha256'][f'map/{key}.xmp'],
        flags_b64=meta['flags_b64'], metadata_b64=meta['metadata_b64'],
        initial_list_observed=False, complete=False)
    if key == '050':
        for i,(resource,x,y,level,hp) in enumerate(MOBS, 1):
            name = f'4:{i}'
            w['entities'][name] = dict(key=name, kind=4, id=i, resource=resource, cell=[x,y],
                hp=hp, max_hp=hp, level=level, entry_generation=900000+i, budget=0, direction=0, status=0)
    return s


ENTER = """async s=>{
 const v=worldPreview,l=v.live,w=s.world;
 l.post=l.get=()=>{__offlineForbidden.push('API');throw Error('Offline')};
 const now=performance.now();
 w.clock.received_ms=now;
 for(const m of s.latest)m.received_ms=now;
 for(const e of Object.values(w.entities))e.received_ms=now;
 await l.sync(s,l.generation);
 const syncMs=performance.now()-now;
 v.setPaused(true);
 const elapsed=[];
 for(let i=0;i<15;i++){
  await new Promise(resolve=>requestAnimationFrame(resolve));
  elapsed.push(performance.now()-now);
 }
 const bars=()=>[...document.querySelectorAll('.party-card')].slice(1).map(c=>
  ['.hp','.mp'].map(selector=>c.querySelector(selector).textContent));
 return {map:v.data.map,ready:l.ready,collision:l.collision.status,pets:v.sim.pets.length,
  bars:bars(),revision:l.ownerRevision,
  mobs:Object.keys(v.liveWorld.entities).length,syncMs,secondFrameMs:elapsed[1],elapsed};
}"""

PAN = """async ()=>{
 const v=worldPreview,g=gameplay,l=v.live,ctx=document.getElementById('world').getContext('2d');
 const next=()=>new Promise(resolve=>requestAnimationFrame(resolve));
 const start=WorldNavigation.gridToWorld(83,229),end=WorldNavigation.gridToWorld(80,225);
 const actors=[v.sim.player,...v.sim.pets];
 const vitals=()=>actors.slice(1).map((a,i)=>{
  const p=v.liveWorld.pets['0:'+i];
  if(!p||g.petActor(i+1)!==a||p.generation!==a.generation)throw Error('pet binding');
  return [p.resource,p.generation,...p.stats.slice(10,14)];
 });
 const initial=vitals(),snapshot=JSON.stringify(initial);
 g.selected='4:3';g.paint();
 const frames=[],errors=[],ids=['character','pet','pet-2','pet-3','4:3'];
 let heap=0,dom=0,queue=0;
 let last=await next();
 // Three round trips. Change only display positions, never motion authority or combat.
 for(let n=1;n<=240;n++){
  const u=1-Math.abs(1-(n%80)/40);
  const x=start.x+(end.x-start.x)*u,y=start.y+(end.y-start.y)*u;
  actors.forEach((a,i)=>{a.pos={x:x+i*24,y:y+i*12}});
  const t=await next();
  frames.push(t-last);last=t;
  const order=v.drawOrder;
  if(document.hidden||!l.ready||v.data.map!=='050'||g.selected!=='4:3'||
     v.camera.x!==x-ctx.canvas.width/2||v.camera.y!==y-ctx.canvas.height/2||
     !ids.every(id=>order.filter(o=>o.id===id).length===1)||
     order.some((o,i)=>i&&order[i-1].y>o.y)||
     JSON.stringify(vitals())!==snapshot)errors.push(n);
  queue=Math.max(queue,v.sim.updates.length);
  if(n%10===0){
   heap=Math.max(heap,performance.memory?.usedJSHeapSize||0);
   dom=Math.max(dom,document.querySelectorAll('*').length);
  }
 }
 frames.sort((a,b)=>a-b);
 return {frameMs:[.5,.95,1].map(q=>Math.round(frames[Math.ceil(frames.length*q)-1]*100)/100),
  frames:frames.length,heap,dom,queue,errors,initial,span:[end.x-start.x,end.y-start.y],
  size:[ctx.canvas.width,ctx.canvas.height],forbidden:__offlineForbidden.length};
}"""


def verify(page, out, report):
    page.set_viewport_size(dict(width=1440,height=900))
    report.update(synthetic=True, real_accounts=0, player_time_seconds=0)
    page.evaluate("""()=>{
        const draw=MapObjectRenderer.drawBase;
        window.plainPaths=[];
        MapObjectRenderer.drawBase=(ctx,atlas,world,camera,buffered)=>{
            if(worldPreview.live.ready&&['050','052'].includes(world.map))plainPaths.push([world.map,buffered]);
            return draw(ctx,atlas,world,camera,buffered);
        };
    }""")
    if report['reference']:
        page.evaluate("""()=>{
          MapObjectRenderer.drawBase=(ctx,atlas,world,camera)=>{
            ctx.fillStyle='#263331';
            ctx.fillRect(0,0,ctx.canvas.width,ctx.canvas.height);
            MapObjectRenderer.drawGround(ctx,atlas,world,camera);
          };
        }""")
    for seq,(key,cell) in enumerate(ROUTE, 1):
        state = entry(seq,key,cell)
        result = page.evaluate(ENTER, state)
        report['checks'].append(result)
        assert len(result['elapsed'])==15 and result['elapsed']==sorted(result['elapsed'])
        assert result['ready'] and result['map']==key and result['collision']=='active', result
        assert result['pets']==3 and result['mobs']==(7 if key=='050' else 0), result
        assert result['revision']==state['world']['pet_roster_revision']
        for i in range(3):
            hp,mp,hmax,mmax = state['world']['pets'][f'0:{i}']['stats'][10:14]
            assert result['bars'][i]==[f'HP {hp} / {hmax}',f'MP {mp} / {mmax}'], result
        if key=='050':
            page.wait_for_load_state('networkidle')
            row = report['pan'] = page.evaluate(PAN)
            assert row['size']==[1440,900] and row['frames']==240 and row['span']==[-224,-16], row
            assert not row['errors'] and not row['forbidden'] and not row['queue'], row
            print(row, flush=True)
    if not report['reference']:
        paths = page.evaluate('plainPaths')
        assert {key for key, _ in paths} == {'050','052'} and all(flag is False for _,flag in paths)
        report['unbufferedFrames'] = len(paths)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--reference', action='store_true')
    args = parser.parse_args()
    def run(page, out, report):
        report['reference'] = args.reference
        verify(page,out,report)
    inputs = (__file__, SAMPLE, 'web/maps/052/world.json', 'web/maps/050/world.json')
    raise SystemExit(run_page(args.output,'plain-pan-',inputs,run))
