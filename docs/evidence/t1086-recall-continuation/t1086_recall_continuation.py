"""Root-only continuation: reuse existing positive lifecycle and recovery, never cast."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import datetime as dt
import importlib.util
import json
import sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('t1086_existing_envelope',ROOT/'var/t1084_self_cast_root.py')
w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
d,m,loading=w.d,w.m,w.loading
sha,read,put=w.sha,w.read,w.put
SELF='var/t1086_recall_continuation.py'
OLD_WRAPPER='var/t1084_self_cast_root.py'
REPORT='var/t1081-pet18-self-actual01/report.json'
PROOF='var/t1086-continuation-proof.json'
OUT='var/t1081-pet18-self-actual02'
RUNTIME=ROOT/'var/t1086-runtime01.json';LEASE=ROOT/'var/t1086-lease01-active.json'
PURPOSE='T1086 slot2 recall current278 after recorded self failure, then recovery; zero cast/summon/move'
w.RUNTIME=RUNTIME;w.LEASE=LEASE;w.PURPOSE=PURPOSE
EXTRAS=(SELF,REPORT,PROOF)
d.EXTRA=d.EXTRA+EXTRAS
ALL_EXTRA=d.EXTRA+d.POSITIVE_EXTRA+d.POSITIVE_SELF_EXTRA+(REPORT,PROOF)

def baseline(args=None):
    r,p=read(ROOT/REPORT),read(ROOT/PROOF)
    d.require(p['status']=='verified_self_cast_failure_continuation' and p['report_sha256']==sha(ROOT/REPORT)
        and p['full_other_assets_verified'] and r['ended_offline'] and r['normal_close_verified']
        and r['actual_outcome']=='failed' and not r.get('cleanup_error'),'Completed actual failure and full root audit required')
    d.require([q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon',d.POSITIVE_PATH,'/api/logout'], 'Prior exact one cast/no recall required')
    states=[q['state'] for q in r['steps'] if q['step']==p['baseline_step']]
    d.require(len(states)==1 and d.positive_digest(states[0])==p['baseline_state_sha256'],'Pinned final active preimage required')
    d.positive_scope(states[0],active=True,self_pet=True)
    return deepcopy(states[0]),(REPORT,PROOF)

def build_session(runtime,lease):
    Base=w.build_session(runtime,lease)
    class RecallOnly(Base):
        automatic_cleanup_path='/api/pets/recall'
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            self.report.update(continuation_of=REPORT,continuation_sha256=sha(ROOT/SELF),actual_outcome='recall_not_attempted',
                limits=dict(max_seconds=600,business_seconds=480,revive=0,summon=0,cast18=0,recall=1,resync=1,move=0,combat=0),
                persistence_debt='Active HP/MP rollback remains unresolved; record fresh values, do not call this fixed')
        def prewrite(self,path,body,s,*,dispatch=False):
            d.require(sha(ROOT/SELF)==lease['continuation_sha256'] and sha(ROOT/OLD_WRAPPER)==lease['wrapper_sha256']
                and sha(LEASE)==self.report['root_lease_sha256'],'Frozen continuation or lease changed')
            d.require(path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout','/api/pets/recall','/api/resync'),'Continuation forbids cast/summon/move/other business')
            if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):
                return super().prewrite(path,body,s,dispatch=dispatch)
            d.positive_budget(self,path)
            d.require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])
                and not self.report['errors'] and self.recovery is None,'Finite clean current continuation only')
            self.exact(s)
            d.require(s['world']['map']=='057' and s['world']['player']['cell']==lease['owner_cell'],'Fixed owner map/cell')
            if path=='/api/pets/recall':
                pet=d.positive_scope(s,active=True,self_pet=True)
                d.require(self.report.get('fresh_continuation_assets_verified') is True
                    and next((i for i in range(20) if '1:'+str(i) not in s['world']['pets']),None)==5,'Fresh assets and exact empty5 required')
                wanted=dict(epoch=s['epoch'],active_slot=0,expected_source=pet)
                d.require(set(body)==set(wanted)|({'request_id'} if dispatch else set())
                    and w.strict_equal({k:v for k,v in body.items() if k!='request_id'},wanted),'Exact current278 recall only')
                if dispatch:
                    self.self_cast_anchor=dict(before=deepcopy(s),offset=m.complete_offset(self.journal),request_body=deepcopy(body),
                        origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
            else:
                d.positive_scope(s,self_pet=True)
                d.require(body=={'epoch':s['epoch']} and self.report.get('recall_proof',{}).get('receipt',{}).get('status')=='confirmed'
                    and 'post_resync' not in self.resync_stages,'Only one confirmed recall recovery')
                if dispatch:
                    self.resync_stages.add('post_resync')
                    self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},
                        origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
    return RecallOnly

def continuation(x,raw,reference,**kwargs):
    d.require(not kwargs.get('revive') and kwargs.get('self_pet') is True,'Explicit recall-only self continuation')
    x.report['self_pet']=True;capture=raw.stat().st_size
    x.page.goto(d.ORIGIN+'/',wait_until='domcontentloaded');x.page.wait_for_function('!!window.petUI && !!window.worldPreview?.live')
    x.select_owned_character(2,m.CHARACTER);s=x.wait(d.ready);x.snapshot('fresh_entry',s)
    d.require(d.writes(s)=={'zone:send:100':1,'zone:send:105':1},'Fresh entry replayed business')
    d.positive_scope(s,active=True,self_pet=True)
    d.positive_compare(x,reference,s,'fresh_continuation',before_key='0:0',after_key='0:0',self_pet=True)
    x.report['fresh_continuation_assets_verified']=True;x.save()
    initial=deepcopy(s);x.panel('pets');x.page.locator('#pet-recall-source').select_option('0')
    offset=raw.stat().st_size
    before=x.snapshot('before_recall');pet=d.positive_scope(before,active=True,self_pet=True)
    d.positive_compare(x,initial,before,'before_recall_assets',before_key='0:0',after_key='0:0',self_pet=True,exact_origin=True)
    body=dict(epoch=before['epoch'],active_slot=0,expected_source=pet)
    life=d.preparation_lifecycle(before,d.read_rows(raw,capture))
    d.positive_once(x,'/api/pets/recall',body,'#pet-recall-confirm');rid=x.report['requests'][-1]['body']['request_id']
    s=x.wait(lambda q:d.pet_terminal(q,rid),timeout=15);x.snapshot('recall_result',s)
    x.report['recall_proof']=d.positive_lifecycle(before,s,body,rid,life,d.read_rows(raw,offset),summon=False)
    x.report['actual_outcome']='recall_confirmed';x.save()
    d.positive_scope(s,self_pet=True);d.positive_compare(x,initial,s,'recalled',before_key='0:0',self_pet=True)
    recalled=deepcopy(s);s=d.positive_resync(x,s,'recovered');d.positive_scope(s,self_pet=True)
    d.positive_compare(x,recalled,s,'recovered_from_recall',exact_selected=True,self_pet=True)
    x.snapshot('final_assets',s);x.shot('recalled-and-recovered');x.close()
    x.report['actual_outcome']='recall_and_recovery_observed';x.save()

def main():
    d.require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode')
    state,_=baseline();now=dt.datetime.now(dt.timezone.utc)
    if sys.argv[1:]==['--prepare']:
        r=read(loading.DEPLOYMENT);s=loading.local(r)
        r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=d.source_hashes(ALL_EXTRA),
            continuation_sha256=sha(ROOT/SELF),deployment_sha256=sha(loading.DEPLOYMENT))
        put(RUNTIME,r)
        put(LEASE,dict(owner='root',status='active',character=m.CHARACTER,slot=2,purpose=PURPOSE,
            max_logins=1,max_recall=1,max_resync=1,max_cast=0,max_summon=0,max_move=0,max_revive=0,
            script_sha256=sha(ROOT/loading.ENVELOPE),wrapper_sha256=sha(ROOT/OLD_WRAPPER),continuation_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),
            issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),
            before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],gateway_pid=r['gateway_pid'],
            owner_cell=state['world']['player']['cell'],baseline_state_sha256=d.positive_digest(state),
            expected_end='One normal recall/recovery/close; no skill or repeat summon'))
        print(json.dumps(dict(status='attested',offline_epoch=s['epoch'],game_POSTs=0)));return 0
    r,lease=read(RUNTIME),read(LEASE)
    d.require(not (ROOT/OUT).exists() and lease['owner']=='root' and lease['status']=='active' and lease['character']==m.CHARACTER
        and lease['slot']==2 and lease['purpose']==PURPOSE and lease['gateway_pid']==r['gateway_pid'],'Fresh own continuation only')
    d.require(all(lease[k]==v for k,v in dict(max_logins=1,max_recall=1,max_resync=1,max_cast=0,max_summon=0,max_move=0,max_revive=0).items()),'Finite zero-cast limits')
    d.require(lease['script_sha256']==sha(ROOT/loading.ENVELOPE) and lease['wrapper_sha256']==sha(ROOT/OLD_WRAPPER)
        and lease['continuation_sha256']==r['continuation_sha256']==sha(ROOT/SELF) and lease['runtime_sha256']==sha(RUNTIME)
        and r['deployment_sha256']==sha(loading.DEPLOYMENT),'Pinned continuation changed')
    d.require(now<dt.datetime.fromisoformat(lease['expires_at_utc']) and 0<=(now-dt.datetime.fromisoformat(r['attested_at_utc'])).total_seconds()<120,'Fresh attestation')
    d.require(d.source_hashes(ALL_EXTRA)==r['driver_source_sha256'],'Source changed')
    s=loading.local(r)
    d.require(all(s[k]==r['offline_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport'))
        and lease['before_offline_epoch']==s['epoch'] and lease['before_last_close']==s['transport']['last_close'],'Exclusive offline changed')
    d.require(lease['owner_cell']==state['world']['player']['cell'] and lease['baseline_state_sha256']==d.positive_digest(state),'Reference changed')
    d.PositiveOwnedSession=build_session(r,lease);d.positive_reference=baseline;d.positive_run=continuation
    sys.argv=[d.__file__,'--positive18','--self-pet','--execute','--gateway-pid',str(r['gateway_pid']),'--output',OUT,
        '--baseline-report',REPORT,'--baseline-sha256',sha(ROOT/REPORT),'--baseline-proof',PROOF,'--baseline-proof-sha256',sha(ROOT/PROOF)]
    return d.positive_main()

if __name__=='__main__':raise SystemExit(main())
