"""Synthetic future after accepted950; no future actual state/operation claim."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from collections import Counter
import ast,datetime as dt,importlib.util,sys,json
sys.dont_write_bytecode=True
R=Path.cwd();D=R/'var/t1738';OUT=Path(__file__).parent;sys.path.insert(0,str(D));import reentry_assets as m;import entry_after_fresh as cont
ref=m.load_reference()
env=dict(m=m,ref=ref,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,Counter=Counter,dt=dt)
tree=ast.parse((R/'var/t1735/check.py').read_text());nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('rebuild','future','mutate_pet')]
exec(compile(ast.Module(body=nodes,type_ignores=[]),'existing synthetic fixture definitions only','exec'),env)
s,rows,kw=env['future']();proof=m.compare_fresh(s,rows,**kw)
assert proof['prior_epoch']==950 and proof['entry_proof']['initial_pets']['0:0']['stats'][10:12]==[77,19]
results=[dict(name='future_new67_strict77_19',status='synthetic_accepted')]
# Reuse old75/17 followed by natural deltas is forbidden for the NEXT saved-entry comparison.
bad=deepcopy(s);rr=deepcopy(rows);env['mutate_pet'](bad,rr,82,75,2);env['mutate_pet'](bad,rr,84,17,2)
rr.extend([dict(epoch=s['epoch'],received_ms=s['bridge_ms']-2,data='bd000a4d00'),dict(epoch=s['epoch'],received_ms=s['bridge_ms']-1,data='bd000b1300')]);env['rebuild'](bad,rr)
try:m.compare_fresh(bad,rr,**kw)
except AssertionError as e:results.append(dict(name='future_raw75_17_thenBD77_19_refused',status='rejected',reason=str(e)))
else:raise AssertionError('Old saved75/17 accepted as next77/19')
# Correct future raw77/19 plus actual-pattern natural HP79: complete snapshot stays untrimmed.
natural=deepcopy(s);nr=deepcopy(rows);nr.append(dict(epoch=s['epoch'],received_ms=s['bridge_ms']-1,data='bd000a4f00'));env['rebuild'](natural,nr)
p=m.compare_fresh(natural,nr,**kw);assert p['entry_proof']['initial_pets']['0:0']['stats'][10]==77 and natural['world']['pets']['0:0']['hp']==79
later=deepcopy(natural);lr=deepcopy(nr);later['bridge_ms']+=10;later['last_event_id']+=1;lr.append(dict(epoch=s['epoch'],received_ms=later['bridge_ms']-1,data='bd000a5100'));env['rebuild'](later,lr)
after=cont.entry_after_fresh(natural,nr,later,lr);assert after['initial_active_stats'][10]==79 and after['current_active_stats'][10]==81
results.append(dict(name='future_initial77_to_current79_then_continuation81',status='synthetic_accepted'))
(OUT/'future-checks.json').write_text(json.dumps(dict(actual_future=False,root950_release_pinned=True,cases=results),indent=2)+'\n')
(OUT/'future-synthetic-proof.json').write_text(json.dumps(dict(strict=proof,natural_entry=p,continuation=after),indent=2)+'\n')
print('PASS',len(results),'finite future synthetic cases; no actual future entry')
