"""Selected AST root adapter proof; real assets with mocked ownership/IO boundaries."""
exec(compile((__import__('pathlib').Path(__file__).parent/'check.py').read_text(),'asset-check-reuse','exec'))
import ast,datetime as dt,uuid
from types import SimpleNamespace
root_tree=ast.parse((O/'return-root.py').read_text())
def fn(tree,name):return next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name==name)
def compilefn(n,env):exec(compile(ast.fix_missing_locations(ast.Module(body=[n],type_ignores=[])),'review-selected-AST','exec'),env);return env[n.name]
class FakeBase:
 def __init__(self):self.report={'requests':[],'errors':[]};self.context={'epoch':base['epoch'],'attempt':base['epoch'],'transport':copy.deepcopy(base['transport'])};self.journal='not-opened'
 def exact(self,s,*args):assert s['epoch']==self.context['epoch'] and s['transport']==self.context['transport']
 def save(self):pass
 def adopt(self,s,attempt):self.context=dict(epoch=s['epoch'],attempt=attempt,transport=copy.deepcopy(s['transport']),map=s['world']['map'])
 def prewrite(self,*args,**kw):raise AssertionError('Auth/close intentionally outside this probe')
fixed=compilefn(fn(ast.parse((R/'var/t1060_root_runner.py').read_text()),'configured_transport'),{'require':a.require})
m=SimpleNamespace(SLOT=2,CHARACTER='1707120702',make_session=lambda *args:FakeBase,configured_transport=fixed,complete_offset=lambda p:0)
env={'deepcopy':copy.deepcopy,'require':a.require,'dt':dt,'uuid':uuid,'OwnedSession':FakeBase,'strict_equal':a.common.equal,'choose':a.scroll.choose,'ready':a.scroll.ready,'proofs':a.scroll.proofs,'snapshot_rx_prefix':lambda s,rows:a.common.prefix(s,rows)}
for node in root_tree.body:
 if isinstance(node,ast.Assign)and any(isinstance(t,ast.Name)and t.id in ('CAPS','BUDGET')for t in node.targets):exec(compile(ast.Module(body=[node],type_ignores=[]),'constant-only','exec'),env)
build=compilefn(fn(root_tree,'build_session'),env)
lease=dict(env['BUDGET'],expires_at_utc=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=180)).isoformat())
guards=[]
C=build(m,None,None,None,None,None,lease,raw_path=None,assets=a,source_guard=lambda:guards.append('frozen'),prior_guard=lambda *args:None)
x=C();x.initial=x.previous=copy.deepcopy(base);x.rows=lambda:rows
wanted={k:v for k,v in body.items()if k!='request_id'}
x.prewrite('/api/inventory/use-return-scroll',wanted,base)
real_body=dict(wanted,request_id=str(uuid.uuid4()));x.prewrite('/api/inventory/use-return-scroll',real_body,base,dispatch=True)
assert len(guards)==2 and x.return_anchor['body']==real_body
for path,b in (('/api/resync',{}),('/api/move',{}),('/api/shop/buy',{}),('/api/skills/learn',{}),('/api/inventory/use-return-scroll',dict(wanted,source_slot=True))):
 try:x.prewrite(path,b,base)
 except AssertionError:pass
 else:raise AssertionError('Unexpected allowed write '+path)
x.report['requests']=[{'path':'/api/inventory/use-return-scroll','body':real_body}]
try:x.prewrite('/api/inventory/use-return-scroll',wanted,base)
except AssertionError:pass
else:raise AssertionError('Repeat accepted')
x.rows=lambda:wire
x.return_transition(after)
assert x.context['epoch']==after['epoch'] and x.context['map']=='057'
# Same proved chain to another genuine raw66 map is adopted only for cleanup;
# business/asset success remains disallowed by the independent proof layer.
y=C();y.return_anchor=dict(before=copy.deepcopy(base),body=real_body);y.report['requests']=copy.deepcopy(x.report['requests'])
other=copy.deepcopy(after);other['world']['map']='003';other_raw=copy.deepcopy(wire)
for row in other_raw:
 if row['epoch']==other['epoch']and row['data'].startswith('66'):
  b=bytearray.fromhex(row['data']);struct.pack_into('<H',b,21,3);row['data']=b.hex()
y.rows=lambda:other_raw;y.return_transition(other);assert y.context['map']=='003'
result={'status':'finite_AST_control_passed','real_assets_at_arm_dispatch':True,'frozen_callback_called_twice':True,'rejects':['resync','move','buy','learn','bool source_slot','second return'],'normal_B0_same_client_six_pet_entry':'adopted in mock root context','non057_raw66':'adopted for cleanup only; helper rejects business success','not_tested':['auth/close transport','live UI','B1 actual sample','main prepare/execute'],'wrapper_imported':False}
(O/'root-checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
