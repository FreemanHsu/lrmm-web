"""Candidate root lease/guard only; T1090 owns the normal UI game flow.

Requires the two separately reviewed compatibility patches. Import is offline;
only explicit root --prepare/--execute may call the existing local verifier.
"""
from copy import deepcopy
from functools import partial
from pathlib import Path
from types import SimpleNamespace
import datetime as dt
import importlib.util
import json
import sys

ROOT=Path('/Users/jun/Repos/lrmm-web')
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('t1094_existing_envelope',ROOT/'var/t1084_self_cast_root.py')
w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
d,m,loading=w.d,w.m,w.loading
sha,read,put=w.sha,w.read,w.put
SELF='var/t1094_other_cast_root.py'
WRAPPER='var/t1084_self_cast_root.py'
METADATA='var/t1091_metadata.py'
DEPLOYMENT=ROOT/'var/t1091-deployment01.json'
DEPLOYMENT_PURPOSE='T1091 load pet18 other-pet backend, own loopback only'
REPORT='var/t1094-baseline-report.json'
PROOF='var/t1094-baseline-proof.json'
RUNTIME=ROOT/'var/t1094-runtime01.json'
LEASE=ROOT/'var/t1094-lease01-active.json'
OUT='var/t1090-pet18-other-actual01'
PURPOSE='T1094 slot2 one pet18 other-pet cast on057; two summons and ordered recalls, no move or revive'
METADATA_CAP=16*1024*1024
LIMITS=dict(max_logins=1,max_select=1,max_summon=2,max_cast=1,max_recall=2,max_resync=1,max_close=1,max_move=0,max_revive=0)
w.RUNTIME=RUNTIME;w.LEASE=LEASE;w.PURPOSE=PURPOSE
# Drop only obsolete baseline inputs inherited from the self wrapper.
d.EXTRA=tuple(p for p in d.EXTRA if p not in (w.REPORT,w.PROOF))+(SELF,METADATA,REPORT,PROOF)
OTHER_EXTRA=('tests/unit/test_pet_positive_other_live_driver.py','docs/tasks/T1090-pet18-other-live-mode.md')
ALL_EXTRA=d.EXTRA+d.POSITIVE_EXTRA+OTHER_EXTRA+(REPORT,PROOF)
SUMMON='/api/pets/summon';RECALL='/api/pets/recall';RESYNC='/api/resync'
CLOSES=('/api/logout','/api/characters/cancel')
AUTH=('/api/login','/api/characters/select')+CLOSES
SCHEDULE=(SUMMON,SUMMON,d.POSITIVE_PATH,RECALL,RECALL,RESYNC)


def arguments():
    return SimpleNamespace(self_pet=False,other_pet=True,baseline_report=REPORT,baseline_sha256=sha(ROOT/REPORT),
        baseline_proof=PROOF,baseline_proof_sha256=sha(ROOT/PROOF))


def driver_ready():
    d.require(hasattr(d,'positive_other_scope') and hasattr(d,'positive_other_compare')
        and tuple(getattr(d,'POSITIVE_OTHER_EXTRA',()))==OTHER_EXTRA,'Reviewed T1090 driver must be integrated first')


def snapshot(report,label):
    states=[q['state'] for q in report['steps'] if q['step']==label]
    d.require(len(states)==1,'One frozen '+label+' snapshot required')
    return states[0]


