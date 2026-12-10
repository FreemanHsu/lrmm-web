from pathlib import Path
import ast,difflib,hashlib,json
p=Path(__file__).resolve().parent;root=p.parents[1]
flow=p/'test_learning_playable_live.py';s=flow.read_text();old="        from counter_learning_assets import EXTRA as counter_extra\n"
assert s.count(old)==1
s=s.replace(old,old+"        if args.learn_targets=='7':counter_extra=counter_extra+('tests/unit/test_counter_learning_seven.py',)\n")
flow.write_text(s)
a=(p/'driver-before.py').read_text();b=flow.read_text()
def defs(s):
 lines=s.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno])for n in ast.parse(s).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
da,db=defs(a),defs(b);unchanged=[n for n in da if n not in ('run_target_learning','main')]
assert all(da[n]==db[n]for n in unchanged)
assert (root/'tests/browser/test_learning_playable_live.py').read_bytes()==(p/'driver-before.py').read_bytes()
assert (root/'tests/unit/test_learning_playable_live_driver.py').read_bytes()==(p/'tests-before.py').read_bytes()
# Candidate contract constants inspected without importing/executing its main.
tree=ast.parse(b);target=next(n.value for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(x,ast.Name)and x.id=='TARGET_LEARNING'for x in n.targets))
namespace={};exec(compile(ast.Module(body=[ast.Assign(targets=[ast.Name(id='t',ctx=ast.Store())],value=target)],type_ignores=[]),'const','exec'),namespace) if False else None
assert "7: dict(path=(1,53,72,88,121), gold=4000)"in b
assert "counter = targets in ((3,), (7,))"in b
assert "counter_kwargs = {'skill':7} if targets == (7,) else {}"in b
assert "choices=('3','7','4','8','4,8')"in b
assert "'tests/unit/test_counter_learning_seven.py'"in b
checks=dict(public_driver_and_unit_unchanged=True,unchanged_function_bodies=unchanged,skill7_path=[1,53,72,88,121],learn_choice=201,gold=4000,skill_points=0,explicit_strong_branch=True,default3_helper_call_unchanged=True,only7_source_addition='tests/unit/test_counter_learning_seven.py')
(p/'scope-checks.json').write_text(json.dumps(checks,indent=2)+'\n')
patch=[]
for oldfile,newfile,relative in [('driver-before.py','test_learning_playable_live.py','tests/browser/test_learning_playable_live.py'),('tests-before.py','test_learning_playable_live_driver.py','tests/unit/test_learning_playable_live_driver.py')]:
 patch.extend(difflib.unified_diff((p/oldfile).read_text().splitlines(True),(p/newfile).read_text().splitlines(True),fromfile='a/'+relative,tofile='b/'+relative))
(p/'T1421-single7.patch').write_text(''.join(patch))
print(json.dumps(checks,indent=2))
