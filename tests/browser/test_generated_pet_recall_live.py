"""T679 ROOT ONLY: saved active269 -> one recall0 -> one production resync.
Offline import/help/digest/preflight/tests. No summon, move, combat, NPC,
economy, revive, SQL, retry or replay. Unknown permits owned cleanup only.
"""
from copy import deepcopy
import argparse
import json
from pathlib import Path
import re
import struct
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_generated_pet_cycle_live as g
h,x,prior,core,leaf,q,old=g.h,g.x,g.prior,g.core,g.leaf,g.q,g.old
ROOT,FIELDS,ORIGIN=g.ROOT,g.FIELDS,g.ORIGIN
require,digest,sha,read,head,safe_error=g.require,g.digest,g.sha,g.read,g.head,g.safe_error
adapted,offline,current_raw,raw_rows=g.adapted,g.offline,g.current_raw,g.raw_rows
LOGIN,SELECT,RECALL,RESYNC,LOGOUT=g.LOGIN,g.SELECT,g.RECALL,g.RESYNC,g.LOGOUT
ORDER=(LOGIN,SELECT,RECALL,RESYNC)
POSTS={*ORDER,LOGOUT}
REPORT='docs/evidence/t676-generated-pet-actual01/report.json'
RAW='docs/evidence/t676-generated-pet-actual01/transition-packets.ndjson'
PROOF='docs/evidence/t676-root-verification-01.json'
PINS={REPORT:'2b5bd275a7b3805134b518f871c488c3e96d354d8c7ad8aa8c21a0a0fc27fc6d',
      RAW:'a2f92d000c1257d93ff45b19a77d946ff77e6516a1cfb46e343dc391c7055286',
      PROOF:'2092a6af0124dd867d9f7472a0cf56061ed9b84b221c280786ef53b56dcd6dec'}
OWN=('tests/browser/test_generated_pet_recall_live.py','tests/unit/test_generated_pet_recall_live_driver.py','docs/tasks/T679-generated-pet-recall.md')
ACTIVE={'0:0',*('1:'+str(i) for i in (2,3,4,5,6))}
POCKET={'1:'+str(i) for i in (0,2,3,4,5,6)}
CONT_REPORT='docs/evidence/t679-generated-pet-recall-actual01/report.json'
CONT_RAW='docs/evidence/t679-generated-pet-recall-actual01/transition-packets.ndjson'
CONT_PROOF='docs/evidence/t679-root-verification-01.json'
CONT_PINS={CONT_REPORT:'8cdcc29faf3219a8a2b22ff7bd2b8f9d092d911cdfcddbf6c363e4431c4c98c1',
    CONT_RAW:'89c7a061c61ef43c6dbf4239e571f873ed0231b3be80ca8075500e979af72a9b',
    CONT_PROOF:'96ec75b8516c0251c80b501e72390f8f660ef0171ca17788dcec7eb438bc032d'}


