"""T1411 finite normal pet UI composition. Import is offline; explicit execution only.

Authentication, one-shot POST reservation, raw lifecycle and normal close are
existing project implementations. This file only closes this experiment's scope.
"""
from copy import deepcopy
from functools import partial
from pathlib import Path
from types import SimpleNamespace
import datetime as dt
import hashlib, importlib.util, json, subprocess, sys, uuid

ROOT=Path('/Users/jun/Repos/lrmm-web')
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
from live_owned_session import OwnedSession, require, source_hashes, ORIGIN
from pet_summon_session import strict_equal
from quickbar_member_item_flow import packet_rows
from test_pet_target_live import preparation_lifecycle, positive_lifecycle, pet_terminal
from test_pet_heal_live import complete
map_scope=module('t1411_private_map_scope','tests/browser/test_map113_live.py')
seed_scope=module('t1411_stationary_scope','var/t1416/stationarity_scope.py')
map_scope.party_motion=seed_scope.party_motion
current,party_motion=map_scope.current,map_scope.party_motion
import test_quest2_return_submit_live as recovery

SELF='var/t1411_web.py';ENVELOPE='var/t1060_root_runner.py';META='var/t1091_metadata.py'
DEPLOY=ROOT/'var/t1400-deployment01.json'
PURPOSE='T1400 reviewed ordinary808 purchase and olive color; own loopback only'
PRIOR=ROOT/'var/t1337-prepared01'
NATIVE=ROOT/'var/t1411-native01'
COMPLETED_PREPARATION='resume_pets'
RECENT_PINS={
    'var/t1411-resume_pets01/report.json':'8af1c79b877eb9da6c3ade9f4ce30633251393fc34f7f1b0b05afe8d4ff2f751',
    'var/t1411-resume_pets01/packets.ndjson':'4c4d6d0307165317c98fa50a059149aa46146f2663d97d5c548709e6b9a4f759',
    'var/t1411-resume_pets01/root-zero-audit.json':'75398941da030a7c37507d8fb44f4c8a57a394ebdb75587fdec0216c88bf1340',
    'var/t1411-resume_pets01-lease.json':'f7a19c104187dac0277f14bb64c135278360bdffab8855f64fe5a72ce1f4525d',
    'docs/evidence/t1418-resume-clock-failure01/execution-sources.tar.gz':'3b7632212a6a63815f0a041d09826df1e1e6e854e25b2aa6c8caed1441ad23b0'}
