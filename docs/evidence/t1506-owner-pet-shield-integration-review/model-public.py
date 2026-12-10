"""Offline current production pure model -> public UI, no transport or secrets."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[2];sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'gateway'))
from owner_pet_positive_intent import OwnerPetPositive,PROFILE,SHIELD_PROFILE
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
target=dict(kind=0,id=22,entry_generation=8,generation=10,resource=543,level=200)
cases={'mp_then_99':[('stats',{11:130}),('alarm',1)],'99_then_mp':[('alarm',1),('stats',{11:130})],
 'natural_then_debit':[('stats',{11:190}),('stats',{11:140}),('alarm',1)],
 'unknown':[('alarm',9)],'partial_unknown':[('stats',{11:130}),('alarm',9)],
 'contradiction':[('alarm',1),('alarm',0)],'wrong_old_cost':[('stats',{11:120})],
 'max_mp_drift':[('stats',{13:201})],'partial_timeout':[('stats',{11:130}),('finish','unconfirmed')],
 'other_skill_then_success':[('other',1),('stats',{11:130}),('alarm',1)]}
scenarios=[]
for name,steps in cases.items():
 m=OwnerPetPositive('owner-positive-1',target,0,mp=180,max_mp=200,skill=7,level=5)
 def public():return dict(m.public(),epoch=3,started_ms=123.5)
 rows=[public()]
 for seq,(kind,value) in enumerate(steps,1):
  if kind=='stats':m.observe_stats(value,seq)
  elif kind in ('alarm','other'):m.observe_alarm(dict(caster_kind=3,target_kind=0,target_id=22,skill=2 if kind=='other' else 7,raw_result=value),seq)
  else:m.finish(value)
  rows.append(public())
 scenarios.append(dict(name=name,rows=rows))
result=dict(synthetic=True,model_sha256=sha(ROOT/'gateway/owner_pet_positive_intent.py'),profiles=[PROFILE,SHIELD_PROFILE],scenarios=scenarios)
(ROOT/'var/t1506/model-public.json').write_text(json.dumps(result,indent=2)+'\n')
# Reuse current test's fake DOM/live setup only, without discovering prior suites.
s=(ROOT/'tests/js/test_owner_pet_positive_ui.js').read_text().split("test('three active slots",1)[0]
s+='''\ntest('T1506 real production7 public trajectories integrate with current UI',async()=>{
 const data=JSON.parse(fs.readFileSync('var/t1506/model-public.json','utf8'));let observed=0;
 for(const scenario of data.scenarios){const s=state();s.owner_pet_positive_capabilities=data.profiles;s.world.skills.push({skill:7,level:5,allocated_sp:50});
  const x=setup(s);x.node('skill').value='7';x.node('skill').onchange();assert(x.ui.select());const p=x.ui.confirm(),r=x.calls[0];assert.deepEqual(r.body.expected,{skill:7,level:5,mp:180});
  for(const op of scenario.rows){assert(x.UI.validOperation(op),scenario.name);x.event(op);assert.deepEqual(copy(x.ui.operation),op,scenario.name);observed++}
  r.resolve(scenario.rows.at(-1));await p;assert.equal(x.calls.length,1);assert.equal(x.ui.operation.effect_observed,false);
 }
 console.log('Synthetic production trajectories='+data.scenarios.length+', public observations='+observed);
});\n'''
(ROOT/'var/t1506/model-ui.js').write_text(s)
print('Generated',len(scenarios),'current production7 synthetic trajectories')
