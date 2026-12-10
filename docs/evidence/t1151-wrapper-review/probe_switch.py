"""Actual new prewrite/main assertion AST; memory only, no root wrapper import."""
import ast,copy,datetime,hashlib,json,sys
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode=True
OUT=Path(__file__).parent
# Initialize actual make_session/build_session/auth_progress without executing prior cases.
ns0={'__file__':str(OUT/'probe_cleanup.py')}
exec((OUT/'probe_cleanup.py').read_text().split('results=[]')[0],ns0)
Class,ns,m,lease=(ns0[k] for k in ('Class','ns','m','lease'))
ROOT=ns0['ROOT']
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_pet_unequip_flow as fixture
from pet_summon_session import strict_equal
f=fixture.f
ns['flow']=f;ns['strict_equal']=strict_equal;m.complete_offset=lambda _:0
before,raw=fixture.fixture()
after,request,_,_=fixture.unequipped(before,raw)
results=[]
def make():
 x=Class.__new__(Class);x.cleanup_only=False;x.recovery=None;x.receipt=None
 x.initial=copy.deepcopy(before);x.previous=copy.deepcopy(before);x.equip_anchor=None;x.journal=Path('memory')
 x.resync_stages=set();x.adopt(before,before['epoch'])
 x.report={'requests':[{'path':'/api/login','body':{}},{'path':'/api/characters/select','body':{}}],
           'errors':[],'steps':[{'step':'pet_unequip_before_confirm','state':copy.deepcopy(before)}]}
 x.asset_gate=lambda *args:None  # T1148 assets pending, explicitly excluded from these field probes.
 return x

def trial(name,action,allowed):
 x=make()
 try:action(x);passed=True
 except (AssertionError,ValueError):passed=False
 assert passed is allowed,(name,passed)
 results.append({'case':name,'allowed':passed,'asset_gate':'excluded_pending_T1148'})

candidate={k:v for k,v in request.items() if k!='request_id'}
trial('fresh_exact_six_field_prewrite',lambda x:x.prewrite(f.UNEQUIP_PATH,candidate,before),True)
trial('fresh_exact_seven_field_dispatch',lambda x:x.prewrite(f.UNEQUIP_PATH,request,before,dispatch=True),True)
trial('old_equip_path_rejected',lambda x:x.prewrite(f.PATH,candidate,before),False)
trial('no_completed_receipt_no_resync',lambda x:x.prewrite('/api/resync',{'epoch':before['epoch']},before),False)
trial('noncanonical_uuid_rejected',lambda x:x.prewrite(f.UNEQUIP_PATH,dict(request,request_id='not-uuid'),before,dispatch=True),False)

def drift(x,source=False):
 s=copy.deepcopy(before)
 if source:s['world']['pets']['1:5']['equipment_durations'][0]-=1
 else:
  first=candidate['expected_bag_slot'];s['world']['inventory']['pocket'][str(first)]=dict(next(iter(s['world']['inventory']['pocket'].values())),slot=first)
 x.prewrite(f.UNEQUIP_PATH,request,s,dispatch=True)
trial('dynamic_first_empty_drift_zero_dispatch',drift,False)
trial('source_duration_drift_zero_dispatch',lambda x:drift(x,True),False)
def duplicate(x):
 x.report['requests'].append({'path':f.UNEQUIP_PATH,'body':copy.deepcopy(request)})
 x.prewrite(f.UNEQUIP_PATH,request,before,dispatch=True)
trial('may_send_record_prevents_business_retry',duplicate,False)
def resync(x,repeat=False):
 x.receipt=copy.deepcopy(after['pet_unequip_operation'])
 x.report['requests'].append({'path':f.UNEQUIP_PATH,'body':copy.deepcopy(request)})
 body={'epoch':after['epoch']}
 x.prewrite('/api/resync',body,after,dispatch=True)
 assert x.recovery['stage']=='post_resync' and x.resync_stages=={'post_resync'}
 if repeat:x.prewrite('/api/resync',body,after,dispatch=True)
