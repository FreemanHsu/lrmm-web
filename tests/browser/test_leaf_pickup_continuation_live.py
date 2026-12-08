"""T625 root-only pickup of one previously observed natural357, then recovery.
Offline unless explicitly executed. No combat, pet or NPC operations.
"""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('_t625_owner_navigation',ROOT/'tests/browser/test_natural_leaf_live.py')
q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
require,digest,sha,read=q.require,q.digest,q.sha,q.read
FIELDS=q.FIELDS
LOGIN,SELECT,MOVE,STOP,PICKUP,RESYNC,LOGOUT=q.LOGIN,q.SELECT,q.MOVE,q.STOP,q.PICKUP,q.RESYNC,q.LOGOUT
POSTS={LOGIN,SELECT,MOVE,STOP,PICKUP,RESYNC,LOGOUT}
INPUTS=('continuation_report','continuation_terminal','continuation_proof')
FROZEN_INPUTS=(*INPUTS,'offline_state')
ACTUAL_REPORT_SHA='acb7adb47447a8259dde14131576be3fc52f6ad6befc7fa1bc1d9e4a968b1b68'
LEAF_FIELDS=('id','kind','item','count','cell')
OWN=('tests/browser/test_leaf_pickup_continuation_live.py','tests/unit/test_leaf_pickup_continuation_live_driver.py','docs/tasks/T625-leaf-pickup-continuation-live.md')
original_hashes,original_assets,original_expected=q.hashes,q.assets,q.expected_post


def hashes():
    return dict(original_hashes(),**{p:sha(ROOT/p) for p in OWN})


def assets(reference,s,events=(),*,pocket=None):
    owner='3:'+str(s['world']['player']['entity_id'])
    require(not s['world']['combat']['target'],'No combat target in pickup continuation')
    for e in q.current_events(s,events):
        require(e['type']!='attack_requested' and not (e['type']=='combat' and owner in (e.get('source'),e.get('target'))),
            'Any owner combat, including zero damage, stops continuation')
    return original_assets(reference,s,events,pocket=pocket)


def continuation_reference(report,terminal,proof,*,report_sha,terminal_sha,source_commit):
    require(report_sha==ACTUAL_REPORT_SHA and report.get('tool')=='T618' and report.get('status')=='partial'
        and report.get('actual_game_server') is True and report.get('real_browser') is True and report.get('synthetic_events') is False
        and report.get('pickups')==[] and report.get('collection_confirmed') is False and report.get('pet_recalled') is True
        and report.get('stop_reason')=='owner_or_pet_health_stop'
        and all(report.get(k) is True for k in ('ended_offline','normal_close_verified','source_hashes_stable','protected_assets_verified'))
        and report.get('errors')==[] and report.get('root_action_required') is False,
        'Only exact unchanged root-reviewed T618 actual02 partial is accepted')
    require(proof.get('status')=='verified_pet_kill_recall_reentry_and_unpicked_leaf'
        and proof.get('report_sha256')==report_sha and proof.get('terminal_sha256')==terminal_sha
        and proof.get('source_commit')==report.get('source_commit')==source_commit and re.fullmatch('[0-9a-f]{40}',source_commit or '')
        and proof.get('source_digest')==report.get('source_digest')==digest(report['source_sha256'])
        and proof.get('source_files_verified')==len(report['source_sha256'])
        and all(proof.get(k) is True for k in ('full_other_assets_verified','no_unresolved_economic_result',
            'normal_close','pet_recalled','reentry_verified','source_verified_after','natural_leaf_observation_verified'))
        and re.fullmatch('[0-9a-f]{64}',proof.get('raw_sha256','')) and type(proof.get('raw_packets')) is int and proof['raw_packets']>0,
        'Independent source/assets/recall/reentry/natural observation proof required')
    require(proof.get('baseline_step')=='before_normal_close','Exact final complete baseline required')
    states=[r['state'] for r in report['steps'] if r['step']==proof['baseline_step']]
    require(len(states)==1 and proof.get('baseline_state_sha256')==digest(states[0]),'Full baseline state SHA required')
    s=states[0];w=s['world'];close=report['close_identity']
    require({k:v for k,v in terminal.items() if k!='bridge_ms'}=={k:v for k,v in report['terminal_state'].items() if k!='bridge_ms'}
        and proof.get('offline_epoch')==terminal['epoch'],'Exact historical terminal required')
    q.offline(terminal,close['public']+1,attempt=close['attempt'],zones=close['zones'],retry=close['retry'])
    require(s['epoch']==close['public'] and s['retry']==close['retry'] and s['phase']=='online' and s['ready'] is True
        and s['connected'] is True and s['pending'] is None and w['map']=='023' and w['player']['name']=='1707120702'
        and w['player']['type']==0 and not w['inventory']['equipment'] and not w['pickup_pending']
        and w.get('inventory_operation') is None and set(w['pets'])=={'1:'+str(i) for i in range(6)} and q.healthy(s)
        and not any(v['item']==357 for v in w['inventory']['pocket'].values())
        and s['transport']['zone_connections']==close['zones']==1 and not s['transport']['handoffs'],
        'Healthy complete023 owner with six pockets, no pickup and no held357 required')
    for key,pet in w['pets'].items():q.validate_pet(key,pet)
    reference={k:deepcopy(w[k]) for k in FIELDS};assets(reference,s)
    cells=q.saved_path(s);require(proof.get('possible_owner_cells')==cells,'Root cells must equal actual finite native path')
    observed=proof['observed_leaf'];current=q.drop_expected(s,observed['id'])
    require(observed=={k:current[k] for k in LEAF_FIELDS}==dict(id=6,kind=0,item=357,count=1,cell=[188,134]),
        'Exact actual02 observed/current unpicked natural leaf required')
    source_epoch=proof['observed_source_epoch']
    original=[e for e in report['events'] if e.get('epoch')==source_epoch and e['type']=='drop' and e['drop']['id']==observed['id']]
    require(source_epoch<s['epoch'] and len(original)==1 and all(original[0]['drop'].get(k)==v for k,v in observed.items()),
        'Root observed leaf must match one unchanged original70')
    return reference,cells,deepcopy(observed)


