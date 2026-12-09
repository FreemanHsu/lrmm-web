from pathlib import Path
src=Path('/Users/jun/Repos/lrmm-web/var/t1086_recall_continuation.py').read_text()
src=src.replace('from copy import deepcopy','from copy import deepcopy\nfrom functools import partial\nimport time\nimport hashlib')
src=src.replace("SELF='var/t1086_recall_continuation.py'","SELF='var/t1098_recall_continuation.py'")
src=src.replace("REPORT='var/t1081-pet18-self-actual01/report.json'","REPORT='var/t1090-pet18-other-actual01/report.json'")
src=src.replace("PROOF='var/t1086-continuation-proof.json'","PROOF='var/t1098-continuation-proof.json'\nAUDIT='var/t1097-root-audit01.json'\nREVIEW='docs/evidence/t1097-other-actual-review/report.json'\nMETADATA='var/t1091_metadata.py'\nDEPLOYMENT=ROOT/'var/t1091-deployment01.json'\nDEPLOYMENT_PURPOSE='T1091 load pet18 other-pet backend, own loopback only'\nMETADATA_CAP=16*1024*1024")
src=src.replace("OUT='var/t1081-pet18-self-actual02'","OUT='var/t1090-pet18-other-actual02'")
src=src.replace("var/t1086-runtime01.json","var/t1098-runtime01.json").replace("var/t1086-lease01-active.json","var/t1098-lease01-active.json")
src=src.replace("T1086 slot2 recall current278 after recorded self failure, then recovery; zero cast/summon/move","T1098 slot2 remaining caster278 recall0 to5 after other18; one recovery; zero cast/summon/target recall/move")
src=src.replace('EXTRAS=(SELF,REPORT,PROOF)','EXTRAS=(SELF,REPORT,PROOF,AUDIT,REVIEW,METADATA)\nd.EXTRA=tuple(p for p in d.EXTRA if p not in (w.REPORT,w.PROOF))')
a=src.index('def baseline(args=None):');b=src.index('\ndef build_session',a)
src=src[:a]+'''def baseline(args=None):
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

''' +src[b:]
src=src.replace("limits=dict(max_seconds=600", "original_other_outcome='result_observed',metadata_max_bytes=METADATA_CAP,\n                limits=dict(max_seconds=600")
src=src.replace("and not self.report['errors'] and self.recovery is None", "and not self.report['errors'] and not self.cleanup_only and self.recovery is None")
src=src.replace("pet=d.positive_scope(s,active=True,self_pet=True)","pet=d.positive_scope(s,active=True,other_pet=True)")
src=src.replace("d.positive_scope(s,self_pet=True)","d.positive_scope(s,other_pet=True)")
# Complete full-assets comparison at both pre-arm and dispatch boundaries.
src=src.replace("wanted=dict(epoch=s['epoch'],active_slot=0,expected_source=pet)","continuation_compare(self,self.report['continuation_fresh'],s,'root_recall_gate'+('_dispatch' if dispatch else ''),before_key='0:0',after_key='0:0',self_pet=True,exact_origin=True)\n                wanted=dict(epoch=s['epoch'],active_slot=0,expected_source=pet)")
src=src.replace("if dispatch:\n                    self.resync_stages.add('post_resync')", "d.require(not any(q['path']=='/api/resync' for q in self.report['requests']), 'Only one explicit recovery')\n                continuation_compare(self,self.report['continuation_recalled'],s,'root_recovery_gate'+('_dispatch' if dispatch else ''),exact_selected=True,self_pet=True)\n                if dispatch:\n                    self.resync_stages.add('post_resync')")
a=src.index('def continuation(')
src=src[:a]+'''def continuation_compare(x, reference, current, label, **kwargs):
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
    # Deliberately retain old comparator's strict other_pet_origins. A cross-entry
    #96..99 difference is recorded then stops; no blanket origin normalization.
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

''' +src[a:]
src=src.replace("initial=deepcopy(s);x.panel('pets');x.page.locator('#pet-recall-source').select_option('0')", "initial=deepcopy(s);x.report['continuation_fresh']=deepcopy(s);x.panel('pets');chosen=stage_recall(x)")
src=src.replace("before=x.snapshot('before_recall');pet=d.positive_scope(before,active=True,self_pet=True)", "before=x.snapshot('before_recall');pet=d.positive_scope(before,active=True,other_pet=True)\n    d.require(chosen['epoch']==before['epoch'] and w.strict_equal(chosen['source'],pet) and w.strict_equal(chosen['current'],pet), 'Selected full source must match exact new snapshot')")
src=src.replace('d.positive_compare(x,','continuation_compare(x,')
# Restore wrapper delegation (not recursive).
src=src.replace('return continuation_compare(x,reference,current,label,**kwargs)','return d.positive_compare(x,reference,current,label,**kwargs)')
src=src.replace("recalled=deepcopy(s);s=d.positive_resync", "recalled=deepcopy(s);x.report['continuation_recalled']=deepcopy(s);x.save();s=d.positive_resync")
src=src.replace("r=read(loading.DEPLOYMENT);s=loading.local(r)","r=read(DEPLOYMENT);s=loading.local(r,expected_purpose=DEPLOYMENT_PURPOSE)")
src=src.replace('sha(loading.DEPLOYMENT)','sha(DEPLOYMENT)')
src=src.replace("continuation_sha256=sha(ROOT/SELF),deployment_sha256", "continuation_sha256=sha(ROOT/SELF),metadata_sha256=sha(ROOT/METADATA),metadata_max_bytes=METADATA_CAP,deployment_sha256")
src=src.replace("before_offline_epoch=s['epoch']", "metadata_sha256=sha(ROOT/METADATA),metadata_max_bytes=METADATA_CAP,before_offline_epoch=s['epoch']")
src=src.replace('s=loading.local(r)\n','s=loading.local(r,expected_purpose=DEPLOYMENT_PURPOSE)\n')
src=src.replace("state,_=baseline();now=", "m.metadata=partial(w.module('t1098_metadata',METADATA).metadata,max_bytes=METADATA_CAP)\n    state,_=baseline();now=")
src=src.replace("d.require(now<dt.datetime.fromisoformat(lease['expires_at_utc'])", "d.require(type(lease['metadata_max_bytes']) is int and lease['metadata_max_bytes']==r['metadata_max_bytes']==METADATA_CAP\n        and lease['metadata_sha256']==r['metadata_sha256']==sha(ROOT/METADATA),'Pinned explicit16MiB metadata required')\n    d.require(now<dt.datetime.fromisoformat(lease['expires_at_utc'])")
src=src.replace('Root-only continuation: reuse existing positive lifecycle and recovery, never cast.', 'UNEXECUTED T1098 candidate adapted from T1086: existing lifecycle/auth/recovery, never cast.')
Path('/private/tmp/t1098-recall-preparation/t1098_recall_continuation.py').write_text(src)
