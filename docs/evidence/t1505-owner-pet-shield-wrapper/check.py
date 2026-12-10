"""Bounded offline loader/AST probes. Never imports either root wrapper."""
from pathlib import Path
from copy import deepcopy
import ast, hashlib, importlib.util, json, sys
ROOT=Path(__file__).resolve().parents[2];sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
p=module('t1505_reference','var/t1505/predecessor.py')
bridge=module('t1505_unchanged_bridge','var/t1482/completed_assets.py')
checks=[]
ref=p.load_reference(ROOT,bridge)
assert len(ref['previous_rows'])==138 and ref['previous']['epoch']==885 and len(ref['actual_tail']['raw'])==3
assert ref['previous']['world']['pets']['0:1']['stats'][11]==679 and ref['actual_tail']['pets']['0:1']['stats'][11]==696
assert ref['previous']['world']['player']['stats'][11]==ref['actual_tail']['owner']['stats'][11]==915
checks.append('real pinned885 complete entry + threeBD tail independently replayed; original snapshot remains679, tail696')
read=lambda path:json.loads((ROOT/path).read_text())
original=[read(p.REPORT),[json.loads(v)for v in(ROOT/p.RAW).read_text().splitlines()],read(p.AUDIT),read(p.INDEPENDENT),read(p.RELEASE),read(p.OLD_RECEIPT)['owner_pet_positive_receipt']['receipt']]
def bad(label,edit):
 args=deepcopy(original);edit(args)
 try:p.validate_reference(*args,bridge)
 except (AssertionError,ValueError,KeyError):checks.append(label);return
 raise AssertionError('Accepted bad reference: '+label)
bad('reject missing actual lateBD',lambda a:a[1].pop())
bad('reject expanded884+885 online interval',lambda a:a[0]['recovery_close_boundary'].__setitem__('clock',deepcopy(a[0]['clock_start'])))
bad('reject wrong independent acceptance',lambda a:a[3].__setitem__('status','pending'))
bad('reject un-released predecessor',lambda a:a[4].__setitem__('status','active'))
bad('reject altered historical receipt/new ACK',lambda a:a[5].__setitem__('skill',7))
def edit_snapshot(a):
 s=next(v['state']for v in a[0]['steps']if v['step']=='completed_before_close');s['world']['player']['stats'][11]=899
