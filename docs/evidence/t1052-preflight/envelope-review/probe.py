import ast,datetime as dt,importlib.util,json,sys,uuid,hashlib
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1052-root-review')
spec=importlib.util.spec_from_file_location('review_runner',ROOT/'var/t1052_root_runner.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
owned_tree=ast.parse((ROOT/'tests/browser/live_owned_session.py').read_text());owned_class=next(n for n in owned_tree.body if isinstance(n,ast.ClassDef) and n.name=='OwnedSession');guard=next(n for n in owned_class.body if isinstance(n,ast.FunctionDef) and n.name=='guard');env={'require':r.require,'urlsplit':r.urlsplit,'ORIGIN':'http://127.0.0.1:18800','uuid':uuid,'deepcopy':deepcopy,'source_hashes':lambda extra:{'synthetic':'frozen'}};exec(compile(ast.Module(body=[guard],type_ignores=[]),'real-owned-guard','exec'),env)
parsed=ast.parse((ROOT/'tests/browser/test_quest2_return_submit_live.py').read_text());fn=next(n for n in parsed.body if isinstance(n,ast.FunctionDef) and n.name=='auth_progress');rg={'require':r.require,'deepcopy':deepcopy};exec(compile(ast.Module(body=[fn],type_ignores=[]),'real-auth-progress','exec'),rg)
lease={'script_sha256':r.sha(r.__file__),'expires_at_utc':(dt.datetime.now(dt.timezone.utc)+dt.timedelta(minutes=5)).isoformat()};lp=OUT/'synthetic-lease.json';lp.write_text(json.dumps(lease));a=SimpleNamespace(lease=lp,lease_sha256=r.sha(lp))
class Base:
 guard=env['guard']
 def state(self):return deepcopy(self.input_state)
 def save(self):pass
 def write(self,path,body,action,*,fresh=False):self.armed=(path,deepcopy(body),fresh);return action()
class Route:
 def __init__(self,path,body,fail=False):self.request=SimpleNamespace(method='POST',url=env['ORIGIN']+path,post_data_json=body);self.continued=False;self.aborted=False;self.fail=fail
 def continue_(self):
  self.continued=True
  if self.fail:raise OSError('synthetic uncertain delivery')
 def abort(self):self.aborted=True
T=r.make_session(Base,None,None,SimpleNamespace(auth_progress=rg['auth_progress']),a,{},lease)
def state():
 item={'slot':0,'item':3704,'count':3,'option':0,'option_level':0,'duration':0,'synergy':0,'synergy_level':0}
 return {'mode':'standalone','epoch':100,'retry':0,'connected':True,'phase':'online','ready':True,'entry_generation':9,'world':{'map':'003','player':{'name':r.CHARACTER,'type':0,'entity_id':7,'stats':[0]*10+[40,10,40,20]},'inventory':{'pocket':{'0':item}},'inventory_operation':None},'latest':[],'pending':None,'last_event_id':50,'bridge_ms':300,'transport':{'last_close':{'epoch':99,'complete':True,'roles':['login','manager','zone']},'manager_login_result':1,'zone_port':20167,'zone_connections':1,'handoffs':[]}}
def create():
 q=T.__new__(T);q.input_state=state();q.context=None;q.adopt(q.input_state,100);q.recovery=None;q.resync_stages=set();q.report={'requests':[{'path':'/api/login','body':{'select_character':True},'http_status':200},{'path':'/api/characters/select','body':{'epoch':100,'selection_id':4,'slot':0,'name':r.CHARACTER}}],'errors':[]};q.armed=None;q.owned=True;q.extra_sources=();q.source={'synthetic':'frozen'};q.selections=[];q.journal=OUT/'synthetic-events.ndjson';q.journal.write_text('');return q
RID='2bd50fdd-7503-4354-931f-f34f4f02766a'
def use_body(q,rid=True):return {'epoch':100,'source_slot':0,'expected':deepcopy(q.input_state['world']['inventory']['pocket']['0']),**({'request_id':RID} if rid else {})}
def used(q):q.report['requests'].append({'path':'/api/inventory/use-stat','body':use_body(q)});q.input_state['world']['inventory_operation']={'kind':'use_stat','status':'confirmed','request_id':RID,'source_slot':0,'item':deepcopy(q.input_state['world']['inventory']['pocket']['0']),'profile_id':'ordinary-character-stat-zero-delay-v1','stat':'hp','stat_index':10,'observed':{'source':True,'stat':True,'value':40}}
results=[]
def record(name,fn):
 try:v=fn();results.append({'case':name,'accepted':True,'details':v})
 except Exception as e:results.append({'case':name,'accepted':False,'error':str(e)})
for field in ('entry_generation','entity_id'):
 q=create();s=deepcopy(q.input_state)
 if field=='entry_generation':s[field]+=1
 else:s['world']['player'][field]+=1
 record('exact_changed_'+field,lambda:q.exact(s))
q=create();q.input_state['world']['inventory']['pocket']['0']['option']=1;record('decorated_first3704',lambda:q.prewrite('/api/inventory/use-stat',use_body(q),q.input_state,dispatch=True))
q=create();used(q);q.input_state['world']['inventory_operation']={'kind':'use_stat','status':'confirmed','request_id':RID};record('resync_status_only_receipt',lambda:q.prewrite('/api/resync',{'epoch':100},q.input_state,dispatch=True))
for fresh in (True,False):
 q=create();body=use_body(q);body['request_id']='not-a-uuid';q.armed=('/api/inventory/use-stat',use_body(q,False) if fresh else body,fresh);route=Route('/api/inventory/use-stat',body);q.guard(route);results.append({'case':'bad_uuid_fresh_'+str(fresh),'continued':route.continued,'errors':q.report['errors']})
for reject in ('unarmed','source','continue'):
 q=create();used(q);body={'epoch':100};q.armed=None if reject=='unarmed' else ('/api/resync',body,False)
 if reject=='source':q.source={'wrong':'source'}
 route=Route('/api/resync',body,fail=reject=='continue');q.guard(route);results.append({'case':'resync_'+reject,'continued':route.continued,'recovery_retained':q.recovery is not None,'stages':list(q.resync_stages),'requests':len(q.report['requests'])})
q=create();body=use_body(q);q.armed=('/api/inventory/use-stat',use_body(q,False),True);first=Route('/api/inventory/use-stat',body);q.guard(first);q.armed=('/api/inventory/use-stat',use_body(q,False),True);second=Route('/api/inventory/use-stat',dict(body,request_id=str(uuid.uuid4())));q.guard(second);results.append({'case':'duplicate_item','first':first.continued,'second':second.continued})
result={'sha256':r.sha(r.__file__),'results':results};print(json.dumps(result,indent=2));(OUT/'probe-results.json').write_text(json.dumps(result,indent=2))
