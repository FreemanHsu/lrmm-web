"""T1439 exact extracted AST methods; no wrapper import, socket or live code."""
import ast,hashlib,json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1439';P=ROOT/'var/t1433_single7.py'
text=P.read_text();tree=ast.parse(text)
cls=next(n for n in ast.walk(tree)if isinstance(n,ast.ClassDef)and n.name=='SingleSevenOwned')
def require(v,message):
    if not v:raise AssertionError(message)
def extract(name,base):
    n=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name==name)
    env=dict(AuthBase=base,deepcopy=deepcopy,require=require,prior_fresh=lambda s:dict(verified=True),SingleSevenAssets=lambda s,r:object())
    exec(compile(ast.Module(body=[n],type_ignores=[]),str(P),'exec'),env)
    return env[name]
checks=[]
class Boundary:
    @staticmethod
    def snapshot(x,label,state):x.events.append(('snapshot',label,deepcopy(state)));return state
    @staticmethod
    def npc300_boundary(x,stage,before,after):x.events.append(('authenticated',stage))
class Fake:
    def __init__(self):
        self.events=[];self.assets=None;self.report={};self.cast_receipt={'confirmed':True};self.recovery={'before':{'epoch':1}}
    def anchor(self,s):self.events.append(('anchor',s['epoch']))
    def rows(self):return []
    def asset_gate(self,s,label):raise AssertionError('synthetic asset rejection')
for label in ('fresh_entry','recovered'):
    x=Fake();state={'epoch':2,'unique_marker':'exact-input'}
    try:extract('snapshot',Boundary)(x,label,state)
    except AssertionError as e:assert str(e)=='synthetic asset rejection'
    else:raise AssertionError('probe must stop at synthetic assets')
    assert x.events[0]==('snapshot',label+'_candidate_unvalidated',state)
    assert x.events[1][0]=='authenticated' and x.events[2][0]=='anchor'
    checks.append(dict(case=label+'_candidate_survives',events=x.events,passed=True))
# Original omission is represented as exact reverse two-line diff, not an
# alleged historical whole-file SHA (the earlier version wasn't saved).
original=deepcopy(tree)
oldcls=next(n for n in ast.walk(original)if isinstance(n,ast.ClassDef)and n.name=='SingleSevenOwned')
method=next(n for n in oldcls.body if isinstance(n,ast.FunctionDef)and n.name=='snapshot')
removed=[]
for n in ast.walk(method):
    if isinstance(n,ast.If)and isinstance(n.test,ast.Compare) and isinstance(n.test.comparators[0],ast.Constant) and n.test.comparators[0].value in ('fresh_entry','recovered'):
        first=n.body[0]
        assert 'candidate_unvalidated' in ast.unparse(first);removed.append(ast.unparse(first));del n.body[0]
assert len(removed)==2
for label in ('fresh_entry','recovered'):
    env=dict(AuthBase=Boundary,deepcopy=deepcopy,require=require,prior_fresh=lambda s:{},SingleSevenAssets=lambda s,r:object())
    exec(compile(ast.Module(body=[method],type_ignores=[]),'reconstructed-original-two-line-omission','exec'),env)
    x=Fake()
    try:env['snapshot'](x,label,{'epoch':2})
    except AssertionError:pass
    assert not any(e[0]=='snapshot'for e in x.events)
    checks.append(dict(case=label+'_original_omission_reproduced',passed=True,source='explicit reconstructed AST minus the two added calls'))
# Actual outer guard restores its two dispatch anchors before continuation;
# entering continue_ retains them conservatively even when transport raises.
class BaseGuard:
    @staticmethod
    def guard(x,route):
        x.allocate_before={'candidate':1};x.cast_before={'candidate':2}
        if x.mode=='abort':return route.abort()
        return route.continue_()
class Route:
    request=SimpleNamespace(method='POST')
    def abort(self):return 'aborted'
    def continue_(self):raise RuntimeError('synthetic transport uncertainty')
for mode in ('abort','continued'):
    x=SimpleNamespace(allocate_before=None,cast_before=None,mode=mode)
    try:extract('guard',BaseGuard)(x,Route())
    except RuntimeError:assert mode=='continued'
    assert (x.allocate_before is None)==(mode=='abort')
    assert (x.cast_before is None)==(mode=='abort')
    checks.append(dict(case='dispatch_anchor_'+mode,passed=True))
# Freeze exact reads and check syntax only, without import/runtime execution.
files=['var/t1433_single7.py','var/t1422_learning.py','var/t1060_root_runner.py','tests/browser/live_owned_session.py','tests/browser/single7_assets.py','tests/browser/test_self_effect_family_live.py','docs/tasks/T1433-single7-allocation-self-cast.md']
sources={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in files}
assert hashlib.sha256(P.read_bytes()).hexdigest()==hashlib.sha256(text.encode()).hexdigest()
result=dict(status='finite_ast_review_passed',actual_game_action=False,checks=checks,sources=sources,limitations=['Root module never imported/executed','Boundary/auth/assets mocked only to inspect snapshot control order; not authentication or asset acceptance proof','Prior original whole-file SHA unavailable; only exact reverse-two-line AST counterexample','Pins/offline reference not yet created; their eventual values require root freeze'])
(OUT/'checks.json').write_text(json.dumps(result,indent=2)+'\n');(OUT/'root-reviewed.py').write_text(text)
print(json.dumps(dict(status=result['status'],cases=len(checks),root_sha256=sources['var/t1433_single7.py'])))