trial('confirmed_receipt_allows_one_resync',resync,True)
trial('reserved_resync_cannot_repeat',lambda x:resync(x,True),False)
original_sha=ns['sha'];ns['sha']=lambda _: 'changed'
trial('wrapper_or_lease_sha_change_rejected',lambda x:x.prewrite(f.UNEQUIP_PATH,candidate,before),False)
ns['sha']=original_sha

# Execute the real standalone execute-side lease/source/time/offline assertions,
# stopping before raw journal/output creation. All inputs below are synthetic.
tree=ast.parse(ns0['sources']['wrapper']);main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
start=next(i for i,n in enumerate(main.body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Tuple) and [v.id for v in t.elts]==['runtime','lease'] for t in n.targets))
stop=next(i for i,n in enumerate(main.body) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='raw' for t in n.targets))
checks=compile(ast.Module(body=main.body[start:stop],type_ignores=[]),'actual-main-preconditions','exec')
budget={'max_logins':1,'max_unequip':1,'max_moves':0,'max_gp':0,'max_resync':1,'max_seconds':600}
now=datetime.datetime.now(datetime.timezone.utc);issued=now-datetime.timedelta(seconds=2)
offline={'mode':'standalone','phase':'offline','epoch':790,'retry':0,'world':None,'pending':None,'transport':{'last_close':{'epoch':789,'complete':True,'roles':['login','manager','zone']}}}
r={'gateway_pid':42,'execution_source_commit':'head','driver_source_sha256':{'source':'hash'},'deployment_sha256':'hash','attested_at_utc':issued.isoformat(),'offline_state':copy.deepcopy(offline)}
l={'owner':'root','status':'active','purpose':'purpose','character':'arlen1707','phase':'equipment','slot':0,'gateway_pid':42,**budget,'source_commit':'head','wrapper_sha256':'hash','script_sha256':'hash','runtime_sha256':'hash','issued_at_utc':issued.isoformat(),'expires_at_utc':(issued+datetime.timedelta(seconds=600)).isoformat(),'before_offline_epoch':790,'before_last_close':copy.deepcopy(offline['transport']['last_close'])}
for name,change,allowed in [('exact_600_second_binding',lambda a,b:None,True),('bool_budget_rejected',lambda a,b:b.update(max_unequip=True),False),('bool_slot_rejected',lambda a,b:b.update(slot=False),False),('wrong_owner_rejected',lambda a,b:b.update(owner='foreign'),False),('old_max_equip_not_substitute',lambda a,b:b.update(max_unequip=0,max_equip=1),False),('source_map_drift_rejected',lambda a,b:a.update(driver_source_sha256={}),False),('duration_601_rejected',lambda a,b:b.update(expires_at_utc=(issued+datetime.timedelta(seconds=601)).isoformat()),False),('offline_close_bool_rejected',lambda a,b:b['before_last_close'].update(epoch=True),False)]:
 rr,ll=copy.deepcopy(r),copy.deepcopy(l);change(rr,ll)
 env={**ns,'dt':datetime,'OUT':OUT/'never-created-output','PURPOSE':'purpose','BUDGET':budget,'head':'head','source':{'source':'hash'},'ENVELOPE':'var/t1060_root_runner.py','DEPLOY':Path('deploy'),'read':lambda p:copy.deepcopy(rr if p==ns['RUNTIME'] else ll),'attest':lambda _:copy.deepcopy(offline)}
 try:exec(checks,env);passed=True
 except AssertionError:passed=False
 assert passed is allowed,(name,passed)
 results.append({'case':name,'allowed':passed})
report={'scope':'actual_AST_checks_only_no_assets_network_main_attest_or_dispatch','cases':results,
        'source_sha256':{str(ns0['source_paths'][k]):hashlib.sha256(v.encode()).hexdigest() for k,v in ns0['sources'].items()},
        'flow_sha256':hashlib.sha256((ROOT/'tests/browser/pet_equipment_flow.py').read_bytes()).hexdigest()}
(OUT/'switch-01.json').write_text(json.dumps(report,indent=2)+'\n')
print('actual AST new field/lease cases:',len(results))
