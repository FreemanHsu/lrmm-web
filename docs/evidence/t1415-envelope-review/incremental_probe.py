"""Finite AST/data review. Does not import or run root wrappers/entrypoints."""
import ast,copy,datetime as dt,hashlib,json,math,uuid
from pathlib import Path
from types import SimpleNamespace
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1415'
source=(R/'var/t1411_web.py').read_text();tree=ast.parse(source)
assert hashlib.sha256(source.encode()).hexdigest()=='11a35951358d4bb70a10fc2b7b23fc574fcc610e868188fcd537d8b2b6b5e0c3'
def require(v,m):
    if not v:raise AssertionError(m)
def get(name):return copy.deepcopy(next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name))
def pure(fn,env):exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'only-selected-function','exec'),env);return env[fn.name]
# Exact applied cleanup fragment equals previously tested proposal, not a new stack.
old=ast.parse((O/'draft-reviewed.py').read_text())
oldstate=copy.deepcopy(next(n for n in ast.walk(old) if isinstance(n,ast.FunctionDef) and n.name=='state'))
proposal=(O/'close-state-proposal.txt').read_text();parts=proposal.split('# Insert before final return s of state():')
oldstate.body[-1:-1]=ast.parse(parts[1]).body
assert ast.dump(oldstate,include_attributes=False)==ast.dump(get('state'),include_attributes=False)
assert ast.dump(ast.parse(parts[0]).body[0],include_attributes=False)==ast.dump(get('close'),include_attributes=False)
# Original interval_budget AST; bounds tested on explicit synthetic UTC envelopes.
t=ast.parse((R/'tests/browser/test_storage_expansion_recovery.py').read_text())
f=next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='interval_budget')
env={'require':require,'utc_seconds':lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp(),'math':math,'deepcopy':copy.deepcopy}
budget=pure(f,env)
def interval(a,b,name):return {'start':f'2026-12-10T00:{a}:00+00:00','end':f'2026-12-10T00:{b}:00+00:00','source':name}
windows=[interval('00','01','W1 actual report'),interval('02','03','root native A'),interval('04','05','root native B'),interval('06','07','W2 actual report')]
b=budget(windows);assert b['wall_seconds']==421 and b['online_seconds']==244
try:budget([windows[0],interval('00','02','overlap')])
except AssertionError:pass
else:raise AssertionError('overlap accepted')
# Existing loop AST: control-only fake page/owned session, no reducer or asset proof claim.
class Locator:
    def __init__(self,x,s):self.x=x;self.selector=s
    def select_option(self,s):self.x.selection.append((self.selector,s))
    def click(self,**kw):pass
class X:
    def __init__(self):
        self.s={'epoch':900,'world':{'pets':{**{'1:'+str(i):{'storage':1,'slot':i} for i in range(1,6)},**{'0:'+str(i):{'storage':0,'slot':i,'resource':r} for i,r in enumerate((543,2035,2034))}}}}
        self.report={'observed_start_utc':'W2start','requests':[]};self.page=self;self.selection=[];self.stage=0
    def locator(self,s):return Locator(self,s)
    def snapshot(self,*a):return copy.deepcopy(a[1] if len(a)>1 else self.s)
    def wait(self,*a,**kw):return self.s
    def npc300_boundary(self,*a):pass
    def anchor(self,*a):pass
    def rows(self):return []
    def check_assets(self,*a):pass
    def panel(self,*a):pass
    def save(self):pass
    def shot(self,*a):pass
    def write(self,path,body,*a,**kw):
        assert path=='/api/pets/recall' and body['active_slot']==len(self.report['requests'])
        assert set(body)=={'epoch','active_slot','expected_source'}
        slot=next(i for i in range(20) if '1:'+str(i) not in self.s['world']['pets'])
        self.destinations.append(slot);self.s['world']['pets']['1:'+str(slot)]=self.s['world']['pets'].pop('0:'+str(body['active_slot']))
        self.report['requests'].append({'path':path,'body':dict(body,request_id=str(uuid.uuid4()))})
