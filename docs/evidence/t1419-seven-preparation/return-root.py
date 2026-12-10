"""T1419 root adapter candidate; no CLI, authentication implementation or launch.
Root supplies already frozen runtime/lease, original make_session dependencies,
source_guard and reviewed808 prior_guard; this file grants no operation right.
"""
from copy import deepcopy
import datetime as dt
import uuid
from live_owned_session import require, ORIGIN, OwnedSession
from quickbar_member_item_flow import packet_rows
from test_pet_target_live import snapshot_rx_prefix
from test_return_scroll_live import choose, ready, terminal, proofs, verify_receipt
from pet_summon_session import strict_equal

CAPS={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,
      '/api/inventory/use-return-scroll':1}
BUDGET=dict(max_logins=1,max_seconds=180,max_moves=0,max_return=1,max_buy=0,max_resync=0,max_gp=0)

def build_session(m,auth,auth_filter,recovery,args,runtime,lease,*,raw_path,assets,source_guard,prior_guard):
    """Wrap original m.make_session; mandatory root callbacks never default True.
    source_guard rechecks frozen self/helpers/lease; prior_guard binds audited808.
    m.SLOT=2, CHARACTER='1707120702', private profile must be root-fixed first.
    args retains original lease/runtime path and SHA fields. Metadata is original
    T1091 helper explicitly bounded16MiB by root before this construction.
    """
    require(m.SLOT==2 and m.CHARACTER=='1707120702','Exact slot2 owned identity')
    require(all(type(lease.get(k)) is int and lease[k]==v for k,v in BUDGET.items()),'Exact return budget')
    Base=m.make_session(OwnedSession,auth,auth_filter,recovery,args,runtime,lease)
    class ReturnOwned(Base):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw);self.initial=None;self.previous=None;self.return_anchor=None
            self.anchor_state=None;self.auto_cleanup=None;self.cleanup_only=False
        def rows(self):
            return packet_rows(raw_path,self.report['raw_offset'],m.complete_offset(raw_path))
        def anchor(self,s):
            self.anchor_state=dict(before=deepcopy(s),offset=m.complete_offset(self.journal),
                origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
        def state(self):
            s=super().state();anchor=self.anchor_state
            if anchor and not any(q['path']=='/api/logout' for q in self.report['requests']):
                old=anchor['before'];sent=self.return_anchor is not None and any(q['path']=='/api/inventory/use-return-scroll' and strict_equal(q['body'],self.return_anchor['body']) for q in self.report['requests'])
                normal=sent and s['phase']=='transitioning' and s['retry']==old['retry'] and s['epoch']==old['epoch']+1
                if s['retry']!=old['retry'] or s['phase']!='online' and not normal or self.auto_cleanup is not None:
                    if self.auto_cleanup is None:
                        self.auto_cleanup=dict(closes={},accepted=False);self.cleanup_only=True;self.report['errors'].append(dict(type='AutomaticRecoveryCleanupOnly'))
                    a=self.auto_cleanup
                    p=recovery.auth_progress(s,m.metadata(self.journal,anchor['offset'],old['last_event_id'],s),a['closes'],
                        start_epoch=old['epoch']+1,start_retry=old['retry']+1,origin_close=anchor['origin_close'],
                        extra_available=True,expected_map=old['world']['map'],expected_character=m.CHARACTER)
                    a['proof']=deepcopy(p)
                    if p['accepted']:
                        require(s['entry_generation']>old['entry_generation'],'Recovery new entry required');self.adopt(s,p['epoch']);a['accepted']=True
                    self.report['automatic_recovery_cleanup']=deepcopy(a);self.save()
            if getattr(self,'in_close',False) and self.auto_cleanup is not None:
                if not self.auto_cleanup['accepted'] and not getattr(self,'waiting_close',False):
                    self.waiting_close=True
                    try:s=OwnedSession.wait(self,lambda q:self.auto_cleanup['accepted'],timeout=40)
                    finally:self.waiting_close=False
                if self.auto_cleanup['accepted']:self.anchor_state=None
            if getattr(self,'in_close',False) and self.return_anchor and self.context and s['phase']=='online' and s['epoch']==self.context['epoch']+1:
                self.return_transition(s)  # ownership first; not a business success claim
            return s
        def return_transition(self,s):
            a=self.return_anchor;require(a is not None,'No actual dispatched return');before=a['before'];body=a['body'];self.exact(before)
            require(sum(q['path']=='/api/inventory/use-return-scroll' and strict_equal(q['body'],body) for q in self.report['requests'])==1,'Unique actual return request')
            rows=self.rows()
            for epoch in (before['epoch'],s['epoch']):snapshot_rx_prefix(dict(s,epoch=epoch),rows)
            rows=[r for r in rows if r['epoch'] in (before['epoch'],s['epoch']) and before['bridge_ms']<r['received_ms']<=s['bridge_ms']]
            proof=proofs(rows,before['epoch'],s['epoch'],body['expected'])
            require(len(proof['transitionB0'])==len(proof['entry66'])==len(proof['inventory68'])==1,'Actual B0/66/68 ownership chain')
            q=proof['entry66'][0]
            require(q['character']==m.CHARACTER and q['map']==s['world']['map'] and q['cell']==s['world']['player']['cell'],'Actual current66 owner')
            old,new=m.configured_transport(before),m.configured_transport(s);delta=lambda k:s['packet_counts'].get(k,0)-before['packet_counts'].get(k,0);b1=delta('zone:receive:177')
            require(s['epoch']==before['epoch']+1 and s['retry']==before['retry'] and b1 in (0,1)
                and delta('zone:receive:176')==1 and delta('zone:receive:103')==6
                and all(delta(k)==1 for k in ('zone:receive:102','zone:receive:104','zone:receive:67','zone:send:105'))
                and delta('zone:send:100')==delta('zone:receive:101')==b1
                and new['last_close']==old['last_close'] and new['zone_connections']==old['zone_connections']+b1
                and new['handoffs'][:len(old['handoffs'])]==old['handoffs'] and len(new['handoffs'])==len(old['handoffs'])+b1,'Original same-client B0/B1 chain')
            require((b1 and new['handoffs'][-1]['from_port']==old['zone_port'] and new['zone_port']!=old['zone_port']) or (not b1 and new['zone_port']==old['zone_port']),'B1/port mismatch')
            require(ready(s) and s['world']['player']['name']==m.CHARACTER and type(s['world']['player']['type']) is int and s['world']['player']['type']==0 and s['entry_generation']>before['entry_generation'],'Complete current owned return entry')
            self.report['root_return_transition']=dict(raw=proof,epoch=s['epoch'],map=s['world']['map'],b1=b1,ownership_only=True)
            self.adopt(s,self.context['attempt']);self.anchor(s);self.save()
        def idle(self,s):
            self.exact(s);require(self.initial is not None,'Owned fresh baseline')
            proof=assets.idle_proof(self.previous,s,self.rows());self.previous=deepcopy(s)
            self.report.setdefault('idle_proofs',[]).append(proof);self.save()
        def prewrite(self,path,body,s,*,dispatch=False):
            source_guard();count=lambda p:sum(q['path']==p for q in self.report['requests'])
            require(path in CAPS and count(path)<CAPS[path] and not count('/api/logout') and not count('/api/characters/cancel'),'One return/close, no retry')
            if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):
                return super().prewrite(path,body,s,dispatch=dispatch)
            require(not self.cleanup_only and not self.report['errors'] and dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']),'Expired/uncertain: cleanup only')
            self.idle(s);item=choose(s)
            require(s['world']['map']=='111' and strict_equal(body,dict(epoch=s['epoch'],source_slot=1,expected=item,**({'request_id':body.get('request_id')} if dispatch else {}))),'Exact111 ordinary8593 source')
            if dispatch:
                require(type(body['request_id']) is str and str(uuid.UUID(body['request_id']))==body['request_id'],'Canonical UI UUID')
                self.return_anchor=dict(before=deepcopy(s),body=deepcopy(body))
        def guard(self,route):
            if route.request.method!='POST':return super().guard(route)
            old=deepcopy(self.return_anchor);continued=False
            class Dispatch:
                request=route.request
                def continue_(proxy,*a,**kw):
                    nonlocal continued
                    continued=True;return route.continue_(*a,**kw)
                def abort(proxy,*a,**kw):return route.abort(*a,**kw)
            try:return super().guard(Dispatch())
            finally:
                if not continued:self.return_anchor=old
        def close(self):
            if not self.owned:return
            self.in_close=True
            return super().close()
        def run_prerequisite(self):
            self.page.goto(ORIGIN,wait_until='domcontentloaded');self.page.wait_for_function('!!window.returnScrollUI')
            self.select_owned_character(2,m.CHARACTER)
            s=self.snapshot('return_fresh',self.wait(ready));self.npc300_boundary('fresh',None,s);self.anchor(s)
            self.report['prior808_mapping']=prior_guard(s,self.rows())
            self.report['fresh_entry']=assets.fresh_proof(s,self.rows());self.initial=self.previous=deepcopy(s);self.save()
            if s['world']['map']=='057':
                self.report['status']='observed_already057_requires_root_review';return s
            item=choose(s);self.panel('bag')
            def preview():
                self.page.locator('#bag-grid [data-slot="1"]').click();self.page.locator('#inventory-use-return-scroll').click()
            n=len(self.report['requests']);preview();self.shot('return-preview');self.page.locator('#return-scroll-cancel').click()
            self.idle(self.snapshot('return_cancelled'));require(len(self.report['requests'])==n,'Cancel sent POST')
            preview();before=self.snapshot('return_before');self.idle(before)
            self.click('#return-scroll-confirm','/api/inventory/use-return-scroll',dict(epoch=before['epoch'],source_slot=1,expected=item),fresh=True)
            rid=self.report['requests'][-1]['body']['request_id']
            after=self.snapshot('return_candidate_unvalidated',self.wait(lambda q:ready(q) and terminal(q,rid),timeout=45))
            self.return_transition(after)  # adopt before map/asset success checks for cleanup
            raw=self.rows();proof=proofs([r for r in raw if before['bridge_ms']<r['received_ms']<=after['bridge_ms']],before['epoch'],after['epoch'],item)
            verify_receipt(before,after,item,rid,proof);assets.check_return_counts(before,after)
            self.report['return_receipt']=deepcopy(after['return_scroll_operation']);self.report['return_raw']=proof;self.save()
            if after['world']['map']!='057':
                self.report['status']='stopped_unexpected_destination';return after
            self.report['return_assets']=assets.return_proof(before,after,self.report['requests'][-1]['body'],raw)
            self.previous=deepcopy(after);self.idle(self.snapshot('return_final'));self.shot('return057')
            self.report['status']='observed_return057_requires_root_review';self.save();return after
    return ReturnOwned
