"""UNEXECUTED T1098 candidate adapted from T1086: existing lifecycle/auth/recovery, never cast."""
from copy import deepcopy
from functools import partial
import time
import hashlib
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
SELF='var/t1098_recall_continuation.py'
OLD_WRAPPER='var/t1084_self_cast_root.py'
REPORT='var/t1090-pet18-other-actual01/report.json'
PROOF='var/t1098-continuation-proof.json'
AUDIT='var/t1097-root-audit01.json'
REVIEW='docs/evidence/t1097-other-actual-review/report.json'
METADATA='var/t1091_metadata.py'
DEPLOYMENT=ROOT/'var/t1091-deployment01.json'
DEPLOYMENT_PURPOSE='T1091 load pet18 other-pet backend, own loopback only'
METADATA_CAP=16*1024*1024
OUT='var/t1090-pet18-other-actual02'
RUNTIME=ROOT/'var/t1098-runtime01.json';LEASE=ROOT/'var/t1098-lease01-active.json'
PURPOSE='T1098 slot2 remaining caster278 recall0 to5 after other18; one recovery; zero cast/summon/target recall/move'
w.RUNTIME=RUNTIME;w.LEASE=LEASE;w.PURPOSE=PURPOSE
EXTRAS=(SELF,REPORT,PROOF,AUDIT,REVIEW,METADATA,'tests/unit/test_pet_positive_self_live_driver.py')
d.EXTRA=tuple(p for p in d.EXTRA if p not in (w.REPORT,w.PROOF))
d.EXTRA=d.EXTRA+EXTRAS
ALL_EXTRA=d.EXTRA+d.POSITIVE_EXTRA+d.POSITIVE_OTHER_EXTRA+(REPORT,PROOF)

def baseline(args=None):
    r,p=read(ROOT/REPORT),read(ROOT/PROOF)
    d.require(p['status']=='verified_other_cast_remaining_caster_recall' and p['report_sha256']==sha(ROOT/REPORT)
        and p['root_audit_sha256']==sha(ROOT/AUDIT) and p['independent_review_sha256']==sha(ROOT/REVIEW)
        and p['full_other_assets_verified'] is True and p['normal_close_verified'] is True
        and p['original_report_failed'] is True and p['no_recast'] is True
        and p['global_active_vital_debt_resolved'] is False
        and r['status']=='failed' and r['ended_offline'] is True and r['normal_close_verified'] is True
        and r['actual_outcome']=='result_observed' and not r.get('cleanup_error'), 'Pinned reviewed partial other run required')
    paths=[q['path'] for q in r['requests']]
    d.require(paths==['/api/login','/api/characters/select','/api/pets/summon','/api/pets/summon',d.POSITIVE_PATH,'/api/pets/recall','/api/logout'], 'Exact prior partial other sequence required')
    d.require(r['requests'][5]['body']['active_slot']==1 and len(r['recall_proofs'])==1
        and r['recall_proofs'][0]['receipt']['active_slot']==1
        and r['recall_proofs'][0]['receipt']['pocket_slot']==1
        and r['recall_proofs'][0]['receipt']['status']=='confirmed'
        and r['cast_receipt']['kind']=='pet_positive_other' and r['cast_receipt']['status']=='result_observed', 'Do not repeat completed target recall/cast')
    states=[q['state'] for q in r['steps'] if q['step']==p['baseline_step']]
    d.require(p['baseline_step']=='failed_current' and len(states)==1
        and d.positive_digest(states[0])==p['baseline_state_sha256'],'Pinned final active preimage required')
    d.positive_scope(states[0],active=True,other_pet=True)
    return deepcopy(states[0]),(REPORT,PROOF,AUDIT,REVIEW)