def baseline():
    require(all(sha(ROOT/p)==v for p,v in PINS.items()),'Frozen actual T676 evidence changed')
    r,p=read(ROOT/REPORT),read(ROOT/PROOF);raw=raw_rows((ROOT/RAW).read_bytes())
    require(r['tool']=='T676' and r['status']=='failed' and r['actual_game_server'] is True
        and r['real_browser'] is True and r['synthetic_events'] is False and r['summon_confirmed']
        and r['joint_movement_verified'] and not r['recall_confirmed'] and not r['recovery_verified']
        and p['status']=='verified_generated_pet_summon_movement_and_predispatch_rejection'
        and p['report_sha256']==PINS[REPORT] and p['raw_sha256']==r['raw_sha256']==PINS[RAW]
        and p['source_commit']==r['source_commit'] and p['source_digest']==r['source_digest']==digest(r['source_sha256'])
        and p['recall_wire_count']==0 and p['normal_close'] and p['gateway_stopped'],'Actual partial T676 remains failed')
    require([v['path'] for v in r['requests']]==[LOGIN,SELECT,g.SUMMON,g.MOVE,g.MOVE,RECALL,LOGOUT]
        and [v for v in r['responses'] if v['path']==RECALL]==[dict(path=RECALL,status=409,body=dict(error=p['recall_error']))],
        'One explicitly rejected historical recall, no retry')
    entry=next(v['state'] for v in r['steps'] if v['step']=='entry_314')
    prior.assets(g.baseline()['world'],entry,cross_entry=True)
    x.entry_raw(entry,[v for v in raw if v['data'][:2] in ('66','67','68','43','44')])
    s=deepcopy(next(v['state'] for v in r['steps'] if v['step']=='before_owned_cleanup'))
    g.replay(s,r['events'],raw)
    g.operation_result(r['summon']['before'],r['summon']['after'],r['summon']['body'],r['events'],raw,g.SUMMON)
    require(set(s['world']['pets'])==ACTIVE and s['world']['pets']['0:0']['stats'][10:12]==[3,3]
        and core.techniques(s)==h.TECHNIQUES and not any(s['packet_counts'].get(k,0) for k in
        ('zone:send:140','zone:receive:83','zone:receive:142')),'Actual active269 HP3 MP3; zero8C/53/8E')
    for walk in r['walks']:g.movement_evidence(walk['before'],walk['after'],walk['plan'],walk['response'],r['events'],raw)
    expected=deepcopy(entry['world']);expected['pets']=deepcopy(s['world']['pets']);prior.assets(expected,s)
    offline(r['terminal_state'],315,attempt=314,zones=1,retry=0)
    return s


def hashes():
    result=g.hashes();result.update({p:sha(ROOT/p) for p in (*OWN,*PINS,*CONT_PINS)})
    return dict(sorted(result.items()))


def cross_pets(before,after):
    """Compare complete new67 to old proven projection, never manufacture67.
    Only active budget serialization and T373 time may differ; saved HP/MP must
    match. Later actual BC/BD may advance stats, with complete raw/SSE evidence.
    """
    require(set(before)==set(after) and set(after) in (ACTIVE,POCKET),'Exact six-pet saved layout')
    differences={}
    for key,oldpet in before.items():
        new=after[key];leaf.packet_row(new)
        a=leaf.projection(oldpet)['projection'];b=leaf.projection(new)['projection']
        left,right=deepcopy(a['view']),deepcopy(b['view']);allowed=set(range(96,100))
        if key=='0:0':
            require(a['stats_current'] is True,'Historical active stats incomplete')
            left.pop('budget');right.pop('budget');allowed|={0,1,30,61,100,*range(62,90)}
        else:leaf.packet_row(oldpet)
        require(left==right,'Saved functional pet fields including HP/MP changed')
        aa,bb=bytes.fromhex(a['origin']['record_hex']),bytes.fromhex(new['record_hex'])
        require(all(aa[i]==bb[i] for i in range(120) if i not in allowed),'Unproved saved raw identity/equipment changed')
        differences[key]=dict(before_origin=a['origin'],after_origin=b['origin'],changed_offsets=[i for i in range(120) if aa[i]!=bb[i]])
    return differences


