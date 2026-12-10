from pathlib import Path
p=Path('var/t1502/candidate/web/owner-pet-positive-ui.js')
s=p.read_text()
def replace(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b)
replace('/* Fixed owner2/lv7 -> current own active pet.', '/* Fixed owner2/lv7 or owner7/lv5 -> current own active pet.')
replace("const capability=x=>exact(x,Object.keys(PROFILE))&&Object.entries(PROFILE).every(([k,v])=>x[k]===v);", """const SHIELD_PROFILE=Object.freeze({profile_id:'owner7-level5-own-pet-v1',skill:7,level:5,target:'own_active_pet',mp_cost:50,max_distance:8,cooldown_ms:7000,duration_ms:6500,effect:5});
const PROFILES=[PROFILE,SHIELD_PROFILE],profile=(skill,level)=>PROFILES.find(p=>p.skill===skill&&p.level===level)||null;
const capability=x=>PROFILES.some(p=>exact(x,Object.keys(p))&&Object.entries(p).every(([k,v])=>x[k]===v));
const capabilities=x=>Array.isArray(x)&&x.length<=2&&x.every((p,i)=>capability(p)&&(i===0||x[i-1].skill<p.skill));
const skillName=skill=>skill===7?'遮蔽术':'强击术',skillLabel=p=>`${p.level}级${skillName(p.skill)}`;""")
a=s.index('const labels=');b=s.index('\nfunction receipt',a)
s=s[:a]+"""const statuses=['pending','result_observed','unconfirmed','conflict'];
function label(op){const name=skillName(op.skill),cost=profile(op.skill,op.level).mp_cost;return {
 pending:`${name}已提交，等待服务器回复；发送后不能撤销。`,
 result_observed:`已收到成功回复，主人消耗${cost} MP；宠物增益状态暂不可确认。`,
 unconfirmed:`${name}结果未确认，请同步当前连接；不会自动重发。`,
 conflict:`${name}结果存在差异，请同步当前连接；不会自动重发。`}[op.status]}
""".rstrip()+s[b:]
replace(" const keys=['kind'", " const p=profile(op?.skill,op?.level);\n const keys=['kind'")
replace("op.skill!==2||op.level!==7", "!p")
replace("!Object.hasOwn(labels,op.status)", "!statuses.includes(op.status)")
replace("op.expected.mp<60||op.expected.cost!==60", "op.expected.mp<p.mp_cost||op.expected.cost!==p.mp_cost")
replace('this.serial=0;',"this.selectedSkill='2';this.capabilities=[];this.serial=0;")
replace("  this.$('target').onchange=()=>{if(this.flight)return;", "  this.$('skill').onchange=()=>{if(this.flight){this.paint();return}this.selectedSkill=this.$('skill').value;this.capability=this.capabilities.find(p=>String(p.skill)===this.selectedSkill)||null;this.preview=null;this.note='';this.paint()};\n  this.$('target').onchange=()=>{if(this.flight){this.paint();return}")
replace('this.world=null;this.capability=null;', 'this.world=null;this.capabilities=[];this.capability=null;')
replace("  if(this.flight)return '请等待此次强击术结果；结果未明时不会重发。';", "  if(this.flight)return `请等待此次${skillName(this.flight.skill)}结果；结果未明时不会重发。`;")
replace("  if(!capability(this.capability))return '当前主人对宠物的强击术能力尚未核定。';", "  const cap=this.capability;\n  if(!capability(cap)||String(cap.skill)!==this.selectedSkill)return '当前所选主人对宠物技能能力尚未核定。';")
replace("w.skills.filter(r=>r?.skill===2).length!==1||!w.skills.some(r=>r?.skill===2&&r.level===7))return '需完整同步已学的7级强击术。';", "w.skills.filter(r=>r?.skill===cap.skill).length!==1||!w.skills.some(r=>r?.skill===cap.skill&&r.level===cap.level))return `需完整同步已学的${skillLabel(cap)}。`;")
replace("  if(p.stats[11]<60)return '强击术需要主人60 MP，当前 MP 不足。';", "  if(p.stats[11]<cap.mp_cost)return `${skillName(cap.skill)}需要主人${cap.mp_cost} MP，当前 MP 不足。`;")
replace('this.preview={...this.context(),target:', 'this.preview={...this.context(),skill:this.capability.skill,level:this.capability.level,cost:this.capability.mp_cost,profile:copy(this.capability),target:')
replace('capability(this.capability)&&!!p', 'capability(this.capability)&&same(s.profile,this.capability)&&s.skill===this.capability.skill&&s.level===this.capability.level&&s.cost===this.capability.mp_cost&&!!p')
replace("this.flight?'已收起预览；已发送的强击术不能撤销。'", "this.flight?`已收起预览；已发送的${skillName(this.flight.skill)}不能撤销。`")
replace('&&a.mp===b.expected.mp}', '&&a.mp===b.expected.mp&&a.skill===b.skill&&a.level===b.level&&a.cost===b.expected.cost&&capability(a.profile)&&same(a.profile,profile(b.skill,b.level))}')
replace('this.sameIntent({...old,mp:old.expected.mp},op)', 'this.sameIntent({...old,mp:old.expected.mp,cost:old.expected.cost,profile:profile(old.skill,old.level)},op)')
replace('request_id:op.request_id,target:copy(op.target),mp:op.expected.mp}', 'request_id:op.request_id,target:copy(op.target),mp:op.expected.mp,skill:op.skill,level:op.level,cost:op.expected.cost,profile:copy(profile(op.skill,op.level))}')
replace("  this.capability=capability(state.owner_pet_positive_capability)?copy(state.owner_pet_positive_capability):null;", "  this.capabilities=Object.hasOwn(state,'owner_pet_positive_capabilities')?(capabilities(state.owner_pet_positive_capabilities)?copy(state.owner_pet_positive_capabilities):[]):(capability(state.owner_pet_positive_capability)&&state.owner_pet_positive_capability.skill===2?[copy(state.owner_pet_positive_capability)]:[]);\n  this.capability=this.capabilities.find(p=>String(p.skill)===this.selectedSkill)||null;")
replace('expected:{skill:2,level:7,mp:token.mp}', 'expected:{skill:token.skill,level:token.level,mp:token.mp}')
replace("this.note='强击术请求发送中，等待服务器回复；不会预扣主人MP。'", "this.note=`${skillName(token.skill)}请求发送中，等待服务器回复；不会预扣主人MP。`")
replace("this.note='网关未提交此次强击术，请核对当前状态后重新选择。'", "this.note=`网关未提交此次${skillName(token.skill)}，请核对当前状态后重新选择。`")
replace("this.note='强击术结果未明，正在同步；不会自动重发。'", "this.note=`${skillName(token.skill)}结果未明，正在同步；不会自动重发。`")
replace("  const rows=this.available(),choice=this.$('target');", """  const rows=this.available(),choice=this.$('target'),skillChoice=this.$('skill');
  if(!this.skillOptions){skillChoice.replaceChildren(...PROFILES.map(p=>{const o=document.createElement('option');o.value=String(p.skill);o.textContent=skillLabel(p);return o}));this.skillOptions=true}
  skillChoice.value=this.selectedSkill;skillChoice.disabled=!this.bound()||!this.snapshotReady||!this.v.live.ready||!!this.flight;
""".rstrip())
replace('。7级强击术消耗主人60 MP（${p.mp} → ${p.mp-60}）', '。${skillLabel(p)}消耗主人${p.cost} MP（${p.mp} → ${p.mp-p.cost}）')
replace("  this.$('status').textContent=[this.note,gate,'主人共享冷却4.5秒；射线与目标条件由服务器最终判定。'].filter(Boolean).join(' ');", "  const shown=this.flight?.profile||this.capability;\n  this.$('status').textContent=[this.note,gate,capability(shown)?`${skillLabel(shown)} · 主人共享冷却${shown.cooldown_ms/1000}秒；射线与目标条件由服务器最终判定。`:''].filter(Boolean).join(' ');")
replace('本次施放记录 · 出战槽 ${op.target.kind+1}：${labels[op.status]}', '本次施放记录 · ${skillLabel(op)} · 出战槽 ${op.target.kind+1}：${label(op)}')
replace('上次施放记录：${labels[this.previousOperation.status]}', '上次施放记录 · ${skillLabel(this.previousOperation)}：${label(this.previousOperation)}')
replace('OwnerPetPositiveUI.validCapability=capability;', 'OwnerPetPositiveUI.validCapability=capability;OwnerPetPositiveUI.validCapabilities=capabilities;')
p.write_text(s)
p=Path('var/t1502/candidate/tests/js/test_owner_pet_positive_ui.js');s=p.read_text().replace("['target','select'", "['skill','target','select'");p.write_text(s)
