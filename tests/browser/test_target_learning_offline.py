"""Normal NPC201 learning previews for deployed target skills; no real economy."""
import argparse
from offline_page import run_page
from test_skill_learning_offline import SETUP

def verify(page,out,r):
 r.update(synthetic_learning=True,limits=['No actual NPC chain, GP debit, learned skill or save; backend and live checks remain separate.'])
 page.evaluate(SETUP)
 page.evaluate('''()=>{
  const h=__t435,base=h.state;
  h.state=(epoch)=>{const s=base(epoch),p=__profile;
   s.world.player.gold=50000;s.world.skills=[{skill:1,level:2,allocated_sp:7},{skill:2,level:1,allocated_sp:3}];s.world.skill_points=3;
   s.npc_session.dialog.text='OFFLINE / SYNTHETIC · '+p.name;s.npc_session.dialog.options[0].text='是，学习'+p.name;
   Object.assign(s.skill_learning.candidate,{skill:p.skill,expected:{gold:50000,skill_points:3,skills:structuredClone(s.world.skills)},cost:{gold:p.gold,skill_points:0}});
   return s;
  };
 }''')
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 for skill,name,gold in [(3,'反击术',4000),(4,'昏迷术',30000),(8,'火球术',6000)]:
  page.evaluate('async p=>{window.__profile=p;await __t435.seed(7590+p.skill)}',dict(skill=skill,name=name,gold=gold))
  if page.locator('#npc-panel').is_hidden():page.locator('#npc-toggle').click()
  count=page.evaluate('__t435.posts.length')
  page.locator('#npc-options [data-choice="201"]').click()
  check('skillLearningUI.draft?.candidate.skill===__profile.skill && document.getElementById("skill-learning-details").textContent.includes(String(__profile.gold))','existing learned skills permit new '+name+' normal price preview')
  page.locator('#skill-learning-cancel').click();check(f'__t435.posts.length==={count} && !skillLearningUI.busy',name+' cancel submits nothing')
  page.locator('#npc-options [data-choice="201"]').click();page.locator('#skill-learning-confirm').click()
  check(f'__t435.posts.length==={count+1} && __t435.posts.at(-1).body.skill==={skill} && worldPreview.liveWorld.player.gold===50000',name+' confirmation submits one intent without pre-debit')
  page.evaluate('''async()=>{
   const {expected_resource,...b}=structuredClone(__t435.posts.at(-1).body),p=__profile;
   window.__learned={skill:p.skill,level:0,allocated_sp:0};window.__pending={kind:'learn_skill',...b,status:'pending',observed:null};
   await __t435.emit(__pending);
   await __t435.emit({...__pending,skill:p.skill===4?8:4,status:'confirmed',observed:{gold:50000-p.gold,skill_points:3,skill:{...__learned,skill:p.skill===4?8:4}}});
  }''')
  check('skillLearningUI.operation.status==="pending" && skillLearningUI.busy',name+' mismatched skill result cannot confirm')
  page.evaluate('''async()=>{
   const h=__t435,p=__profile;
   await h.event({type:'gold',gold:50000-p.gold});
   await h.event({type:'skills_state',complete:true,skill_points:3,skills:[...worldPreview.liveWorld.skills,__learned],fireball_capability:null,monster_stun_capability:null});
   await h.emit({...__pending,status:'confirmed',observed:{gold:50000-p.gold,skill_points:3,skill:__learned}});
   h.settle(h.posts.length-1,__pending);await Promise.resolve();await Promise.resolve();
  }''')
  check('skillLearningUI.operation.status==="confirmed" && !skillLearningUI.busy && worldPreview.liveWorld.player.gold===50000-__profile.gold && worldPreview.liveWorld.skills.some(s=>s.skill===__profile.skill&&s.level===0)',name+' authoritative GP and level0 result survive late HTTP')
  check('!fireballUI.getProfile() && !monsterStunUI.getProfile() && !selfEvasionUI.available().some(p=>p.skill===3)',name+' learning level0 does not authorize a cast')
  page.locator('#skill-learning-panel').screenshot(path=str(out/f'learning-{skill}-synthetic.png'))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t759-learning-browser-',(__file__,'tests/browser/test_skill_learning_offline.py','docs/evidence/t757-learning-config-01.json','docs/evidence/t703-learning-config-01.json'),verify))