def replay(s,events,raw,*,entry_layout=ACTIVE):
    """Every current lifecycle raw body needs ordered contiguous owner SSE."""
    es=[e for e in events if e.get('epoch')==s['epoch'] and e['type']=='owner_pets' and e['id']<=s['last_event_id']]
    require(len(es)>=6,'All six actual entry owner events required')
    life=x.PetLifecycle(s['epoch']);seq=last_id=0;used=[];phase=[];initial={};cursor=-1
    frames=[r for r in raw if r['epoch']==s['epoch']]
    boundaries=[i for i,r in enumerate(frames) if r['data'].startswith('66')]
    require(len(boundaries)==1,'One actual66 lifecycle boundary')
    boundary=boundaries[0]
    require(not any(r['data'].startswith('8f') for r in frames),'No summon in this continuation entry')
    for e in es:
        require(e['id']>last_id and type(e.get('sequence')) is int and e['sequence']>seq
            and e['revision']==life.snapshot()['revision']+1,'Contiguous owner revision/sequence/id')
        matches=[i for i,r in enumerate(frames) if r['received_ms']==e.get('received_ms') and int(r['data'][:2],16)==e.get('opcode')]
        require(len(matches)==1 and matches[0]>cursor,'Unique ordered actual raw body/time')
        cursor=matches[0];body=bytes.fromhex(frames[cursor]['data']);op=body[0];before=x._rows(life.snapshot()['records'])
        if len(initial)<6:
            require(op==0x67 and f'{body[1]}:{body[2]}' in entry_layout and f'{body[1]}:{body[2]}' not in before,'Six distinct initial67 including saved active')
        else:
            require(entry_layout==ACTIVE and op in (0xbc,0xbd,0x53,0x8e,0x67),'No summon/growth/death/foreign lifecycle')
            if op in (0xbc,0xbd):require(body[1]==0 and phase in ([],[0x53]),'Current target stats only, including retired53 source')
            elif op==0x53:require(not phase and body==b'\x53\x00','One active0 removal')
            elif op==0x8e:require(phase==[0x53] and body[1:3]==b'\x00\x00','Actual first empty0 conversion')
            else:require(phase==[0x53,0x8e] and body[1:3]==b'\x01\x00','One recalled full pocket0 record')
            if op not in (0xbc,0xbd):phase.append(op)
        life.apply(body,s['epoch'],e['sequence']);snap=life.snapshot();actual=x._rows(snap['records'])
        require(actual==e['pets'] and snap['revision']==e['revision'],'Raw lifecycle differs from SSE')
        if len(initial)<6:initial=deepcopy(actual)
        else:
            for key,p in before.items():
                if key not in ('0:0','1:0'):require(actual.get(key)==p,'Non-target exact within entry')
            if op==0x67:require(leaf._record_matches(leaf.projection(before['1:0']),leaf.projection(actual['1:0'])),'Recall67 matches latest raw-backed projection')
        used.append(frames[cursor]);seq=e['sequence'];last_id=e['id']
    require(set(initial)==entry_layout and x._rows(life.snapshot()['records'])==s['world']['pets']
        and life.snapshot()['revision']==s['world']['pet_roster_revision'],'Full initial/final owner evidence')
    # Standalone.receive journals before dispatch, while observe_owner_pet is
    # gated on self.world. Actual316 has BC00 before66, then matching active67.
    # Preserve and validate that pre-entry body separately; never invent SSE.
    pre_entry=frames[:boundary]
    require(len(pre_entry)<=1,'Only observed single pre66 active BC is supported')
    for r in pre_entry:
        body=bytes.fromhex(r['data'])
        require(entry_layout==ACTIVE and len(body)==31 and body[:2]==b'\xbc\x00'
            and r['received_ms']<frames[boundary]['received_ms'],'Unexpected pre66 lifecycle packet')
        values=struct.unpack('<BB14HB',body);pet=initial['0:0']
        require(list(values[2:16])==pet['stats'] and values[16]==pet['synergy'],
            'Pre66 BC must agree with authoritative initial67')
    relevant=[r for r in frames[boundary+1:cursor+1] if int(r['data'][:2],16) in {0x67,0x8f,0xbc,0xbd,0x53,0x8e}]
    require(relevant==used,'Unconsumed raw lifecycle body')
    return dict(raw=used,initial_pets=initial,phase=phase,pre_entry_raw=pre_entry)


