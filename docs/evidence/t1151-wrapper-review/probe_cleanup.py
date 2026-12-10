"""AST-load real wrapper/base/auth functions; pure memory metadata and transport."""
import ast,copy,datetime,hashlib,json,uuid,sys
sys.dont_write_bytecode=True
from pathlib import Path
from types import SimpleNamespace,MethodType
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
source_paths={name:ROOT/path for name,path in {'base':'var/t1060_root_runner.py','wrapper':'var/t1149_root_runner01.py','auth':'tests/browser/test_quest2_return_submit_live.py'}.items()}
sources={name:path.read_text() for name,path in source_paths.items()}
def functions(source,names,namespace):
 tree=ast.parse(source);nodes=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names]
 assert len(nodes)==len(names);exec(compile(ast.Module(body=nodes,type_ignores=[]),'review-ast','exec'),namespace)
def require(ok,message):
 if not ok:raise AssertionError(message)
common={'deepcopy':copy.deepcopy,'require':require,'dt':datetime,'ROOT':ROOT,'sha':lambda p:'hash','uuid':uuid}
base_ns={**common,'__file__':str(source_paths['base']),'CHARACTER':'arlen1707','CHARACTER_PROFILE':'slot0-pet-unequip','SLOT':0,'PATHS':{'/api/login','/api/characters/select','/api/characters/cancel','/api/move','/api/pets/recall','/api/quests/npc300-guidance','/api/npc/open','/api/npc/select','/api/resync','/api/logout'}}
functions(sources['base'],['make_session','binding'],base_ns)
auth_ns={**common};functions(sources['auth'],['auth_progress'],auth_ns)
EVENTS=[]
base_ns['metadata']=lambda *args:copy.deepcopy(EVENTS)
m=SimpleNamespace(**{k:base_ns[k] for k in ('make_session','binding','CHARACTER')},AUTH='auth',AUTH_SHA='a',FILTER='filter',FILTER_SHA='f',load=lambda *a:None,metadata=base_ns['metadata'])
class FakeOwned:
 def state(self):return copy.deepcopy(self.mock_state)
 def save(self):pass
 def wait(self,predicate,timeout=40):
  require(timeout==40,'Bounded wait changed');s=self.state();require(predicate(s),'Mock pending auth; no new write');return s
ns={**common,'SimpleNamespace':SimpleNamespace,'m':m,'recovery':SimpleNamespace(auth_progress=auth_ns['auth_progress']),'OwnedSession':FakeOwned,'strict_equal':lambda a,b:type(a) is type(b) and a==b,'LEASE':Path('lease'),'RUNTIME':Path('runtime'),'SELF':'var/t1149_root_runner01.py','PURPOSE':'test','flow':SimpleNamespace(UNEQUIP_PATH='/api/pets/equipment/unequip')}
functions(sources['wrapper'],['build_session'],ns)
lease={'phase':'equipment','wrapper_sha256':'hash','script_sha256':'hash','expires_at_utc':'2099-01-01T00:00:00+00:00'}
Class=ns['build_session']({},lease)
origin={'epoch':7,'complete':True,'roles':['login','manager','zone']}
def sample(epoch,retry):
 return dict(mode='standalone',epoch=epoch,retry=retry,connected=True,phase='online',ready=True,entry_generation=epoch,last_event_id=99,world={'map':'111','player':{'name':'arlen1707','type':0,'entity_id':1}},transport={'zone_connections':1,'handoffs':[],'manager_login_result':1,'zone_port':20167,'last_close':copy.deepcopy(origin)})
def make():
 x=Class.__new__(Class);x.owned=True;x.recovery=None;x.last_move_before=None;x.last_npc=None;x.last_npc_before=None;x.armed=None;x.auto_cleanup=None;x.cleanup_only=False;x.journal=Path('mock');x.initial=None;x.previous=None;x.receipt=None;x.resync_stages=set()
 before=sample(7,0);x.adopt(before,7);body={'request_id':'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa','epoch':7}
 x.equip_anchor={'before':before,'offset':0,'request_body':body,'origin_close':copy.deepcopy(origin)}
 x.report={'requests':[{'path':p,'body':copy.deepcopy(body) if p==ns['flow'].UNEQUIP_PATH else {}} for p in ('/api/login','/api/characters/select',ns['flow'].UNEQUIP_PATH)],'errors':[]}
 x.mock_state=sample(8,1);x.sent=[]
 def write(self,path,body,action):
  self.prewrite(path,body,self.mock_state)
  self.sent.append(path)
  c=self.closing
  self.mock_state=dict(mode='standalone',epoch=c['public']+1,retry=c['retry'],phase='offline',connected=False,world=None,latest=[],ready=False,pending=None,transport={'zone_connections':0,'handoffs':[],'last_close':{'epoch':c['attempt'],'complete':True,'roles':c['roles']}})
 x.write=MethodType(write,x)
 return x
results=[]
def run(name,change,success):
 global EVENTS
 EVENTS=[dict(id=90,epoch=8,type='login_status',stage='manager_auth',shape='valid',result=1)]
 x=make();change(x)
 try:x.close();result={'case':name,'closed':True,'sent':x.sent,'cleanup_only':x.cleanup_only,'context':x.context,'normal_close_verified':x.report.get('normal_close_verified')}
 except AssertionError as error:result={'case':name,'closed':False,'sent':x.sent,'reason':str(error)}
 assert result['closed'] is success,result
 assert result['sent']==(['/api/logout'] if success else []),result
 results.append(result)
run('unique_dispatch_real_auth_then_normal_logout',lambda x:None,True)
run('wrong_character',lambda x:x.mock_state['world']['player'].update(name='foreign'),False)
run('wrong_map',lambda x:x.mock_state['world'].update(map='057'),False)
run('old_entry_generation',lambda x:x.mock_state.update(entry_generation=7),False)
run('missing_original_close',lambda x:x.mock_state['transport'].update(last_close=None),False)
run('anchor_without_dispatch',lambda x:x.report['requests'].pop(),False)
run('dispatch_body_mismatch',lambda x:x.report['requests'][-1]['body'].update(epoch=6),False)
run('duplicate_business_dispatch',lambda x:x.report['requests'].append(copy.deepcopy(x.report['requests'][-1])),False)
x=make();EVENTS=[dict(id=90,epoch=8,type='login_status',stage='manager_auth',shape='valid',result=1)];x.state();assert x.cleanup_only
for path in ('/api/resync',ns['flow'].UNEQUIP_PATH,'/api/move','/api/pets/recall','/api/login'):
 try:x.prewrite(path,{},x.mock_state)
 except AssertionError:results.append({'case':'cleanup_blocks_'+path,'rejected':True})
 else:raise AssertionError(path)
# Explicit recovery remains on the existing independent auth boundary path.
def explicit(x):
 x.equip_anchor=None;x.report['requests'].append({'path':'/api/resync','body':{'epoch':7}})
 x.recovery={'stage':'post_resync','before':sample(7,0),'offset':0,'closes':{},'origin_close':copy.deepcopy(origin)}
run('explicit_completed_recovery_cleanup_still_adopts',explicit,True)
report={'kind':'actual_wrapper_base_auth_progress_in_memory_no_imports_or_network','source_sha256':{str(source_paths[k]):hashlib.sha256(v.encode()).hexdigest() for k,v in sources.items()},'cases':results}
(OUT/'cleanup-01.json').write_text(json.dumps(report,indent=2)+'\n')
print('actual AST cleanup cases:',len(results))
