"""Normal Chrome lazy mixed543 rendering, historical539 identities/synthetic poses."""
import argparse,json
from offline_page import ROOT,run_page
from test_pet_target_offline import SETUP
HISTORY='docs/evidence/t928-pet19-actual02/report.json'
def verify(page,out,r):
 cdp=page.context.new_cdp_session(page)
 def heap(label):
  cdp.send('HeapProfiler.collectGarbage')
  r.setdefault('retained_heap',{})[label]=cdp.send('Runtime.getHeapUsage')
 heap('before_actor')
 assert page.evaluate('!window.PET543_ASSETS && !Pet543Renderer.ready()')
 r['checks'].append('initial normal page does not load unused28MB actor')
 state=next(v['state']for v in json.loads((ROOT/HISTORY).read_text())['steps']if v['step']=='relogged')
 r['limits']=['Historical actual539 owned543; synthetic positions/poses and offline sync only, no API/game commands.','Original source pixel comparison separately covers all1000 steps; this is normal-page48 poses plus browser timing, not Windows or long-run acceptance.','No skill19 animation/audio or new live claim.']
 state['pet_target_capabilities']={'casters':[]}
 page.evaluate(SETUP,state)
 page.wait_for_function('Pet543Renderer.ready()',timeout=30000)
 r['checks'].append('actual543 presence loads validated original mixed actor once')
 heap('after_actor')
 page.evaluate('''async()=>{const s=structuredClone(__petSeed),c=s.latest.find(m=>m.slot===0).cell;
 s.world.player.name='OFFLINE 原543演员';s.world.entities={};s.world.combat.events=[];
 const m=s.latest.find(m=>m.slot===1);m.cell=[c[0]-3,c[1]-2];m.target=m.cell;
 await __petSync(s);gameplay.selected=null;gameplay.attacks.clear();
 window.__original543Draw=Pet543Renderer.draw;window.__draw543=[];
 Pet543Renderer.draw=(...args)=>{const ok=__original543Draw(...args);__draw543.push(ok);return ok};
 }''')
 for action in range(6):
  for direction in range(8):
   result=page.evaluate('''v=>{
    const a=gameplay.petActor(1),p=worldPreview.liveWorld.pets['0:0'];a.action=v.action;a.direction=v.direction;a.elapsed=v.action===4?200:0;p.status=v.action===5?1:0;
    const before=JSON.stringify(worldPreview.liveWorld);__draw543=[];worldPreview.render();
    const ctx=document.getElementById('world').getContext('2d'),withBody=ctx.getImageData(0,0,ctx.canvas.width,ctx.canvas.height).data;
    const draw=Pet543Renderer.draw;Pet543Renderer.draw=()=>true;worldPreview.render();const without=ctx.getImageData(0,0,ctx.canvas.width,ctx.canvas.height).data;Pet543Renderer.draw=draw;
    let different=0;for(let i=0;i<withBody.length;i+=4)if(withBody[i]!==without[i]||withBody[i+1]!==without[i+1]||withBody[i+2]!==without[i+2])different++;
    worldPreview.render();return {handled:__draw543.length>0&&__draw543.every(Boolean),different,unchanged:before===JSON.stringify(worldPreview.liveWorld),posts:__calls.length};
   }''',dict(action=action,direction=direction))
   assert result['handled']and result['different']>0 and result['unchanged']and result['posts']==0,result
   r['checks'].append(f'normal543 action{action}/direction{direction} contributes original pixels without world writes')
   if direction==3 and action in (0,4,5):page.locator('#world').screenshot(path=str(out/f'pet543-action{action}.png'))
 metrics=page.evaluate('''()=>{
  const a=gameplay.petActor(1);a.action=0;a.direction=0;a.elapsed=0;worldPreview.liveWorld.pets['0:0'].status=0;
  const c=document.createElement('canvas');c.width=384;c.height=384;const ctx=c.getContext('2d',{willReadFrequently:true}),times=[];
  ctx.fillStyle='#639751';ctx.fillRect(0,0,384,384);
  for(let i=0;i<120;i++){const start=performance.now();Pet543Renderer.draw(ctx,PET543_ASSETS,1,i%8,i*50,{x:190,y:350},{x:0,y:0});times.push(performance.now()-start)}
  times.sort((a,b)=>a-b);
  return {draw_p50_ms:times[60],draw_p95_ms:times[114],draw_max_ms:times[119],resource_requests:performance.getEntriesByType('resource').filter(e=>e.name.endsWith('/pet543/pet543-assets.js')).map(e=>({duration:e.duration,encoded:e.encodedBodySize,decoded:e.decodedBodySize})),heap:performance.memory?{used:performance.memory.usedJSHeapSize,total:performance.memory.totalJSHeapSize}:null};
 }''')
 heap('after_pixel_comparisons')
 assert len(metrics['resource_requests'])==1; r['browser_metrics']=metrics;r['checks'].append('one lazy resource request and bounded120 draw measurements recorded')
 page.evaluate('''async()=>{const s=structuredClone(__petSeed);s.epoch++;delete s.world.pets['0:0'];s.latest=s.latest.filter(m=>m.slot!==1);await __petSync(s);__draw543=[];worldPreview.render()}''')
 assert page.evaluate('__draw543.length===0 && __calls.length===0');r['checks'].append('removed current pet has no stale mixed draw or command replay')
 heap('after_departure')
 cdp.detach()
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t931-pet543-browser-',(__file__,HISTORY,'tests/browser/test_pet_target_offline.py'),verify))
