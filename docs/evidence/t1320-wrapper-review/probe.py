"""T1320: AST-only extraction; never imports or executes the wrapper module."""
import ast
from copy import deepcopy
import datetime as dt
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import uuid

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'var/t1320'
PATH=ROOT/'var/t1318_root_runner.py'
text=PATH.read_text(); tree=ast.parse(text)
checks=[]
def require(ok,why='check failed'):
    if not ok:raise AssertionError(why)
def check(name,ok):
    require(ok,name); checks.append(name)
def reject(name,call):
    try:call()
    except AssertionError:checks.append(name)
    else:raise AssertionError(name+' unexpectedly accepted')
def literal(name,source=tree):
    return next(ast.literal_eval(n.value) for n in source.body if isinstance(n,ast.Assign)
                and any(isinstance(t,ast.Name)and t.id==name for t in n.targets))

check('current SELF binds actual reviewed file',literal('SELF')==str(PATH.relative_to(ROOT)))
pins=literal('PINS'); check('exactly12 pinned evidence files',len(pins)==12)
env=dict(ROOT=ROOT,Path=Path,hashlib=hashlib,json=json,deepcopy=deepcopy,require=require,PINS=pins,SimpleNamespace=SimpleNamespace)
names={'sha','read','json_equal','config','reviewed_predecessor','tail_floor'}
nodes=[deepcopy(n)for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in names]
# The only local import in selected tail_floor is the pure _bd function below.
for n in nodes:
    if n.name=='tail_floor':n.body=[v for v in n.body if not isinstance(v,ast.ImportFrom)]
bd_tree=ast.parse((ROOT/'tests/browser/synergy_upgrade_assets.py').read_text())
nodes.append(next(n for n in bd_tree.body if isinstance(n,ast.FunctionDef)and n.name=='_bd'))
exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),str(PATH),'exec'),env)
report,audit,ref=env['reviewed_predecessor']()
check('12 actual pins match;3 leases released; completed879 recovery retained',ref==pins and report['status']=='observed_refined_prepared_requires_root_review')
last=next(x['state']for x in report['steps']if x['step']=='refined_before_close')
raw=ROOT/'var/t1302-prepared01/packets.ndjson'
fresh=deepcopy(last); fresh['world']['player']['stats'][10]=39543;fresh['world']['player']['hp']=39543
check('actual complete state and empty tail establishes39543/915',env['tail_floor'](report,audit,raw,last,fresh)==dict(hp=39543,mp=915))
low=deepcopy(fresh);low['world']['player']['stats'][10]=39542;low['world']['player']['hp']=39542
reject('above old full snapshot but below actual final vitality rejected',lambda:env['tail_floor'](report,audit,raw,last,low))
wrong=deepcopy(audit);wrong['close_tail']['actual_snapshot_after_tail_available']=True
reject('invented full tail snapshot rejected',lambda:env['tail_floor'](report,wrong,raw,last,fresh))
check('full original float clocks JSON accepted, bool/int alias refused',env['json_equal'](audit,audit) and not env['json_equal'](1,True))

# Isolated actual prewrite method, with explicit fake collaborators; not full flow validation.
method=deepcopy(next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='prewrite'))
class Base:
    def prewrite(self,*args,**kwargs):return 'base'
def strict_equal(a,b):
    return type(a)is type(b) and (a.keys()==b.keys()and all(strict_equal(a[k],b[k])for k in a) if type(a)is dict else
       len(a)==len(b)and all(strict_equal(x,y)for x,y in zip(a,b)) if type(a)is list else a==b)
def quote(self,c,item):
    return dict(kind=2,resource=item,base_price=2500 if item==201 else 5000000,tax_ratio=100,quantity=1,
                total=2500 if item==201 else 5000000,profile_id=f'ordinary-{item}-v1'),dict(slot=4)
selected=dict(epoch=900,material_slot=22,expected_material={'item':880},target_slot=21,expected_target={'item':201})
flow=SimpleNamespace(refined_current=lambda *a,**k:None,refined_selection=lambda *a,**k:deepcopy(selected),
     RefinedFlow=SimpleNamespace(purchase_quote=quote),ACCURACY_PROFILE={'material_item':880},ACCURACY_SOURCES={})
cfg=SimpleNamespace(mode='acquire',lease='fake-lease')
lease=dict(wrapper_sha256='fake-sha',expires_at_utc='9999-01-01T00:00:00+00:00')
pe=dict(Base=Base,require=require,ROOT=ROOT,SELF=literal('SELF'),lease=lease,cfg=cfg,a=SimpleNamespace(lease_sha256='fake-sha'),
    sha=lambda p:'fake-sha',dt=dt,uuid=uuid,flow=flow,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,
    strict_equal=strict_equal,PROFILE=literal('PROFILE'),m=SimpleNamespace(complete_offset=lambda p:0),
    npc=lambda s,resource,near:dict(id=7,key='5:7'))
klass=ast.ClassDef(name='Probe',bases=[ast.Name(id='Base',ctx=ast.Load())],keywords=[],body=[method],decorator_list=[])
exec(compile(ast.fix_missing_locations(ast.Module(body=[klass],type_ignores=[])),'extracted_prewrite','exec'),pe)
def instance(paths=(),receipts=()):
    x=pe['Probe']();x.report=dict(requests=[dict(path=p)for p in paths],errors=[]);x.receipts=list(receipts)
    x.cleanup_only=False;x.recovery=None;x.initial={};x.resync_stages=set();x.journal='fake';x.context={'attempt':900}
    x.exact=lambda s:None;x.asset_gate=lambda s,label:None
    return x