def preflight(a):
    source=hashes();current=q.head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==a.loaded_gateway_commit==current
        and a.source_digest==digest(source),'Frozen loaded source differs')
    for name in (*FROZEN_INPUTS,'root_lease'):
        require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'),'Exact input SHA required: '+name)
    r,t,p=(read(Path(getattr(a,k)).resolve()) for k in INPUTS)
    reference,cells,leaf=continuation_reference(r,t,p,report_sha=a.continuation_report_sha256,
        terminal_sha=a.continuation_terminal_sha256,source_commit=a.continuation_source_commit)
    require(type(a.before_epoch) is int and a.before_epoch==t['epoch'] and type(a.gateway_pid) is int
        and a.gateway_pid>1 and a.exclusive_root_lease,'Latest actual offline/PID/root lease required')
    q.offline(read(Path(a.offline_state).resolve()),a.before_epoch)
    a.saved_cells=cells;a.observed_leaf=leaf
    a.continuation_baseline=dict(original_tool=r['tool'],original_report_status=r['status'],step=p['baseline_step'],
        root_proof_status=p['status'],historical_terminal_epoch=t['epoch'],historical_terminal_retry=t['retry'],observed_source_epoch=p['observed_source_epoch'])
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,loaded_gateway_commit=current,
        gateway_pid=a.gateway_pid,before_offline_epoch=a.before_epoch,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)')
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T625' in lease.get('purpose','') and bool(lease.get('expected_end')),
        'Current exclusive T625 root lease required')
    return source,reference


class Budget(q.Budget):
    def claim(self,path,body,expected,*,token=None):
        try:
            require(path in POSTS and body==expected and not self.counts.get(LOGOUT),'Forbidden/repeated continuation POST')
            n=self.counts.get(path,0)
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={},'Only own login may close')
            else:
                require(not self.poisoned,'Unknown outcome: close only')
                if path==LOGIN:require(not self.counts,'One login only')
                else:
                    require(self.counts.get(LOGIN)==1,'Login required')
                    if path==SELECT:require(n==0 and not self.counts.get(RESYNC),'One initial slot2 selection')
                    else:
                        require(self.counts.get(SELECT)==1,'Initial selection required')
                        if path in (MOVE,STOP):require(not self.counts.get(RESYNC) and self.counts.get(MOVE,0)+self.counts.get(STOP,0)<40,'At most40 owner moves before recovery')
                        if path==PICKUP:
                            require(n==0 and not self.counts.get(RESYNC) and token is not None,'One new-entry leaf pickup before recovery');self.drops.add(token)
                        if path==RESYNC:require(n==0 and self.counts.get(PICKUP)==1,'One post-pickup recovery only')
                if 'request_id' in body:
                    require(re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id'])
                        and body['request_id'] not in self.ids,'Unique UI UUID required');self.ids.add(body['request_id'])
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