def build_session(runtime,lease):
    Base=w.build_session(runtime,lease)
    class RecallOnly(Base):
        automatic_cleanup_path='/api/pets/recall'
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            self.report.update(continuation_of=REPORT,continuation_sha256=sha(ROOT/SELF),actual_outcome='recall_not_attempted',
                original_other_outcome='result_observed',metadata_max_bytes=METADATA_CAP,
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
                and not self.report['errors'] and not self.cleanup_only and self.recovery is None,'Finite clean current continuation only')
            self.exact(s)
            d.require(s['world']['map']=='057' and s['world']['player']['cell']==lease['owner_cell'],'Fixed owner map/cell')
            if path=='/api/pets/recall':
                d.require(not any(q['path']=='/api/pets/recall' for q in self.report['requests']), 'Only one remaining caster recall')
                pet=d.positive_scope(s,active=True,other_pet=True)
                d.require(pet['stats'][11]==pet['stats'][13] and pet['hp']>=self.report['continuation_fresh']['world']['pets']['0:0']['hp'], 'Full MP and non-regressed source HP before recall')
                d.require(self.report.get('fresh_continuation_assets_verified') is True
                    and next((i for i in range(20) if '1:'+str(i) not in s['world']['pets']),None)==5,'Fresh assets and exact empty5 required')
                continuation_compare(self,self.report['continuation_fresh'],s,'root_recall_gate'+('_dispatch' if dispatch else ''),before_key='0:0',after_key='0:0',self_pet=True,exact_origin=True)
                wanted=dict(epoch=s['epoch'],active_slot=0,expected_source=pet)
                d.require(set(body)==set(wanted)|({'request_id'} if dispatch else set())
                    and w.strict_equal({k:v for k,v in body.items() if k!='request_id'},wanted),'Exact current278 recall only')
                if dispatch:
                    self.self_cast_anchor=dict(before=deepcopy(s),offset=m.complete_offset(self.journal),request_body=deepcopy(body),
                        origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
            else:
                d.positive_scope(s,other_pet=True)
                d.require(body=={'epoch':s['epoch']} and self.report.get('recall_proof',{}).get('receipt',{}).get('status')=='confirmed'
                    and 'post_resync' not in self.resync_stages,'Only one confirmed recall recovery')
                d.require(not any(q['path']=='/api/resync' for q in self.report['requests']), 'Only one explicit recovery')
                continuation_compare(self,self.report['continuation_recalled'],s,'root_recovery_gate'+('_dispatch' if dispatch else ''),exact_selected=True,self_pet=True)
                if dispatch:
                    self.resync_stages.add('post_resync')
                    self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},
                        origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
    return RecallOnly

def continuation_compare(x, reference, current, label, **kwargs):
    # Actual full120B and vitals are recorded before the original comparison can fail.
    before_key=kwargs.get('before_key','1:5');after_key=kwargs.get('after_key','1:5')
    records=[]
    for key,pet in reference['world']['pets'].items():
        target=after_key if key==before_key else key
        now=current['world']['pets'].get(target)
        if now is None: continue
        a,b=d.origin_bytes(pet),d.origin_bytes(now)
        records.append(dict(before_key=key,after_key=target,before=a.hex(),after=b.hex(),
            before_sha256=hashlib.sha256(a).hexdigest(),after_sha256=hashlib.sha256(b).hexdigest(),
            offsets=[i for i,(u,v) in enumerate(zip(a,b)) if u!=v],
            before_vitals=pet['stats'][10:14],after_vitals=now['stats'][10:14]))
    x.report.setdefault('continuation_wire_observations',{})[label]=dict(epoch_before=reference['epoch'],epoch_after=current['epoch'],pets=records,
        interpretation='Observation only; selected cross-entry HP/MP normalization is existing debt, not persistence proof')
    x.save()
    # Only fresh_continuation opts into the separately reviewed96..99 helper;
    # same-entry and exact selected recovery comparisons retain their old guards.
    if kwargs.pop('other_recovery',False):
        return d.positive_other_compare(x,reference,current,label)
    return d.positive_compare(x,reference,current,label,**kwargs)

UI_READ = """() => {
 const u=window.petUI,b=document.getElementById('pet-recall-confirm');
 if(!u||!b)return null;
 return {gate:u.gate(),sending:u.sending,flight:!!u.flight,pending:u.v.live.pending?.size??0,
   epoch:u.v.live.epoch,stream:u.v.live.generation,ready:u.v.live.ready,
   validSelection:u.validSelection(),disabled:b.disabled,
   kind:u.selection?.kind??null,active:u.selection?.active??null,pocket:u.selection?.pocket??null,
   source:u.selection?.source??null,current:u.world?.pets?.['0:0']??null};
}"""

