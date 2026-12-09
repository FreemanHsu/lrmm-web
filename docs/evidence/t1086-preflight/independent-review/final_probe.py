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
    x=session();x.state();assert x.context['epoch']==after['epoch'] and x.auto_cleanup['accepted'] and x.cleanup_only
    assert x.recovery is None and not x.resync_stages
    for path in ('/api/pets/recall','/api/resync','/api/pets/summon','/api/login',w.d.POSITIVE_PATH):
        try:x.prewrite(path,{},after)
        except AssertionError:pass
        else:raise AssertionError('Business allowed after auto cleanup: '+path)
    x.close();assert x.report['normal_close_verified'] and x.report['ended_offline'] and not x.owned
    assert [q['path'] for q in x.report['requests']]==['/api/pets/recall','/api/logout']
    result['auto_recovery_exact_cleanup_after_expired_lease_and_errors']='passed'
    result['no_explicit_resync_stage_pollution']='passed'
    for field in ('map','role','close','entry_generation','manager_result'):
        s=deepcopy(after);e=deepcopy(events)
        if field=='map':s['world']['map']='111'
        elif field=='role':s['world']['player']['name']='other'
        elif field=='close':s['transport']['last_close']['epoch']+=90
        elif field=='entry_generation':s['entry_generation']=before['entry_generation']
        else:e[0]['result']=0
        x=session(s)
        with patch.object(w.m,'metadata',return_value=e):
            try:x.state()
            except AssertionError:pass
            else:raise AssertionError('Wrong ownership accepted: '+field)
    result['wrong_map_role_close_entry_manager_rejected']='passed'
    for kind in ('unsent','different_body','duplicate'):
        x=session(sent=kind!='unsent')
        if kind=='different_body':x.report['requests'][0]['body']['request_id']='different'
        if kind=='duplicate':x.report['requests']*=2
        x.state();assert x.context['epoch']==before['epoch'] and x.auto_cleanup is None and not x.cleanup_only
    result['unsent_unbound_duplicate_anchor_never_adopted']='passed'
    x=session(before)
    try:x.close()
    except AssertionError as exc:result['recall_then_plain_logout_without_any_recovery']=str(exc)
    else:
        assert x.report['normal_close_verified'] and x.auto_cleanup is None
        result['recall_then_plain_logout_without_any_recovery']='passed'
result['source_sha256']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'var/t1086_recall_continuation.py',ROOT/'var/t1084_self_cast_root.py',ROOT/'docs/evidence/t1084-self-actual01/t1084_self_cast_root.py')}
assert C.automatic_cleanup_path=='/api/pets/recall'
result['recall_binding_path']='passed'
print(json.dumps(result,ensure_ascii=False,indent=2))
