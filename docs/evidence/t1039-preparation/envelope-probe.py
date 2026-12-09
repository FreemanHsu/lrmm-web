import sys,importlib.util,datetime as dt
from types import SimpleNamespace as N
from copy import deepcopy
sys.dont_write_bytecode=True

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
r=load('envelope','/Users/jun/Repos/lrmm-web/var/t1039_root_runner.py')
b=load('base','/Users/jun/Repos/lrmm-web/tests/browser/live_owned_session.py')
r.sha=lambda p:'fixed';b.source_hashes=lambda extra: {}
a=N(lease='none',lease_sha256='fixed');lease={'script_sha256':'fixed','expires_at_utc':(dt.datetime.now(dt.timezone.utc)+dt.timedelta(minutes=10)).isoformat()}
C=r.session_class(N(OwnedSession=b.OwnedSession,CHARACTER='arlen1707'),None,a,{},lease)
state={'mode':'standalone','epoch':20,'retry':1,'phase':'online','ready':True,'connected':True,'world':{'player':{'name':'arlen1707','type':0}},'pending':None,'transport':{'last_close':None,'handoffs':[],'zone_connections':1}}
class Page:
 def expect_response(self,*a,**k):return self
 def __enter__(self):return N(value=N(status=200,json=lambda:{}))
 def __exit__(self,*args):pass
class Route:
 def __init__(self,body):self.request=N(method='POST',url=b.ORIGIN+'/api/skill/owner-weaken',post_data_json=body);self.sent=False;self.aborted=False
 def continue_(self):self.sent=True
 def abort(self):self.aborted=True

def inst(s=None):
 x=object.__new__(C);x.report={'requests':[],'errors':[]};x.source={};x.extra_sources=();x.armed=None;x.owned=True;x.owned_context={'epoch':20,'retry':1,'last_close':None};x.state=lambda:deepcopy(s or state);x.save=lambda:None;x.page=Page();return x
body={'epoch':20,'expected':{'skill':9,'level':1,'mp':100,'target_motion_revision':0},'target':{'key':'4:1','resource':1,'entry_generation':1}}
def denied(fn):
 try:fn()
 except AssertionError:return True
 return False
out={}
x=inst();route=Route(dict(body,request_id='12345678-1234-4234-8234-123456789abc'));x.write('/api/skill/owner-weaken',body,lambda:x.guard(route),fresh=True);out['write_plus_guard_once']=route.sent and len(x.report['requests'])==1
out['duplicate_rejected']=denied(lambda:x.prewrite('/api/skill/owner-weaken',body,state))
x=inst();route=Route(dict(body,request_id='not-uuid'));x.armed=('/api/skill/owner-weaken',body,True);x.guard(route);out['bad_uuid_aborted']=route.aborted and not x.report['requests']
s=deepcopy(state);s['epoch']+=1;x=inst(s);out['replacement_epoch_logout_denied']=denied(lambda:x.prewrite('/api/logout',{},s))
s=deepcopy(state);s['ready']=False;x=inst(s);out['owned_online_notready_cleanup_allowed']=not denied(lambda:x.online_close(s));out['owned_online_notready_cast_denied']=denied(lambda:x.prewrite('/api/skill/owner-weaken',body,s))
for label,change in [('newretry',lambda s:s.update(retry=2)),('newrole',lambda s:s['world']['player'].update(name='other')),('nozone',lambda s:s['transport'].update(zone_connections=0)),('handoff',lambda s:s['transport'].update(handoffs=[1])),('changedclose',lambda s:s['transport'].update(last_close={'epoch':19}))]:
 s=deepcopy(state);change(s);x=inst(s);out[label+'_close_denied']=denied(lambda:x.online_close(s))
lease['expires_at_utc']=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(seconds=1)).isoformat();x=inst();out['expired_cast_denied']=denied(lambda:x.prewrite('/api/skill/owner-weaken',body,state));out['expired_logout_allowed']=not denied(lambda:x.prewrite('/api/logout',{},state))
x=inst();x.write=lambda path,body,action:setattr(x,'closing',{'epoch':20,'retry':1,'roles':['login','manager','zone']})
end=deepcopy(state);end.update(epoch=21,phase='offline',ready=False,connected=False,world=None,latest=[]);end['transport'].update(zone_connections=0,last_close={'epoch':20,'complete':True,'roles':['login','manager','zone']},handoffs=[{'unexpected':True}]);x.wait=lambda pred:end
out['terminal_handoffs_denied']=denied(x.close)
x=inst();x.write=lambda path,body,action:setattr(x,'closing',{'epoch':20,'retry':1,'roles':['login','manager','zone']});end['transport']['handoffs']=[];x.wait=lambda pred:end;x.close();out['exact_final_close_accepted']=x.report.get('exact_close_verified') is True
import gzip,json
from pathlib import Path
auth=load('auth',str(r.AUTH_SOURCE))
proof_report=json.loads(gzip.decompress(Path('/Users/jun/Repos/lrmm-web/docs/evidence/t1033-subset-actual03/report.json.gz').read_bytes()))
steps={v['step']:v['state'] for v in proof_report['steps']};initial=steps['login_gateway'];current=steps['login_roster'];requests=proof_report['requests'][:1];rows=proof_report['authentication_boundaries'][0]['events']
out['actual03_auth_proof']=auth.auth_boundary(initial,current,requests,rows)['context']['epoch']==715
out['actual03_cleanup_selecting']=auth.auth_boundary(initial,current,requests,rows,cleanup=True)['selection_id']==current['character_selection']['selection_id']
for label,change in [('zone',lambda s:s['transport'].update(zone_connections=1)),('old_epoch',lambda s:s.update(epoch=714)),('world',lambda s:s.update(world={'player':{}}))]:
 t=deepcopy(current);change(t);out['auth_'+label+'_denied']=denied(lambda:auth.auth_boundary(initial,t,requests,rows,cleanup=True))
out['auth_after_selection_denied']=denied(lambda:auth.auth_boundary(initial,current,requests+[{'path':'/api/characters/select'}],rows,cleanup=True))
journal=Path('/private/tmp/t1039-envelope-journal.ndjson');journal.write_text(''.join(json.dumps(dict(row,token='never-emit',password='never-emit'))+'\n' for row in rows));clean=auth.auth_journal_rows(journal,0,initial,current);out['auth_journal_secrets_filtered']=all('token' not in row and 'password' not in row for row in clean)
assert all(out.values()),out
print(out)
