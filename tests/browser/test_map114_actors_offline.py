"""Actual encounter identities, synthetic placement/poses, original base art only."""
import argparse,json,gzip
from offline_page import ROOT,run_page
from test_fireball_offline import SETUP
HISTORY='docs/evidence/t881-area-damage-actual03/report.json'
MAP014_HISTORY='docs/evidence/t944-map014-actual02/report.json.gz'

def verify_map014(page,out,r):
 report=json.loads(gzip.decompress((ROOT/MAP014_HISTORY).read_bytes()))
 state=next(x['state'] for x in report['steps'] if x['step']=='before_refresh')
 ids=[199,202,219,220,225,226,228]
 assert sorted({e['resource'] for e in state['world']['entities'].values() if e['kind']==4})==ids
 r.update(historical_snapshot_replay=True,synthetic_placement_and_poses=False,limits=['No new live encounter, combat, original timing/audio or Windows parity.','Actual entity identities and cells retained; camera pan only.'])
 page.evaluate('''async ({s,ids})=>{const live=worldPreview.live;s.world.clock.received_ms=performance.now();for(const u of s.latest)u.received_ms=performance.now();live.close();await live.sync(s,live.generation);worldPreview.setPaused(true);
 const badge=document.createElement('div');badge.textContent='OFFLINE / T944 实际014快照 · 原怪物图 · 零实服请求';badge.style='background:#8b1616;color:white;padding:8px';document.querySelector('.map-area').prepend(badge);
 window.__actorDraws=[];const draw=gameplay.sprite.bind(gameplay);gameplay.sprite=(resource,a,status,key,kind,...rest)=>{const result=draw(resource,a,status,key,kind,...rest);if(kind===4&&ids.includes(resource))__actorDraws.push({resource,key,result});return result};
 }''',dict(s=state,ids=ids))
 page.wait_for_load_state('networkidle')
 for resource in ids:
  page.wait_for_function('r=>gameplay.images[r]?.complete && gameplay.images[r].naturalWidth>0',arg=resource)
  target=page.evaluate('r=>Object.values(gameplay.world.entities).find(e=>e.kind===4&&e.resource===r)',resource)
  page.locator('#world').scroll_into_view_if_needed();box=page.locator('#world').bounding_box()
  point=page.evaluate('c=>worldPreview.screen({x:c[0],y:c[1]})',target['cell'])
  dx=(640-point['x'])*box['width']/1280;dy=(410-point['y'])*box['height']/820
  x=box['x']+box['width']/2;y=box['y']+box['height']/2
  page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+dx,y+dy,steps=8);page.mouse.up()
  page.evaluate('__actorDraws=[];worldPreview.render()')
  assert any(d['resource']==resource and d['key']==target['key'] and d['result'] for d in page.evaluate('__actorDraws'))
  page.locator('#world').screenshot(path=str(out/f'map014-actor-{resource}.png'))
  r['checks'].append(f'actual resource{resource} renders original atlas on normal canvas')
 current=page.evaluate('Object.values(gameplay.world.entities).map(e=>[e.key,e.resource,e.cell])')
 assert current==[[e['key'],e['resource'],e['cell']] for e in state['world']['entities'].values()]
 r['checks'].append('all actual entity identities and cells preserved')