def continuation_baseline():
    require(all(sha(ROOT/p)==v for p,v in CONT_PINS.items()),'Frozen actual316 continuation changed')
    r,p=read(ROOT/CONT_REPORT),read(ROOT/CONT_PROOF);raw=raw_rows((ROOT/CONT_RAW).read_bytes())
    require(r['status']=='failed' and r['actual_game_server'] is True and r['real_browser'] is True
        and r['synthetic_events'] is False and not r['recall_confirmed'] and not r['recovery_verified']
        and p['status']=='verified_saved_active_entry_and_predispatch_driver_failure'
        and p['report_sha256']==CONT_PINS[CONT_REPORT] and p['raw_sha256']==r['raw_sha256']==CONT_PINS[CONT_RAW]
        and p['source_commit']==r['source_commit'] and p['source_digest']==r['source_digest']==digest(r['source_sha256'])
        and p['recall_wire_count']==0 and p['normal_close'] and p['gateway_stopped'], 'Root-verified no-dispatch continuation only')
    require([v['path'] for v in r['requests']]==[LOGIN,SELECT,LOGOUT]
        and r['requests'][1]['body']['slot']==2,'No prior recall may be retried')
    s=deepcopy(next(v['state'] for v in r['steps'] if v['step']=='before_owned_cleanup'))
    proof=replay(s,r['events'],raw);prior_state=baseline()
    cross_pets(prior_state['world']['pets'],proof['initial_pets'])
    entry=deepcopy(s);entry['world']['pets']=proof['initial_pets']
    x.entry_raw(entry,[v for v in raw if v['data'][:2] in ('66','67','68','43','44')])
    expected=deepcopy(prior_state['world']);expected['pets']=deepcopy(s['world']['pets']);prior.assets(expected,s)
    require(s['epoch']==316 and proof['phase']==[] and s['world']['pets']['0:0']['stats'][10:12]==[4,4]
        and core.techniques(s)==h.TECHNIQUES and s['packet_counts'].get('zone:send:140',0)==0,
        'Only proven passive HP/MP4 and unchanged complete assets')
    offline(r['terminal_state'],317,attempt=316,zones=1,retry=0)
    return s


def expected_post(path,s,epoch,body,plan=None,choice=None,level=None):
    require(path in POSTS,'Only login/select/recall/resync/logout')
    result=g.expected_post(path,s,epoch,body,level=level)
    if path==RECALL:
        pet=s['world']['pets']['0:0']
        require(pet['stats_current'] is True and pet.get('status',0)!=1 and pet['equipment_durations']==[0,0,0],
            'Complete ordinary current target, no equipped duration')
    return result


class Budget:
    def __init__(self):self.counts={};self.ids=set();self.poisoned=False
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and body==expected and not self.counts.get(LOGOUT),'Forbidden/changed/closed POST')
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={},'Owned close only')
            else:
                require(not self.poisoned and len(self.counts)<len(ORDER) and path==ORDER[len(self.counts)],'One ordered attempt; unknown never retries')
                if 'request_id' in body:
                    require(body['request_id'] not in self.ids,'Unique UUID');self.ids.add(body['request_id'])
            self.counts[path]=1
        except Exception:self.poisoned=True;raise


operation_result=adapted(g.operation_result,replay=replay,expected_post=expected_post)


