"""T627 root-only single summon, real-health wait and same-run collection."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import re
import time

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('_t627_pet_leaf',ROOT/'tests/browser/test_pet_leaf_collection_live.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
q=p.q
require,digest,sha,read=p.require,p.digest,p.sha,p.read
FIELDS=p.FIELDS
LOGIN,SELECT,MOVE,ATTACK,STOP,PICKUP,RESYNC,LOGOUT,RECALL=p.LOGIN,p.SELECT,p.MOVE,p.ATTACK,p.STOP,p.PICKUP,p.RESYNC,p.LOGOUT,p.RECALL
SUMMON='/api/pets/summon'
POSTS=q.POSTS|{SUMMON}
INPUTS=('continuation_report','continuation_terminal','continuation_proof')
FROZEN_INPUTS=(*INPUTS,'offline_state')
ACTUAL_REPORT_SHA='b2c36ce955f20d39b64fbe57d56feb26467cdf9fddc79727ad327646acf5eb19'
OWN=('tests/browser/test_pet_collection_cycle_live.py','tests/unit/test_pet_collection_cycle_live_driver.py','docs/tasks/T627-pet-collection-cycle-live.md')
original_hashes,original_apply,original_expected=p.hashes,p.apply_pet_event,p.expected_post


def hashes():return dict(original_hashes(),**{path:sha(ROOT/path) for path in OWN})


def source_pet(row):
    p.packet_row(row)
    require(row['storage']==1 and row['slot']==0 and row['resource']==208 and row['variant']==0
        and row['level']==17 and row['experience']=='33969' and row['base_experience']=='30753'
        and row['next_experience']=='39848' and row['hp']==59 and row['max_hp']==132
        and row['equipment_slots']==0 and not any(row['equipment_items']), 'Exact live T625 pocket0 baseline required')


def continuation_reference(report,terminal,proof,*,report_sha,terminal_sha,source_commit):
    require(report_sha==ACTUAL_REPORT_SHA and report.get('tool')=='T625' and report.get('status')=='partial'
        and report.get('actual_game_server') is True and report.get('real_browser') is True and report.get('synthetic_events') is False
        and report.get('stop_reason')=='observed_leaf_not_current_or_mismatched'
        and report.get('pickups')==[] and report.get('fights')==[] and report.get('walks')==[]
        and report.get('collection_confirmed') is False and not report.get('recovery')
        and all(report.get(k) is True for k in ('ended_offline','normal_close_verified','source_hashes_stable','protected_assets_verified'))
        and report.get('errors')==[] and report.get('root_action_required') is False,
        'Exact unchanged T625 actual01 no-business partial required')
    require(proof.get('status')=='verified_current_leaf_absent_no_business_writes'
        and proof.get('report_sha256')==report_sha and proof.get('terminal_sha256')==terminal_sha
        and proof.get('source_commit')==report.get('source_commit')==source_commit and re.fullmatch('[0-9a-f]{40}',source_commit or '')
        and proof.get('source_digest')==report.get('source_digest')==digest(report['source_sha256'])
        and proof.get('source_files_verified')==len(report['source_sha256'])
        and all(proof.get(k) is True for k in ('full_other_assets_verified','no_unresolved_economic_result','normal_close'))
        and proof.get('collection_confirmed') is False and proof.get('raw_packets')==33
        and re.fullmatch('[0-9a-f]{64}',proof.get('raw_sha256','')),'Independent full-assets/source/raw proof required')
    require(proof.get('baseline_step')=='before_normal_close','Complete last baseline required')
    states=[v['state'] for v in report['steps'] if v['step']=='before_normal_close']
    require(len(states)==1 and digest(states[0])==proof.get('baseline_state_sha256'),'Full baseline SHA required')
    s=states[0];w=s['world'];close=report['close_identity']
    require({k:v for k,v in terminal.items() if k!='bridge_ms'}=={k:v for k,v in report['terminal_state'].items() if k!='bridge_ms'}
        and terminal['epoch']==proof.get('offline_epoch')==233,'Exact historical offline233 required')
    q.offline(terminal,close['public']+1,attempt=close['attempt'],zones=close['zones'],retry=close['retry'])
    require(s['epoch']==close['public']==232 and s['retry']==close['retry']==1 and s['phase']=='online'
        and s['ready'] is True and s['connected'] is True and s['pending'] is None
        and s['transport']['zone_connections']==close['zones']==1 and not s['transport']['handoffs']
        and w['map']=='023' and w['player']['name']=='1707120702' and w['player']['type']==0
        and w['player']['level']==14 and w['player']['gold']==1302594 and q.healthy(s)
        and w['quests']=={'1':2,'2':1} and set(w['pets'])=={'1:'+str(i) for i in range(6)}
        and not w['inventory']['equipment'] and not w['pickup_pending'] and w.get('inventory_operation') is None
        and not w['drops'] and not any(v['item']==357 for v in w['inventory']['pocket'].values()),'Actual quiet023/six-pockets/no-leaf baseline required')
    require([r['path'] for r in report['requests']]==[LOGIN,SELECT,LOGOUT],'Historical run must have no business write')
    for key,row in w['pets'].items():q.validate_pet(key,row)
    source_pet(w['pets']['1:0'])
    reference={k:deepcopy(w[k]) for k in FIELDS};p.assets(reference,s)
    cells=q.saved_path(s);require(cells==proof.get('possible_owner_cells')==[[184,133]],'Actual saved cells required')
    return reference,cells


def preflight(a):
    source=hashes();current=q.head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==a.loaded_gateway_commit==current
        and a.source_digest==digest(source),'Frozen loaded source differs')
    for name in (*FROZEN_INPUTS,'root_lease'):
        require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'),'Exact input SHA required: '+name)
    r,t,proof=(read(Path(getattr(a,k)).resolve()) for k in INPUTS)
    reference,cells=continuation_reference(r,t,proof,report_sha=a.continuation_report_sha256,
        terminal_sha=a.continuation_terminal_sha256,source_commit=a.continuation_source_commit)
    require(type(a.before_epoch) is int and a.before_epoch==t['epoch'] and type(a.gateway_pid) is int
        and a.gateway_pid>1 and a.exclusive_root_lease,'Current offline/PID/root lease required')
    q.offline(read(Path(a.offline_state).resolve()),a.before_epoch)
    a.saved_cells=cells;a.continuation_baseline=dict(original_tool=r['tool'],original_report_status=r['status'],
        step=proof['baseline_step'],root_proof_status=proof['status'],historical_terminal_epoch=t['epoch'],historical_terminal_retry=t['retry'])
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,loaded_gateway_commit=current,
        gateway_pid=a.gateway_pid,before_offline_epoch=a.before_epoch,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)')
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T627' in lease.get('purpose','') and bool(lease.get('expected_end')),
        'Current exclusive T627 root lease required')
    return source,reference


def prepared_pets(pets):
    require(set(pets)=={'0:0',*('1:'+str(i) for i in range(1,6))},'Exactly active0/pocket1..5 required')
    for key,row in pets.items():
        if key!='0:0':p.packet_row(row)
    row=pets['0:0'];parsed=p.PetView.from_packet(b'\x67'+bytes.fromhex(row['origin']['record_hex'])).public()
    require(row['origin']==parsed['origin'] and row==p._rows({'x':p.projection(row)})['x'],'Complete real origin/projection required')
    require(row['storage']==row['slot']==row['variant']==0 and row['resource']==208 and row['level']==17
        and row['experience']=='33969' and row['stats_current'] is True and row['hp']>0
        and row['hp']==row['stats'][10] and row['max_hp']==row['stats'][12],'Current trusted Lv17 active0 required')
    require(all(row[k]==parsed['view'][k] for k in ('resource','name','sex','level','record91','equipment_slots','equipment_items')),
        'Stable summon identity/equipment required')


def pet_healthy(s):
    row=s['world']['pets'].get('0:0')
    return bool(row and row['stats_current'] is True and row['variant']==0 and row['hp']>row['max_hp']/2 and row['max_hp']>0)


def apply_pet_event(pets,retired,event,wire):
    if event.get('opcode')!=0x8f:return original_apply(pets,retired,event,wire)
    require(type(event.get('sequence')) is int and event['sequence']>0 and type(event.get('received_ms')) in (int,float)
        and not retired and set(pets)=={'1:'+str(i) for i in range(6)},'One actual8F from six pockets required')
    old=pets['1:0'];source_pet(old);candidate=event['pets'];row=candidate['0:0']
    view=p.PetView.from_packet(b'\x67'+bytes.fromhex(old['record_hex'])).converted(0,0,())
    require(row['generation']>old['generation'],'Summon must advance actual generation')
    expected=deepcopy(pets);expected.pop('1:0')
    expected['0:0']=p._rows({'x':dict(generation=row['generation'],projection=view.public())})['x']
    require(expected==candidate,'8F must preserve every non-target pet and exact source identity')
    return expected


def expected_post(path,s,epoch,body,plan=None,enemy=None,drop=None):
    if path==SUMMON:
        require(s['epoch']==epoch and s['phase']=='online' and s['ready'] is True and s['pending'] is None
            and q.healthy(s) and not s['world']['combat']['target'] and not s['world']['pickup_pending']
            and set(s['world']['pets'])=={'1:'+str(i) for i in range(6)},'Ready living quiet summon source required')
        source_pet(s['world']['pets']['1:0'])
        return dict(epoch=epoch,request_id=body.get('request_id'),pocket_slot=0,active_slot=0,
            expected_source=deepcopy(s['world']['pets']['1:0']),expected_target=None)
    if path==ATTACK:require(pet_healthy(s),'Actual pet HP must exceed half at attack dispatch')
    return original_expected(path,s,epoch,body,plan,enemy,drop)


class Budget(p.Budget):
    def claim(self,path,body,expected,*,token=None):
        try:
            if path==SUMMON:
                require(not self.poisoned and self.counts.get(SELECT)==1 and not any(self.counts.get(k) for k in (SUMMON,ATTACK,RECALL,RESYNC,LOGOUT))
                    and body==expected,'Only one initial summon')
                rid=body.get('request_id');require(type(rid) is str and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',rid)
                    and rid not in self.ids,'Unique summon UI UUID required')
                self.ids.add(rid);self.counts[path]=1;return
            if path in (ATTACK,RECALL,RESYNC,PICKUP):require(self.counts.get(SUMMON)==1,'Summon must precede cycle action')
            if path==ATTACK:require(not self.counts.get(RECALL),'No attack after recall')
            if path in (RESYNC,PICKUP):require(self.counts.get(RECALL)==1,'Recall must precede recovery/pickup')
            return super().claim(path,body,expected,token=token)
        except Exception:self.poisoned=True;raise


# Hooks affect only the private T618/T613 instances, never production/shared modules.
p.prepared_pets=prepared_pets;p.apply_pet_event=apply_pet_event
q.hashes=hashes;q.input_names=lambda a:FROZEN_INPUTS;q.expected_post=expected_post;q.Budget=Budget;q.POSTS=POSTS


class Run(p.Run):
    def __init__(self,a,source,reference,out):
        a.preparation_source_commit=a.continuation_source_commit
        super().__init__(a,source,reference,out)
        self.report.pop('preparation_source_commit');self.report.pop('preparation_baseline')
        self.report.update(tool='T627',continuation_source_commit=a.continuation_source_commit,
            continuation_baseline=deepcopy(a.continuation_baseline),pet_summoned=False)
        self.report['limits'].append('One living pocket0 summon; at most60s read-only real BC/BD health wait; same-run recall/recovery/pickup. No revive, medicine, NPC or SQL.')

    def audit(self,s):
        copy=deepcopy(s);sent=copy['packet_counts'].pop('zone:send:141',0)
        expected=sum(r['path']==SUMMON and r.get('attempt')==self.attempt for r in self.report['requests'])
        require(sent==expected,'Only unique actual8D summon allowed')
        super().audit(copy)

    def inspect(self,s):
        result=super().inspect(s);op=result['world'].get('pet_operation')
        require(not op or op.get('prior_session') or op.get('status') not in ('unconfirmed','conflict'),
            'Unknown pet economic outcome: close only')
        return result

    def summon(self):
        s=self.inspect(self.state());self.panel('pets-panel')
        self.page.locator('#pet-summon-source').select_option('0');self.page.locator('#pet-summon-target').select_option('0')
        require(self.page.locator('#pet-summon-confirm').is_enabled(),'Normal summon preview must be enabled')
        self.snapshot('before_pet_summon',s);self.economic_pending=True;self.click('#pet-summon-confirm',SUMMON,s)
        body=next(r['body'] for r in self.report['requests'] if r['path']==SUMMON)
        after=self.wait(lambda v:(v.get('world',{}).get('pet_operation') or {}).get('request_id')==body['request_id']
            and v['world']['pet_operation']['status']!='pending',timeout=12)
        self.page.wait_for_function('id => (window.t613LastSeen||0)>=id',arg=after['last_event_id'],timeout=3000);self.collect()
        expected=dict(kind='pet_summon',request_id=body['request_id'],epoch=s['epoch'],pocket_slot=0,active_slot=0,
            source_generation=body['expected_source']['generation'],status='confirmed')
        require(after['world']['pet_operation']==expected,'Exact current confirmed summon receipt required')
        for key,delta in (('zone:send:141',1),('zone:receive:143',1),('zone:receive:144',0)):
            require(after['packet_counts'].get(key,0)-s['packet_counts'].get(key,0)==delta,'Actual unique8D/8F/no90 required')
        rows=[e for e in q.current_events(after,self.report['events']) if e['id']>s['last_event_id']]
        conversion=[e for e in rows if e['type']=='owner_pets' and e.get('opcode')==0x8f]
        require(len(conversion)==1 and any(e['type']=='owner_pets' and e.get('opcode')==0xbc and e['id']>conversion[0]['id'] for e in rows)
            and any(e['type']=='pet_operation' and e.get('operation')==expected for e in rows),'Real ordered8F then BC and receipt SSE required')
        self.inspect(after);prepared_pets(after['world']['pets'])
        self.page.wait_for_function("a=>petUI.world?.pet_operation?.request_id===a && petUI.world.pet_operation.status==='confirmed' && document.getElementById('pet-summon-status').textContent.includes('确认')",arg=body['request_id'],timeout=10000)
        self.economic_pending=False;self.report.update(pet_summoned=True,summon=dict(before=deepcopy(s),after=deepcopy(after),body=body,receipt=expected))
        self.snapshot('pet_summon_confirmed',after);self.shot('summoned');self.save()

    def wait_health(self):
        start=self.inspect(self.state());deadline=min(self.end-30,time.monotonic()+60)
        row=dict(before=deepcopy(start),timeout_seconds=60,healthy=False);self.report['health_wait']=row
        while True:
            s=self.inspect(self.state())
            if not q.healthy(s):raise q.Partial('owner_health_stop')
            if pet_healthy(s):row.update(healthy=True,after=deepcopy(s));self.save();return s
            if time.monotonic()>=deadline:
                row['after']=deepcopy(s);self.save();raise q.Partial('no_actual_healthy_pet_within_60s')
            self.page.wait_for_timeout(100)

    def pace(self,goal,gate=None):
        s=super().pace(goal,gate)
        if '0:0' in s['world']['pets'] and not pet_healthy(s):raise q.Partial('pet_health_stop_before_attack')
        return s

    def approach_drop(self,drop):
        s=super().approach_drop(drop)
        require(q.drop_expected(s,drop['id'])==drop and drop in self.available_drops(s),'Same selected generation required after final wait')
        return s

    def normal(self):
        self.page.goto(q.ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe();self.click('#character-login',LOGIN,s)
        s,_=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];expected_post(SELECT,s,self.epoch,{})
        self.snapshot('actual_roster',s);self.page.wait_for_function('() => !!worldPreview.live.source')
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True)
        self.summon();reason=None
        try:
            self.wait_health();self.fight(self.approach_enemy())
            until=min(self.end,time.monotonic()+0.75)
            while time.monotonic()<until:self.inspect(self.state());self.page.wait_for_timeout(100)
            self.report['fights'][0]['after']=deepcopy(self.inspect(self.state()))
            if any(e['type']=='growth_notice_unsupported' and e.get('epoch')==self.epoch for e in self.report['events']):
                raise q.Partial('unsupported_pet_growth_requires_root_review')
            try:self.report['attributed_drops']=p.attributed_drops(self.report['fights'][0],self.report['events'])
            except AssertionError as e:
                self.report['drop_attribution_rejected']=q.safe_error(e);raise q.Partial('ambiguous_natural_drop_source')
        except q.Partial as e:reason=str(e)
        self.report.update(stop_reason_before_recovery=reason,stop_reason=reason);self.save()
        s=self.inspect(self.state())
        if s['world']['combat']['target']:self.stop()
        # Uncertain recall propagates to owned close-only cleanup; no repair by resync.
        self.recall();s=self.inspect(self.state())
        if reason is None:
            if not q.healthy(s):reason='owner_health_stop'
            else:
                try:
                    drops=self.available_drops(s)
                    if not drops:raise q.Partial('no_attributed_natural357_available')
                    self.recover(via_drop=drops[0] if s['latest'][0].get('position_requires_resync') else None)
                    drops=self.available_drops(self.inspect(self.state()))
                    if not drops:raise q.Partial('natural357_missing_after_recovery')
                    self.pickup(drops[0])
                except q.Partial as e:reason=str(e)
        self.report['pet_lifecycle_ledger']=[deepcopy(e) for e in self.report['events'] if e['type']=='owner_pets']
        self.close_normal()
        complete=bool(len(self.report['pickups'])==1 and self.report.get('recovery') and self.report['pet_summoned'] and self.report['pet_recalled'] and reason is None)
        self.report.update(status='passed' if complete else 'partial',collection_confirmed=complete,
            stop_reason=reason or ('bounded_pet_natural_leaf_collected' if complete else 'no_natural_leaf_collected'),
            quest_completed=False,post_pickup_save_verified=False,probability_denominator_claimed=False,protocol_drop_owner_proven=False)
        self.save()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-pet-collection-cycle-live','exclusive-root-lease'):parser.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','continuation-source-commit','root-lease','root-lease-sha256','offline-state','offline-state-sha256')
    for n in (*names,'output'):parser.add_argument('--'+n)
    for n in INPUTS:parser.add_argument('--'+n.replace('_','-'));parser.add_argument('--'+n.replace('_','-')+'-sha256')
    parser.add_argument('--before-epoch',type=int);parser.add_argument('--gateway-pid',type=int);a=parser.parse_args(argv)
    if a.print_source_digest:print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,*INPUTS,'before-epoch','gateway-pid')),'Complete actual root/T625/fresh inputs required')
    source,reference=preflight(a)
    if a.preflight_only:print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source),before_epoch=a.before_epoch)));return 0
    require(a.execute_pet_collection_cycle_live and a.output,'Explicit root execution and fresh output required')
    out=(ROOT/a.output).resolve();require(out.is_relative_to((ROOT/'var').resolve()) and out!=(ROOT/'var').resolve() and not out.exists(),'Fresh var output required')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','collection_confirmed','pet_summoned','pet_recalled','stop_reason','ended_offline','root_action_required')}));return result


if __name__=='__main__':raise SystemExit(main())
