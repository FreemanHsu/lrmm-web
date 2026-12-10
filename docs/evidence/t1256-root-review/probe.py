"""AST-isolated cross_fresh only; mocks cross mapping/clock, never imports runner mains."""
import ast,copy,hashlib,json,sys
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from pet_summon_session import strict_equal
def require(ok,why):
 if not ok:raise AssertionError(why)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def functions(path,names):
 tree=ast.parse(path.read_text());return ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names],type_ignores=[])
jsonenv={};exec(compile(functions(ROOT/'var/t1201_root_runner01.py',{'json_equal'}),'json_equal-only','exec'),{'json':json},jsonenv)
json_equal=jsonenv['json_equal']
source=(OUT/'runner-original.py').read_text();tree=ast.parse(source)
pins=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PINS' for t in n.targets))
env=dict(ROOT=ROOT,PINS=pins,CONFIG='docs/evidence/t1243-current-configuration01/t1243-current-configuration01.json',sha=sha,read=read,require=require,deepcopy=copy.deepcopy,json=json,strict_equal=strict_equal,json_equal=json_equal)
exec(compile(functions(OUT/'runner-original.py',{'predecessor'}),'predecessor-only','exec'),env)
report,audit=env['predecessor']()
def unique(r,n):
 rows=[v['state'] for v in r['steps'] if v['step']==n];assert len(rows)==1;return rows[0]
last=unique(report,'root_failed_current')
cross=SimpleNamespace(unique=unique,raw_anchor=lambda *a:0,compare_fresh=lambda *a,**k:{'isolated_cross_comparison_mocked':True},clock=lambda:None)
env.update(CROSS='mocked-cross',module=lambda *a:cross)
code=functions(OUT/'runner-original.py',{'cross_fresh'});exec(compile(code,'original-cross-only','exec'),env)
state=copy.deepcopy(last);state['world']['player']['stats'][10]=37873;state['world']['player']['hp']=37873
checks=[]
try:env['cross_fresh'](state,None)
except AssertionError as e:
 assert str(e)=='Pinned actual BD close tail changed';checks.append('original rejects exact actual tail float before vital floor: reproduced blocker')
else:raise AssertionError('Original expected blocker missing')
# One exact candidate change in memory only, never write shared runner.
candidate=source.replace("strict_equal(audit['close_tail'],dict(raw=tail", "json_equal(audit['close_tail'],dict(raw=tail")
assert candidate!=source
tree2=ast.parse(candidate);selected=ast.Module(body=[n for n in tree2.body if isinstance(n,ast.FunctionDef) and n.name=='cross_fresh'],type_ignores=[])
exec(compile(selected,'candidate-cross-only','exec'),env)
current=functions(ROOT/'var/t1255_root_runner.py',{'cross_fresh'})
assert ast.dump(current,include_attributes=False)==ast.dump(selected,include_attributes=False)
exec(compile(current,'current-cross-only','exec'),env)
result=env['cross_fresh'](state,None);assert result['actual_tail_vital_floor']=={'hp':37873,'mp':915}
checks.append('one comparator candidate accepts actual tail37873/MP915; no fullsnapshot invented')
low=copy.deepcopy(state);low['world']['player']['stats'][10]=37840;low['world']['player']['hp']=37840
assert last['world']['player']['hp']==37807<37840<37873
try:env['cross_fresh'](low,None)
except AssertionError as e:
 assert str(e)=='Fresh owner vital below actual last raw tail';checks.append('37840 > old snapshot37807 but < tail37873 rejected')
else:raise AssertionError('Tail rollback passed')
checks.append('all11 predecessor pins + released3 leases and exact failed/audit/save/config conditions passed')
def nested(path,name):
 return next(n for n in ast.walk(ast.parse(path.read_text())) if isinstance(n,ast.FunctionDef) and n.name==name)
for name in ('state','close','anchor'):
 assert ast.dump(nested(ROOT/'var/t1227_root_runner.py',name),include_attributes=False)==ast.dump(nested(ROOT/'var/t1255_root_runner.py',name),include_attributes=False)
checks.append('current corrected cross_fresh is exact one-comparator change; anchor/state/close AST unchanged from accepted1227')
(OUT/'probe.json').write_text(json.dumps(dict(checks=checks,comparison_scope='cross.compare_fresh/raw_anchor/clock mocked only; actual predecessor pins, raw BD, audit equality and floor real',tail_floor=result['actual_tail_vital_floor'],original_runner_sha256=sha(OUT/'runner-original.py')),ensure_ascii=False,indent=2)+'\n')
for c in checks:print('PASS',c)