s=dict(epoch=900,world=dict(map='057',player=dict(gold=999999999),inventory={'pocket':{}},inventory_operation=None),
    shop_session=dict(catalog=dict(npc=7,resource=57,request_id='catalog',revision=3),pending=False,uncertain=False),
    transport=dict(zone_connections=1))
move=dict(epoch=900,actors=[dict(slot=0)])
x=instance();check('initial move permitted by actual outer gate',x.prewrite('/api/move',move,s)=='base')
x=instance(['/api/shop/open','/api/shop/close']);check('move after quote cancel permitted',x.prewrite('/api/move',move,s)=='base')
x=instance(['/api/shop/buy']);reject('pending buy blocks next movement',lambda:x.prewrite('/api/move',move,s))
x=instance(['/api/shop/open']*4+['/api/shop/close']*3+['/api/shop/buy']*2,[{},{}])
check('second merchant confirmed buy permits its normal close',x.prewrite('/api/shop/close',dict(epoch=900,request_id='catalog'),s)is None)
reject('movement after both purchases refused',lambda:x.prewrite('/api/move',move,s))
x=instance();x.cleanup_only=True;reject('auto recovery prevents new business',lambda:x.prewrite('/api/move',move,s))
check('cleanup-only still delegates normal logout',x.prewrite('/api/logout',{},s)=='base')
cfg.mode='prepared';x=instance();check('one exact880 selected body accepted',x.prewrite('/api/inventory/enchant',selected,s)is None)
bad=dict(selected,target_slot=20);reject('old201 slot substituted rejected',lambda:x.prewrite('/api/inventory/enchant',bad,s))
reject('resync before completed receipt rejected',lambda:x.prewrite('/api/resync',dict(epoch=900),s))
op=dict(status='confirmed',request_id='sealed');s['world']['inventory_operation']=op
x=instance(['/api/inventory/enchant'],[dict(kind='enchant',receipt=op)])
check('completed resync arm accepted without mutation',x.prewrite('/api/resync',dict(epoch=900),s)is None and x.recovery is None)
x.prewrite('/api/resync',dict(epoch=900),s,dispatch=True)
check('resync dispatch reserves recovery before continuation',x.recovery['stage']=='post_resync' and x.resync_stages=={'post_resync'})
reject('second resync cannot dispatch',lambda:x.prewrite('/api/resync',dict(epoch=900),s,dispatch=True))
check('actual report and audit inputs unchanged',env['sha'](raw)==pins[str(raw.relative_to(ROOT))])
# Actual827 full entry proof and absence of close-tail rows; original files read only.
import sys
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_equipment_enchant_live as realflow
entry=next(q['state'] for q in report['steps'] if q['step']=='refined_recovered')
rows=[json.loads(line) for line in raw.read_text().splitlines()]
check('actual833 full original entry proof equals recovery_raw',realflow.refined_entry_proof(rows,entry)==report['refined_recovery_raw'])
check('actual reviewed close tail is empty',audit['close_tail']['raw']==[])
# Execute only the exact finite lease require expressions, never main.
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
msgs={'Fresh owned lease','Exact finite budget','Fresh bounded runtime'}
calls=[n for n in main.body if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='require' and isinstance(n.value.args[-1],ast.Constant) and n.value.args[-1].value in msgs]
assert len(calls)==3
code=compile(ast.Module(body=calls,type_ignores=[]),'lease_requirements','exec')
now=dt.datetime(2026,12,10,tzinfo=dt.timezone.utc);cfg0=env['config']('prepared')
l0=dict(owner='root',status='active',purpose=cfg0.purpose,character='arlen1707',phase='refined',mode='prepared',slot=0,gateway_pid=123,**cfg0.budget,issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat())
def lc(changes):
 l=l0|changes
 exec(code,dict(require=require,cfg=SimpleNamespace(**(vars(cfg0)|{'out':ROOT/'var/t1320/never-created'})),m=SimpleNamespace(CHARACTER='arlen1707'),lease=l,runtime={'gateway_pid':123,'attested_at_utc':l0['issued_at_utc']},dt=dt,now=now,issued=dt.datetime.fromisoformat(l['issued_at_utc']),expires=dt.datetime.fromisoformat(l['expires_at_utc'])))
check('exact 600-second UTC lease accepted',lc({}) is None)
for name,change in [('bool slot',{'slot':False}),('bool login budget',{'max_logins':True}),('float seconds',{'max_seconds':600.0}),('long expiry',{'expires_at_utc':(now+dt.timedelta(hours=1)).isoformat()}),('nonUTC',{'expires_at_utc':'2026-12-10T08:10:00+08:00'})]:reject('reject '+name,lambda c=change:lc(c))
result=dict(status='passed',count=len(checks),checks=checks,wrapper_sha256=hashlib.sha256(PATH.read_bytes()).hexdigest(),
            scope='AST-selected pure functions and actual prewrite with fake collaborators; no wrapper import/entry/network',
            dependencies_pending=[], mock_scope='prewrite collaborators only; real integrated flow entry proof separately checked',pins=pins)
(OUT/'probe.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(f'{len(checks)} bounded checks passed; wrapper SHA {result["wrapper_sha256"]}')
