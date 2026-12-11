"""Single added UTC lease-margin statement only; no root wrapper import."""
import ast,datetime as real_dt,difflib,hashlib,json
from pathlib import Path
from types import SimpleNamespace
O=Path(__file__).resolve().parent;R=O.parents[1]
new=(R/'var/t1740/growth_root.py').read_text()
old=(O/'wrapper-first-read.py').read_text().replace("<1500000,'Whole recall-only300-second deadline'","<300000,'Whole recall-only300-second deadline'",1)
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(old.encode())=='d1bccfe06566a7ca5cabe985ac19b570a4a292f942b16531b5208f31f00b8353'
lines=new.splitlines(keepends=True);added=[s for s in lines if 'Recall needs at least150seconds remaining in actual root lease' in s]
assert len(added)==1 and new.replace(added[0],'',1)==old,'Only one new statement allowed'
t=ast.parse(new);gate=next(n for n in ast.walk(t)if isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and any(isinstance(a,ast.Constant)and a.value=='Recall needs at least150seconds remaining in actual root lease'for a in n.value.args))
code=compile(ast.Module(body=[gate],type_ignores=[]),'actual_UTC_gate_AST','exec')
now=real_dt.datetime(2026,12,11,tzinfo=real_dt.timezone.utc)
class Clock:
 @staticmethod
 def now(tz):assert tz==real_dt.timezone.utc;return now
 fromisoformat=real_dt.datetime.fromisoformat

def require(value,message):
 if not value:raise AssertionError(message)
cases=[]
for remaining,expected in [(149.999,False),(150,True),(150.001,True)]:
 lease={'expires_at_utc':(now+real_dt.timedelta(seconds=remaining)).isoformat()};accepted=True
 try:exec(code,dict(dt=SimpleNamespace(datetime=Clock,timezone=real_dt.timezone),lease=lease,require=require))
 except AssertionError:accepted=False
 assert accepted==expected
 cases.append(dict(remaining_seconds=remaining,accepted=accepted,expected=expected,synthetic=True))
assert any(isinstance(n,ast.Assign)and any(isinstance(x,ast.Name)and x.id=='ROOT_REVIEWED'for x in n.targets)and isinstance(n.value,ast.Constant)and n.value.value is False for n in t.body)
result=dict(single_statement_only=True,source_sha256=sha(new.encode()),old_reviewed_sha256=sha(old.encode()),still_disabled=True,cases=cases,wrapper_imported=False)
(O/'lease-margin-checks.json').write_text(json.dumps(result,indent=2)+'\n')
(O/'lease-margin.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='previous-reviewed',tofile='final-UTC-margin')))
print(json.dumps(result,indent=2))