class Run(g.Run):
    def __init__(self,a,source,s,out):
        super().__init__(a,source,s,out);self.budget=Budget()
        self.report.update(tool='T679',historical_evidence_sha256={**PINS,**CONT_PINS},historical_status='T676_and_T679_actual01_failed_preserved',
            limits=['One normal UI recall0, one production resync; no summon, move, combat, economy, NPC, revive, SQL or retry.',
                'New active67 must preserve proven saved stats; only actual current BC/BD can advance target stats.',
                'Unknown remains unresolved; normal owned cleanup only. No crash durability claim.'])
    def frozen(self):
        adapted(old.Run.frozen,hashes=hashes)(self)
        require(all(sha(ROOT/p)==v for p,v in {**PINS,**CONT_PINS}.items()),'Frozen continuation history changed');current_raw(self.args)
    def guard(self,route):
        def captured_expected(path,s,*a,**kw):
            expected=expected_post(path,s,*a,**kw)
            if path==RECALL:self.dispatch_before=deepcopy(s)
            return expected
        return adapted(old.Run.guard,POSTS=POSTS,expected_post=captured_expected)(self,route)
    response=adapted(core.baseline.Run.response,POSTS=POSTS)
    inspect=adapted(g.Run.inspect,replay=replay)
    def unresolved(self):return bool(self.budget.counts.get(RECALL) and not self.report['recall_confirmed'])
    def entry(self,s,*,initial=False):
        require(self.entry_pending and s['epoch']==self.epoch,'Expected new owned entry only')
        if initial:require(s['world'].get('pet_operation') is None,'Fresh gateway has no imported pet receipt')
        self.sync_events(s);raw=current_raw(self.args);proof=replay(s,self.report['events'],raw,entry_layout=ACTIVE if initial else POCKET)
        require(proof['phase']==[],'Fresh entry cannot contain unsolicited recall effects')
        differences=cross_pets(self.reference['pets'],proof['initial_pets'])
        initial_state=deepcopy(s);initial_state['world']['pets']=proof['initial_pets']
        entry_frames=[r for r in raw if r['epoch']==s['epoch'] and r['data'][:2] not in ('bc','bd','53','8e')]
        evidence=x.entry_raw(initial_state,entry_frames)
        ref=deepcopy(self.reference);ref['pets']=deepcopy(s['world']['pets']);prior.assets(ref,s)
        require(core.techniques(s)==self.first_techniques==h.TECHNIQUES,'Unchanged complete44')
        m=prior.owner(s);require(m['cell']==m['target']==s['world']['player']['cell'] and m['position_valid'] is True
            and not m.get('position_requires_resync') and 'request_id' not in m,'New66 establishes position; no assumed coordinates')
        evidence.update(owner_events=q.entry_events(s,self.report['events']),actual44=core.technique_entry(s,self.report['events']),
            saved_pet_differences=differences,lifecycle=proof)
        self.report.setdefault('entries',[]).append(evidence);self.remember(s);self.entry_pending=False
        self.inspect(s);self.snapshot('entry_'+str(s['epoch']),s);self.view(s);self.shot('entry-'+str(s['epoch']))
    def operation(self):
        self.stage='recall';self.inspect(self.state());self.panel('pets-panel')
        self.page.locator('#pet-recall-source').select_option('0')
        self.page.wait_for_function('()=>!document.getElementById("pet-recall-confirm").disabled')
        self.shot('recall-preview-before-cancel');count=len(self.report['requests'])
        self.page.locator('#pet-recall-cancel').click()
        self.page.wait_for_function('()=>document.getElementById("pet-recall-confirm").disabled')
        require(len(self.report['requests'])==count,'Cancel zero POST');self.report['cancel_zero_POST']=[RECALL]
        # Evidence IO ends before the final selection. The normal request/socket
        # guards remain exact and may still refuse a newly stale source; no retry.
        self.frozen();before=self.inspect(self.state());self.page.locator('#pet-recall-source').select_option('0')
        self.click('#pet-recall-confirm',RECALL,before)
        before=self.dispatch_before  # Actual strict guard snapshot, not an earlier preview.
        body=next(r['body'] for r in self.report['requests'] if r['path']==RECALL)
        after=self.wait(lambda s:(s['world'].get('pet_operation') or {}).get('request_id')==body['request_id'] and
            (s['world'].get('pet_operation') or {}).get('status') in ('confirmed','rejected','conflict','unconfirmed'))
        self.sync_events(after);self.report['recall']=dict(before=before,after=after,body=body,status='unconfirmed')
        receipt=operation_result(before,after,body,self.report['events'],current_raw(self.args),RECALL)
        self.report['recall'].update(receipt=receipt,status='confirmed');self.report['recall_confirmed']=True
        self.remember(after);self.inspect(after);self.snapshot('recall_confirmed',after);self.shot('recall-confirmed')
    def normal(self):
        self.stage='fresh_gateway_authentication';self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.worldPreview&&!!window.characterSelectionUI&&!!window.petUI&&!!window.gameplay')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.report['raw_capture_boundary']=dict(path=str(Path(self.args.raw_capture).resolve()),prefix_bytes=self.args.raw_prefix_bytes,prefix_sha256=self.args.raw_prefix_sha256)
        self.click('#character-login',LOGIN,s);s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.snapshot('actual_roster',s);expected_post(SELECT,s,self.epoch,{})
        self.page.locator('#character-selection input[type="radio"][value="2"]').check();self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True);self.operation();self.recover();self.stage='normal_owned_logout'
        before=self.inspect(self.state());self.sync_events(before);self.snapshot('before_normal_close',before)
        self.report['close_identity']=dict(attempt=self.attempt,public=self.epoch,zones=1,retry=self.retry)
        self.click('#live-disconnect',LOGOUT,before);final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=1,retry=self.retry);self.owned=False;self.frozen()
        require([r['path'] for r in self.report['requests']]==[*ORDER,LOGOUT],'Exactly five allowed POSTs')
        self.report.update(status='passed',ended_offline=True,normal_close_verified=True,terminal_state=final,
            protected_assets_verified=True,source_hashes_stable=True,raw_replay_verified=True)


