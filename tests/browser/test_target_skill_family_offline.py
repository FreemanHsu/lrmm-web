"""Normal-page all11 target-skill entries; synthetic transport, never real casts."""
import argparse,json
from offline_page import ROOT,run_page
from experience_controls import SOURCE,front,close
from test_fireball_offline import SETUP,HISTORY
CONFIG='docs/evidence/t752-target-skill-family-config-01.json'

def verify(page,out,r,include_weaken=False,include_bind=False):
 r.update(historical_state_replay=True,synthetic_skill_levels_and_receipts=True,limits=['All learned levels, MP and receipts here are synthetic; no low-level live cast or save proof.','Does not validate original low-level artwork, audio or Windows parity.'])
 base=next(x['state']for x in json.loads((ROOT/HISTORY).read_text())['steps']if x['step']=='recovered')
 rows=json.loads((ROOT/CONFIG).read_text())['rows'];assert len(rows)==11
 if include_weaken:rows+=json.loads((ROOT/'docs/evidence/t937-weaken-configuration/profiles.json').read_text())['rows']
 if include_bind:rows+=json.loads((ROOT/'docs/evidence/t949-bind-configuration/profiles.json').read_text())['skill10_data_property']['actual']
 page.evaluate(SETUP,base);page.wait_for_load_state('networkidle')
 page.evaluate("n=>document.querySelector('#skills-panel div[style]').textContent='OFFLINE / SYNTHETIC · 目标技能'+n+'等级 · 无实服请求'",len(rows))
 def check(js,label):assert page.evaluate(js),label;r['checks'].append(label)
 for row in rows:
  skill,level,cost,_,_,sp,duration,cooldown=row[:8]
  profile=dict(skill=skill,level=level,target='monster',mp_cost=cost,max_distance=8,cooldown_ms=cooldown)
  if skill in (4,9,10):profile['duration_ms']=duration
  name={8:'fireball',4:'monster-stun',9:'owner-weaken',10:'owner-bind'}[skill];ui={8:'fireballUI',4:'monsterStunUI',9:'ownerWeakenUI',10:'ownerBindUI'}[skill]
  page.evaluate('''async p=>{
   const s=__fireState,w=s.world;s.epoch++;w.map_collision.epoch=s.epoch;w.skill_effects.epoch=s.epoch;
   w.player.name='OFFLINE TARGET FAMILY';w.player.stats[11]=p.mp_cost*2;w.player.mp=w.player.stats[11];w.skill_operation=null;
   w.skills=w.skills.filter(x=>![4,8,9,10].includes(x.skill));w.skills.push({skill:p.skill,level:p.level,allocated_sp:p.sp});
   const c={...p};delete c.sp;s.fireball_capability=p.skill===8?c:null;s.monster_stun_capability=p.skill===4?c:null;s.owner_weaken_capability=p.skill===9?c:null;s.owner_bind_capability=p.skill===10?c:null;
   if(p.skill===9){w.skills.push({skill:4,level:1,allocated_sp:30});s.monster_stun_capability={skill:4,level:1,target:'monster',mp_cost:40,max_distance:8,cooldown_ms:6000,duration_ms:4000}}
   delete w.entities['4:23'].skill_observations;w.entities['4:23'].hp=100;w.entities['4:23'].status=0;
   // Skill 9 requires a target motion revision even for a stationary spawn.
   w.entities['4:23'].motion_revision=100+p.level;
   await __seedFire();window.__calls=[];window.__profile=c;window.__activeUI=({8:fireballUI,9:ownerWeakenUI,10:ownerBindUI,4:monsterStunUI})[p.skill];
   window.__fireEvent=e=>worldPreview.live.event({...e,epoch:worldPreview.live.epoch,id:Math.max(worldPreview.live.lastId,__activeUI.eventId||0)+1});
  }''',dict(profile,sp=sp))
  if page.locator('#skills-panel').is_hidden():page.locator('#skills-toggle').click()
  check(f'document.getElementById("{name}-title").textContent.includes("{level}级") && {ui}.getProfile().level==={level}',f'{skill}/{level}: normal title matches current verified level')
  if skill==9 and level==1:
   check("""(()=>{
    const mob=worldPreview.liveWorld.entities['4:23'],revision=mob.motion_revision;
    delete mob.motion_revision;
    try{return !!ownerWeakenUI.gate() && ownerWeakenUI.select()===false && !ownerWeakenUI.preview && __calls.length===0}
    finally{mob.motion_revision=revision}
   })()""",'missing target motion revision blocks 9 without a request')
   check('monsterStunUI.getProfile()?.skill===4 && monsterStunUI.gate()==="" && ownerWeakenUI.gate()===""','both4/9 independently ready before preview')
   page.locator('#monster-stun-select').click();check('!!monsterStunUI.preview && !!ownerWeakenUI.gate() && __calls.length===0','4 preview blocks9 through common host gate');page.locator('#monster-stun-cancel').click()
  front(page,'system-panel')
  page.locator('#quickbar-source').select_option(f'skill:{skill}:0')
  page.locator('#quickbar-target').select_option('0')
  page.locator('#quickbar-bind').click()
  close(page,'system-panel')
  page.locator('#world').focus()
  page.keyboard.press('F1')
  check('__activeUI.preview && __calls.length===0',f'{skill}/{level}: F1 selects only; no POST')
  if skill==9 and level==1:check('!!monsterStunUI.gate()','9 preview blocks4 through common host gate')
  page.locator('#'+name+'-cancel').click();check('!__activeUI.busy && __calls.length===0',f'{skill}/{level}: normal cancel sends nothing')
  page.locator('#'+name+'-select').click();page.locator('#'+name+'-confirm').click()
  if skill==9:
   check(f'__calls[0]?.body.expected.target_motion_revision==={100+level}',f'9/{level}: bound to current target motion')
  check(f'__calls.length===1 && __calls[0].path==="/api/skill/{name}" && __calls[0].body.expected.skill==={skill} && __calls[0].body.expected.level==={level} && __calls[0].body.expected.mp==={cost*2}',f'{skill}/{level}: one exact current-level intent')
  page.evaluate('''()=>{
   const b=__calls[0].body,p=__profile;
   window.__familyPending={kind:({8:'fireball',9:'owner_weaken',10:'owner_bind',4:'monster_stun'})[p.skill],epoch:b.epoch,request_id:b.request_id,skill:p.skill,level:p.level,target:structuredClone(b.target),expected:{mp:b.expected.mp,cost:p.mp_cost},status:'pending',mp_observed:false,success_observed:false,death_observed:false,started_ms:123};
   __fireEvent({type:'skill_operation',operation:__familyPending});
   __fireEvent({type:'skill_operation',operation:{...__familyPending,level:p.level===1?2:1,status:'confirmed',mp_observed:true,success_observed:true,raw_result:1,...(p.skill===8?{damage:7}:{})}});
  }''')
  check('__activeUI.operation?.status!=="confirmed" && __activeUI.busy',f'{skill}/{level}: wrong-level receipt cannot confirm')
  page.evaluate('''async()=>{
   __fireEvent({type:'vitals',actor_kind:3,index:11,value:__profile.mp_cost});
   window.__familyConfirmed={...__familyPending,status:'confirmed',mp_observed:true,success_observed:true,raw_result:1,...(__profile.skill===8?{damage:7}:{})};
   __fireEvent({type:'skill_operation',operation:__familyConfirmed});__calls[0].resolve(__familyPending);await Promise.resolve();await Promise.resolve();
  }''')
  check('__activeUI.operation?.status==="confirmed" && __activeUI.operation.level===__profile.level && __calls.length===1',f'{skill}/{level}: authoritative level result survives late HTTP')
  if level==1:page.locator('#skills-panel').screenshot(path=str(out/f'{name}-level1-synthetic.png'))
  if level==1:
   nxt=next(x for x in rows if x[0]==skill and x[1]==2)
   upgrade=dict(profile,level=2,mp_cost=nxt[2],cooldown_ms=nxt[7])
   if skill in (4,9,10):upgrade['duration_ms']=nxt[6]
   page.evaluate('''p=>{
    __fireEvent({type:'vitals',actor_kind:3,index:11,value:300});
    window.__generationBefore=worldPreview.live.generation;
    const skills=worldPreview.liveWorld.skills.map(s=>s.skill===p.skill?{...s,level:p.level}:s);
    __fireEvent({type:'skills_state',skills,skill_points:worldPreview.liveWorld.skill_points,complete:true,[({8:'fireball_capability',9:'owner_weaken_capability',10:'owner_bind_capability',4:'monster_stun_capability'})[p.skill]]:p});
   }''',upgrade)
   check('__activeUI.getProfile()?.level===2 && worldPreview.live.generation===__generationBefore && __activeUI.operation.level===1',f'{skill}: realtime upgrade refreshes capability without replaying old level receipt')
   page.locator('#world').focus();page.keyboard.press('F1')
   check('__activeUI.preview?.level===2 && __calls.length===1',f'{skill}: existing F1 binding follows authoritative upgraded level with no extra POST')
   page.locator('#'+name+'-cancel').click()

 page.set_viewport_size({'width':430,'height':932});page.locator('#skills-panel').screenshot(path=str(out/'family-mobile-synthetic.png'))
 check('document.getElementById("skills-panel").getBoundingClientRect().right<=innerWidth+1','mobile normal skill panel stays in viewport')
 r['configured_levels']=[row[:2]for row in rows]

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--with-weaken',action='store_true');p.add_argument('--with-bind',action='store_true');a=p.parse_args()
 raise SystemExit(run_page(a.output,'t953-bind-browser-' if a.with_bind else 't937-weaken-browser-' if a.with_weaken else 't755-target-family-browser-',(__file__,SOURCE,CONFIG,HISTORY,'tests/browser/test_fireball_offline.py','docs/evidence/t937-weaken-configuration/profiles.json','docs/evidence/t949-bind-configuration/profiles.json'),lambda page,out,r:verify(page,out,r,a.with_weaken,a.with_bind)))
