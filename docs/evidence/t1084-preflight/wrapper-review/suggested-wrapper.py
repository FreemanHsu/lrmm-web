"""Root ownership envelope only; gameplay remains T1081's existing driver."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import datetime as dt
import importlib.util
import json
import sys

ROOT=Path('/Users/jun/Repos/lrmm-web')
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_pet_target_live as d
import test_quest2_return_submit_live as recovery
from pet_summon_session import strict_equal

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

loading=module('t1084_loading','var/t1082_observe_slot2.py')
m=loading.m
sha,read,put=loading.sha,loading.read,loading.put
SELF='var/t1084_self_cast_root.py'
OUT='var/t1081-pet18-self-actual01'
REPORT='var/t1082-loading01/report.json'
PROOF='var/t1084-baseline-proof.json'
RUNTIME=ROOT/'var/t1084-runtime01.json'
LEASE=ROOT/'var/t1084-lease01-active.json'
EXTRAS=(SELF,'var/t1082_observe_slot2.py',loading.ENVELOPE,m.AUTH,m.FILTER,REPORT,PROOF)
d.EXTRA=d.EXTRA+EXTRAS
ALL_EXTRA=d.EXTRA+d.POSITIVE_EXTRA+d.POSITIVE_SELF_EXTRA+(REPORT,PROOF)
PURPOSE='T1084 slot2 one pet18 caster-self cast on057, no revive or move'

def arguments():
    return SimpleNamespace(self_pet=True,baseline_report=REPORT,baseline_sha256=sha(ROOT/REPORT),
        baseline_proof=PROOF,baseline_proof_sha256=sha(ROOT/PROOF))

def build_session(runtime,lease):
    args=SimpleNamespace(lease=LEASE,lease_sha256=sha(LEASE),runtime_sha256=sha(RUNTIME))
    auth=m.load('t1084_auth',m.AUTH,m.AUTH_SHA)
    filt=m.load('t1084_filter',m.FILTER,m.FILTER_SHA)
    Base=m.make_session(d.PositiveOwnedSession,auth,filt,recovery,args,runtime,lease)
    class RootPositive(Base):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            self.report.update(root_scope=PURPOSE,root_wrapper_sha256=sha(ROOT/SELF))
            self.self_cast_anchor=None; self.auto_cleanup=None
            self.self_cast_anchor=None;self.auto_cleanup=None;self.cleanup_only=False
        def state(self):
            s=super().state()
            a=self.self_cast_anchor
            # Separate from explicit resync/post_resync; no new command or retry.
            closes={'/api/logout','/api/characters/cancel'}
            sent=[q for q in self.report['requests'] if q['path']==d.POSITIVE_PATH]
            if (a is not None and self.auto_cleanup is None and self.recovery is None
                    and len(sent)==1 and strict_equal(sent[0]['body'],a['request_body'])
                    and not any(q['path'] in closes|{'/api/resync'} for q in self.report['requests'])
                    and any(s[k]!=a['before'][k] for k in ('epoch','retry','phase'))):
                self.auto_cleanup=dict(closes={},accepted=False)
                self.report['cleanup_only']=True
                self.report['errors'].append(dict(type='AutomaticSelfRecoveryCleanupOnly'))
            if self.auto_cleanup is not None and not self.auto_cleanup['accepted']:
                r=self.auto_cleanup
                rows=m.metadata(self.journal,a['offset'],a['before']['last_event_id'],s)
                proof=recovery.auth_progress(s,rows,r['closes'],
                    start_epoch=a['before']['epoch']+1,start_retry=a['before']['retry']+1,
                    origin_close=a['origin_close'],extra_available=True,goal='online',
                    expected_map='057',expected_character=m.CHARACTER)
                r['latest_proof']=deepcopy(proof)
                observations=self.report.setdefault('automatic_cleanup_observations',[])
                observations.append(dict(epoch=s['epoch'],retry=s['retry'],phase=s['phase'],
                    last_event_id=s['last_event_id'],transport=deepcopy(s['transport']),proof=deepcopy(proof)))
                d.require(len(observations)<=2000,'Automatic cleanup polling bound exceeded')
                if proof['accepted']:
                    d.require(s['entry_generation']>a['before']['entry_generation'], 'Automatic recovery entry is not fresh')
                    self.adopt(s,proof['epoch']); self.exact(s)
                    r['accepted']=True
                self.save()
            anchor=self.self_cast_anchor
            sent=[q for q in self.report['requests'] if q['path']==d.POSITIVE_PATH]
            explicit=any(q['path']=='/api/resync' for q in self.report['requests'])
            if anchor and len(sent)==1 and strict_equal(sent[0]['body'],anchor['request_body']) and not explicit and self.recovery is None:
                before=anchor['before']
                changed=(s['epoch'],s['retry'],s['phase'])!=(before['epoch'],before['retry'],'online')
                if changed or self.auto_cleanup is not None:
                    if self.auto_cleanup is None:
                        self.auto_cleanup=dict(closes={},accepted=False)
                        self.cleanup_only=True
                        self.report['errors'].append(dict(type='AutomaticRecoveryCleanupOnly'))
                    auto=self.auto_cleanup
                    rows=m.metadata(self.journal,anchor['offset'],before['last_event_id'],s)
                    proof=recovery.auth_progress(s,rows,auto['closes'],start_epoch=before['epoch']+1,
                        start_retry=before['retry']+1,origin_close=anchor['origin_close'],extra_available=True,
                        expected_map='057',expected_character=m.CHARACTER)
                    auto['proof']=deepcopy(proof)
                    if proof['accepted']:
                        d.require(s['entry_generation']>before['entry_generation'],'Automatic recovery needs fresh entry')
                        self.adopt(s,proof['epoch']);auto['accepted']=True
                    self.report['automatic_recovery_cleanup']=deepcopy(auto);self.save()
            if d.ready(s) and s.get('connected'):
                if self.context is None and self.selections:
                    self.npc300_boundary('fresh',None,s)
                elif self.recovery is not None and self.recovery.get('latest_proof',{}).get('accepted'):
                    self.npc300_boundary(self.recovery['stage'],self.recovery['before'],s)
            return s
        def close(self):
            if not self.owned:return
            self.state()
            if self.auto_cleanup is not None and not self.auto_cleanup['accepted']:
                # Read-only cleanup allowance, independent of exhausted business window.
                d.OwnedSession.wait(self,lambda s:self.auto_cleanup['accepted'],timeout=40)
            # Once adopted, stop the watcher so the normal owned logout may reach offline.
            if self.auto_cleanup is not None and self.auto_cleanup['accepted']:
                self.self_cast_anchor=None
            return super().close()
        def snapshot(self,label,state=None):
            s=super().snapshot(label,state)
            if label=='cast_result':self.shot('self-cast-result')
            return s
        def close(self):
            if not self.owned:return
            # Read-only proof completion has the existing cleanup observation
            # budget, even when the business deadline/errors have already fired.
            self.state()
            if self.auto_cleanup is not None and not self.auto_cleanup['accepted']:
                d.OwnedSession.wait(self,lambda s:self.auto_cleanup['accepted'],timeout=40)
            return super().close()
        def transition(self,before,after):
            raise AssertionError('Self cast has no map transitions')
        def prewrite(self,path,body,s,*,dispatch=False):
            d.require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(LEASE)==args.lease_sha256
                and sha(ROOT/loading.ENVELOPE)==lease['script_sha256'],'Root self envelope/lease changed')
            allowed={'/api/login','/api/characters/select','/api/characters/cancel','/api/logout',
                '/api/pets/summon',d.POSITIVE_PATH,'/api/pets/recall','/api/resync'}
            d.require(path in allowed,'Self cast scope forbids other POST')
            d.positive_budget(self,path)
            d.require(not self.cleanup_only or path in ('/api/logout','/api/characters/cancel'),'Automatic recovery permits exact cleanup only')
            if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):
                return super().prewrite(path,body,s,dispatch=dispatch)
            d.require(not self.report.get('cleanup_only'),'Automatic recovery permits exact cleanup only')
            d.require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])
                and not self.report['errors'],'Lease ended/error; exact cleanup only')
            self.exact(s)
            d.require(s['world']['map']=='057' and s['world']['player']['cell']==lease['owner_cell']
                and self.recovery is None,'Fixed current owned057 required')
            active='0:0' in s['world']['pets']
            pet=d.positive_scope(s,active=active,self_pet=True)
            candidate={k:v for k,v in body.items() if k!='request_id'}
            if path=='/api/pets/summon':
                d.require(not active and not any(q['path'] in (d.POSITIVE_PATH,'/api/pets/recall','/api/resync') for q in self.report['requests']), 'One initial summon only')
                wanted=dict(epoch=s['epoch'],pocket_slot=5,active_slot=0,expected_source=pet,expected_target=None)
            elif path==d.POSITIVE_PATH:
                d.require(active and self.report.get('summon_proof',{}).get('receipt',{}).get('status')=='confirmed'
                    and self.report.get('cancel_zero_POST') is True,'Current confirmed summon and cancelled preview required')
                wanted=d.positive_intent(s,self_pet=True)
            elif path=='/api/pets/recall':
                op=s.get('pet_positive_operation') or {}
                d.require(active and self.report.get('hard_refresh_zero_POST') is True
                    and op==self.report.get('cast_receipt') and op.get('kind')=='pet_positive_self'
                    and op.get('epoch')==s['epoch'] and not op.get('prior_session')
                    and op.get('status') in d.positive_terminals(True)-{'unconfirmed'}
                    and self.report.get('raw_proofs') is not None,'Resolved current self receipt only before recall')
                d.require(next((i for i in range(20) if '1:'+str(i) not in s['world']['pets']),None)==5,'First empty pocket must be5')
                wanted=dict(epoch=s['epoch'],active_slot=0,expected_source=pet)
            else:
                op=s.get('pet_positive_operation') or {}
                d.require(body=={'epoch':s['epoch']} and self.report.get('hard_refresh_zero_POST') is True
                    and op==self.report.get('cast_receipt') and op.get('kind')=='pet_positive_self'
                    and op.get('epoch')==s['epoch'] and not op.get('prior_session')
                    and op.get('status') in d.positive_terminals(True),'Current observed self receipt before one recovery')
                d.require((op['status']=='unconfirmed' and active) or
                    (not active and self.report.get('recall_proof',{}).get('receipt',{}).get('status')=='confirmed'),
                    'Only unconfirmed active or confirmed pocket recovery')
                d.require('post_resync' not in self.resync_stages,'Recovery already attempted')
                if dispatch:
                    self.resync_stages.add('post_resync')
                    self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),
                        closes={},origin_close=dict(epoch=self.context['attempt'],complete=True,
                        roles=['login','manager']+['zone']*s['transport']['zone_connections']))
                return
            d.require(set(body)==set(wanted)|({'request_id'} if dispatch else set())
                and strict_equal(candidate,wanted),'Current exact self/pet lifecycle intent required')
            if dispatch and path==d.POSITIVE_PATH:
                self.self_cast_anchor=dict(before=deepcopy(s),offset=m.complete_offset(self.journal),
                    request_body=deepcopy(body),origin_close=dict(epoch=self.context['attempt'],complete=True,
                    roles=['login','manager']+['zone']*s['transport']['zone_connections']))
            if dispatch and path==d.POSITIVE_PATH:
                # Candidate anchor alone authorizes nothing: state() must also
                # see the exact sole request recorded by OwnedSession.guard.
                self.self_cast_anchor=dict(before=deepcopy(s),request_body=deepcopy(body),
                    offset=m.complete_offset(self.journal),origin_close=dict(
                        epoch=self.context['attempt'],complete=True,
                        roles=['login','manager']+['zone']*s['transport']['zone_connections']))
            # Canonical unique UUID and frozen complete envelope are also checked by OwnedSession.guard.
    return RootPositive

def main():
    d.require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode required')
    baseline,_=d.positive_reference(arguments())
    if sys.argv[1:]==['--prepare']:
        r=read(loading.DEPLOYMENT);s=loading.local(r);now=dt.datetime.now(dt.timezone.utc)
        r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=d.source_hashes(ALL_EXTRA),
            wrapper_sha256=sha(ROOT/SELF),deployment_sha256=sha(loading.DEPLOYMENT))
        put(RUNTIME,r)
        put(LEASE,dict(owner='root',status='active',character=m.CHARACTER,slot=2,purpose=PURPOSE,
            max_logins=1,max_resync=1,max_summon=1,max_cast=1,max_recall=1,max_move=0,max_revive=0,
            script_sha256=sha(ROOT/loading.ENVELOPE),wrapper_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),
            issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),
            before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],gateway_pid=r['gateway_pid'],
            owner_cell=baseline['world']['player']['cell'],baseline_state_sha256=d.positive_digest(baseline),
            expected_end='One cast outcome retained; hard refresh; resolved recall; one recovery; exact own close; no repeat'))
        print(json.dumps(dict(status='attested',offline_epoch=s['epoch'],game_POSTs=0)));return 0
    d.require(not (ROOT/OUT).exists(),'Fresh output only')
    r,lease=read(RUNTIME),read(LEASE);now=dt.datetime.now(dt.timezone.utc)
    d.require(lease['owner']=='root' and lease['status']=='active' and lease['character']==m.CHARACTER
        and lease['slot']==2 and lease['purpose']==PURPOSE and lease['gateway_pid']==r['gateway_pid'],'Exact root lease required')
    d.require(all(lease[k]==v for k,v in dict(max_logins=1,max_resync=1,max_summon=1,max_cast=1,max_recall=1,max_move=0,max_revive=0).items()),'Finite action limits changed')
    d.require(lease['script_sha256']==sha(ROOT/loading.ENVELOPE)
        and lease['wrapper_sha256']==r['wrapper_sha256']==sha(ROOT/SELF)
        and lease['runtime_sha256']==sha(RUNTIME) and r['deployment_sha256']==sha(loading.DEPLOYMENT),'Frozen execution files changed')
    d.require(now<dt.datetime.fromisoformat(lease['expires_at_utc'])
        and 0<=(now-dt.datetime.fromisoformat(r['attested_at_utc'])).total_seconds()<120,'Fresh finite attestation required')
    d.require(d.source_hashes(ALL_EXTRA)==r['driver_source_sha256'],'Driver sources changed')
    s=loading.local(r)
    d.require(all(s[k]==r['offline_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport'))
        and lease['before_offline_epoch']==s['epoch'] and lease['before_last_close']==s['transport']['last_close'],'Exclusive offline changed')
    d.require(lease['owner_cell']==baseline['world']['player']['cell']
        and lease['baseline_state_sha256']==d.positive_digest(baseline),'Pinned baseline changed')
    d.PositiveOwnedSession=build_session(r,lease)
    a=arguments()
    sys.argv=[d.__file__,'--positive18','--self-pet','--execute','--gateway-pid',str(r['gateway_pid']),'--output',OUT]
    for key in ('baseline_report','baseline_sha256','baseline_proof','baseline_proof_sha256'):
        sys.argv.extend(['--'+key.replace('_','-'),getattr(a,key)])
    return d.positive_main()

if __name__=='__main__':raise SystemExit(main())