def expected_post(path,s,epoch,body,plan=None,enemy=None,drop=None):
    require(path in POSTS,'No attack, pet or NPC action in continuation')
    return original_expected(path,s,epoch,body,plan,enemy,drop)


# Hooks affect only this private helper instance, never shared modules/production.
q.hashes=hashes;q.assets=assets;q.input_names=lambda a:FROZEN_INPUTS
q.Budget=Budget;q.expected_post=expected_post;q.POSTS=POSTS


class Run(q.Run):
    def __init__(self,a,source,reference,out):
        a.route_source_commit=a.continuation_source_commit
        super().__init__(a,source,reference,out)
        self.report.update(tool='T625',continuation_source_commit=a.continuation_source_commit,
            continuation_baseline=deepcopy(a.continuation_baseline),observed_leaf=deepcopy(a.observed_leaf))
        self.report.pop('route_source_commit');self.report.pop('partial_source_commit')
        self.report['limits']=['Only root-reviewed actual02 observed357 matched again to one current70; no protocol owner tag.',
            '40 owner movements including stop, one pickup, one post-pickup recovery, 600 seconds total; no attack/pet/NPC actions.',
            'Missing/changed/reused leaf closes partial; unknown economic result never retried or repaired by fresh68.',
            'Initial/recovery authentication share at most one extra manager retry; actual close identity required.',
            'Root independently reviews original packets/all assets; no SQL persistence claim.']

    def fresh_gateway(self,s):
        q.offline(s,self.args.before_epoch)
        attested=read(Path(self.args.offline_state).resolve());q.offline(attested,self.args.before_epoch)
        volatile=('bridge_ms','last_event_id')
        require({k:v for k,v in s.items() if k not in volatile}=={k:v for k,v in attested.items() if k not in volatile},
            'Fresh gateway differs from independent root offline attestation')

    def guard(self,route):
        if route.request.method=='POST' and q.urlsplit(route.request.url).path==LOGIN:
            try:self.fresh_gateway(self.state())
            except Exception as e:
                self.budget.poisoned=True;self.report['errors'].append(dict(source='guard',method='POST',path=LOGIN,error=q.safe_error(e)))
                self.safe_save();route.abort();return
        super().guard(route)

    def entry(self,s,*,initial=False):
        if initial:
            differences=q.cross_entry_pets(self.reference['pets'],s['world']['pets'])
            self.reference,unexposed=q.recovered_assets(dict(world=self.reference),s,self.pocket)
            self.report['initial_unexposed_growth_fields']=unexposed
            self.report['initial_owner_experience_save_verified']=False
        super().entry(s,initial=initial)
        if initial:self.report['initial_pet_entry_differences']=differences

    def available_drops(self,s):
        observed=self.args.observed_leaf
        try:current=q.drop_expected(s,observed['id'])
        except (AssertionError,KeyError,ValueError):return []
        if any(current[k]!=observed[k] for k in LEAF_FIELDS):return []
        rows=q.current_events(s,self.report['events'])
        seen=[e for e in rows if e['type']=='drop' and e['drop']['id']==current['id']]
        if len(seen)!=1 or not all(seen[0]['drop'].get(k)==v for k,v in current.items()):return []
        if any(e['type'] in ('drop_removed','pickup') and e.get('drop_id')==current['id'] for e in rows):return []
        if (s['epoch'],current['id'],current['generation']) in self.budget.drops:return []
        self.report['current_leaf_observation']=dict(epoch=s['epoch'],source_event_id=seen[0]['id'],drop=deepcopy(current),
            historical_tuple_match=True,protocol_drop_owner_proven=False)
        return [current]

    def approach_drop(self,drop):
        try:
            current=super().approach_drop(drop)
            # The inherited pickup reads its returned state again. Do not let
            # a drop replaced during the final pacing wait become a new intent.
            require(self.available_drops(current)==[drop],'Original current leaf changed during approach')
            return current
        except (AssertionError,KeyError) as error:
            current=self.state()
            if not self.budget.counts.get(PICKUP) and self.available_drops(current)!=[drop]:
                raise q.Partial('observed_leaf_disappeared_or_changed') from error
            raise

    def recover(self):
        before=self.inspect(self.state());self.snapshot('before_resync',before);self.collect()
        prior=deepcopy(before['world'].get('inventory_operation'))
        require(len(self.report['pickups'])==1 and prior==self.report['pickups'][0]['receipt'] and prior['status']=='confirmed'
            and self.budget.counts.get(PICKUP)==1,'Only actual current dual-confirmed pickup enters recovery')
        previous=dict(epoch=self.attempt,complete=True,roles=['login','manager']+['zone']*before['transport']['zone_connections'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True;count=len(self.report['requests'])
        result=self.page.evaluate('epoch => worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown owned resync outcome')
        s,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=previous)
        require(s['retry']==self.retry+1+int(auth['extra_used']) and s['world']['map']==before['world']['map']
            and q.collision(s)['entry_generation']>q.collision(before)['entry_generation']
            and s['world']['player']['cell'] in q.saved_path(before),'Actual saved position and fresh023 required')
        q.prior_receipt(prior,s,before['epoch'])
        require(s['world'].get('inventory_operation') is None,'Recovered history cannot become a current pickup receipt')
        differences=q.cross_entry_pets(before['world']['pets'],s['world']['pets'])
        old,unexposed=q.recovered_assets(before,s,self.pocket)
        for op in (102,104,67):require(s['packet_counts'].get('zone:receive:'+str(op))==1,'Fresh66/68/43 required')
        require([r['path'] for r in self.report['requests'][count:]]==[RESYNC],'Recovery must send no old business POST')
        self.reference=old;self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.recover_pending=False
        self.entry(s)
        require(self.page.evaluate('() => gameplay.selectedDrop===null'),'Recovery clears old drop selection')
        self.report['recovery']=dict(prior_connection_close=previous,public_epoch=self.epoch,authentication=auth,
            fresh66_68_43=True,quest2_in_progress=True,no_old_POST_replay=True,before_pickups=1,
            trigger='explicit_production_resync',proves_post_pickup_save=True,prior_receipt_unchanged=True,
            pet_entry_differences=differences,unexposed_growth_fields=unexposed,experience_save_verified=False)
        self.snapshot('after_owned_recovery',s);self.shot('recovered');return s

    def normal(self):
        self.page.goto(q.ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.click('#character-login',LOGIN,s)
        s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry']
        expected_post(SELECT,s,self.epoch,{});self.snapshot('actual_roster',s)
        self.page.wait_for_function('() => !!worldPreview.live.source')
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        s=self.wait(lambda v:v['ready'],timeout=45);self.entry(s,initial=True)
        reason=None
        try:
            s=self.inspect(self.state());drops=self.available_drops(s)
            if not drops:raise q.Partial('observed_leaf_not_current_or_mismatched')
            if not q.healthy(s):raise q.Partial('half_health_or_death')
            self.pickup(drops[0]);self.recover()
        except q.Partial as e:reason=str(e)
        self.close_normal()
        complete=bool(self.report['pickups']) and bool(self.report.get('recovery')) and reason is None
        self.report.update(status='passed' if complete else 'partial',collection_confirmed=bool(self.report['pickups']),
            stop_reason=reason or 'observed_natural_leaf_collected_and_recovered',quest_completed=False,
            post_pickup_save_verified=complete,probability_denominator_claimed=False,protocol_drop_owner_proven=False)
        self.save()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-leaf-pickup-continuation-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','continuation-source-commit','root-lease','root-lease-sha256','offline-state','offline-state-sha256')
    for n in (*names,'output'):p.add_argument('--'+n)
    for n in INPUTS:p.add_argument('--'+n.replace('_','-'));p.add_argument('--'+n.replace('_','-')+'-sha256')
    p.add_argument('--before-epoch',type=int);p.add_argument('--gateway-pid',type=int);a=p.parse_args(argv)
    if a.print_source_digest:print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,*INPUTS,'before-epoch','gateway-pid')),'Complete actual root/continuation/fresh-offline inputs required')
    source,reference=preflight(a)
    if a.preflight_only:print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source),before_epoch=a.before_epoch)));return 0
    require(a.execute_leaf_pickup_continuation_live and a.output,'Explicit root execution and fresh output required')
    out=(ROOT/a.output).resolve();require(out.is_relative_to((ROOT/'var').resolve()) and out!=(ROOT/'var').resolve() and not out.exists(),'Fresh var output required')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','collection_confirmed','stop_reason','ended_offline','root_action_required')}));return result


if __name__=='__main__':raise SystemExit(main())
