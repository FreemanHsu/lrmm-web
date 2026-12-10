"""Pure combination counterexample; no driver run, DOM, network or write."""
from pathlib import Path
import importlib.util,json,sys
sys.dont_write_bytecode=True
P=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('t1504_checks',P/'check.py');f=importlib.util.module_from_spec(s);sys.modules[s.name]=f;s.loader.exec_module(f)
out=[]
for skill,level,guard_skill,guard_level in ((7,5,2,7),(2,7,7,5)):
 state,rows,requests=f.fresh(7)
 guard=f.a.OwnerPetPositiveAssets(state,rows,skill=guard_skill,level=guard_level)
 selected=f.public.owner_pet_positive_target(state,skill=skill,level=level)
 initial=guard.observe(state,rows,requests=requests)
 after,more,body=f.cast(state,rows,skill=skill,level=level)
 direct=f.public.owner_pet_positive_proof(state,after,body,more,skill=skill,level=level)
 try:guard.cast_proof(state,after,body,more)
 except AssertionError as e:failure=str(e)
 else:raise AssertionError('Expected late independent-profile rejection')
 out.append(dict(driver=[skill,level],guard=[guard_skill,guard_level],fresh_asset_gate_passed=initial['full_assets_verified'],driver_target_passed=True,synthetic_driver_cast_proof=direct['receipt']['status'],independent_proof_rejected_after_result=failure,actual_send=False))
(P/'profile-mismatch.json').write_text(json.dumps(dict(synthetic=True,actual_game_server=False,cases=out),indent=2)+'\n');print(json.dumps(out,indent=2))
