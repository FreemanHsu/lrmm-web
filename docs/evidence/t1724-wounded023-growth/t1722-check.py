"""Read-only original health-policy evidence, not full actual944 acceptance."""
from pathlib import Path
from copy import deepcopy
import ast,hashlib,json,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
import fireball_growth_assets as ga
from fireball_prerequisite_growth import current_events
r=json.loads((R/'var/t1718-growth01/report.json').read_text());es=json.loads((R/'var/t1718-growth01/growth-safe-events.json').read_text())
s=next(v['state']for v in reversed(r['steps'])if v.get('state',{}).get('world'));initial=next(v['state']for v in r['steps']if v['step']=='growth_cycle_0_fresh_candidate_unvalidated')
ref=ga.g.growth_reference(initial);actual=ga.g.growth_health(ref,s,es);assert actual is None
p=s['world']['pets']['1:1'];owner=s['world']['player'];active=[e['pets']['0:0']for e in es if e['type']=='owner_pets'and e['id']>initial['last_event_id']and '0:0'in e['pets']]
results=[]
def gate(name,values,expected):
 state=deepcopy(s);rows=[]
 for i,hp in enumerate(values):
  target=deepcopy(p);target['storage']=0;target['slot']=0;target['hp']=target['stats'][10]=hp
  if hp==0:target['variant']=1
  rows.append(dict(type='owner_pets',epoch=s['epoch'],id=initial['last_event_id']+i+1,bridge_ms=initial['bridge_ms']+i+1,pets={'0:0':target}))
 state['last_event_id']=rows[-1]['id'];state['bridge_ms']=rows[-1]['bridge_ms']+1
 value=ga.g.growth_health(ref,state,rows);assert value==expected,(name,value)
 results.append(dict(name=name,synthetic_health_predicate_only=True,hp_history=values,result=value))
gate('above_half_177',[177],None)
gate('exact_half_91_then_restored',[91,182],'pet_half_health_or_death_stop')
gate('above_half_92',[92],None)
gate('death_then_restored',[0,182],'pet_half_health_or_death_stop')
# Actual inventory support intersection, from closed literal item enumerations.
tree=ast.parse((R/'gateway/pet_stat_consumables.py').read_text());supported=set()
for n in tree.body:
 if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id in ('ITEMS','DELAYED_ITEMS')for t in n.targets):supported.update(ast.literal_eval(n.value))
inventory=s['world']['inventory']['pocket'];intersection=[deepcopy(v)for v in inventory.values()if v['item']in supported];assert not intersection
out=dict(scope='Original helper policy only; not independent full raw/asset audit',original_status=r['status'],epoch=s['epoch'],step=next(v['step']for v in reversed(r['steps'])if v.get('state',{}).get('world')),growth_batch=r['growth_batch'],owner={k:owner[k]for k in('level','hp','max_hp','experience','gold')},sp=s['world']['skill_points'],pet={k:p[k]for k in('resource','variant','level','hp','max_hp','experience')},pet_mp=p['stats'][11],pet_max_mp=p['stats'][13],actual_active_hp_min=min(v['hp']for v in active),original_health_result=actual,policy_cases=results,inventory_pet_consumables=intersection,skills=s['world']['skills'],revive_scroll_count=sum(v['count']for v in inventory.values()if v['item']==8115),current_target_variant=p['variant'],actual_inputs_modified=False)
Path('var/t1722/facts.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(dict(original_health_result=actual,minimum_observed_active_hp=out['actual_active_hp_min'],policy_cases=len(results),current_pet_consumables=0)))
