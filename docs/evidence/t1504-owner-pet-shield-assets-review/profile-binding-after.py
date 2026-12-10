"""Real run entry only, stop before any host/DOM: profile guard compatibility."""
from pathlib import Path
from types import SimpleNamespace
import hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
O=Path(__file__).resolve().parent;R=O.parents[1]
s=importlib.util.spec_from_file_location('t1504_check_after',O/'check.py');f=importlib.util.module_from_spec(s);sys.modules[s.name]=f;s.loader.exec_module(f)
class HostReached(Exception):pass
class UntouchedHost:
 def __getattribute__(self,k):raise HostReached('Entry profile accepted; stopped before host')
source=R/'tests/browser/test_self_effect_family_live.py';current=source.read_text()
added="    require(owner_pet_positive_equal(getattr(assets,'profile',None),profile)\n            or (skill==2 and level==7 and not hasattr(assets,'profile')),\n            'Selected skill must match the complete asset guard before any UI action')\n"
assert current.count(added)==1
old=current.replace(added,'');assert hashlib.sha256(old.encode()).hexdigest()=='42bccdaa82b4a61a49d30c8ed19421bd412212d726d1f618eedcdf3192f5f6ea'
(O/'driver-reviewed-before-profile-bind.py').write_text(old)
results=[]
for skill,level,guard_skill,guard_level in ((7,5,2,7),(2,7,7,5),(7,5,7,5),(2,7,2,7)):
 state,rows,_=f.fresh(7);guard=f.a.OwnerPetPositiveAssets(state,rows,skill=guard_skill,level=guard_level)
 try:f.public.run_owner_pet_positive(UntouchedHost(),None,assets=guard,skill=skill,level=level)
 except HostReached:result='matched_gate_accepted_stopped_before_host'
 except AssertionError as e:
  assert str(e)=='Selected skill must match the complete asset guard before any UI action';result='mismatch_rejected_before_host'
 assert (result.startswith('matched'))==((skill,level)==(guard_skill,guard_level))
 results.append(dict(driver=[skill,level],guard=[guard_skill,guard_level],result=result,DOM_actions=0,POSTs=0))
state,rows,_=f.fresh();oldguard=f.oldassets.OwnerPetPositiveAssets(state,rows)
for skill,level in ((2,7),(7,5)):
 try:f.public.run_owner_pet_positive(UntouchedHost(),None,assets=oldguard,skill=skill,level=level)
 except HostReached:result='legacy_default_accepted_stopped_before_host'
 except AssertionError as e:
  assert str(e)=='Selected skill must match the complete asset guard before any UI action';result='legacy_new7_rejected_before_host'
 assert result.startswith('legacy_default')==(skill==2)
 results.append(dict(driver=[skill,level],guard='original_T1475_without_profile',result=result,DOM_actions=0,POSTs=0))
sha=f.hashes();(O/'source-sha256-after.json').write_text(json.dumps(sha,indent=2)+'\n')
(O/'profile-binding-after.json').write_text(json.dumps(dict(checks=results,actual_game_server=False,source_sha256=sha),indent=2)+'\n');print(json.dumps(results,indent=2))