def verify(page,out,r):
 report=json.loads((ROOT/HISTORY).read_text())
 state=next(x['state'] for x in report['steps'] if x['step']=='before_cast')
 observed={}
 for step in report['steps']:
  world=step.get('state',{}).get('world') or {}
  if world.get('map')=='114':
   for entity in world['entities'].values():
    if entity.get('kind')==4:observed[entity['resource']]=entity
 assert set(observed)=={385,386,418,423}
 r.update(historical_state_replay=True,synthetic_placement_and_poses=True,limits=['No new game encounter/movement/combat proof.','Original INA audio events and original combat timing remain unimplemented or unverified.','Original base PNG art and fixed810 only; no Windows comparison.'])
 page.evaluate(SETUP,state)
 page.evaluate('''async rows=>{
  const s=__fireState,w=s.world,c=s.latest.find(x=>x.slot===0).cell;
  w.entities={};const offsets=[[-5,-2],[3,-3],[-3,4],[4,2]];
  rows.forEach((e,i)=>{const p=offsets[i];e.cell=[c[0]+p[0],c[1]+p[1]];e.status=0;e.hp=e.max_hp;e.direction=0;e.budget=0;w.entities[e.key]=e});
  await __seedFire();gameplay.selected=null;
  const sprite=gameplay.sprite.bind(gameplay);window.__drawn=[];window.__attachedOrder=[];
  gameplay.sprite=(resource,...args)=>{const ok=sprite(resource,...args);if([385,386,418,423].includes(resource)){__drawn.push([resource,ok]);__attachedOrder.push(['body',resource])}return ok};
  const attached=gameplay.forestLayer.draw.bind(gameplay.forestLayer);
  gameplay.forestLayer.draw=(ctx,binding,...args)=>{const ok=attached(ctx,binding,...args);if(ok)__attachedOrder.push(['effect',binding.resource]);return ok};
 }''',[observed[k] for k in (385,386,418,423)])
 page.wait_for_load_state('networkidle')
 assert page.evaluate('[385,386,418,423].every(k=>gameplay.images[k]?.complete&&gameplay.images[k].naturalWidth>0)')
 r['checks'].append('normal page loads all four original atlases through existing actor resource selection')
 assert page.evaluate('gameplay.forestLayer.supportsResource(385)&&gameplay.forestLayer.supportsResource(422)&&![386,418,423].some(r=>gameplay.forestLayer.supportsResource(r))')
 r['checks'].append('normal page uses the exact 385/422 effect810 mapping')
 for action,direction in ((0,0),(1,3),(2,7),(3,2),(4,5),(5,1)):
  result=page.evaluate('''({action,direction})=>{
   const w=worldPreview.liveWorld;
   for(const e of Object.values(w.entities)){const a=worldPreview.remoteActors.get(e.key).player;a.action=action;a.direction=direction;a.elapsed=0;e.status=action===5?1:0}
   const before=JSON.stringify(w);__drawn=[];__attachedOrder=[];worldPreview.render();
   return {drawn:__drawn,order:__attachedOrder,unchanged:before===JSON.stringify(w),writes:__calls.length};
  }''',dict(action=action,direction=direction))
  assert result['unchanged'] and result['writes']==0 and sorted(result['drawn'])==[[k,True] for k in (385,386,418,423)],result
  assert result['order'].count(['effect',385])==1 and result['order'].index(['effect',385])<result['order'].index(['body',385]),result
  r['checks'].append(f'four original actors render action{action}/direction{direction} without fallback or state writes')
  if action in (0,2):page.locator('#world').screenshot(path=str(out/f'map114-actors-action{action}.png'))
 assert page.evaluate('''()=>{const layer=gameplay.forestLayer,b=gameplay.forestBindings().find(b=>b.resource===385),key=JSON.stringify(['epoch','map','generation','key','entity_generation','resource'].map(k=>b[k]));const before=layer.instances.get(key);worldPreview.advance(25);return layer.instances.get(key)===(before+1)%6}''')
 r['checks'].append('385 attached layer advances once in normal 25ms scene logic even after body action/death changes')
 page.evaluate("window.dispatchEvent(new Event('pagehide'));worldPreview.render()")
 assert page.evaluate('gameplay.forestLayer.instances.size===0')
 r['checks'].append('pagehide releases 385 attachments without redraw recreation')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--map014',action='store_true');a=p.parse_args()
 raise SystemExit(run_page(a.output,'t950-map014-browser-' if a.map014 else 't888-map114-browser-',(__file__,MAP014_HISTORY if a.map014 else HISTORY,'tests/browser/test_fireball_offline.py'),verify_map014 if a.map014 else verify))