m=module('t1411_envelope',ENVELOPE);m.SLOT=0;m.CHARACTER='arlen1707';m.CHARACTER_PROFILE='slot0-native-vital-comparison'
loading=module('t1411_loading','var/t1082_observe_slot2.py')
cross=module('t1411_cross','var/t1201_cross_entry.py')
def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def equal(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def put(path,value):
    require(not path.exists(),'Exclusive output already exists')
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def config(mode):
    require(mode in ('prepare_pets','resume_pets','recall_pets'),'Explicit finite phase only')
    prefix='var/t1411-'+mode+('02' if mode=='resume_pets' else '01')
    return SimpleNamespace(mode=mode,runtime=ROOT/(prefix+'-runtime.json'),lease=ROOT/(prefix+'-lease-active.json'),out=ROOT/prefix,
        released=ROOT/(prefix+'-lease.json'),start_slot=1 if mode=='resume_pets' else 0,business=2 if mode=='resume_pets' else 3)
def sources(mode):
    extra=tuple(str(p.relative_to(ROOT)) for p in (ROOT/'tests/browser').glob('*.py'))+(SELF,ENVELOPE,META,
        'var/t1082_observe_slot2.py',loading.ENVELOPE,m.AUTH,m.FILTER,'var/t1201_cross_entry.py',
        'var/t1413/asset_guard.py','var/t1416/stationarity_scope.py','var/t1417/partial_assets_budget_bridge.py',
        'docs/tasks/T1411-native-vital-comparison.md','docs/tasks/T1418-native-partial-continuation.md',
        'var/t1337-prepared01/report.json','var/t1337-prepared01/packets.ndjson',
        'var/t1337-prepared01/root-audit.json','var/t1337-prepared01-lease.json')
    extra+=tuple(RECENT_PINS)+('var/t1411-prepare_pets01/report.json','var/t1411-prepare_pets01/packets.ndjson',
        'var/t1411-prepare_pets01/root-partial-audit.json','var/t1411-prepare_pets01-lease.json')
    if mode=='recall_pets':
        extra+=tuple(str(p.relative_to(ROOT)) for p in (config(COMPLETED_PREPARATION).out/'report.json',config(COMPLETED_PREPARATION).out/'packets.ndjson',
            config(COMPLETED_PREPARATION).released,NATIVE/'root-boundary.json',NATIVE/'native.ndjson'))
    return extra,source_hashes(extra)
def attest(runtime):return loading.local(runtime,expected_purpose=PURPOSE)

def recent_reference():
    require(all(sha(ROOT/p)==digest for p,digest in RECENT_PINS.items()),'Fixed actual864 report/raw/root audit/release/archive changed')
    directory=ROOT/'var/t1411-resume_pets01';r=read(directory/'report.json');audit=read(directory/'root-zero-audit.json')
    released=read(ROOT/'var/t1411-resume_pets01-lease.json')
    require(r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Actual fresh snapshot inside current clock window')
        and r['normal_close_verified'] is True and r['source_hashes_stable'] is True and not r['errors']
        and [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/logout'],'Only actual closed zero-business864 predecessor')
    require(audit['status']=='root_zero_business864_assets_verified_original_failed' and audit['normal_close_verified'] is True
        and audit['source_count']==577 and audit['close_raw_tail']==[] and audit['business_POSTs']==0
        and released['status']=='released' and released['offline_epoch']==audit['offline_epoch']==865
        and audit['report_sha256']==released['report_sha256']==sha(directory/'report.json')
        and audit['raw_sha256']==released['raw_sha256']==r['raw_sha256']==sha(directory/'packets.ndjson'),'Accepted complete new864 original entry')
    before=cross.unique(r,audit['last_complete_step'])
    require(before['epoch']==864 and set(before['world']['pets'])=={'0:0',*('1:'+str(i) for i in range(1,8))}
        and before['world']['pets']['0:0']['budget']==0,'Actual one-active current zero-budget baseline')
    rows=[json.loads(line) for line in (directory/'packets.ndjson').read_text().splitlines() if line]
    return r,audit,before,rows

def prior_fresh(fresh,start):
    r=read(PRIOR/'report.json');audit=read(PRIOR/'root-audit.json');released=read(ROOT/'var/t1337-prepared01-lease.json')
    require(r['normal_close_verified'] is True and r['source_hashes_stable'] is True and not r['errors']
        and audit['report_sha256']==released['report_sha256']==sha(PRIOR/'report.json')
        and audit['raw_sha256']==r['raw_sha256']==sha(PRIOR/'packets.ndjson') and released['status']=='released'
        and audit['status']=='root_prepared_enchant_verified' and audit['normal_close_verified'] is True,
        'Reviewed completed881 predecessor required')
    last=cross.unique(r,'refined_before_close');entry=cross.unique(r,'refined_recovered')
    anchor=cross.raw_anchor(r,PRIOR/'packets.ndjson',entry,'refined_recovery_raw')
    proof=cross.compare_fresh(last,entry,fresh,anchor_68_received_ms=anchor,
        historical_intervals=[dict(start=r['observed_start_utc'],end=r['observed_end_utc'],source='reviewed881_prepared01')],
        current_start=start,current_fresh=cross.clock())
    require([fresh['world']['pets']['1:'+str(i)]['resource'] for i in (0,6,7)]==[543,2035,2034],
        'Full predecessor mapping must preserve the three exact candidate addresses')
    return proof

def build(runtime,lease,cfg,asset):
    args=SimpleNamespace(lease=cfg.lease,lease_sha256=sha(cfg.lease),runtime_sha256=sha(cfg.runtime))
    auth=m.load('t1411_auth',m.AUTH,m.AUTH_SHA);filt=m.load('t1411_filter',m.FILTER,m.FILTER_SHA)
    Base=m.make_session(OwnedSession,auth,filt,recovery,args,runtime,lease)
    class PetOwned(Base):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            self.initial=None;self.previous=None;self.stage=cfg.start_slot;self.intent=None
            self.ownership_anchor=None;self.auto_cleanup=None;self.cleanup_only=False
        def rows(self):return packet_rows(ROOT/'var/transition-packets.ndjson',self.report['raw_offset'],m.complete_offset(ROOT/'var/transition-packets.ndjson'))
        def anchor(self,s):
            self.ownership_anchor=dict(before=deepcopy(s),offset=m.complete_offset(self.journal),
                origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
        def state(self):
            s=super().state();anchor=self.ownership_anchor
            if anchor and not any(q['path']=='/api/logout' for q in self.report['requests']):
                before=anchor['before']
                if s['retry']!=before['retry'] or s['phase']!='online' or self.auto_cleanup is not None:
                    if self.auto_cleanup is None:
                        self.auto_cleanup=dict(closes={},accepted=False);self.cleanup_only=True
                        self.report['errors'].append(dict(type='AutomaticRecoveryCleanupOnly'))
                    auto=self.auto_cleanup;rows=m.metadata(self.journal,anchor['offset'],before['last_event_id'],s)
                    proof=recovery.auth_progress(s,rows,auto['closes'],start_epoch=before['epoch']+1,start_retry=before['retry']+1,
                        origin_close=anchor['origin_close'],extra_available=True,expected_map='057',expected_character=m.CHARACTER)
                    auto['proof']=deepcopy(proof)
                    if proof['accepted']:
                        require(s['entry_generation']>before['entry_generation'],'Automatic recovery requires new entry')
                        self.adopt(s,proof['epoch']);auto['accepted']=True
                    self.report['automatic_recovery_cleanup']=deepcopy(auto);self.save()
            if getattr(self,'in_close',False) and self.auto_cleanup is not None:
                if not self.auto_cleanup['accepted'] and not getattr(self,'waiting_close',False):
                    self.waiting_close=True
                    try:s=OwnedSession.wait(self,lambda q:self.auto_cleanup['accepted'],timeout=40)
                    finally:self.waiting_close=False
                if self.auto_cleanup['accepted']:self.ownership_anchor=None
            return s
        def scope(self,s):
            self.exact(s);current(s,{'057':None},m.CHARACTER)
            require(s['world']['player']['level']==200 and len(s['world']['pets'])==8,'Exact slot0 eight-pet roster')
            require(self.initial is not None and s['world']['player']['cell']==self.initial['world']['player']['cell'],'No owner movement')
            party_motion(s)
            require(all(q['cell']==q['target'] for q in s['latest']),'All current party movement must be settled')
        def check_assets(self,s,label):
            self.scope(s)
            proof=asset.validate_step(self.previous,s,self.rows(),baseline=self.initial)
            self.report.setdefault('asset_checks',[]).append(dict(label=label,proof=proof))
            self.previous=deepcopy(s);self.save()
        def prewrite(self,path,body,s,*,dispatch=False):
            require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(cfg.lease)==args.lease_sha256,'Frozen wrapper/lease changed')
            caps={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,
                '/api/pets/summon' if cfg.mode!='recall_pets' else '/api/pets/recall':cfg.business}
            count=lambda p:sum(q['path']==p for q in self.report['requests'])
            require(path in caps and count(path)<caps[path] and not count('/api/logout') and not count('/api/characters/cancel'),'Finite one-shot phase scope')
            require(not self.cleanup_only or path in ('/api/logout','/api/characters/cancel'),'Automatic recovery permits cleanup only')
            if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):
                return super().prewrite(path,body,s,dispatch=dispatch)
            require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']) and not self.report['errors'],'Expired/error; exact close only')
            self.check_assets(s,('dispatch_' if dispatch else 'arm_')+path)
            require(self.intent is not None and self.stage in range(cfg.start_slot,3) and count(path)==self.stage-cfg.start_slot,'Exactly next reviewed pet operation; no replay of completed source0')
            clean={k:v for k,v in body.items() if k!='request_id'}
            require(strict_equal(clean,self.intent) and set(body)==set(clean)|({'request_id'} if dispatch else set()),'Full frozen pet intent')
            if dispatch:require(type(body['request_id']) is str and str(uuid.UUID(body['request_id']))==body['request_id'],'Canonical UI UUID')
            key='1:'+str((0,6,7)[self.stage]) if cfg.mode!='recall_pets' else '0:'+str(self.stage)
            require(body['epoch']==s['epoch'] and body['active_slot']==self.stage
                and strict_equal(body['expected_source'],s['world']['pets'][key]),'Fresh full current source required')
            if cfg.mode!='recall_pets':
                require(body['pocket_slot']==(0,6,7)[self.stage] and body['expected_target'] is None
                    and '0:'+str(self.stage) not in s['world']['pets'],'Exact empty active target')
        def close(self):
            if not self.owned:return
            self.in_close=True
            return super().close()
    return PetOwned

def run_steps(x,cfg,asset):
    fresh=x.snapshot('fresh_complete',x.wait(complete))
    fresh_clock=cross.clock();x.report['fresh_clock']=deepcopy(fresh_clock);x.save()
    x.npc300_boundary('fresh',None,fresh);x.anchor(fresh)
    x.initial=deepcopy(fresh);x.previous=deepcopy(fresh)
    if cfg.mode=='prepare_pets':
        import test_equipment_enchant_live as flow
        x.report['fresh_original_entry']=flow.refined_entry_proof(x.rows(),fresh)
        x.report['fresh_predecessor']=prior_fresh(fresh,x.report['clock_start'])
    elif cfg.mode=='resume_pets':
        partial=module('t1411_partial_assets','var/t1417/partial_assets_budget_bridge.py')
        prior,audit,last,old_rows=recent_reference()
        now=fresh_clock
        intervals=[dict(start=prior['observed_start_utc'],end=prior['observed_end_utc'],source='actual864_zero_business_normal_close'),
            dict(start=x.report['clock_start']['utc'],end=now['utc'],source='current_remaining_two_summons_fresh')]
        proof=partial.compare_entries(last,fresh,old_rows,x.rows(),intervals=intervals,expected_active_slots=(0,),
            current_start=x.report['clock_start'],current_fresh=now)
        require(not proof['budget_bridges'],'Already active-origin864 budget0 must remain0; no repeated conversion permission')
        x.report['fresh_partial_mapping']=dict(reference_sha256=deepcopy(RECENT_PINS),comparison=proof,remaining_active_slots=[1,2],replay_active0_permitted=False)
        x.report['fresh_original_entry']=asset.entry_proof(fresh,x.rows())
    else:
        prepared,native=recall_predecessor()
        old=cross.unique(prepared,'before_normal_close')
        before_rows=[json.loads(line) for line in (config(COMPLETED_PREPARATION).out/'packets.ndjson').read_text().splitlines() if line]
        intervals=[dict(start=prepared['observed_start_utc'],end=prepared['observed_end_utc'],source='actual_web_preparation')]
        intervals+=native['online_intervals']
        intervals.append(dict(start=x.report['observed_start_utc'],end=cross.clock()['utc'],source='current_web_finish'))
        x.report['fresh_native_asset_mapping']=asset.compare_entries(old,fresh,before_rows,x.rows(),intervals=intervals)
        x.report['native_boundary_sha256']=sha(NATIVE/'root-boundary.json')
    x.check_assets(fresh,'fresh');x.panel('pets')
    for active in range(cfg.start_slot,3):
        pocket=(0,6,7)[active];summon=cfg.mode!='recall_pets'
        if summon:
            x.page.locator('#pet-summon-source').select_option(str(pocket))
            x.page.locator('#pet-summon-target').select_option(str(active))
        else:x.page.locator('#pet-recall-source').select_option(str(active))
        before=x.snapshot('pet'+str(active)+'_before');x.check_assets(before,'step_before')
        life=preparation_lifecycle(before,x.rows())
        key='1:'+str(pocket) if summon else '0:'+str(active)
        body=dict(epoch=before['epoch'],active_slot=active,expected_source=deepcopy(before['world']['pets'][key]))
        if summon:body.update(pocket_slot=pocket,expected_target=None)
        else:pocket=next(i for i in range(20) if '1:'+str(i) not in before['world']['pets'])
        x.intent=deepcopy(body)
        path='/api/pets/summon' if summon else '/api/pets/recall'
        selector='#pet-summon-confirm' if summon else '#pet-recall-confirm'
        x.write(path,body,lambda:x.page.locator(selector).click(timeout=1000),fresh=True)
        rid=x.report['requests'][-1]['body']['request_id']
        after=x.snapshot('pet'+str(active)+'_candidate',x.wait(lambda s:pet_terminal(s,rid),timeout=15))
        proof=positive_lifecycle(before,after,body,rid,life,x.rows(),summon=summon,pocket_slot=pocket,active_slot=active)
        x.report.setdefault('lifecycle_proofs',[]).append(proof);x.save()
        require(proof['receipt']['status']=='confirmed','Rejected/unknown stops remaining operations')
        result=asset.validate_step(before,after,x.rows(),body=dict(body,request_id=rid),baseline=x.initial)
        x.report.setdefault('asset_checks',[]).append(dict(label='confirmed'+str(active),proof=result))
        x.previous=deepcopy(after);x.stage+=1;x.intent=None;x.save()
    final=x.snapshot('before_normal_close');x.check_assets(final,'final')
    require({k for k,p in final['world']['pets'].items() if p['storage']==0}==({'0:0','0:1','0:2'} if cfg.mode!='recall_pets' else set()),'Exact final planned active set')
    x.shot('three_pet_final')

def recall_predecessor():
    cfg=config(COMPLETED_PREPARATION);r=read(cfg.out/'report.json');l=read(cfg.released)
    recent_reference()
    n=read(NATIVE/'root-boundary.json')
    require(r['status']=='observed_requires_root_review' and r['normal_close_verified'] is True
        and r['source_hashes_stable'] is True and not r['errors'] and len(r['lifecycle_proofs'])==2
        and [v['receipt']['active_slot'] for v in r['lifecycle_proofs']]==[1,2]
        and all(v['receipt']['status']=='confirmed' for v in r['lifecycle_proofs'])
        and l['status']=='released' and l['report_sha256']==sha(cfg.out/'report.json')
        and l['raw_sha256']==r['raw_sha256']==sha(cfg.out/'packets.ndjson'),'Complete reviewed web preparation required')
    require(n['owner']=='root' and n['character']==m.CHARACTER and n['status']=='closed_requires_web_assets'
        and n['normal_close_verified'] is True and n['game_process_absent'] is True
        and n['capture_stopped'] is True and n['journal_sha256']==sha(NATIVE/'native.ndjson')
        and n['web_preparation_report_sha256']==sha(cfg.out/'report.json')
        and type(n['online_intervals']) is list and len(n['online_intervals']) in (1,2),'Closed exact native experiment required')
    require(0<=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(r['observed_start_utc'])).total_seconds()<900,'Overall900-second experiment budget')
    return r,n

def main():
    require(len(sys.argv)==3 and sys.argv[1] in ('--prepare','--execute'),'Explicit command and finite phase')
    cfg=config(sys.argv[2])
    asset=module('t1411_assets','var/t1413/asset_guard.py')
    budget_bridge=module('t1411_native_entry_assets','var/t1417/partial_assets_budget_bridge.py')
    asset.compare_entries=budget_bridge.compare_entries
    m.metadata=partial(module('t1411_metadata',META).metadata,max_bytes=16*1024*1024)
    extra,source=sources(cfg.mode);head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    if sys.argv[1]=='--prepare':
        require(not cfg.out.exists() and not cfg.runtime.exists() and not cfg.lease.exists(),'One exclusive phase')
        r=read(DEPLOY);s=attest(r)
        for p in ('var/t1400-lease01.json','var/t1405-selected-save01-lease.json'):
            require(read(ROOT/p)['status']=='released','Prior root operation must be released')
        prepared=None
        if cfg.mode=='prepare_pets':raise AssertionError('Original first preparation already attempted; never replay source0')
        elif cfg.mode=='resume_pets':
            prior,_,_,_=recent_reference();old=prior['terminal_state']
        else:
            prepared,native=recall_predecessor();old=prepared['terminal_state']
        require(all(equal(s[k],old[k]) for k in ('mode','phase','epoch','retry','world','pending','transport')),'Latest accepted offline changed')
        require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Loaded product differs')
        now=dt.datetime.now(dt.timezone.utc)
        expiry=now+dt.timedelta(seconds=180)
        if prepared:expiry=min(expiry,dt.datetime.fromisoformat(prepared['observed_start_utc'])+dt.timedelta(seconds=900))
        r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
        put(cfg.runtime,r)
        put(cfg.lease,dict(owner='root',status='active',character=m.CHARACTER,slot=0,phase='native_comparison',mode=cfg.mode,
            purpose='T1411 '+cfg.mode+' fixed normal pet UI operations',max_logins=1,max_business=cfg.business,max_seconds=180,
            max_moves=0,max_resync=0,max_economics=0,source_commit=head,wrapper_sha256=sha(ROOT/SELF),script_sha256=sha(ROOT/ENVELOPE),
            runtime_sha256=sha(cfg.runtime),issued_at_utc=now.isoformat(),expires_at_utc=expiry.isoformat(),
            gateway_pid=r['gateway_pid'],before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],
            expected_end='Three fully proved normal pet operations or stop on first uncertainty; own normal close'))
        print(json.dumps(dict(status='prepared',offline_epoch=s['epoch'],game_POSTs=0)));return 0
    runtime,lease=read(cfg.runtime),read(cfg.lease);now=dt.datetime.now(dt.timezone.utc)
    require(not cfg.out.exists() and lease['owner']=='root' and lease['status']=='active' and lease['slot']==0
        and type(lease['slot']) is int and lease['character']==m.CHARACTER and lease['mode']==cfg.mode
        and lease['phase']=='native_comparison' and lease['purpose']=='T1411 '+cfg.mode+' fixed normal pet UI operations',
        'Exact unused phase lease')
    require(all(type(lease[k]) is int and lease[k]==v for k,v in dict(max_logins=1,max_business=cfg.business,max_seconds=180,max_moves=0,max_resync=0,max_economics=0).items())
        and type(lease['gateway_pid']) is int and lease['gateway_pid']==runtime['gateway_pid'],'Exact phase budget and process')
    require(lease['source_commit']==runtime['execution_source_commit']==head and runtime['driver_source_sha256']==source
        and lease['wrapper_sha256']==sha(ROOT/SELF) and lease['script_sha256']==sha(ROOT/ENVELOPE)
        and lease['runtime_sha256']==sha(cfg.runtime) and runtime['deployment_sha256']==sha(DEPLOY),'Frozen source/runtime')
    issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expiry=dt.datetime.fromisoformat(lease['expires_at_utc'])
    require(lease['issued_at_utc']==runtime['attested_at_utc'] and 0<=(now-issued).total_seconds()<120 and now<expiry
        and 0<(expiry-issued).total_seconds()<=180,'Fresh finite ownership')
    if cfg.mode=='recall_pets':recall_predecessor()
    s=attest(runtime);require(all(equal(s[k],runtime['offline_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport')),'Offline changed')
    raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);cfg.out.mkdir()
    report=dict(tool='T1411',status='running',mode=cfg.mode,raw_offset=offset,actual_game_server=True,synthetic_events=False,
        clock_start=cross.clock(),observed_start_utc=now.isoformat(),source_commit=head,gateway_pid_attested=runtime['gateway_pid'],
        ended_offline=False,normal_close_verified=False)
    Session=build(runtime,lease,cfg,asset)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        report['browser']=browser.version;x=None
        try:
            x=Session(browser.new_page(viewport={'width':1440,'height':1100}),cfg.out,report,extra_sources=extra)
            x.page.goto(ORIGIN,wait_until='domcontentloaded');x.page.wait_for_function('!!window.petUI')
            x.select_owned_character(0,m.CHARACTER);run_steps(x,cfg,asset)
            report['status']='observed_requires_root_review'
        except Exception as e:
            report.update(status='failed',failure=dict(type=type(e).__name__,message=str(e)[:500] if isinstance(e,AssertionError) else ''))
            if x is not None:
                try:x.snapshot('root_failed_current')
                except Exception:pass
        finally:
            try:
                if x is not None:x.close()
            except Exception as e:
                report.update(status='failed_cleanup',cleanup_error=dict(type=type(e).__name__,message=str(e)[:500] if isinstance(e,AssertionError) else ''))
            report.update(root_action_required=not report.get('normal_close_verified'),observed_end_utc=dt.datetime.now(dt.timezone.utc).isoformat())
            end=m.complete_offset(raw)
            require(offset<=end and end-offset<=8*1024*1024,'Bounded raw archive')
            with raw.open('rb') as stream:stream.seek(offset);data=stream.read(end-offset)
            (cfg.out/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest()
            report['source_hashes_stable']=sources(cfg.mode)[1]==source
            (cfg.out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
            browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')}))
    return 0 if report['status']=='observed_requires_root_review' and report['normal_close_verified'] and report['source_hashes_stable'] else 1
if __name__=='__main__':raise SystemExit(main())