def stage_recall(x):
    # One bounded read-only settle, then one ordinary change event, before arm.
    deadline=time.monotonic()+40
    start=x.state();x.exact(start)
    def full(q):
        x.exact(q)
        pet=d.positive_scope(q,active=True,other_pet=True)
        d.require(pet['stats'][10]>=start['world']['pets']['0:0']['stats'][10] and pet['stats'][11]>=start['world']['pets']['0:0']['stats'][11], 'No vital regression during read-only settle')
        return q['epoch']==start['epoch'] and pet['stats'][11]==pet['stats'][13]
    settled=x.wait(full,timeout=40);x.snapshot('recall_mp_settled',settled)
    x.page.wait_for_function("""() => {const u=window.petUI,p=u?.world?.pets?.['0:0'];
      return !!u&&!u.gate()&&!u.sending&&!u.flight&&p?.stats?.[11]===p?.stats?.[13];}""",
      timeout=max(1,int((deadline-time.monotonic())*1000)))
    pre=x.page.evaluate(UI_READ)
    d.require(pre and not pre['gate'] and not pre['sending'] and not pre['flight'] and pre['pending']==0,
        'Normal UI must settle before one choice')
    x.report['recall_ui_before_choice']=pre;x.save()
    x.page.locator('#pet-recall-source').select_option('0',timeout=1000)
    x.page.locator('#pet-recall-confirm').scroll_into_view_if_needed(timeout=1000)
    chosen=x.page.evaluate(UI_READ)
    x.report['recall_ui_after_choice']=chosen;x.save()
    d.require(chosen and chosen['validSelection'] and not chosen['disabled'] and not chosen['gate']
        and not chosen['sending'] and not chosen['flight'] and chosen['pending']==0
        and chosen['kind']=='pet_recall' and chosen['active']==0 and chosen['pocket']==5,
        'One normal recall choice must be enabled; no retry')
    return chosen

def continuation(x,raw,reference,**kwargs):
    d.require(not kwargs.get('revive') and kwargs.get('other_pet') is True and not kwargs.get('self_pet'),'Explicit recall-only other continuation')
    x.report.update(self_pet=False,other_pet=True,continuation_only=True);capture=raw.stat().st_size
    x.page.goto(d.ORIGIN+'/',wait_until='domcontentloaded');x.page.wait_for_function('!!window.petUI && !!window.worldPreview?.live')
    x.select_owned_character(2,m.CHARACTER);s=x.wait(d.ready);x.snapshot('fresh_entry',s)
    d.require(d.writes(s)=={'zone:send:100':1,'zone:send:105':1},'Fresh entry replayed business')
    d.positive_scope(s,active=True,other_pet=True)
    continuation_compare(x,reference,s,'fresh_continuation',before_key='0:0',after_key='0:0',self_pet=True,allow_cross_entry_packet_fields=True)
    x.report['fresh_continuation_assets_verified']=True;x.save()
    initial=deepcopy(s);x.report['continuation_fresh']=deepcopy(s);x.panel('pets');chosen=stage_recall(x)
    offset=raw.stat().st_size
    before=x.snapshot('before_recall');pet=d.positive_scope(before,active=True,other_pet=True)
    d.require(chosen['epoch']==before['epoch'] and w.strict_equal(chosen['source'],pet) and w.strict_equal(chosen['current'],pet), 'Selected full source must match exact new snapshot')
    continuation_compare(x,initial,before,'before_recall_assets',before_key='0:0',after_key='0:0',self_pet=True,exact_origin=True)
    body=dict(epoch=before['epoch'],active_slot=0,expected_source=pet)
    life=d.preparation_lifecycle(before,d.read_rows(raw,capture))
    armed_view=x.page.evaluate(UI_READ);x.report['recall_ui_before_arm']=armed_view;x.save()
    d.require(armed_view and armed_view['validSelection'] and not armed_view['disabled'] and not armed_view['gate']
        and not armed_view['flight'] and not armed_view['sending'] and armed_view['pending']==0
        and armed_view['kind']=='pet_recall' and armed_view['active']==0 and armed_view['pocket']==5
        and armed_view['epoch']==before['epoch'] and w.strict_equal(armed_view['source'],pet)
        and w.strict_equal(armed_view['current'],pet),'Normal UI source changed before arm; stop without retry')
    d.positive_once(x,'/api/pets/recall',body,'#pet-recall-confirm');rid=x.report['requests'][-1]['body']['request_id']
    s=x.wait(lambda q:d.pet_terminal(q,rid),timeout=15);x.snapshot('recall_result',s)
    x.report['recall_proof']=d.positive_lifecycle(before,s,body,rid,life,d.read_rows(raw,offset),summon=False)
    x.report['actual_outcome']='recall_confirmed';x.save()
    d.positive_scope(s,other_pet=True);continuation_compare(x,initial,s,'recalled',before_key='0:0',self_pet=True)
    recalled=deepcopy(s);x.report['continuation_recalled']=deepcopy(s);x.save();s=d.positive_resync(x,s,'recovered');d.positive_scope(s,other_pet=True)
    continuation_compare(x,recalled,s,'recovered_from_recall',other_recovery=True)
    x.snapshot('final_assets',s);x.shot('recalled-and-recovered');x.close()
    x.report['actual_outcome']='recall_and_recovery_observed';x.save()