def preflight(a):
    require(30<=a.max_seconds<=600,'Maximum600 seconds');source=hashes();state=continuation_baseline();current=head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current==a.loaded_gateway_commit
        and digest(source)==a.source_digest,'Frozen loaded source differs')
    require(type(a.before_epoch) is int and a.before_epoch>=317 and type(a.gateway_pid) is int and a.gateway_pid>1
        and a.exclusive_root_lease,'Fresh >=317 epoch/PID/root lease')
    for name in ('offline_state','root_lease'):
        require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'),'Root attestation changed')
    fresh=read(Path(a.offline_state).resolve());offline(fresh,a.before_epoch)
    require(fresh.get('pet_synthesis_operation') is None and fresh.get('pet_synthesis_operations')==[],'Fresh gateway without imported receipt')
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',
        source_commit=current,loaded_gateway_commit=current,source_digest=a.source_digest,gateway_pid=a.gateway_pid,
        before_offline_epoch=a.before_epoch,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)',historical_evidence_sha256={**PINS,**CONT_PINS},
        raw_capture=str(Path(a.raw_capture).resolve()),raw_prefix_bytes=a.raw_prefix_bytes,raw_prefix_sha256=a.raw_prefix_sha256)
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T679' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Exact current root lease')
    require(current_raw(a)==[],'Fresh raw boundary precedes login');return source,state



def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'No duplicate flags');p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-generated-pet-recall-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','raw-capture','raw-prefix-sha256')
    for n in (*names,'output'):p.add_argument('--'+n)
    for n in ('before-epoch','gateway-pid','raw-prefix-bytes'):p.add_argument('--'+n,type=int)
    p.add_argument('--max-seconds',type=int,default=600);a=p.parse_args(argv)
    if a.print_source_digest:
        require(argv==['--print-source-digest'],'Digest cannot execute');print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,'before-epoch','gateway-pid','raw-prefix-bytes')),'Full root attestations required')
    source,s=preflight(a)
    if a.preflight_only:
        require(not a.execute_generated_pet_recall_live,'Preflight cannot execute');print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source))));return 0
    require(a.execute_generated_pet_recall_live and a.output,'Explicit execute/fresh output required');raw=ROOT/a.output
    require(not any(v.is_symlink() for v in (raw,*raw.parents)),'No output symlinks');out=raw.resolve()
    require(out.parent==ROOT/'var' and out.name.startswith('t679-') and not out.exists(),'Fresh var/t679-* only');out.mkdir(parents=True,exist_ok=False)
    run=Run(a,source,s,out);run.save();run.execute();print(json.dumps({k:run.report.get(k) for k in ('status','ended_offline','root_action_required','error')}))
    return 0 if run.report['status']=='passed' else 1

if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as e:print(json.dumps(dict(status='failed',stage='preflight',error=safe_error(e))));raise SystemExit(1)
