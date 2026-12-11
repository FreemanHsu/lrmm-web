from pathlib import Path
from copy import deepcopy
import ast,hashlib,importlib.util,json,sys
R=Path.cwd();sys.dont_write_bytecode=True
sp=importlib.util.spec_from_file_location('root_candidate',R/'var/t1782/growth_root.py');r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r);r.reference=r.module('fixed991',r.REFERENCE)
ref=r.reference.load_reference();prior=r.reference.fixed('var/t1780-growth01/report.json')['terminal_state'];r.predecessor_offline(prior)
for key,value in (('epoch',990),('pending',{}),('ready',True)):
 bad=deepcopy(prior);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Incorrect predecessor accepted')
a=ast.parse((R/'var/t1780/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text().replace('T1782','T1780').replace('t1782_original_auth','t1780_original_auth'))
fn=lambda tree,name:next(n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name==name)
unchanged=['sources','attest','safe_events','safe_failure','CurrentActiveEntry','main','aligned_fresh','run_growth','build_session']
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
old=fn(a,'growth_hooks');new=deepcopy(fn(b,'growth_hooks'));oldwait=next(n for n in old.body if isinstance(n,ast.FunctionDef)and n.name=='wait_idle');newwait=next(n for n in new.body if isinstance(n,ast.FunctionDef)and n.name=='wait_idle')
expected=ast.unparse(oldwait).replace("start = cross.clock()['monotonic_ms']", "start = cross.clock()['monotonic_ms']\n    initial_vitals = None").replace("if local['idle'] is True:\n            return", "pet = s['world']['pets']['0:0']\n        vitals = pet['stats'][10:12]\n        if initial_vitals is None:\n            initial_vitals = deepcopy(vitals)\n        fresh_vitals = vitals == pet['stats'][12:14] or vitals != initial_vitals\n        if local['idle'] is True and fresh_vitals:\n            return").replace('Local animation/route did not finish; no recall','Local idle/new naturalBD not observed within8seconds; no recall')
assert ast.dump(ast.parse(expected).body[0])==ast.dump(newwait)
new.body[new.body.index(newwait)]=oldwait;assert ast.dump(old)==ast.dump(new)
assert not r.ROOT_REVIEWED and r.BUDGET['max_seconds']==180 and r.BUDGET['max_recall']==1
extra,source=r.sources();result=dict(status='root_fixed991_save_and_normal_recall_with_fresh_BD_window_reviewed',previous_game_epoch=991,latest_offline_epoch=992,actual_future=False,source_count=len(source),opaque_count=1,unchanged_functions=unchanged,only_hook_change='Existing8s read-only idle also waits for fully proved new naturalBD unless full vitals',wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1782/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
