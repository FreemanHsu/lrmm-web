"""Normal hero revival UI and death motion handling; synthetic offline events only."""
import argparse
from offline_page import run_page
from test_skill_learning_offline import SETUP


def verify(page,out,r):
 r.update(synthetic=True,limits=['No actual death, C0, B0, server revival or persistence proof.'])
 page.evaluate(SETUP)
 page.evaluate('''()=>{
  const h=__t435,base=h.state;
  h.state=epoch=>{const s=base(epoch);s.npc_session={dialog:null,pending:null,uncertain:false};
   s.skill_learning={candidate:null,operation:null};s.hero_revival={eligible:false,death_revision:0,operation:null};
   s.world.player.cell=[...s.latest[0].cell];return s};
  h.live.post=(path,body)=>{h.live.beforePost?.(path);if(path!=='/api/player/revive')throw Error('unexpected intent');
   h.posts.push({path,body:structuredClone(body)});return new Promise((resolve,reject)=>h.settlers.push({resolve,reject,done:false}))};
  const banner=document.createElement('p');banner.textContent='OFFLINE / SYNTHETIC · 非真实死亡或复活';banner.style='background:#8b1616;color:white;padding:10px';
  document.getElementById('hero-revival-panel').prepend(banner);
 }''')
 def check(js,label):
  assert page.evaluate(js),label+' / '+page.locator('#hero-revival-status').inner_text();r['checks'].append(label)
 page.evaluate('()=>__t435.seed(7640)')
 check('document.getElementById("hero-revival-select").disabled','alive character cannot submit revival')
 page.evaluate('''async()=>{
  const a=worldPreview.sim.player;a.route=[{x:a.cell.x+1,y:a.cell.y}];a.target={...a.route[0]};a.action=1;
  await __t435.event({type:'entity_state',key:'3:9',status:1,cell:[a.cell.x,a.cell.y]});
  await __t435.event({type:'vitals',actor_kind:3,entity_id:9,index:11,value:0});
  await __t435.event({type:'hero_revival',state:{eligible:true,death_revision:1,operation:null}});
 }''')
 check('worldPreview.liveWorld.player.hp===0 && !worldPreview.sim.player.route.length && !worldPreview.sim.player.segment','own death stops movement on authority')
 check('!document.getElementById("hero-revival-panel").hidden && !document.getElementById("hero-revival-select").disabled','normal death panel exposes return option')
 check('worldPreview.command({x:90,y:90}).status==="unavailable" && __t435.posts.length===0','dead player cannot send movement')
 page.locator('#hero-revival-select').click();page.locator('#hero-revival-cancel').click()
 check('__t435.posts.length===0 && !heroRevivalUI.busy','preview cancel sends nothing')
 page.locator('#hero-revival-select').click();page.locator('#hero-revival-confirm').click()
 check('__t435.posts.length===1 && __t435.posts[0].body.epoch===7640 && __t435.posts[0].body.death_revision===1 && worldPreview.liveWorld.player.hp===0','confirmation sends one intent without local revival')
 page.evaluate('''async()=>{
  const h=__t435,w=worldPreview.liveWorld,b=h.posts[0].body;
  window.__revival={kind:'hero_revive',request_id:b.request_id,epoch:b.epoch,character:w.player.name,status:'pending',from:{map:w.map,entity:w.player.entity_id,cell:[...w.player.cell]},to:null};
  await h.event({type:'hero_revival',state:{eligible:false,death_revision:1,operation:__revival}});
 }''')
 page.locator('#hero-revival-panel').screenshot(path=str(out/'death-pending-synthetic.png'))
 page.evaluate('''async()=>{
  const h=__t435,s=h.state(7641);s.world.player.hp=s.world.player.stats[10]=s.world.player.max_hp;
  s.world.player.mp=s.world.player.stats[11]=s.world.player.max_mp;
  window.__revived={...__revival,status:'confirmed',to:{epoch:7641,map:s.world.map,cell:s.world.player.cell,hp:s.world.player.hp,max_hp:s.world.player.max_hp,mp:s.world.player.mp,max_mp:s.world.player.max_mp}};
  s.hero_revival={eligible:false,death_revision:1,operation:__revived};
  await h.event({type:'phase',phase:'transitioning'});await h.live.sync(s,h.live.generation);
  h.settle(0,__revival);await Promise.resolve();await Promise.resolve();
 }''')
 check('__t435.posts.length===1 && worldPreview.liveWorld.player.hp===20 && document.getElementById("hero-revival-status").textContent.includes("确认")','new authoritative entry confirms while late HTTP cannot restore pending')
 check('!document.getElementById("hero-revival-panel").open && document.querySelector("#hero-revival-panel summary").textContent.includes("已确认")','confirmed return folds clear of NPC controls')
 page.evaluate('''async()=>{
  const h=__t435,s=h.state(7642);s.hero_revival={eligible:false,death_revision:1,operation:{...__revival,status:'unconfirmed',prior_session:true}};
  await h.live.sync(s,h.live.generation);
  await h.event({type:'hero_revival',epoch:7641,state:{eligible:false,death_revision:1,operation:__revived}});
 }''')
 check('__t435.posts.length===1 && document.getElementById("hero-revival-status").textContent.includes("未确认")','recovery keeps old request unconfirmed and ignores stale success')
 check('document.getElementById("hero-revival-panel").open','unconfirmed recovery record reopens')
 page.locator('#hero-revival-panel').screenshot(path=str(out/'recovered-unconfirmed-synthetic.png'))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t764-revival-browser-',(__file__,'tests/browser/test_skill_learning_offline.py'),verify))
