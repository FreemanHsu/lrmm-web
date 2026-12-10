"""Pure prior_reference binding test; in-memory candidate pins, no pins file created."""
from pathlib import Path
from copy import deepcopy
import ast,hashlib,json
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
files=['var/t1477-cast01/report.json','var/t1477-cast01/packets.ndjson','var/t1477-cast01/root-audit.json','var/t1477-lease01.json','var/t1481/audit.json','var/t1477-cast01/execution-sources.tar.gz']
pins={p:hashlib.sha256((R/p).read_bytes()).hexdigest()for p in files};marker=object()
def require(v,m):
 if not v:raise AssertionError(m)
def run(path,values,wrong=False):
 def read(p):
  if p is marker:return deepcopy(values)
  d=json.loads(p.read_text())
  if wrong and p==R/'var/t1481/audit.json':d['report_sha256']='0'*64
  return d
 env=dict(ROOT=R,PINS=marker,read=read,sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest(),require=require)
 fn=next(n for n in ast.parse((R/path).read_text()).body if isinstance(n,ast.FunctionDef)and n.name=='prior_reference')
 exec(compile(ast.Module(body=[fn],type_ignores=[]),path,'exec'),env);return env['prior_reference']()
old='var/t1484-before-pins-binding.py';new='var/t1484_completed.py'
assert run(old,{},wrong=True)['terminal_state']['epoch']==881
results=[dict(case='original_empty_pins_and_wrong_independent_report_hash',accepted=True,defect=True)]
assert run(new,pins)['terminal_state']['epoch']==881
results.append(dict(case='new_exact_six_in_memory_pins_actual880',accepted=True))
for name,v,w in [('empty',{},False),('missing_tar',{k:h for k,h in pins.items()if not k.endswith('.gz')},False),('wrong_independent_report',pins,True),('wrong_pin',dict(pins,**{'var/t1481/audit.json':'0'*64}),False)]:
 try:run(new,v,w)
 except AssertionError:results.append(dict(case=name,rejected=True))
 else:raise AssertionError(name)
(O/'pins-probe.json').write_text(json.dumps(dict(scope='pure binding function only; prospective pins are in memory, not actual authorization files',results=results),indent=2)+'\n');print(json.dumps(results,indent=2))