def main():
    d.require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode')
    m.metadata=partial(w.module('t1098_metadata',METADATA).metadata,max_bytes=METADATA_CAP)
    state,_=baseline();now=dt.datetime.now(dt.timezone.utc)
    if sys.argv[1:]==['--prepare']:
        r=read(DEPLOYMENT);s=loading.local(r,expected_purpose=DEPLOYMENT_PURPOSE)
        r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=d.source_hashes(ALL_EXTRA),
            continuation_sha256=sha(ROOT/SELF),metadata_sha256=sha(ROOT/METADATA),metadata_max_bytes=METADATA_CAP,deployment_sha256=sha(DEPLOYMENT))
        put(RUNTIME,r)
        put(LEASE,dict(owner='root',status='active',character=m.CHARACTER,slot=2,purpose=PURPOSE,
            max_logins=1,max_recall=1,max_resync=1,max_cast=0,max_summon=0,max_move=0,max_revive=0,
            script_sha256=sha(ROOT/loading.ENVELOPE),wrapper_sha256=sha(ROOT/OLD_WRAPPER),continuation_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),
            issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),
            metadata_sha256=sha(ROOT/METADATA),metadata_max_bytes=METADATA_CAP,before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],gateway_pid=r['gateway_pid'],
            owner_cell=state['world']['player']['cell'],baseline_state_sha256=d.positive_digest(state),
            expected_end='One normal recall/recovery/close; no skill or repeat summon'))
        print(json.dumps(dict(status='attested',offline_epoch=s['epoch'],game_POSTs=0)));return 0
    r,lease=read(RUNTIME),read(LEASE)
    d.require(not (ROOT/OUT).exists() and lease['owner']=='root' and lease['status']=='active' and lease['character']==m.CHARACTER
        and lease['slot']==2 and lease['purpose']==PURPOSE and lease['gateway_pid']==r['gateway_pid'],'Fresh own continuation only')
    d.require(all(type(lease[k]) is int and lease[k]==v for k,v in dict(max_logins=1,max_recall=1,max_resync=1,max_cast=0,max_summon=0,max_move=0,max_revive=0).items()),'Finite zero-cast limits')
    d.require(lease['script_sha256']==sha(ROOT/loading.ENVELOPE) and lease['wrapper_sha256']==sha(ROOT/OLD_WRAPPER)
        and lease['continuation_sha256']==r['continuation_sha256']==sha(ROOT/SELF) and lease['runtime_sha256']==sha(RUNTIME)
        and r['deployment_sha256']==sha(DEPLOYMENT),'Pinned continuation changed')
    d.require(type(lease['metadata_max_bytes']) is int and lease['metadata_max_bytes']==r['metadata_max_bytes']==METADATA_CAP
        and lease['metadata_sha256']==r['metadata_sha256']==sha(ROOT/METADATA),'Pinned explicit16MiB metadata required')
    d.require(now<dt.datetime.fromisoformat(lease['expires_at_utc']) and 0<=(now-dt.datetime.fromisoformat(r['attested_at_utc'])).total_seconds()<120,'Fresh attestation')
    d.require(d.source_hashes(ALL_EXTRA)==r['driver_source_sha256'],'Source changed')
    s=loading.local(r,expected_purpose=DEPLOYMENT_PURPOSE)
    d.require(all(s[k]==r['offline_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport'))
        and lease['before_offline_epoch']==s['epoch'] and lease['before_last_close']==s['transport']['last_close'],'Exclusive offline changed')
    d.require(lease['owner_cell']==state['world']['player']['cell'] and lease['baseline_state_sha256']==d.positive_digest(state),'Reference changed')
    d.PositiveOwnedSession=build_session(r,lease);d.positive_reference=baseline;d.positive_run=continuation
    sys.argv=[d.__file__,'--positive18','--other-pet','--execute','--gateway-pid',str(r['gateway_pid']),'--output',OUT,
        '--baseline-report',REPORT,'--baseline-sha256',sha(ROOT/REPORT),'--baseline-proof',PROOF,'--baseline-proof-sha256',sha(ROOT/PROOF)]
    return d.positive_main()

if __name__=='__main__':raise SystemExit(main())
