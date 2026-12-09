"""Offline candidate guards using real T1090 reducers; no main/local/network calls."""
import sys,ast,importlib.util,json,time,struct,hashlib
from pathlib import Path
from copy import copy,deepcopy
from types import SimpleNamespace
from unittest.mock import Mock,patch

ROOT=Path('/Users/jun/Repos/lrmm-web');TREE=Path('/Users/jun/.codex/worktrees/t1090/lrmm-web')
OUT=Path('/private/tmp/t1094-other-envelope');sys.dont_write_bytecode=True
sys.path[:0]=[str(TREE/'tests/unit'),str(TREE/'tests/browser'),str(TREE/'gateway')]
import test_pet_positive_other_live_driver as t
d=t.d
spec=importlib.util.spec_from_file_location('t1094_candidate',OUT/'t1094_other_cast_root.py')
c=importlib.util.module_from_spec(spec)
with patch('live_owned_session.source_hashes',return_value={}):spec.loader.exec_module(c)
# Apply only the separately proposed source patch in memory for this probe.
source=ast.parse((OUT/'t1084_self_cast_root.py.proposed').read_text())
node=next(n for n in source.body if isinstance(n,ast.FunctionDef) and n.name=='build_session')
exec(compile(ast.Module(body=[node],type_ignores=[]),'proposed RootPositive.build_session','exec'),c.w.__dict__)
assert c.d is d

initial,prefix=t.fixture();initial.update(mode='standalone',phase='online',ready=True,connected=True,retry=0,last_event_id=10)
initial['transport']=dict(zone_connections=1,zone_port=20167,handoffs=[],last_close=None,manager_login_result=1)
lease=dict(metadata_max_bytes=c.METADATA_CAP,metadata_sha256='h',envelope_sha256='h',wrapper_sha256='h',
    script_sha256='h',runtime_sha256='h',owner_cell=initial['world']['player']['cell'],expires_at_utc='2999-01-01T00:00:00+00:00')
runtime=dict(metadata_max_bytes=c.METADATA_CAP,metadata_sha256='h')

def route(path,body):
    r=Mock();r.request.method='POST';r.request.url=d.ORIGIN+path;r.request.post_data_json=deepcopy(body);return r

def state_session(C,state,report=None):
    x=object.__new__(C);x.page=Mock();x.page.evaluate.return_value=deepcopy(state);x.save=Mock();x.shot=Mock()
    x.report=deepcopy(report) if report is not None else dict(other_pet=True,self_pet=False,root_lease_sha256='h',requests=[dict(path='/api/login',body={}),dict(path='/api/characters/select',body={})],errors=[],steps=[])
    x.source={};x.extra_sources=();x.deadline=time.monotonic()+480;x.armed=None;x.owned=True
    x.context=None;x.adopt(state,state['epoch']);x.recovery=None;x.resync_stages=set();x.selections=[{}]
    x.journal=OUT/'no-journal-opened';x.last_move=x.last_move_before=x.last_npc=x.last_npc_before=None
    x.self_cast_anchor=None;x.auto_cleanup=None;x.cleanup_only=False
    return x

def frozen_step(x,label,s):x.report['steps'].append(dict(step=label,state=deepcopy(s)))
def rid(n):return f'00000000-0000-4000-8000-{n:012d}'
def action_body(s,stage):
    if stage in (0,1):
        pocket,slot=((5,0),(1,1))[stage]
        return dict(epoch=s['epoch'],pocket_slot=pocket,active_slot=slot,expected_source=deepcopy(s['world']['pets'][f'1:{pocket}']),expected_target=None)
    if stage==2:return d.positive_intent(s,other_pet=True)
    if stage in (3,4):
        slot=(1,0)[stage-3];return dict(epoch=s['epoch'],active_slot=slot,expected_source=deepcopy(s['world']['pets'][f'0:{slot}']))
    return dict(epoch=s['epoch'])

