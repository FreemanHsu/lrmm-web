import sys,importlib.util,json,copy,contextlib,io
from pathlib import Path
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('details','/private/tmp/t1068-review/recheck_details.py');d=importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):spec.loader.exec_module(d)
t=d.Recheck();t.setUp()
try:
 prepared,offline,report,audit,write=t.material();offline['latest']=[];report['ended_offline']=True
 ref=write();assert d.r.preparation_baseline(ref,offline)==prepared
 results=[dict(case='complete_offline',accepted=True)]
 for key,value in [('connected',True),('ready',True),('latest',[{}]),('phase','online'),('world',{}),('pending',{})]:
  saved=copy.deepcopy(offline[key]);offline[key]=value;ref=write()
  try:d.r.preparation_baseline(ref,offline);accepted=True
  except AssertionError:accepted=False
  results.append(dict(case=key,accepted=accepted));assert not accepted
  offline[key]=saved
 report['ended_offline']=False;ref=write()
 try:d.r.preparation_baseline(ref,offline);accepted=True
 except AssertionError:accepted=False
 results.append(dict(case='ended_offline',accepted=accepted));assert not accepted
 print(json.dumps(results,indent=2))
finally:t.tearDown()