x=X();x.destinations=[]
class Asset:
    @staticmethod
    def compare_entries(*a,**kw):assert [q['source'] for q in kw['intervals']]==['actual_web_preparation','native A','native B','current_web_finish'];return {'control_mock':True}
    @staticmethod
    def validate_step(*a,**kw):return {'control_mock':True}
class EmptyPath:
    def __truediv__(self,s):return self
    def read_text(self):return ''
def positive(before,after,body,rid,life,rows,*,summon,pocket_slot,active_slot):
    assert summon is False and active_slot==len(x.report['requests'])-1 and pocket_slot==x.destinations[-1]
    return {'receipt':{'status':'confirmed'}}
env={'deepcopy':copy.deepcopy,'require':require,'complete':lambda s:True,'recall_predecessor':lambda:({'observed_start_utc':'W1start','observed_end_utc':'W1end'},{'online_intervals':[{'source':'native A'},{'source':'native B'}]}),'cross':SimpleNamespace(unique=lambda *a:{},clock=lambda:{'utc':'W2end'}),'config':lambda *a:SimpleNamespace(out=EmptyPath()),'json':json,'sha':lambda p:'synthetic','NATIVE':EmptyPath(),'preparation_lifecycle':lambda *a:None,'positive_lifecycle':positive,'pet_terminal':lambda *a:True}
pure(get('run_steps'),env)(x,SimpleNamespace(mode='recall_pets'),Asset)
assert x.destinations==[0,6,7] and x.selection==[('#pet-recall-source',str(i)) for i in range(3)]
assert len(x.s['world']['pets'])==8 and all(k.startswith('1:') for k in x.s['world']['pets'])
# Full actual prewrite AST with scope/assets deliberately delegated as mock boundary.
prewrite=pure(get('prewrite'),{'require':require,'sha':lambda p:'pinned','ROOT':EmptyPath(),'SELF':'web','lease':{'wrapper_sha256':'pinned','expires_at_utc':(dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=30)).isoformat()},'cfg':SimpleNamespace(mode='recall_pets',lease=EmptyPath()),'args':SimpleNamespace(lease_sha256='pinned'),'strict_equal':lambda a,b:json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True),'dt':dt,'uuid':uuid})
y=SimpleNamespace(report={'requests':[],'errors':[]},cleanup_only=False,stage=0,intent={'epoch':900,'active_slot':0,'expected_source':{'slot':0}},check_assets=lambda *a:None)
s={'epoch':900,'world':{'pets':{'0:0':{'slot':0}}}}
prewrite(y,'/api/pets/recall',copy.deepcopy(y.intent),s)
prewrite(y,'/api/pets/recall',dict(y.intent,request_id=str(uuid.uuid4())),s,dispatch=True)
for body in (dict(y.intent,active_slot=1),dict(y.intent,expected_source={'slot':1})):
    try:prewrite(y,'/api/pets/recall',body,s)
    except AssertionError:pass
    else:raise AssertionError('stale or wrong source accepted')
y.stage=3;y.report['requests']=[{'path':'/api/pets/recall'}]*3
try:prewrite(y,'/api/pets/recall',y.intent,s)
except AssertionError:pass
else:raise AssertionError('fourth recall accepted')
result={'wrapper_sha256':hashlib.sha256(source.encode()).hexdigest(),'cleanup_exact_AST_matches_tested_proposal':True,'synthetic_recall_active_sequence':[0,1,2],'synthetic_first_empty_sequence':x.destinations,'arm_dispatch_wrong_source_and_fourth_recall':'passed','interval_order_overlap_and_inclusive_budget':'passed','bounds':'phase expiry=min(now+180,W1_start+900); business checks it, normal close exempt','native_interval_source':'root authored pinned root-boundary.json; journal hash/preparation report hash checked; actual timing not yet present','not_tested':['actual assets/reducer integration','native timing authenticity','authentication','UI','game','network']}
(O/'incremental-checks.json').write_text(json.dumps(result,indent=2)+'\n');(O/'incremental-reviewed.py').write_text(source)
print(json.dumps(result,indent=2))
