"""Evaluate only two actual admission expressions, with pure fixed clocks."""
from pathlib import Path
from types import SimpleNamespace
import ast,datetime as dt,json,hashlib
D=Path('var/t1745');source=(D/'root-reviewed-disabled.py').read_text();t=ast.parse(source)
run=next(n for n in t.body if isinstance(n,ast.FunctionDef)and n.name=='run_growth')
loop=next(n for n in run.body if isinstance(n,ast.For));stop=loop.body[0];assert isinstance(stop,ast.If)
build=next(n for n in t.body if isinstance(n,ast.FunctionDef)and n.name=='build_session')
klass=next(n for n in build.body if isinstance(n,ast.ClassDef));pre=next(n for n in klass.body if isinstance(n,ast.FunctionDef)and n.name=='prewrite')
gate=next(n for n in pre.body if isinstance(n,ast.If)and ast.unparse(n.test)=="kind == 'summon'")
allow=gate.body[0].value.args[0];assert isinstance(gate.body[0],ast.Expr)
fixed=dt.datetime(2026,12,11,tzinfo=dt.timezone.utc)
class ClockDate:
 @staticmethod
 def now(tz):return fixed
 fromisoformat=staticmethod(dt.datetime.fromisoformat)
results=[]
for elapsed,remaining,want in [(359999,240,True),(360000,240,False),(359999,239.999,False),(450000,300,False),(0,240.001,True)]:
 lease={'expires_at_utc':(fixed+dt.timedelta(seconds=remaining)).isoformat()};report={'clock_start':{'monotonic_ms':0}}
 env=dict(cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=elapsed)),dt=SimpleNamespace(datetime=ClockDate,timezone=dt.timezone),self=SimpleNamespace(report=report),x=SimpleNamespace(report=report),lease=lease,read=lambda p:lease,LEASE=None)
 a=eval(compile(ast.Expression(allow),'<actual prewrite admission>','eval'),env)
 b=eval(compile(ast.Expression(stop.test),'<actual loop admission>','eval'),env)
 assert a is want and b is not want
 results.append(dict(elapsed_ms=elapsed,lease_remaining=remaining,allows_summon=a,loop_stops=b))
assert 'dispatch'not in {n.id for n in ast.walk(gate)if isinstance(n,ast.Name)}
assert ast.unparse(loop.body[1]).startswith("x.report['growth_cycles'].append({})")
assert any(isinstance(n,ast.Assign)and any(isinstance(x,ast.Name)and x.id=='ROOT_REVIEWED'for x in n.targets)and isinstance(n.value,ast.Constant)and n.value.value is False for n in t.body)
result=dict(status='two_actual_admission_predicates_verified',synthetic_only=True,root_disabled_sha256=hashlib.sha256(source.encode()).hexdigest(),cases=results,same_gate_at_arm_and_dispatch=True,stop_before_empty_cycle_or_summon=True)
(D/'admission-checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
