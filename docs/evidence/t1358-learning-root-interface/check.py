"""T1358 source-only interface checks. No imports of execution/auth scripts."""
import ast,hashlib,json
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1358'
FILES=['var/t1060_root_runner.py','var/t1337_root_runner.py','tests/browser/test_learning_playable_live.py','tests/browser/live_owned_session.py','tests/browser/test_quest2_return_submit_live.py','docs/evidence/t1033-subset-actual03/execution-script.py','docs/evidence/t1039-loading01/execution-script.py']
FILES += [str(p.relative_to(ROOT)) for p in (ROOT/'docs/tasks').glob('T1356*')]
sources={p:(ROOT/p).read_bytes() for p in FILES};sha=lambda b:hashlib.sha256(b).hexdigest()
flow=sources[FILES[2]].decode();tree=ast.parse(flow)
target=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='run_target_learning')
s=ast.get_source_segment(flow,target)
assert s.index("x.snapshot('learning_result_'") < s.index("require(op['status']=='confirmed'") < s.index("x.report.setdefault('learning_receipts'")
base=sources[FILES[0]].decode();refined=sources[FILES[1]].decode()
assert "((283,1),(283,2),(300,1),(300,12))" in base
assert "counts[path]+self.prior_route_moves<140" in base and "counts[path]<2" in base
assert "if self.recovery is not None and not self.recovery.get('latest_proof',{}).get('accepted')" in refined
assert "super().npc300_boundary('fresh',None,after);self.anchor(after)" in refined
assert "super().npc300_boundary('post_resync',before,after);self.anchor(after)" in refined
positions={}
for path,data in sources.items():
 if not path.endswith('.py'):continue
 t=ast.parse(data)
 positions[path]={n.name:n.lineno for n in ast.walk(t) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in ('make_session','prewrite','guard','snapshot','close','state','npc300_boundary','refined_attack_boundary','run_target_learning','auth_progress','auth_boundary','root_auth_rows')}
result={'scope':'read-only AST/text; no execution-script imports or actions','confirmed':{'learning_result_snapshot_precedes_flow_validation_and_receipt_append':True,'base_business_is_npc300_specific':True,'base_move_cap':140,'base_resync_cap':2,'refined_auth_then_anchor_pattern':True,'learning3_implementation_not_yet_claimed':True},'locations':positions,'sources':{p:sha(b) for p,b in sources.items()},'read_end_sha256':{p:sha((ROOT/p).read_bytes()) for p in FILES}}
(OUT/'source-review.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result['confirmed']))