results={};stages=[]
with patch.object(c,'sha',return_value='h'),patch.object(c.w,'sha',return_value='h'),patch.object(c.m,'sha',return_value='h'),\
     patch.object(c.m,'load',return_value=SimpleNamespace()),patch.object(c.m,'complete_offset',return_value=0),\
     patch('live_owned_session.source_hashes',return_value={}):
    C=c.build_session(runtime,lease,initial)
    assert c.m.metadata.keywords=={'max_bytes':16777216};results['shared_metadata_partial_16MiB']='passed'
    x=state_session(C,initial);s=deepcopy(initial);whole=deepcopy(prefix)
    frozen_step(x,'fresh_entry',s)
    for stage,path in enumerate(c.SCHEDULE):
        if stage==2:t.caps(s);x.report['cancel_zero_POST']=True
        x.page.evaluate.return_value=deepcopy(s)
        label=('before_summon' if stage==0 else 'before_summon_target' if stage==1 else 'before_cast' if stage==2 else
               'before_recall_target' if stage==3 else 'before_recall' if stage==4 else None)
        if label:frozen_step(x,label,s)
        before=deepcopy(s);body=action_body(s,stage);wire=dict(body,request_id=rid(stage)) if stage<5 else body
        stages.append(dict(state=deepcopy(s),report=deepcopy(x.report),body=deepcopy(body),wire=deepcopy(wire),stage=stage,path=path))
        x.prewrite(path,body,s)
        previous=deepcopy(x.self_cast_anchor)
        x.armed=(path,deepcopy(body),stage<5);r=route(path,wire);x.guard(r)
        assert r.continue_.call_count==1 and not r.abort.called,(stage,x.report['errors'])
        assert x.report['requests'][-1]['body']==wire
        x.report['requests'][-1]['http_status']=200
        if stage<5:assert x.self_cast_anchor['path']==path and x.self_cast_anchor['request_body']==wire
        if stage in (0,1,3,4):
            summon=stage<2;pocket,slot=((5,0),(1,1),(1,1),(5,0))[(0,1,3,4).index(stage)]
            after,rows,_=t.transfer(before,whole,pocket,slot,summon=summon)
            after['world']['pet_operation']['request_id']=wire['request_id']
            proof=d.positive_lifecycle(before,after,body,wire['request_id'],d.preparation_lifecycle(before,whole),rows,
                summon=summon,pocket_slot=pocket,active_slot=slot)
            # Actual public() keys/values are checked by lifecycle_proofs, not invented fixture schemas.
            key='summon_proofs' if summon else 'recall_proofs';x.report.setdefault(key,[]).append(proof)
            suffix='_target' if slot==1 else '';frozen_step(x,('summon_result' if summon else 'recall_result')+suffix,after)
            d.positive_other_compare(x,before,after,'synthetic_lifecycle_'+str(stage),lifecycle=proof)
            s=after;whole+=rows
        elif stage==2:
            rows=[dict(r,received_ms=s['bridge_ms']+3+i) for i,r in enumerate(t.old.rows(*t.channels(s),epoch=s['epoch']))]
            pure=d.positive_proof(before,body,wire['request_id'],rows,other_pet=True)['replayed']
            op=dict(pure,epoch=s['epoch'],started_ms=s['bridge_ms']+1,write_started_ms=s['bridge_ms']+2,cooldown_until=s['bridge_ms']+5002)
            proof=d.positive_proof(before,body,wire['request_id'],rows,op,other_pet=True)
            life=d.preparation_lifecycle(before,whole);life.apply(bytes.fromhex(rows[0]['data']),s['epoch'],life.snapshot()['last_sequence']+1)
            s=deepcopy(before);s['world']['pets']=d._rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
            s['bridge_ms']+=6;s['packet_counts']['zone:send:152']=1;s['pet_positive_operation']=op
            x.report.update(cast_receipt=op,raw_proofs=proof,actual_outcome='result_observed',hard_refresh_zero_POST=True)
            frozen_step(x,'cast_result',s);frozen_step(x,'hard_refreshed',s);whole+=rows
        else:
            assert x.recovery is not None and x.resync_stages=={'post_resync'}
    results['six_ordered_prewrite_and_dispatch_guards_real_public_receipts']='passed'
    results['same_path_two_distinct_complete_anchors']='passed'
    # Each guard gets a new synthetic object so rejection errors cannot mask a later check.
    for item in stages:
        stage=item['stage'];s0=item['state'];path=item['path']
        for mutation in ('wrong_body','wrong_epoch','expired','prior_error'):
            q=state_session(C,s0,item['report']);body=deepcopy(item['body']);s1=deepcopy(s0)
            if mutation=='wrong_body':body['extra']=1
            if mutation=='wrong_epoch':s1['epoch']+=1
            if mutation=='prior_error':q.report['errors'].append({'type':'prior'})
            if mutation=='expired':lease['expires_at_utc']='2000-01-01T00:00:00+00:00'
            try:q.prewrite(path,body,s1)
            except (AssertionError,KeyError,ValueError):pass
            else:raise AssertionError(('invalid guard passed',stage,mutation))
            finally:lease['expires_at_utc']='2999-01-01T00:00:00+00:00'
    for item in stages[1:]:
        q=state_session(C,item['state'],item['report'])
        key='recall_proofs' if item['stage']>=4 else 'summon_proofs'
        q.report[key]=[]
        try:q.prewrite(item['path'],item['body'],item['state'])
        except AssertionError:pass
        else:raise AssertionError(('missing proof passed',item['stage']))
    item=stages[3]
    for mutate in (lambda r:r.update(actual_outcome='unconfirmed'),lambda r:r['raw_proofs'].update(write_baseline_verified=False),
                   lambda r:r['cast_receipt'].update(kind='pet_positive_self'),lambda r:r.update(hard_refresh_zero_POST=False)):
        q=state_session(C,item['state'],item['report']);mutate(q.report)
        try:q.prewrite(item['path'],item['body'],item['state'])
        except AssertionError:pass
        else:raise AssertionError('Invalid resolved-cast gate passed')
    results['bad_body_epoch_expiry_error_proof_cast_kind_and_unknown_rejected']='passed'
    # Auto cleanup after the SECOND same-path recall must bind exactly its body.
    item=stages[4];old=item['state'];new=deepcopy(old);new.update(epoch=old['epoch']+1,retry=old['retry']+1,
        entry_generation=old['entry_generation']+1,last_event_id=100)
    origin=dict(epoch=old['epoch'],complete=True,roles=['login','manager','zone'])
    new['transport']['last_close']=origin;new['transport']['manager_login_result']=1
    events=[dict(id=90,type='login_status',epoch=new['epoch'],stage='manager_auth',shape='valid',result=1)]
    def automatic(sent=True,changed_body=False,duplicate=False):
        q=state_session(C,old,item['report']);q.report['requests'].append(dict(path=c.RECALL,body=deepcopy(item['wire'])))
        if not sent:q.report['requests'].pop()
        if changed_body:q.report['requests'][-1]['body']['request_id']='different'
        if duplicate:q.report['requests'].append(deepcopy(q.report['requests'][-1]))
        q.self_cast_anchor=dict(path=c.RECALL,before=deepcopy(old),offset=0,request_body=deepcopy(item['wire']),origin_close=origin)
        q.page.evaluate.return_value=deepcopy(new);return q
    with patch.object(c.m,'metadata',return_value=events):
        q=automatic();snew=q.state();assert q.cleanup_only and q.auto_cleanup['accepted'] and q.context['epoch']==new['epoch']
        assert q.recovery is None and not q.resync_stages
        lease['expires_at_utc']='2000-01-01T00:00:00+00:00';q.deadline=0
        def exact_close(path,body,action,**kwargs):
            assert path=='/api/logout' and body=={}
            q.prewrite(path,body,q.state());q.armed=(path,{},False);r=route(path,{})
            q.guard(r);assert r.continue_.called and not r.abort.called
            cl=q.closing;q.page.evaluate.return_value=dict(mode='standalone',phase='offline',epoch=cl['public']+1,retry=cl['retry'],
                connected=False,ready=False,world=None,pending=None,latest=[],transport=dict(zone_connections=0,handoffs=[],
                    last_close=dict(epoch=cl['attempt'],complete=True,roles=cl['roles'])))
        q.write=exact_close;q.close()
        assert q.report['normal_close_verified'] and q.report['requests'][-1]['path']=='/api/logout'
        lease['expires_at_utc']='2999-01-01T00:00:00+00:00'
        for kw in (dict(sent=False),dict(changed_body=True),dict(duplicate=True)):
            q=automatic(**kw);q.state();assert q.auto_cleanup is None and q.context['epoch']==old['epoch']
        for mutation in ('role','close'):
            q=automatic();bad=deepcopy(new)
            if mutation=='role':bad['world']['player']['name']='other'
            else:bad['transport']['last_close']=dict(origin,epoch=999)
            q.page.evaluate.return_value=bad
            try:q.state()
            except AssertionError:pass
            else:raise AssertionError('Wrong automatic owner adopted')
    results['second_same_path_auto_recovery_exact_body_only_and_cleanup_after_expiry']='passed'
    results['unmatched_duplicate_unsent_anchor_wrong_role_close_rejected']='passed'

results['test_driver_source']=str(Path(d.__file__))
results['candidate_sha256']=hashlib.sha256((OUT/'t1094_other_cast_root.py').read_bytes()).hexdigest()
(OUT/'probe-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(results,ensure_ascii=False,indent=2))