bad('reject replacing actual owner915 with old unexplained899',edit_snapshot)
bad('reject treating derived tail as complete snapshot',lambda a:a[2]['tail'].__setitem__('complete_public_snapshot_after_tail',True))
# Examine actual composition syntax, not a wrapper import or synthetic live run.
text=(ROOT/'var/t1505/owner7_cast.py').read_text();tree=ast.parse(text);compile(tree,'candidate','exec')
functions={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
constants={}
for n in tree.body:
 if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
  try:constants[n.targets[0].id]=ast.literal_eval(n.value)
  except (ValueError,TypeError):pass
assert constants['SELF']=='var/t1509_cast.py' and constants['ASSET']=='tests/browser/owner_pet_positive_assets.py'
assert constants['DEPLOY_PURPOSE']=='T1507 reviewed owner7 level5 to own active pet; own loopback only'
assert 'var/t1436/'not in text and 'historical_fresh'not in text and 'load_completed_reference'not in text
assert 'T1499-owner-pet-shield-contract.md'in text and 'var/t1494/audit.json'in text
assert 'var/t1489-completed01/execution-sources.tar.gz'in text
checks.append('AST exact T1509 paths/public helper/T1499 and885 evidence; no866 continuation or880 loader')
for name in ('OwnerPetPositiveAssets','run_owner_pet_positive','owner_pet_positive_proof','owner_pet_positive_target'):
 calls=[n for n in ast.walk(tree)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr==name]
 assert len(calls)==1 and {kw.arg:ast.literal_eval(kw.value)for kw in calls[0].keywords if kw.arg in('skill','level')}=={'skill':7,'level':5}
checks.append('AST all four public entrypoints explicitly7/5')
assert 'max_seconds=180'in text and 'max_owner_mp=50'in text and 'seconds=180'in text and 'total_seconds()==180'in text and '<=180000'in text
assert 'business=0'in text and 'start_slot=3'in text and 'max_resync=0'in text and 'max_economics=0'in text and 'max_moves=0'in text
checks.append('AST finite180s/50MP and no inherited summon/recovery/economics/movement budget')
old=ast.parse((ROOT/'var/t1477_cast.py').read_text());oldbuild=next(n for n in old.body if isinstance(n,ast.FunctionDef)and n.name=='build')
getmethod=lambda build,name:next(n for n in ast.walk(build)if isinstance(n,ast.FunctionDef)and n.name==name)
assert ast.dump(getmethod(oldbuild,'guard'),include_attributes=False)==ast.dump(getmethod(functions['build'],'guard'),include_attributes=False)
checks.append('AST dispatch reservation/failed-continue rollback unchanged; cleanup inherited existing T1411 build')
# Extract only the nested class scope method to test real history-vs-current proof logic.
scope=deepcopy(getmethod(functions['build'],'scope'))
class Parent:
 def scope(self,s):return s
klass=ast.ClassDef(name='ScopeProbe',bases=[ast.Name(id='Parent',ctx=ast.Load())],keywords=[],body=[scope],decorator_list=[])
from types import SimpleNamespace
ns={'Parent':Parent,'reference':ref,'base':SimpleNamespace(equal=p.equal),'deepcopy':deepcopy,'require':p.require}
exec(compile(ast.fix_missing_locations(ast.Module(body=[klass],type_ignores=[])),'extracted_scope','exec'),ns)
obj=ns['ScopeProbe']();obj.assets=None
state=deepcopy(ref['previous']);before=deepcopy(state);result=obj.scope(state)
assert result['world']['skill_operation']is None and p.equal(state,before)
state['world']['skill_operation']=None;assert obj.scope(state)['world']['skill_operation']is None
state['world']['skill_operation']=deepcopy(ref['receipt'])
try:obj.scope(state)
except AssertionError:pass
else:raise AssertionError('Historical receipt accepted as current proof')
state['world']['skill_operation']=dict(ref['receipt'],prior_session=True,skill=7)
try:obj.scope(state)
except AssertionError:pass
else:raise AssertionError('Altered prior receipt accepted')
checks.append('actual extracted scope accepts None/exact old prior copy only; old current/altered prior reject without mutating source')
# Explicitly synthetic deployment metadata; never writes future root records.
before={'status':'verified_own_idle_runtime_no_users','offline_state':deepcopy(ref['previous_terminal']),
        'processes':{'gateway':{'pid':101},'ssh':{'pid':102}},'game_POSTs':0}
after={'status':'own_runtime_closed_and_ports_free','before_sha256':'a'*64,'processes':deepcopy(before['processes']),'ports':[18800,34005,33286,33167,33168]}
deployment={'purpose':constants['DEPLOY_PURPOSE'],'predecessor_stop_sha256':'b'*64,'offline_state':deepcopy(ref['previous_terminal'])}
deployment['offline_state']['epoch']=887;deployment['offline_state']['transport']['last_close']=None
kwargs=dict(before_sha256='a'*64,after_sha256='b'*64,reference=ref)
proof=p.deployment_boundary(deployment,before,after,**kwargs);assert proof['startup_offline_epoch']==887
for label,obj,key,value in [('wrong stop-after hash',deployment,'predecessor_stop_sha256','c'*64),('wrong stop-before hash',after,'before_sha256','c'*64)]:
 old=obj[key];obj[key]=value
 try:p.deployment_boundary(deployment,before,after,**kwargs)
 except AssertionError:pass
 else:raise AssertionError('Accepted '+label)
 obj[key]=old
before['offline_state']['epoch']=885
try:p.deployment_boundary(deployment,before,after,**kwargs)
except AssertionError:pass
else:raise AssertionError('Accepted wrong old terminal')
checks.append('synthetic startup887/no-close accepted only through exact886 predecessor SHA chain; wrong hashes/old terminal reject')
assert "s['epoch']==886" not in ast.get_source_segment(text,functions['attest'])
assert 'deployment_boundary' in ast.get_source_segment(text,functions['attest'])
assert 'helper.OFFLINE_KEYS' in ast.get_source_segment(text,functions['attest'])
checks.append('AST current startup bound to deployment offline; never assumes old886 current last_close')

# Source imports are intentionally limited to pure loaders/reducers above.
result={'status':'bounded_offline_checks_passed','checks':checks,'count':len(checks),
 'actual_reference':{'epoch':885,'raw_count':138,'tail_count':3,'owner_mp':915,'previous_interval':ref['previous_interval']},
 'wrapper_imported':False,'prepare_execute_attest_called':False,'future_fresh_verified':False,'live_pass_claim':False}
(ROOT/'var/t1505/checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
