"""Finite offline classifier tests, no actual862/864/native execution."""
import hashlib,importlib.util,json,sys
from pathlib import Path
from copy import deepcopy
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
# Reuse the already-reviewed synthetic setup only; do not run/write its results.
setup=(HERE/'check_synthetic.py').read_text().split('r=analyze(rows,plan);assert')[0]
ns={};exec(compile(setup,str(HERE/'check_synthetic.py'),'exec'),ns)
rows,base=ns['rows'],ns['plan']
spec=importlib.util.spec_from_file_location('budget_analyzer',HERE/'analyze-budget.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
def source(plan,slot,*,storage=1,budget=3,current=3):
    row=plan['w1_pets'][str(slot)];b=bytearray.fromhex(row['origin']['record_hex']);b[0]=storage;b[1]=slot if storage==0 else slot+5;b[61]=budget
    row['origin'].update(record_hex=b.hex(),raw_hash=hashlib.sha256(b).hexdigest(),storage=storage,slot=b[1]);row['budget']=current
p=deepcopy(base)
for slot in range(3):source(p,slot)
try:ns['analyze'](rows,p)
except ValueError:pass
else:raise AssertionError('Original strict comparator should reject known transition')
r=module.analyze(rows,p);assert len(r['budget_evidence'])==6 and r['gate_slots']==[1]
assert all(v['offset']==61 and v['w1_current_budget']==3 and v['native_budget']==0 for v in r['budget_evidence'])
cases=[('2_to_0',dict(budget=2,current=2)),('active_origin3_to_0',dict(storage=0)),('current0_origin3',dict(current=0))]
for name,kwargs in cases:
    q=deepcopy(p);source(q,1,**kwargs)
    try:module.analyze(rows,q)
    except ValueError:pass
    else:raise AssertionError(name)
q=deepcopy(base)
for slot in range(3):source(q,slot,storage=0,budget=0,current=0)
assert module.analyze(rows,q)['budget_evidence']==[]
bad=deepcopy(rows)
for e in bad:
    if e.get('type')=='vitals' and e.get('opcode')==0x67:
        b=bytearray.fromhex(e['data']);b[62]=1;e['data']=b.hex();break
try:module.analyze(bad,p)
except ValueError:pass
else:raise AssertionError('3_to_1')
q=deepcopy(p);q['w1_pets']['1']['name']='wrong'
try:module.analyze(rows,q)
except ValueError:pass
else:raise AssertionError('full_identity_mismatch')
assert hashlib.sha256((HERE/'analyze.py').read_bytes()).hexdigest()=='e301f0a4769bcc2ac94a6c8ed01222b2a51d0665ce2cf9fd6745607b382ad099'
(HERE/'budget-checks.json').write_text(json.dumps(dict(synthetic=True,checks=8,original_strict_reproduced=True,classification=r['budget_evidence'],original_unchanged=True,actual_native_sample=False),indent=2)+'\n')
print('PASS 8: original failure reproduced; only complete pocket-origin3/current3 to nativeactive0 accepted; active-origin0 strict; 2to0/active-origin3/current0/3to1/identity mismatch reject')