def lifecycle_proofs(report,path,count,epoch):
    """Bind each already-verified reducer proof to its own request and snapshots."""
    summon=path==SUMMON
    proofs=report.get('summon_proofs' if summon else 'recall_proofs',[])
    requests=[q for q in report['requests'] if q['path']==path]
    d.require(type(proofs) is list and len(proofs)==len(requests)==count,'Complete ordered lifecycle proof array required')
    pairs=((5,0,''),(1,1,'_target')) if summon else ((1,1,'_target'),(5,0,''))
    latest=None
    for (pocket,slot,suffix),request,proof in zip(pairs,requests,proofs):
        body=request['body'];receipt=proof['receipt']
        before=snapshot(report,('before_summon' if summon else 'before_recall')+suffix)
        after=snapshot(report,('summon_result' if summon else 'recall_result')+suffix)
        key=('1:' if summon else '0:')+str(pocket if summon else slot)
        wanted=dict(epoch=epoch,active_slot=slot,expected_source=before['world']['pets'][key])
        if summon:wanted.update(pocket_slot=pocket,expected_target=None)
        d.require(w.strict_equal({k:v for k,v in body.items() if k!='request_id'},wanted)
            and before['epoch']==after['epoch']==epoch,'Lifecycle request/source/epoch differs')
        d.require(receipt==dict(kind='pet_summon' if summon else 'pet_recall',request_id=body['request_id'],
            pocket_slot=pocket,active_slot=slot,source_generation=body['expected_source']['generation'],epoch=epoch,status='confirmed'),
            'Only exact confirmed lifecycle receipt may advance')
        d.require(proof.get('before_pets_sha256')==d.positive_digest(before['world']['pets'])
            and proof.get('after_pets_sha256')==d.positive_digest(after['world']['pets'])
            and proof.get('raw'),'Lifecycle proof must bind complete before/after pet snapshots')
        latest=after
    return latest


def cast_receipt(report,state):
    requests=[q for q in report['requests'] if q['path']==d.POSITIVE_PATH]
    d.require(len(requests)==1 and report.get('hard_refresh_zero_POST') is True,'One cast and read-only hard refresh required')
    request=requests[0];body={k:v for k,v in request['body'].items() if k!='request_id'}
    before=snapshot(report,'before_cast')
    d.require(w.strict_equal(body,d.positive_intent(before,other_pet=True)),'Frozen other target/caster generation differs')
    op=state.get('pet_positive_operation') or {}
    d.require(op==report.get('cast_receipt') and op.get('kind')=='pet_positive_other'
        and op.get('epoch')==state['epoch'] and not op.get('prior_session'),'Current frozen other receipt required')
    outcome=d.positive_verify(op,body,request['body']['request_id'],report['raw_proofs'],other_pet=True)
    d.require(outcome in d.positive_terminals(other_pet=True)-{'unconfirmed'} and report.get('actual_outcome')==outcome,
        'Unconfirmed or unverified cast permits cleanup only')
    return snapshot(report,'hard_refreshed')


