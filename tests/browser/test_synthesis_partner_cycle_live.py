"""T673 root-only bounded next natural21 partner cycle from actual T670 assets.
Import/help/digest/preflight are offline. No revive/recall/NPC/A0/SQL or replay.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_synthesis_core_live as core
import test_core_revive_return_live as pointer
import test_synthesis_result_recovery_live as recovered
paid, q, t, old, leaf = core.paid, core.q, core.t, core.old, core.leaf
ROOT, FIELDS, ORIGIN = core.ROOT, core.FIELDS, core.ORIGIN
require, digest, sha, read, head, safe_error = core.require, core.digest, core.sha, core.read, core.head, core.safe_error
adapted, offline = core.adapted, core.offline
LOGIN, SELECT, MOVE, RESYNC, LOGOUT = core.LOGIN, core.SELECT, core.MOVE, core.RESYNC, core.LOGOUT
ATTACK, STOP, CORE, SUMMON = core.ATTACK, core.STOP, core.CORE, core.SUMMON
POSTS, GATES, MAX_MOVES = core.POSTS, core.GATES, core.MAX_MOVES
SUMMON_SLOT = 6
POCKETS = {'1:'+str(i) for i in (0,2,3,4,5,6)}
REPORT = 'docs/evidence/t670-result-recovery-actual01/report.json'
PROOF = 'docs/evidence/t670-root-verification-01.json'
RAW = 'docs/evidence/t670-result-recovery-actual01/transition-packets.ndjson'
PINS = {REPORT:'17a2203ade4617578e355aa3248141a12671f456770a61ee061ba2ff146cdd57',
        PROOF:'bf6cf30d3d369d26a6310073b222599d31af34aad4f73289192d079773b0b22c',
        RAW:'f41f12ce4647af00c9da771280cb04d2233c7f0cc84e7883c221748aff4bde71'}
OWN = ('tests/browser/test_synthesis_partner_cycle_live.py',
       'tests/unit/test_synthesis_partner_cycle_live_driver.py','docs/tasks/T673-synthesis-partner-cycle.md')
# Non-auth packets only. Actual75/76 remain SSE evidence: production raw capture
# omits those movement bodies. Never manufacture missing bytes from projections.
RAW_ALLOW = recovered.d.RAW_ALLOW | {0x53,0x8e,0x8f,0xa4,0x6a,0x6b,0x6c,0x6d,0x6e,0x78,
    0xb0,0x70,0x71,0x77,0x7b,0x7c,0x85,0x86,0x87,0xb6,0xb8,0xbc,0xbd}
raw_rows = adapted(recovered.d.raw_rows, RAW_ALLOW=RAW_ALLOW)
current_raw = adapted(recovered.d.current_raw, raw_rows=raw_rows)
collision, peaceful = core.collision, core.peaceful
navigation = adapted(pointer.navigation, GATES=GATES, collision=collision)
undispatched_pointer = adapted(pointer.undispatched_pointer, assets=peaceful)


def historical_reference(r,p,raw):
    require(r['tool']=='T670' and r['status']=='passed' and r['actual_game_server'] is True
        and r['real_browser'] is True and r['synthetic_events'] is False and not r['errors']
        and all(r[k] is True for k in ('recovery_verified','protected_assets_verified','normal_close_verified','ended_offline'))
        and not r['root_action_required'] and not r['actual_A0_verified'], 'Actual completed T670 recovery required')
    require(p['status']=='verified_synthesis_result_display_and_recovery' and p['report_sha256']==PINS[REPORT]
        and p['raw_sha256']==PINS[RAW] and r['raw_sha256']==PINS[RAW]
        and p['source_commit']==r['source_commit']=='615063ed14aa072cee2a98f16ca0405e4626cd1d'
        and r['source_digest']==digest(r['source_sha256']) and p['full_assets_recovered'] is True
        and p['normal_close'] is True and p['old_conflict_not_upgraded'] is True and p['actual_A0_count']==0,
        'Root verified six-pet history, not another synthesis')
    require([x['path'] for x in r['requests']]==[LOGIN,SELECT,RESYNC,LOGOUT]
        and r['requests'][1]['body']['slot']==2 and r['requests'][1]['body']['name']=='1707120702', 'Historical four-POST owner only')
    states=[]
    for epoch in (311,312):
        rows=[x['state'] for x in r['steps'] if x['step']=='entry_'+str(epoch)]
        require(len(rows)==1 and rows[0]['epoch']==epoch,'Actual two entry states required')
        s=rows[0];recovered.d.entry_raw(s,raw);recovered.isolated(s);states.append(s)
    rows=[x['state'] for x in r['steps'] if x['step']=='before_normal_close'];require(len(rows)==1,'Unique last full assets')
    s=rows[0];peaceful(states[0]['world'],states[1],cross_entry=True);peaceful(states[1]['world'],s)
    require(s['epoch']==312 and s['world']['map']=='057' and s['world']['player']['cell']==[130,97]
        and s['world']['player']['gold']==p['gold']==2825212 and set(s['world']['pets'])==POCKETS
        and core.techniques(s)==p['techniques']==recovered.TECHNIQUES, 'Current six-pet/GP/44 baseline only')
    require(s['world']['pets']['1:0']['resource']==269 and s['world']['pets']['1:0']['hp']==0
        and s['world']['pets']['1:6']['resource']==208 and s['world']['pets']['1:6']['experience']=='29269'
        and s['world']['inventory']['pocket']['2']['item']==8115 and s['world']['inventory']['pocket']['2']['count']==8,
        'Consumed old sources must never return')
    offline(r['terminal_state'],313,attempt=312,zones=1,retry=2)
    return deepcopy(s)


def baseline():
    require(all(sha(ROOT/p)==v for p,v in PINS.items()),'Frozen T670 evidence changed')
    return historical_reference(read(ROOT/REPORT),read(ROOT/PROOF),raw_rows((ROOT/RAW).read_bytes()))


def hashes():
    result=core.hashes();result.update({p:sha(ROOT/p) for p in (*OWN,*PINS)})
    return dict(sorted(result.items()))


def expected_post(path,s,epoch,body,plan=None,choice=None,level=None):
    if path!=SUMMON:return core.expected_post(path,s,epoch,body,plan,choice,level)
    require(s['epoch']==epoch and s['phase']=='online' and s['ready'] is True and s['pending'] is None
        and s['world']['map']=='023' and set(s['world']['pets'])==POCKETS, 'Only current six-pocket023 summon')
    require(type(body.get('request_id')) is str and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id']), 'Normal UI UUID')
    source=s['world']['pets']['1:6'];leaf.packet_row(source)
    require(source['resource']==208 and source['variant']==0 and source['hp']>0
        and source['storage']==1 and source['slot']==6 and type(source['generation']) is int and source['generation']>0,
        'Current full pocket6 live208 with generation required')
    return dict(epoch=epoch,request_id=body['request_id'],pocket_slot=6,active_slot=0,expected_source=deepcopy(source),expected_target=None)


class Budget(core.Budget):
    def claim(self,path,body,expected):
        if self.counts.get(CORE) and path not in (RESYNC,LOGOUT):
            self.poisoned=True;raise AssertionError('First core stops all hunting')
        super().claim(path,body,expected)


def preflight(a):
    require(type(a.max_kills) is int and 1<=a.max_kills<=30 and type(a.max_seconds) is int
        and 30<=a.max_seconds<=900,'At most30 kills/300 moves/900 seconds')
    source=hashes();s=baseline();current=head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current==a.loaded_gateway_commit
        and digest(source)==a.source_digest,'Frozen loaded source differs')
    require(type(a.before_epoch) is int and a.before_epoch>=313 and type(a.gateway_pid) is int and a.gateway_pid>1
        and a.exclusive_root_lease,'Fresh >=313 root epoch/PID/lease')
    for n in ('offline_state','root_lease'):
        require(sha(Path(getattr(a,n)).resolve())==getattr(a,n+'_sha256'),'Root input changed')
    fresh=read(Path(a.offline_state).resolve());offline(fresh,a.before_epoch);recovered.isolated(fresh)
    expected=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',
        source_commit=current,loaded_gateway_commit=current,source_digest=a.source_digest,gateway_pid=a.gateway_pid,
        before_offline_epoch=a.before_epoch,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)',historical_evidence_sha256=PINS,
        raw_capture=str(Path(a.raw_capture).resolve()),raw_prefix_bytes=a.raw_prefix_bytes,raw_prefix_sha256=a.raw_prefix_sha256)
    lease=read(Path(a.root_lease).resolve())
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T673' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Exact root lease')
    require(current_raw(a)==[],'Raw boundary must precede login')
    return source,s


class Run(core.Run):
    def __init__(self,a,source,s,out):
        q.Run.__init__(self,a,source,{k:deepcopy(s['world'][k]) for k in FIELDS},out)
        self.baseline_state=deepcopy(s);self.first_techniques=core.techniques(s)
        self.budget=Budget(a.max_kills);self.current_map='057';self.gates=0;self.cross_pending=False;self.gate_before=None
        self.auth_cleanup_proof=None;self.entry_pending=True;self.stage='peaceful';self.active_ready=False
        self.end=time.monotonic()+a.max_seconds
        self.report.update(tool='T673',historical_evidence_sha256=PINS,fights=[],acquisition=None,recovery_verified=False,
            actual_A0_verified=False,selected_sql_save_verified=False,
            limits=['Normal057->003->017->059->023; current pocket6 to active0, actual21 own kill and first natural core only.',
                'At most30 attacks/300 combined moves and stops/900 seconds. No drop is partial, never sex filtering.',
                'One81 requires fresh67/own87/confirmed; unknown never replayed. One production resync then owned close.',
                'No C3/8C/A0/NPC/SQL. Owner XP absent from66; full synthesis and random result remain unverified.'])
    def frozen(self):
        adapted(old.Run.frozen,hashes=hashes)(self);current_raw(self.args)
    guard=adapted(old.Run.guard,POSTS=POSTS,expected_post=expected_post)
    observe=pointer.Run.observe
    navigation_plan=adapted(pointer.Run.navigation_plan,navigation=navigation)
    _pace=adapted(old.Run.pace,navigation=navigation)
    def _walk(self,goal=None):
        return adapted(old.Run.walk,MAX_MOVES=MAX_MOVES,GATES=GATES,navigation=self.navigation_plan,
            collision=collision,transition=core.transition)(self,goal)
    canvas_move=adapted(pointer.Run.canvas_move,undispatched_pointer=undispatched_pointer)
    summon=adapted(core.Run.summon,SUMMON_SLOT=SUMMON_SLOT)
    def audit(self,s):
        core.Run.audit(self,s);recovered.isolated(s)
        for code in (0xc3,0x8c,0xa0,0x9b,0xc1,0xa6,0x9f,0x82):
            require(s['packet_counts'].get('zone:send:'+str(code),0)==0,'Forbidden operation packet')
        for code in (0xa3,0xa4,0x53,0x8e,0xc2,0x9c):
            require(s['packet_counts'].get('zone:receive:'+str(code),0)==0,'No old economic result replay')
    def entry(self,s,*,initial=False):
        require(self.entry_pending and s['epoch']==self.epoch,'Expected current entry only')
        peaceful(self.reference,s,cross_entry=True);require(core.techniques(s)==self.first_techniques,'Actual unchanged44')
        m=pointer.owner(s)
        require(m['cell']==m['target']==s['world']['player']['cell'] and m.get('position_valid') is True
            and not m.get('position_requires_resync') and 'request_id' not in m,'Actual fresh66 owner position')
        if initial:require(s['world']['map']=='057' and set(s['world']['pets'])==POCKETS,'Fresh T670 six-pocket entry')
        self.page.wait_for_function('id=>(window.t609LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000);self.collect()
        evidence=q.entry_events(s,self.report['events']);evidence['actual44']=core.technique_entry(s,self.report['events'])
        evidence['raw']=recovered.d.entry_raw(s,current_raw(self.args))
        self.report.setdefault('entries',[]).append(evidence);self.remember(s);self.entry_pending=False
        self.inspect(s);self.snapshot('entry_'+str(s['epoch']),s);self.view(s);self.shot('entry-'+str(s['epoch']))
    def recover(self):
        try:
            super().recover()
            require(self.state()['world'].get('pet_operation') is None,'Old summon cannot survive as current receipt')
        except Exception:
            self.report['recovery_verified']=False;raise
    def hunt(self):
        goals=core.layer1_goals(self.inspect(self.state()));require(goals,'No collision-reachable layer1 points')
        index=0;seen=set();reason='no_random_core'
        while self.budget.counts.get(ATTACK,0)<self.args.max_kills and time.monotonic()<self.end-90 and self.budget.counts.get(MOVE,0)+self.budget.counts.get(STOP,0)<MAX_MOVES-20:
            s=self.inspect(self.state());pet=s['world']['pets']['0:0']
            if pet['hp']<=pet['max_hp']/2 or s['world']['player']['hp']<=s['world']['player']['max_hp']/2:reason='health_threshold';break
            candidates=[e for e in s['world']['entities'].values() if e.get('kind')==4 and e.get('resource')==21 and e.get('hp',0)>0 and e.get('status')!=1
                and (s['epoch'],e['key'],e['entry_generation']) not in seen]
            candidates.sort(key=lambda e:core.distance(pointer.owner(s)['target'],e['cell']));ready=None
            for e in candidates:
                try:core.pet_paths(s,e['cell'])
                except (AssertionError,subprocess.SubprocessError):continue
                ready=core.target(s,e['key']);break
            if ready:
                seen.add((s['epoch'],ready['entity']['key'],ready['entry_generation']));drop=self.fight(ready)
                if drop:self.acquire(drop);reason='core_acquired';break
            else:
                goal=goals[index%len(goals)]
                if core.distance(pointer.owner(s)['target'],goal)<=2:index+=1;self.page.wait_for_timeout(500)
                else:self.walk(goal)
        self.report['stop_reason']=reason
    def normal(self):
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.worldPreview&&!!window.gameplay&&!!window.characterSelectionUI&&!!window.petUI')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.report['raw_capture_boundary']=dict(path=str(Path(self.args.raw_capture).resolve()),prefix_bytes=self.args.raw_prefix_bytes,
            prefix_sha256=self.args.raw_prefix_sha256,before_epoch=s['epoch'],first_event_id=s['last_event_id'])
        self.click('#character-login',LOGIN,s)
        s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.snapshot('actual_roster',s)
        expected_post(SELECT,s,self.epoch,{},level=self.reference['player']['level'])
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True)
        while self.current_map!='023':self.walk()
        self.summon();self.hunt();self.recover()
        before=self.inspect(self.state());self.collect();self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=before['transport']['zone_connections'],retry=self.retry)
        self.report['close_identity']=identity;self.click('#live-disconnect',LOGOUT,before)
        final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=identity['zones'],retry=self.retry);self.owned=False;self.frozen()
        self.report.update(status=core.classify(self.report['acquisition'],self.report['recovery_verified']),ended_offline=True,
            normal_close_verified=True,terminal_state=final,protected_assets_verified=True,source_hashes_stable=True,raw_replay_verified=False)
    def save(self):
        self.report['stage']=self.stage;q.Run.save(self)
    def execute(self):
        try:super().execute()
        finally:
            try:
                rows=current_raw(self.args);p=self.out/'transition-packets.ndjson'
                p.write_text(''.join(json.dumps(r)+'\n' for r in rows));self.report['raw_sha256']=sha(p)
            except Exception as e:self.report.update(status='failed',raw_archive_error=safe_error(e))
            self.safe_save()


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[x.split('=',1)[0] for x in argv if x.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate options refused');p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-partner-cycle-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','raw-capture','raw-prefix-sha256')
    for n in (*names,'output'):p.add_argument('--'+n)
    for n in ('before-epoch','gateway-pid','raw-prefix-bytes'):p.add_argument('--'+n,type=int)
    p.add_argument('--max-seconds',type=int,default=900);p.add_argument('--max-kills',type=int,default=30);a=p.parse_args(argv)
    if a.print_source_digest:
        require(argv==['--print-source-digest'],'Digest cannot execute');print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,'before-epoch','gateway-pid','raw-prefix-bytes')),'Complete root attestations')
    source,s=preflight(a)
    if a.preflight_only:
        require(not a.execute_partner_cycle_live,'Preflight cannot execute');print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source))));return 0
    require(a.execute_partner_cycle_live and a.output,'Explicit execution and fresh output');raw=ROOT/a.output
    require(not any(x.is_symlink() for x in (raw,*raw.parents)),'No output symlinks');out=raw.resolve()
    require(out.parent==ROOT/'var' and out.name.startswith('t673-') and not out.exists(),'Fresh var/t673-* only');out.mkdir(parents=True,exist_ok=False)
    run=Run(a,source,s,out);run.save();run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','stop_reason','ended_offline','root_action_required','error')}))
    return 0 if run.report['status'] in ('passed','partial') else 1


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as e:print(json.dumps(dict(status='failed',stage='preflight',error=safe_error(e))));raise SystemExit(1)
