"""Read-only synthetic proof; never invokes local(), main(), HTTP or a browser."""
import sys,importlib.util,json,hashlib
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch,Mock
ROOT=Path('/Users/jun/Repos/lrmm-web')
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
spec=importlib.util.spec_from_file_location('review_wrapper',ROOT/'var/t1084_self_cast_root.py')
w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
from test_pet_positive_self_live_driver import fixture
from pet_positive_skill import PetPositiveSelfCast
from pet_positive_session import PetPositiveSession
before,_=fixture(True);before.update(mode='standalone',phase='online',ready=True,connected=True,retry=0,last_event_id=10)
before['transport']=dict(zone_connections=1,zone_port=20167,handoffs=[],last_close=None,manager_login_result=1)
after=deepcopy(before);after.update(epoch=before['epoch']+1,retry=1,entry_generation=before['entry_generation']+1,last_event_id=20)
origin=dict(epoch=before['epoch'],complete=True,roles=['login','manager','zone'])
after['transport']['last_close']=origin
class Fake:
    def state(self):return deepcopy(self.observed)
    def save(self):pass
with patch.object(w.d,'PositiveOwnedSession',Fake),patch.object(w,'sha',return_value='sha'),patch.object(w.m,'load',return_value=SimpleNamespace()):
    C=w.build_session({},dict(wrapper_sha256='sha',script_sha256='sha'))
x=object.__new__(C);x.observed=after;x.context=None;x.adopt(before,before['epoch'])
x.recovery=None;x.selections=[{}];x.owned=True;x.report=dict(requests=[dict(path=w.d.POSITIVE_PATH,body={'request_id':'rid'})],errors=[])
x.last_npc=x.last_npc_before=None;x.last_move_before=None;x.resync_stages=set()
seen=x.state()
result={'auto_online_seen':seen['epoch'],'context_after_state':x.context['epoch'],'context_remained_old':x.context['epoch']==before['epoch']}
try:x.close()
except AssertionError as e:result['current_wrapper_close_failure']=str(e)
else:raise AssertionError('Expected old wrapper to reject automatic-recovery cleanup')
assert result['current_wrapper_close_failure']=='Cleanup requires current dispatched NPC283 transition'
events=[dict(id=19,type='login_status',epoch=after['epoch'],stage='manager_auth',shape='valid',result=1)]
proof=w.recovery.auth_progress(after,events,{},start_epoch=before['epoch']+1,start_retry=before['retry']+1,origin_close=origin,expected_map='057',expected_character='1707120702')
assert proof['accepted'];result['same_existing_auth_progress_accepts_bound_recovery']=proof
bad=deepcopy(after);bad['world']['map']='111'
try:w.recovery.auth_progress(bad,events,{},start_epoch=before['epoch']+1,start_retry=1,origin_close=origin,expected_map='057')
except AssertionError as e:result['wrong_map_rejected']=str(e)
else:raise AssertionError('Wrong map accepted')
body=w.d.positive_intent(before,self_pet=True)
pure=PetPositiveSelfCast('rid',body['caster'],body['target'],50,50,0)
class Host(PetPositiveSession):
    def _pet_target_current(self,c):return True
op=dict(pure=pure,context=(before['epoch'],),started_ms=1,write_started_ms=2,cooldown_until=5002,prior_session=False)
view=Host()._pet_positive_view(op)
assert view['kind']=='pet_positive_self';result['actual_serialized_receipt_kind']=view['kind']
result['source_sha256']={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ('var/t1084_self_cast_root.py','var/t1060_root_runner_before_t1068.py','gateway/pet_positive_skill.py','gateway/pet_positive_session.py','tests/browser/test_quest2_return_submit_live.py')}
print(json.dumps(result,ensure_ascii=False,indent=2))
