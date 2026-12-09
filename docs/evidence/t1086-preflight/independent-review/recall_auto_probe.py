"""Synthetic read-only root-envelope checks. No local()/main()/HTTP/browser."""
import sys,importlib.util,json,hashlib
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
spec=importlib.util.spec_from_file_location('review_revised',ROOT/'var/t1086_recall_continuation.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c);w=c.w
from test_pet_positive_self_live_driver import fixture
before,_=fixture(True);before.update(mode='standalone',phase='online',ready=True,connected=True,retry=0,last_event_id=10)
before['transport']=dict(zone_connections=1,zone_port=20167,handoffs=[],last_close=None,manager_login_result=1)
after=deepcopy(before);after.update(epoch=before['epoch']+1,retry=1,entry_generation=before['entry_generation']+1,last_event_id=20)
origin=dict(epoch=before['epoch'],complete=True,roles=['login','manager','zone']);after['transport']['last_close']=origin
body=dict(epoch=before['epoch'],active_slot=0,expected_source=deepcopy(before['world']['pets']['0:0']),request_id='11111111-1111-4111-8111-111111111111')
events=[dict(id=19,type='login_status',epoch=after['epoch'],stage='manager_auth',shape='valid',result=1)]
class Fake:
    def state(self):return deepcopy(self.observed)
    def save(self):pass
    def write(self,path,body,action,*,fresh=False):
        self.prewrite(path,body,self.state(),dispatch=True)
        self.report['requests'].append(dict(path=path,body=deepcopy(body)))
        assert path=='/api/logout'
        s=self.observed;c=self.closing
        self.observed=dict(mode='standalone',phase='offline',epoch=c['public']+1,retry=c['retry'],world=None,pending=None,
            latest=[],ready=False,connected=False,entry_generation=s['entry_generation'],last_event_id=s['last_event_id']+1,
            transport=dict(zone_connections=0,handoffs=[],last_close=dict(epoch=c['attempt'],complete=True,roles=c['roles'])))
    def wait(self,predicate,timeout=40):
        s=self.state();assert predicate(s);return s
lease=dict(wrapper_sha256='sha',script_sha256='sha',expires_at_utc='2000-01-01T00:00:00+00:00',owner_cell=[88,113])
with patch.object(w.d,'PositiveOwnedSession',Fake),patch.object(w,'sha',return_value='sha'),patch.object(w.m,'load',return_value=SimpleNamespace()):
    C=c.build_session({},dict(lease,continuation_sha256='sha'))
def session(observed=after,sent=True):
    x=object.__new__(C);x.observed=deepcopy(observed);x.context=None;x.adopt(before,before['epoch'])
    x.recovery=None;x.selections=[{}];x.owned=True;x.report=dict(self_pet=True,root_lease_sha256='sha',requests=[dict(path='/api/pets/recall',body=deepcopy(body))] if sent else [],errors=[])
    x.last_npc=x.last_npc_before=None;x.last_move_before=None;x.resync_stages=set();x.cleanup_only=False;x.auto_cleanup=None
    x.journal=Path('/unused/offline-only');x.self_cast_anchor=dict(before=deepcopy(before),offset=0,request_body=deepcopy(body),origin_close=deepcopy(origin))
    return x
result={}
with patch.object(c,'sha',return_value='sha'),patch.object(w,'sha',return_value='sha'),patch.object(w.m,'sha',return_value='sha'),patch.object(w.m,'metadata',return_value=events):
    x=session();x.state()
    result['context_epoch']=x.context['epoch'];result['current_epoch']=after['epoch']
    result['adopted_for_cleanup']=x.context['epoch']==after['epoch'] and x.cleanup_only
    try:x.close()
    except AssertionError as e:result['close_error']=str(e)
    else:result['normal_close_verified']=x.report['normal_close_verified']
result['source_sha256']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'var/t1086_recall_continuation.py',ROOT/'var/t1084_self_cast_root.py')}
print(json.dumps(result,ensure_ascii=False,indent=2))
