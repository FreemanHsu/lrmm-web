import ast, copy, datetime as dt, hashlib, json, sys, uuid
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web')
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_pet_revive_all_flow as fixtures
import pet_revive_all_flow as flow
from pet_summon_session import strict_equal
from live_owned_session import require,npc
source=(ROOT/'var/t1114_root_runner.py').read_text();tree=ast.parse(source)
class Base:
    def __init__(self):
        self.report=dict(requests=[],errors=[],steps=[]);self.recovery=None;self.resync_stages=set();self.context={'attempt':775};self.journal=Path('/not-read')
    def save(self):pass
    def exact(self,s):require(s['epoch']==775,'wrong owned epoch')
    def prewrite(self,*args,**kwargs):return None
    def npc300_boundary(self,*args,**kwargs):return True
m=SimpleNamespace(AUTH='a',AUTH_SHA='a',FILTER='f',FILTER_SHA='f',load=lambda *a:None,make_session=lambda *a:Base,complete_offset=lambda p:0)
lease={'wrapper_sha256':'hash','expires_at_utc':(dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=600)).isoformat()}
ns=dict(ROOT=ROOT,SELF='var/t1114_root_runner.py',LEASE=Path('/not-read'),RUNTIME=Path('/not-read'),sha=lambda p:'hash',SimpleNamespace=SimpleNamespace,m=m,OwnedSession=Base,recovery=None,deepcopy=copy.deepcopy,PURPOSE='synthetic',flow=flow,require=require,strict_equal=strict_equal,dt=dt,uuid=uuid,npc=npc,navigation=lambda s,t:{'remaining_ms':0,'target':[99,100]})
fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='build_session')
exec(compile(ast.Module(body=[fn],type_ignores=[]),'<actual build_session AST>','exec'),ns)
C=ns['build_session']({},lease);passed=[]
def run(name,action,reject=False):
    try:action()
    except AssertionError:
        if not reject:raise
    else:
        if reject:raise AssertionError('accepted '+name)
    passed.append(name)
def session(s):
    x=C();x.initial=copy.deepcopy(s);x.previous=copy.deepcopy(s);return x
fresh,rows=fixtures.fixture();opened,rows=fixtures.opened(fresh,rows)
pay=flow.selection(opened);pay['request_id']=str(uuid.uuid4())
x=session(fresh)
move={'epoch':fresh['epoch'],'actors':[{'slot':0,'generation':fresh['latest'][0]['generation'],'target':[99,100]}]}
run('move exact current shape',lambda:x.prewrite('/api/move',move,fresh,dispatch=True))
run('move altered target',lambda:x.prewrite('/api/move',{**move,'actors':[dict(move['actors'][0],target=[100,100])]},fresh,dispatch=True),True)
x.report['requests']=[{'path':'/api/move'}]*12
run('move 13 rejected',lambda:x.prewrite('/api/move',move,fresh,dispatch=True),True)
x=session(fresh);op={'epoch':fresh['epoch'],'npc_key':'5:4','expected_resource':28,'request_id':str(uuid.uuid4())}
run('open exact dispatch UUID',lambda:x.prewrite(flow.OPEN,op,fresh,dispatch=True))
x.report['requests']=[{'path':flow.OPEN}]
run('open already may-send rejected',lambda:x.prewrite(flow.OPEN,op,fresh,dispatch=True),True)
x.report['steps']=[{'step':'bulk_before_confirm','state':opened}]
run('PAY current exact complete20',lambda:x.prewrite(flow.PAY,pay,opened,dispatch=True))
changed=copy.deepcopy(pay);changed['expected_pockets'][19]={}
run('PAY changed empty preimage',lambda:x.prewrite(flow.PAY,changed,opened,dispatch=True),True)
changed=copy.deepcopy(pay);changed['maximum_total_fee']=45396.0
run('PAY float bound',lambda:x.prewrite(flow.PAY,changed,opened,dispatch=True),True)
x.report['requests'].append({'path':flow.PAY})
run('PAY already may-send rejected',lambda:x.prewrite(flow.PAY,pay,opened,dispatch=True),True)
after,_,_,_=fixtures.paid(opened,rows);x.revived=True;x.spent=17802;x.report['bulk_proof']={'receipt':after['pet_revive_all_operation']}
close={'epoch':after['epoch'],'request_id':after['pet_revive_service']['service']['request_id']}
run('CLOSE after complete proof',lambda:x.prewrite(flow.CLOSE,close,after,dispatch=True))
x.report['requests'].append({'path':flow.CLOSE});after['pet_revive_service']['service']=None
run('resync after complete+closed',lambda:x.prewrite('/api/resync',{'epoch':after['epoch']},after,dispatch=True))
assert x.recovery is not None and x.resync_stages=={'post_resync'}
run('resync reserved before may-send',lambda:x.prewrite('/api/resync',{'epoch':after['epoch']},after,dispatch=True),True)
# Directly evaluate the actual execute lease identity condition, with all other clauses true.
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
expr=next(n.value.args[0] for n in ast.walk(main) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='require' and any(isinstance(a,ast.Constant) and a.value=='Fresh owned lease required' for a in n.value.args))
class Out:
    def exists(self):return False
scope={'OUT':Out(),'lease':dict(owner='root',status='active',purpose='p',character='c',slot=2.0,gateway_pid=1),'PURPOSE':'p','m':SimpleNamespace(CHARACTER='c'),'runtime':{'gateway_pid':1}}
assert eval(compile(ast.Expression(expr),'<actual lease gate>','eval'),scope) is False
print(json.dumps({'passed':passed,'count':len(passed),'lease_slot_2_float_rejected_by_fixed_actual_condition':True,'scope':'No imports/actions of root runner; actual build_session AST and pure fixtures; no sockets/browser/lease/process'},indent=2))
def condition(message):
    return next(n.value.args[0] for n in ast.walk(main) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='require' and any(isinstance(a,ast.Constant) and a.value==message for a in n.value.args))
expr2=condition('Offline predecessor changed')
state=dict(mode='standalone',phase='offline',epoch=776,retry=0,world=None,pending=None,transport=dict(last_close=dict(epoch=775,complete=True,roles=['login','manager','zone']),zone_connections=0,handoffs=[]))
bound={'before_offline_epoch':state['epoch'],'before_last_close':copy.deepcopy(state['transport']['last_close'])}
context={'strict_equal':strict_equal,'s':state,'runtime':{'offline_state':copy.deepcopy(state)},'lease':bound}
assert eval(compile(ast.Expression(expr2),'<fixed predecessor>','eval'),context)
bound['before_offline_epoch']=float(state['epoch'])
assert not eval(compile(ast.Expression(expr2),'<fixed predecessor>','eval'),context)
bound['before_offline_epoch']=state['epoch']
bound['before_last_close']['epoch']=float(bound['before_last_close']['epoch'])
assert not eval(compile(ast.Expression(expr2),'<fixed predecessor>','eval'),context)
print('Fixed actual predecessor gate: exact accepted; float epoch and float close epoch rejected')
