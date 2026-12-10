"""Actual888 pure replay and narrow compatibility; no wrapper import/actual entry."""
from pathlib import Path
from copy import deepcopy
import ast,hashlib,importlib.util,json,sys
R=Path(__file__).resolve().parents[2];D=R/'var/t1513';sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
p=module('t1513_reference','var/t1513/predecessor.py');a=module('t1513_assets','var/t1513/completed_assets.py');ref=p.load_reference();checks=[]
assert ref['constructor']['previous']['epoch']==888 and ref['tail']['raw']==[] and ref['tail']['owner']['stats'][11]==887
assert len(ref['constructor']['previous_rows'])==75 and ref['constructor']['receipt']['skill']==7 and ref['constructor']['receipt']['level']==5
checks.append('real pinned75RX/603source archive SHA binding, all actual snapshots and7/5 double proof replay; complete888MP887/empty tail')
assert a.compare is a.base.compare
for name in ('bridge','recover','observe','tail_proof','_http'):
 assert getattr(a.CompletedOwnerPetAssets,name)is getattr(a.base.CompletedOwnerPetAssets,name)
checks.append('compare/bridge/recover/zero-business HTTP/observe/tail methods identical inherited functions')
obj=a.CompletedOwnerPetAssets(**ref['constructor']);fresh=next(v['state']for v in ref['report']['steps']if v['step']=='fresh_complete')
obj._adopt(fresh,ref['constructor']['previous_rows'],ref['report']['clock_start'])
assert obj.guard.profile['skill']==7 and obj.guard.profile['level']==5 and obj.guard.cast is None
obj._http(ref['report']['requests'][:2])
try:obj._http(ref['report']['requests'][:3])
except AssertionError:pass
else:raise AssertionError('Cast accepted by zero-business HTTP')
checks.append('public7/5 guard actual fresh constructor; zero-business auth accepts and historicalcast POST rejects')
wrong=deepcopy(ref['constructor']);wrong['receipt']['skill']=2;wrong['receipt']['level']=7
try:a.CompletedOwnerPetAssets(**wrong)
except AssertionError:pass
else:raise AssertionError('Old2 receipt accepted')
s=deepcopy(ref['constructor']['previous']);s['world']['skill_operation']=dict(ref['constructor']['receipt'],prior_session=True)
a.base._history(s,ref['constructor']['receipt']);s['world']['skill_operation']=None;a.base._history(s,ref['constructor']['receipt'])
s['world']['skill_operation']=dict(wrong['receipt'],prior_session=True)
try:a.base._history(s,ref['constructor']['receipt'])
except AssertionError:pass
else:raise AssertionError('Old2 history accepted')
checks.append('new7 history exact prior-or-None; old2 history/constructor rejects')
source=(D/'completed_wrapper.py').read_text();tree=ast.parse(source);compile(tree,'candidate','exec')
old=ast.parse((R/'var/t1489/completed_wrapper.py').read_text())
method=lambda tree,name:next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name==name)
for name in ('state','snapshot','prewrite'):
 assert ast.dump(method(tree,name),include_attributes=False)==ast.dump(method(old,name),include_attributes=False)
checks.append('AST original actual-close/pre66 observation/resync ordering/prewrite unchanged; flow only adds explicit debt flags')
assert "SELF='var/t1516_completed.py'"in source and 'max_seconds=180'in source and 'max_cast=0'in source and 'max_resync=1'in source
assert 'var/t1512/audit.json'in source and 'opaque_evidence_sha256'in source
assert "execution_pins=tuple(p for p in pins if not p.endswith('.tar.gz'))"in source
assert "all(sha(ROOT/p)==h for p,h in opaque.items())"in source
checks.append('AST T1516 paths/future1512 requiredpin, unchanged180s/cast0/resync1; opaque tar hashes checked outside packed source closure')
# New66 mismatch stays literally unchanged in the inherited pure comparator.
compare_source=ast.get_source_segment((R/'var/t1482/completed_assets.py').read_text(),method(ast.parse((R/'var/t1482/completed_assets.py').read_text()),'compare'))
assert "require(equal(owner66,expected),'New66 owner differs from proven old tail; no guessed MP reset/regeneration')"in compare_source
checks.append('original exact owner new66 vs real887 tail gate retained, no50/22MP mask')
actual_tools=sorted({str(Path(m.__file__).resolve().relative_to(R))for m in list(sys.modules.values())if getattr(m,'__file__',None)and str(Path(m.__file__).resolve()).startswith(str(R/'tools')+'/')})
assert set(actual_tools)<=set(p.IMPORTED_TOOLS)and len(p.IMPORTED_TOOLS)==7
assert 'tuple(reference.IMPORTED_TOOLS)'in source and "['git','show','HEAD:'+path]"in source
checks.append('seven identified transitive tools explicitly frozen/current Git-equal; no additional tool imports in actual pure replay')
result=dict(actual_pure_replay_tools=actual_tools,status='bounded_pure_candidate_checks_passed',checks=checks,count=len(checks),actual_reference_epoch=888,actual_tail_count=0,owner_tail_mp=887,
 independent1512_binding_verified=True,independent1512_reaudited=False,new_fresh_or_recovery_verified=False,wrapper_imported=False,network_or_live_called=False)
(D/'checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
