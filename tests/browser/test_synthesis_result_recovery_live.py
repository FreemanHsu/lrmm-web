"""T670 root-only display/reentry of the already generated T668 pet.
Offline import/help/digest/preflight. Four POSTs only: login/select/resync/logout.
No new synthesis, service opening, movement, economic action, SQL or replay.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_pet_synthesis_execute_live as d
ROOT, FIELDS, ORIGIN = d.ROOT, d.FIELDS, d.ORIGIN
require, digest, sha, read, head, safe_error = d.require, d.digest, d.sha, d.read, d.head, d.safe_error
LOGIN, SELECT, RESYNC, LOGOUT = d.LOGIN, d.SELECT, d.RESYNC, d.LOGOUT
POSTS = {LOGIN, SELECT, RESYNC, LOGOUT}
REPORT = 'docs/evidence/t668-synthesis-actual01/report.json'
RAW = 'docs/evidence/t668-synthesis-actual01/transition-packets.ndjson'
PROOF = 'docs/evidence/t668-root-verification-01.json'
RECOVERED = 'docs/evidence/t668-root-recovered-state-01.json'
CLOSE = 'docs/evidence/t668-root-close-01.json'
PINS = {
    REPORT: '4e53894fa0461ad66f1c0766c96ec0627cfb23778c902d8196566c57ed501196',
    RAW: 'de92c800bbf73e1edaa783fc10832f71b73a7a8ca87e9e6e839fc1917d51a84a',
    PROOF: 'f0b1dfdbbca5b1c85f9787f3a2c317171eb32acdc9ab7a689bd4378f172814e6',
    RECOVERED: 'f1cf2d0b1d3854db59b9d9fc0526eb80fb68bbe3895eb2f92ffb6d66536e64f1',
    CLOSE: '74a6515653cb3c72a56cf970b52ae2daf2351757a8dacfb5088dac2a6421ee67',
}
OWN = ('tests/browser/test_synthesis_result_recovery_live.py',
       'tests/unit/test_synthesis_result_recovery_live_driver.py',
       'docs/tasks/T670-synthesis-result-recovery.md')
TECHNIQUES = [0, 2, 0, 0, 0, 0, 0, 0, 0, 0]


def historical_reference(r, p, s, c, raw):
    """Validate immutable history without upgrading its failed/conflict receipt."""
    require(r['tool']=='T668' and r['status']=='failed' and r['actual_game_server'] is True
        and r['real_browser'] is True and r['synthetic_events'] is False
        and not any(r[k] for k in ('execution_verified','actual_A0_verified','recovery_verified','ended_offline'))
        and r['root_action_required'] is True and r['execution']['status']=='unconfirmed',
        'Original failed T668 must remain failed, not a repaired live run')
    require(p['status']=='verified_actual_synthesis_success_after_conflict_recovery'
        and p['source_commit']==r['source_commit']=='aeeb0be453fb95d6f3dfed239c23892391e55757'
        and p['report_sha256']==PINS[REPORT] and p['raw_sha256']==PINS[RAW]
        and p['source_files_verified']==len(r['source_sha256'])
        and r['source_digest']==digest(r['source_sha256'])
        and p['actual_A0_count']==1 and p['actual_success'] is True and p['full_assets_recovered'] is True
        and p['normal_offline_epoch']==309 and p['close_attempt']==308,
        'Root verified actual success/recovered assets/normal close required')
    paths=[x['path'] for x in r['requests']]
    require(paths==[LOGIN,SELECT,d.OPEN,d.QUERY,d.EXECUTE], 'Historical unique A0 and normal selection only')
    before=r['execution']['before'];body=r['execution']['body']
    require(before['epoch']==body['epoch']==307 and body==r['requests'][-1]['body']
        and body==d.expected_post(d.EXECUTE,before,307,body)
        and r['requests'][1]['body']['slot']==2 and r['requests'][1]['body']['name']=='1707120702',
        'Actual307 exact directed execution preimage')
    rr=[x for x in raw if x['epoch']==307]; cuts=[i for i,x in enumerate(rr) if x['data'].startswith('c2')]
    require(len(cuts)==1, 'Unique historical query')
    cut=cuts[0]; initial=rr[:cut]; actual=rr[cut+1:]
    require(rr[cut]['data']=='c21e021e0304' and [x['data'][:2] for x in actual]==['91','91','67','be','a3']
        and actual[0]['data']=='9100' and actual[1]['data']=='9101'
        and actual[2]['data'].startswith('6701000d01') and actual[3]['data']=='befc1b2b00'
        and actual[4]['data']==p['actual_A3']=='a30d0100020200', 'Actual unique ordered success packets')
    d.entry_raw(before,initial)
    life=d.PetLifecycle(307)
    for i,x in enumerate(initial,1):
        if x['data'].startswith('67'):life.apply(bytes.fromhex(x['data']),307,i)
    require(d._rows(life.snapshot()['records'])==before['world']['pets'], 'Historical seven-pet preimage')
    owners=[e for e in r['events'] if e.get('epoch')==307 and e['type']=='owner_pets' and e['id']>before['last_event_id']]
    require(len(owners)==3, 'Actual continuous three owner transitions')
    for i,(x,e) in enumerate(zip(actual[:3],owners),len(initial)+2):
        b=bytes.fromhex(x['data']);life.apply(b,307,i)
        require(e['opcode']==b[0] and e['received_ms']==x['received_ms']
            and e['pets']==d._rows(life.snapshot()['records']) and e['revision']==life.snapshot()['revision'],
            'Original owner SSE must match raw effects')
    expected={k:deepcopy(before['world'][k]) for k in FIELDS}
    expected['pets']=d._rows(life.snapshot()['records']);expected['player']['gold']=2825212
    d.prior.assets(expected,s,cross_entry=True)
    require(s['epoch']==308 and s['phase']=='online' and s['ready'] is True and s['retry']==1
        and s['world']['map']=='057' and s['world']['player']['name']=='1707120702'
        and s['world']['player']['type']==0 and s['world']['player']['level']==15
        and set(s['world']['pets'])=={'1:'+str(i) for i in (0,2,3,4,5,6)}
        and s['world']['inventory']['pocket']['2']['item']==8115
        and s['world']['inventory']['pocket']['2']['count']==8, 'Actual308 complete six-pocket result')
    pet=s['world']['pets']['1:0'];d.leaf.packet_row(pet)
    require((pet['resource'],pet['level'],pet['slot'],pet['equipment_slots'])==(269,16,0,1)
        and pet['equipment_items']==pet['equipment_durations']==[0,0,0]
        and p['result_resource']==269 and p['result_level']==16 and p['result_slot']==0
        and p['result_equipment_capacity']==1 and p['result_equipment_items']==[0,0,0]
        and (p['gold_before'],p['gold_after'])==(2827812,2825212), 'Actual empty equipment capacity is not equipped gear')
    require(d.core.techniques(before)==[0]*10 and d.core.techniques(s)==p['techniques']==TECHNIQUES
        and d.validate_synthesis_technique_growth(d.core.techniques(before),bytes.fromhex(actual[-1]['data']),expected_skill=2)==TECHNIQUES,
        'Actual full A3 and recovered44 technique growth')
    d.entry_raw(s,raw)
    op=s['pet_synthesis_operation']
    require(op['status']=='conflict' and op['prior_session'] is True and op['epoch']==307
        and op['request_id']==body['request_id'] and not op['technique_growth_verified']
        and op['evidence']['status']=='conflict' and op['evidence']['result'] is None
        and s['pet_synthesis_operations']==[], 'Original conflict remains historical, never confirmed')
    require(c['owner']=='root' and c['prior_epoch']==308 and c['response']=={'offline':True}
        and c['final_state']['pet_synthesis_operation']==op, 'Root closure preserves old conflict')
    d.offline(c['final_state'],309,attempt=308,zones=1,retry=1)
    return deepcopy(s)


def baseline():
    require(all(sha(ROOT/p)==v for p,v in PINS.items()), 'Frozen actual01 evidence changed')
    return historical_reference(*(read(ROOT/p) for p in (REPORT,PROOF,RECOVERED,CLOSE)),d.raw_rows((ROOT/RAW).read_bytes()))


def hashes():
    result=d.hashes();result.update({p:sha(ROOT/p) for p in (*OWN,*PINS)})
    return dict(sorted(result.items()))


def isolated(s):
    f=s['pet_synthesis_service']
    require(all(f.get(k) is None for k in ('service','pending','result','candidate')) and not f['uncertain']
        and s.get('pet_synthesis_operation') is None and s.get('pet_synthesis_operations')==[],
        'Fresh gateway has no old service, candidate, receipt or new operation')


def expected_post(path,s,epoch,body,plan=None,choice=None,level=None):
    require(path in POSTS, 'Only login/select/resync/logout permitted')
    return d.prior.t.expected_post(path,s,epoch,body,level=15)


class Budget:
    def __init__(self):self.counts={};self.poisoned=False
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and digest(body)==digest(expected) and not self.counts.get(path)
                and not self.counts.get(LOGOUT), 'Forbidden/changed/repeated POST')
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={}, 'Only owned login may close')
            else:
                require(not self.poisoned, 'Unknown dispatch: only normal owned close remains')
                previous={LOGIN:{},SELECT:{LOGIN:1},RESYNC:{LOGIN:1,SELECT:1}}[path]
                require(self.counts==previous, 'Exact four-POST order and single recovery')
            self.counts[path]=1
        except Exception:self.poisoned=True;raise


def preflight(a):
    require(30<=a.max_seconds<=600, 'Maximum600 seconds');source=hashes();s=baseline();current=head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current==a.loaded_gateway_commit
        and digest(source)==a.source_digest, 'Frozen loaded source differs')
    require(type(a.before_epoch) is int and a.before_epoch>=309 and type(a.gateway_pid) is int
        and a.gateway_pid>1 and a.exclusive_root_lease, 'Fresh >=309 epoch/PID/root lease')
    for name in ('offline_state','root_lease'):
        require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'), 'Root attestation changed')
    fresh=read(Path(a.offline_state).resolve());d.offline(fresh,a.before_epoch)
    require(fresh.get('pet_synthesis_operation') is None and fresh.get('pet_synthesis_operations')==[], 'New gateway without imported receipt required')
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',
        source_commit=current,loaded_gateway_commit=current,source_digest=a.source_digest,gateway_pid=a.gateway_pid,
        before_offline_epoch=a.before_epoch,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)',historical_evidence_sha256=PINS,
        raw_capture=str(Path(a.raw_capture).resolve()),raw_prefix_bytes=a.raw_prefix_bytes,raw_prefix_sha256=a.raw_prefix_sha256)
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T670' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']), 'Exact current root lease')
    require(d.current_raw(a)==[], 'Fresh raw boundary must precede login')
    return source,s


class Run(d.Run):
    def __init__(self,a,source,s,out):
        d.q.Run.__init__(self,a,source,{k:deepcopy(s['world'][k]) for k in FIELDS},out)
        self.baseline_state=deepcopy(s);self.reference_state=deepcopy(s);self.first_techniques=d.core.techniques(s)
        self.budget=Budget();self.current_map='057';self.gates=0;self.cross_pending=False;self.gate_before=None
        self.auth_cleanup_proof=None;self.entry_pending=True;self.stage='preflight';self.end=time.monotonic()+a.max_seconds;self.continuation=True
        self.report.update(tool='T670',historical_evidence_sha256=PINS,historical_status='failed_conflict_preserved',
            result_display_verified=False,recovery_verified=False,actual_A0_verified=False,execution_verified=False,
            limits=['Already generated T668 pet display and reentry only; not another synthesis or repaired historical confirmation.',
                'Only login/select/one production resync/logout. No service open/query, movement, economic POST or replay.',
                'New66 position and complete six67/68/44 are authoritative; old307 conflict remains untouched.',
                'Visible detail fields and full server attributes recorded separately; no SQL/crash durability or direct confirmed UI/random failure claim.'])
    def frozen(self):
        d.adapted(d.old.Run.frozen,hashes=hashes)(self)
        require(all(sha(ROOT/p)==v for p,v in PINS.items()), 'Frozen historical evidence changed')
        d.current_raw(self.args)
    guard=d.adapted(d.old.Run.guard,POSTS=POSTS,expected_post=expected_post)
    response=d.adapted(d.core.baseline.Run.response,POSTS=POSTS)
    def unresolved(self):return False  # This driver cannot dispatch an economic action.
    def audit(self,s):
        super().audit(s)
        require(s['packet_counts'].get('zone:receive:103',0)==6, 'Exactly six entry pets')
        for op in (0x91,0xbe,0xa3,0x9c,0xc2):
            require(s['packet_counts'].get('zone:receive:'+str(op),0)==0, 'No old synthesis/economic packet replay')
    def inspect(self,s):
        super().inspect(s);isolated(s);return s
    def display(self,label):
        self.stage='normal_result_display';before=self.inspect(self.state());count=len(self.report['requests']);pet=before['world']['pets']['1:0']
        self.panel('pets-panel');self.page.locator('#pet-pocket-grid [data-slot="0"]').click()
        self.page.wait_for_function('()=>document.getElementById("pet-detail").textContent.includes("Lv.16")')
        detail=self.page.locator('#pet-detail').inner_text();empty=self.page.locator('#pet-pocket-grid [data-slot="1"]').inner_text()
        require(all(v in detail for v in (pet['name'],'Lv.16',f"HP {pet['hp']}/{pet['max_hp']}",pet['experience'],pet['base_experience'],pet['next_experience']))
            and '空槽' in empty and self.page.locator('#pet-pocket-count').inner_text()=='宠物口袋 6/20', 'Normal detail and empty pocket1')
        # Read production state only; never inject a pet, service, selection, ACK or event.
        visible=self.page.evaluate('()=>({pet:gameplay.world.pets["1:0"],source:petSynthesisUI.source(0),choices:petSynthesisUI.choices})')
        require(visible['pet']==visible['source']==pet and visible['choices']=={}, 'Current complete server pet and eligible empty-equipment source')
        self.shot(label+'-pet-detail');self.panel('pet-synthesis-panel')
        options={}
        for which in ('main','sub'):
            loc=self.page.locator('#pet-synthesis-'+which+' option[value="0"]')
            options[which]=dict(text=loc.inner_text(),option_disabled=loc.evaluate('(o)=>o.disabled'),control_disabled=self.page.locator('#pet-synthesis-'+which).is_disabled())
            # option.disabled is independent of the parent select's no-service gate.
            require(options[which]['option_disabled'] is False and pet['name'] in options[which]['text']
                and '等级 16' in options[which]['text'] and options[which]['control_disabled'] is True,
                '269 source option exists; service-closed selection control remains disabled')
        require(self.page.locator('#pet-synthesis-main').input_value()==self.page.locator('#pet-synthesis-sub').input_value()==''
            and self.page.locator('#pet-synthesis-query').is_disabled() and self.page.locator('#pet-synthesis-confirm').is_disabled(), 'No chosen/query/execution intent')
        after=self.inspect(self.state());require(len(self.report['requests'])==count, 'Read-only panel actions must send zero POST')
        self.report.setdefault('displays',[]).append(dict(label=label,epoch=after['epoch'],detail_text=detail,empty_slot1_text=empty,
            server_pet=deepcopy(pet),synthesis_options=options,source_eligible=True,service_opened=False,zero_POST=True))
        self.snapshot(label+'_display',after);self.shot(label+'-synthesis-options');self.report['result_display_verified']=True
    def recover(self):
        self.stage='production_resync';before=self.inspect(self.state());self.sync_events(before);self.snapshot('before_resync',before)
        previous=dict(epoch=self.attempt,complete=True,roles=['login','manager','zone'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True;count=len(self.report['requests'])
        result=self.page.evaluate('epoch=>worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch), 'Unknown owned resync')
        self.report['resync_started']=True;s,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=previous)
        require([r['path'] for r in self.report['requests'][count:]]==[RESYNC], 'No POST replay during resync')
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.moves=self.gates=0;self.recover_pending=False;self.entry_pending=True
        self.entry(s);isolated(s)
        self.report['recovery']=dict(authentication=auth,prior_close=previous,no_old_POST_replay=True,full_assets_verified=True,
            actual44_verified=True,new_receipt_absent=True,old307_conflict_not_upgraded=True,old_service_and_selection_isolated=True,selected_sql_save_verified=False)
        self.display('recovered');self.report['recovery_verified']=True
    def normal(self):
        self.stage='fresh_gateway_authentication';self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.worldPreview&&!!window.characterSelectionUI&&!!window.petSynthesisUI&&!!window.gameplay')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.report['raw_capture_boundary']=dict(path=str(Path(self.args.raw_capture).resolve()),prefix_bytes=self.args.raw_prefix_bytes,
            prefix_sha256=self.args.raw_prefix_sha256,before_epoch=s['epoch'],first_event_id=s['last_event_id'])
        self.click('#character-login',LOGIN,s);s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.snapshot('actual_roster',s);expected_post(SELECT,s,self.epoch,{})
        self.page.locator('#character-selection input[type="radio"][value="2"]').check();self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True);self.display('initial');self.recover()
        self.stage='normal_owned_logout';before=self.inspect(self.state());self.sync_events(before);self.snapshot('before_normal_close',before)
        self.report['close_identity']=dict(attempt=self.attempt,public=self.epoch,zones=1,retry=self.retry)
        self.click('#live-disconnect',LOGOUT,before);final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        d.offline(final,self.epoch+1,attempt=self.attempt,zones=1,retry=self.retry);self.owned=False;self.frozen()
        require([r['path'] for r in self.report['requests']]==[LOGIN,SELECT,RESYNC,LOGOUT], 'Exactly four allowed POSTs')
        rows=d.current_raw(self.args);(self.out/'transition-packets.ndjson').write_text(''.join(json.dumps(r)+'\n' for r in rows))
        self.report.update(status='passed',ended_offline=True,normal_close_verified=True,terminal_state=final,
            protected_assets_verified=True,source_hashes_stable=True,selected_sql_save_verified=False,
            raw_sha256=sha(self.out/'transition-packets.ndjson'))


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[x.split('=',1)[0] for x in argv if x.startswith('--')]
    require(len(flags)==len(set(flags)), 'Duplicate options refused');p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-result-recovery-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','raw-capture','raw-prefix-sha256')
    for n in (*names,'output'):p.add_argument('--'+n)
    for n in ('before-epoch','gateway-pid','raw-prefix-bytes'):p.add_argument('--'+n,type=int)
    p.add_argument('--max-seconds',type=int,default=600);a=p.parse_args(argv)
    if a.print_source_digest:
        require(argv==['--print-source-digest'], 'Digest cannot execute');print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,'before-epoch','gateway-pid','raw-prefix-bytes')), 'Complete root attestations required')
    source,s=preflight(a)
    if a.preflight_only:
        require(not a.execute_result_recovery_live, 'Preflight cannot execute');print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source))));return 0
    require(a.execute_result_recovery_live and a.output, 'Explicit execution/fresh output required');raw=ROOT/a.output
    require(not any(x.is_symlink() for x in (raw,*raw.parents)), 'No output symlinks');out=raw.resolve()
    require(out.parent==ROOT/'var' and out.name.startswith('t670-') and not out.exists(), 'Fresh var/t670-* only');out.mkdir(parents=True,exist_ok=False)
    run=Run(a,source,s,out);run.save();run.execute();print(json.dumps({k:run.report.get(k) for k in ('status','ended_offline','root_action_required','error')}))
    return 0 if run.report['status']=='passed' else 1


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as e:print(json.dumps(dict(status='failed',stage='preflight',error=safe_error(e))));raise SystemExit(1)
