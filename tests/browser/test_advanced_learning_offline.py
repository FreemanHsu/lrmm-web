"""Normal NPC256 advanced9 UI with isolated synthetic authority, no economy."""
import argparse
from offline_page import run_page
from test_skill_learning_offline import SETUP

def verify(page,out,r):
 r['limits']=['Synthetic NPC256 menu, GP/SP/skills and receipts; no actual chain, asset debit, learning, saving or casting.']
 page.evaluate(SETUP)
 page.evaluate('''async()=>{
 const h=__t435,base=h.state;
 h.state=epoch=>{const s=base(epoch),w=s.world,c=s.skill_learning.candidate;
 w.player.gold=200000;w.skills=[{skill:1,level:7,allocated_sp:60}];w.entities['5:7'].resource=256;
 s.npc_capabilities={256:{open:true,choices:[3,22,203]}};
 Object.assign(s.npc_session.dialog,{resource:256,text:'OFFLINE / SYNTHETIC · 选择之镜 · 学习虚弱术',options:[{id:202,text:'是，学习虚弱术'},{id:203,text:'否'}]});
 Object.assign(c,{skill:9,expected_resource:256,expected:{gold:200000,skill_points:5,skills:structuredClone(w.skills)},cost:{gold:70000,skill_points:0}});return s};await h.seed(9371);
 }''')
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 if page.locator('#npc-panel').is_hidden():page.locator('#npc-toggle').click()
 page.locator('#npc-options [data-choice="202"]').click()
 check('skillLearningUI.draft?.candidate.skill===9 && document.getElementById("skill-learning-details").textContent.includes("70000 GP")','normal256 paid202 opens advanced9 original cost preview')
 page.locator('#skill-learning-cancel').click();check('__t435.posts.length===0 && !skillLearningUI.busy','preview cancel makes zero request')
 page.locator('#npc-options [data-choice="202"]').click();page.locator('#skill-learning-confirm').click()
 check('__t435.posts.length===1 && __t435.posts[0].body.skill===9 && __t435.posts[0].body.expected_resource===256 && worldPreview.liveWorld.player.gold===200000','one bound intent without optimistic GP or skill mutation')
 page.evaluate('''async()=>{const h=__t435,{expected_resource,...b}=structuredClone(h.posts[0].body);window.__pending={kind:'learn_skill',...b,status:'pending',observed:null};await h.emit(__pending);
 await h.event({type:'gold',gold:130000});await h.event({type:'skills_state',complete:true,skill_points:5,skills:[{skill:1,level:7,allocated_sp:60},{skill:9,level:0,allocated_sp:0}]});
 await h.emit({...__pending,status:'confirmed',observed:{gold:130000,skill_points:5,skill:{skill:9,level:0,allocated_sp:0}}});h.settle(0,__pending);await Promise.resolve();await Promise.resolve();}''')
 check('skillLearningUI.operation.status==="confirmed" && !skillLearningUI.busy && worldPreview.liveWorld.player.gold===130000 && worldPreview.liveWorld.skills.some(x=>x.skill===9&&x.level===0)','authority projects GP and learned0; late HTTP cannot regress success')
 page.locator('#skill-learning-panel').screenshot(path=str(out/'advanced9-synthetic.png'))
 page.evaluate('async()=>{await __t435.seed(9372);worldPreview.liveWorld.skills[0].level=6;skillLearningUI.candidate.expected.skills[0].level=6}')
 check('!skillLearningUI.canPreview(skillLearningUI.dialog) && __t435.posts.length===1','missing full prerequisite disables advanced preview without replay')

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
 raise SystemExit(run_page(a.output,'t937-advanced-learning-browser-',(__file__,'tests/browser/test_skill_learning_offline.py'),verify))