def build_session(runtime,lease,baseline):
    driver_ready()
    d.require(type(lease.get('metadata_max_bytes')) is int and lease['metadata_max_bytes']==runtime.get('metadata_max_bytes')==METADATA_CAP
        and sha(ROOT/METADATA)==lease['metadata_sha256']==runtime['metadata_sha256'],'Frozen explicit16MiB metadata policy required')
    reader=w.module('t1094_bounded_metadata',METADATA)
    m.metadata=partial(reader.metadata,max_bytes=lease['metadata_max_bytes'])
    Base=w.build_session(runtime,lease)
    frozen_baseline=deepcopy(baseline)
    class RootOther(Base):
        @property
        def automatic_cleanup_path(self):
            return (self.self_cast_anchor or {}).get('path',d.POSITIVE_PATH)
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            self.report.update(root_scope=PURPOSE,root_envelope_sha256=sha(ROOT/SELF),metadata_max_bytes=METADATA_CAP)
        def snapshot(self,label,state=None):
            # Keep the existing snapshot API without the self-specific shot name.
            s=d.OwnedSession.snapshot(self,label,state)
            if label=='cast_result':self.shot('other-pet-cast-result')
            return s
        def prewrite(self,path,body,s,*,dispatch=False):
            d.require(sha(ROOT/SELF)==lease['envelope_sha256'] and sha(ROOT/WRAPPER)==lease['wrapper_sha256']
                and sha(ROOT/loading.ENVELOPE)==lease['script_sha256'] and sha(ROOT/METADATA)==lease['metadata_sha256']
                and sha(RUNTIME)==lease['runtime_sha256'] and sha(LEASE)==self.report['root_lease_sha256'],
                'Frozen other envelope/runtime/lease changed')
            d.require(path in AUTH+(SUMMON,d.POSITIVE_PATH,RECALL,RESYNC),'Other-pet scope forbids this POST')
            d.positive_budget(self,path)
            d.require(not self.cleanup_only or path in CLOSES,'Automatic recovery permits exact cleanup only')
            if path in AUTH:return super().prewrite(path,body,s,dispatch=dispatch)
            d.require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])
                and not self.report['errors'] and self.recovery is None,'Finite clean owned business window required')
            self.exact(s)
            d.require(s['world']['map']=='057' and s['world']['player']['cell']==lease['owner_cell'],'Fixed057 owner cell required')
            d.positive_other_scope(s)
            prior=[q for q in self.report['requests'] if q['path'] not in AUTH]
            stage=len(prior)
            d.require(stage<len(SCHEDULE) and [q['path'] for q in prior]==list(SCHEDULE[:stage])
                and path==SCHEDULE[stage],'Exactly ordered two summon/one cast/two recall/one resync only')
            if stage<2:
                pocket,slot=((5,0),(1,1))[stage]
                if stage==0:
                    d.positive_scope(s,other_pet=True);comparison=frozen_baseline
                else:
                    comparison=lifecycle_proofs(self.report,SUMMON,1,s['epoch'])
                    d.positive_scope(s,active=True,other_pet=True)
                wanted=dict(epoch=s['epoch'],pocket_slot=pocket,active_slot=slot,
                    expected_source=s['world']['pets']['1:'+str(pocket)],expected_target=None)
            elif stage==2:
                comparison=lifecycle_proofs(self.report,SUMMON,2,s['epoch'])
                d.require(self.report.get('cancel_zero_POST') is True,'Normal other-target preview must have been cancelled without POST')
                wanted=d.positive_intent(s,other_pet=True)
            else:
                lifecycle_proofs(self.report,SUMMON,2,s['epoch'])
                comparison=cast_receipt(self.report,s)
                if stage>=4:comparison=lifecycle_proofs(self.report,RECALL,stage-3,s['epoch'])
                if path==RECALL:
                    slot,pocket=((1,1),(0,5))[stage-3]
                    d.positive_scope(s,active=True,other_pet=True,target_active=slot==1)
                    d.require(next((i for i in range(20) if '1:'+str(i) not in s['world']['pets']),None)==pocket,
                        'Exact current first empty pocket required')
                    wanted=dict(epoch=s['epoch'],active_slot=slot,expected_source=s['world']['pets']['0:'+str(slot)])
                else:
                    d.positive_scope(s,other_pet=True)
                    d.require('post_resync' not in self.resync_stages,'Only one explicit post-recall recovery')
                    wanted=dict(epoch=s['epoch'])
            d.positive_other_compare(self,comparison,s,'root_write_gate_'+str(stage)+('_dispatch' if dispatch else ''))
            fields=set(wanted)|({'request_id'} if dispatch and path!=RESYNC else set())
            d.require(type(body) is dict and set(body)==fields
                and w.strict_equal({k:v for k,v in body.items() if k!='request_id'},wanted),'Current complete other-pet intent changed')
            if dispatch and path==RESYNC:
                self.resync_stages.add('post_resync')
                self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},
                    origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
            elif dispatch:
                # Parent guard still checks canonical UUID/body and records before dispatch.
                self.self_cast_anchor=dict(path=path,before=deepcopy(s),offset=m.complete_offset(self.journal),request_body=deepcopy(body),
                    origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
    return RootOther


def main():
    d.require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode required')
    driver_ready();baseline,_=d.positive_reference(arguments())
    if sys.argv[1:]==['--prepare']:
        r=read(DEPLOYMENT);s=loading.local(r,expected_purpose=DEPLOYMENT_PURPOSE);now=dt.datetime.now(dt.timezone.utc)
        r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=d.source_hashes(ALL_EXTRA),
            envelope_sha256=sha(ROOT/SELF),wrapper_sha256=sha(ROOT/WRAPPER),metadata_sha256=sha(ROOT/METADATA),
            metadata_max_bytes=METADATA_CAP,deployment_sha256=sha(DEPLOYMENT))
        put(RUNTIME,r)
        put(LEASE,dict(owner='root',status='active',character=m.CHARACTER,slot=2,purpose=PURPOSE,**LIMITS,
            metadata_max_bytes=METADATA_CAP,metadata_sha256=r['metadata_sha256'],script_sha256=sha(ROOT/loading.ENVELOPE),
            wrapper_sha256=sha(ROOT/WRAPPER),envelope_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),
            issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),
            before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],gateway_pid=r['gateway_pid'],
            owner_cell=baseline['world']['player']['cell'],baseline_state_sha256=d.positive_digest(baseline),
            expected_end='One other outcome preserved; target recall1 then caster recall5; one recovery; exact own close; no repeat'))
        print(json.dumps(dict(status='attested',offline_epoch=s['epoch'],game_POSTs=0)));return 0
    d.require(not (ROOT/OUT).exists(),'Fresh output required')
    r,lease=read(RUNTIME),read(LEASE);now=dt.datetime.now(dt.timezone.utc)
    d.require(lease['owner']=='root' and lease['status']=='active' and lease['character']==m.CHARACTER
        and lease['slot']==2 and lease['purpose']==PURPOSE and lease['gateway_pid']==r['gateway_pid'],'Exact active root lease required')
    d.require(all(type(lease[k]) is int and lease[k]==v for k,v in LIMITS.items()),'Finite action limits changed')
    d.require(type(lease['metadata_max_bytes']) is int and lease['metadata_max_bytes']==r['metadata_max_bytes']==METADATA_CAP,
        'Explicit16MiB metadata bound changed')
    d.require(lease['script_sha256']==sha(ROOT/loading.ENVELOPE) and lease['wrapper_sha256']==r['wrapper_sha256']==sha(ROOT/WRAPPER)
        and lease['envelope_sha256']==r['envelope_sha256']==sha(ROOT/SELF) and lease['metadata_sha256']==r['metadata_sha256']==sha(ROOT/METADATA)
        and lease['runtime_sha256']==sha(RUNTIME) and r['deployment_sha256']==sha(DEPLOYMENT),'Frozen execution inputs changed')
    d.require(now<dt.datetime.fromisoformat(lease['expires_at_utc'])
        and 0<=(now-dt.datetime.fromisoformat(r['attested_at_utc'])).total_seconds()<120,'Fresh finite attestation required')
    d.require(d.source_hashes(ALL_EXTRA)==r['driver_source_sha256'],'Source changed')
    s=loading.local(r,expected_purpose=DEPLOYMENT_PURPOSE)
    d.require(all(s[k]==r['offline_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport'))
        and lease['before_offline_epoch']==s['epoch'] and lease['before_last_close']==s['transport']['last_close'],'Exclusive offline changed')
    d.require(lease['owner_cell']==baseline['world']['player']['cell'] and lease['baseline_state_sha256']==d.positive_digest(baseline),'Pinned baseline changed')
    d.PositiveOwnedSession=build_session(r,lease,baseline);a=arguments()
    sys.argv=[d.__file__,'--positive18','--other-pet','--execute','--gateway-pid',str(r['gateway_pid']),'--output',OUT]
    for key in ('baseline_report','baseline_sha256','baseline_proof','baseline_proof_sha256'):
        sys.argv.extend(['--'+key.replace('_','-'),getattr(a,key)])
    return d.positive_main()

if __name__=='__main__':raise SystemExit(main())
