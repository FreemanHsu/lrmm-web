"""T1149 root envelope: existing slot0 auth/close, one normal pocket unequip.
No action on import. Exact root-owned lease, source/target, assets and recovery.
"""
from copy import deepcopy
from functools import partial
from pathlib import Path
from types import SimpleNamespace
import datetime as dt
import gzip,hashlib,importlib.util,json,subprocess,sys,uuid
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
loading=module('t1149_loading','var/t1082_observe_slot2.py')
ENVELOPE='var/t1060_root_runner.py'
m=module('t1149_current_envelope',ENVELOPE)
m.SLOT=0;m.CHARACTER='arlen1707';m.CHARACTER_PROFILE='slot0-pet-unequip'
from live_owned_session import OwnedSession,source_hashes,require,ORIGIN
from pet_summon_session import strict_equal
import pet_equipment_flow as flow
import test_quest2_return_submit_live as recovery
assets=module('t1149_root_assets','var/t1149_root_assets.py')
KNOWN_EQUIP_ARCHIVE=ROOT/'docs/evidence/t1137-equipment-actual01/actual/report.json.gz'
require(hashlib.sha256(KNOWN_EQUIP_ARCHIVE.read_bytes()).hexdigest()=='d934341ae83f48bdf36801402bddd66b0d839681e180a1b40ba2cc21fe7b502f','Known ordinary equipment evidence changed')
KNOWN_EQUIP_RECEIPT=json.loads(gzip.decompress(KNOWN_EQUIP_ARCHIVE.read_bytes()))['pet_equipment_proof']['receipt']

SELF='var/t1149_root_runner01.py';META='var/t1091_metadata.py'
DEPLOY=ROOT/'var/t1150-deployment01.json';RUNTIME=ROOT/'var/t1149-runtime01.json';LEASE=ROOT/'var/t1149-lease01-active.json'
OUT=ROOT/'var/t1149-actual01'
PURPOSE='T1149 one current pocket5 resource1318 equip0 ordinary3709 to current first-empty bag; no moves/setup; one completed recovery'
DEPLOY_PURPOSE='T1150 load reviewed pocket pet unequip backend; own loopback only'
BUDGET=dict(max_logins=1,max_unequip=1,max_moves=0,max_gp=0,max_resync=1,max_seconds=600)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,r):
    require(not p.exists(),'Exclusive output already exists');p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
def attest(r):
    s=loading.local(r,expected_purpose=DEPLOY_PURPOSE)
    for kind in ('gateway','ssh'):
        argv=subprocess.check_output(['ps','-p',str(r[kind+'_pid']),'-o','command='],text=True).strip()
        require('gateway/standalone.py' in argv if kind=='gateway' else 'ssh -fNT -M -S /tmp/lrmm-web-ssh.' in argv,'Known process source required')
    listeners=subprocess.check_output(['lsof','-nP','-a','-p',str(r['ssh_pid']),'-iTCP','-sTCP:LISTEN'],text=True).splitlines()
    require(len(listeners)==5 and all(any(f'127.0.0.1:{port} (LISTEN)' in line for line in listeners[1:]) for port in (34005,33286,33167,33168)),'Exact four owned loopback forwards required')
    return s
def sources():
    extra=flow.EXTRA+(SELF,META,ENVELOPE,loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER,
      'var/t1149_root_assets.py',str(KNOWN_EQUIP_ARCHIVE.relative_to(ROOT)),'var/t1084_self_cast_root.py','tests/browser/tree_handoff_flow.py','tests/browser/npc300_recall_preparation.py',
      'tests/browser/test_quest2_017_live.py','tests/browser/test_quest2_return_submit_live.py',
      'tests/browser/test_quest2_leaf_route_live.py','tests/browser/npc300_guidance_flow.py',
      'tests/browser/observe_owned_session.py','tests/browser/test_area_stun_live.py',
      'tests/browser/test_owner_weaken_live.py','tests/browser/test_pet_leaf_collection_live.py',
      'tests/browser/test_return_scroll_live.py')
    return extra,source_hashes(extra)
def build_session(runtime,lease):
    a=SimpleNamespace(lease=LEASE,lease_sha256=sha(LEASE),runtime_sha256=sha(RUNTIME))
    auth=m.load('t1149_auth',m.AUTH,m.AUTH_SHA);filt=m.load('t1149_filter',m.FILTER,m.FILTER_SHA)
    Base=m.make_session(OwnedSession,auth,filt,recovery,a,runtime,lease)
    class EquipOwned(Base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.initial=None;self.previous=None;self.receipt=None
            self.equip_anchor=None;self.auto_cleanup=None;self.cleanup_only=False
            self.report.update(root_scope=PURPOSE,root_script_sha256=sha(ROOT/SELF),metadata_max_bytes=16*1024*1024)
        def state(self):
            s=super().state()
            anchor=self.equip_anchor
            sent=[q for q in self.report['requests'] if anchor and q['path']==flow.UNEQUIP_PATH
                  and strict_equal(q['body'],anchor['request_body'])]
            explicit=any(q['path'] in ('/api/resync','/api/logout','/api/characters/cancel') for q in self.report['requests'])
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
                        expected_map=before['world']['map'],expected_character=m.CHARACTER)
                    auto['proof']=deepcopy(proof)
                    if proof['accepted']:
                        require(s['entry_generation']>before['entry_generation'],'Automatic recovery needs fresh entry')
                        self.adopt(s,proof['epoch']);auto['accepted']=True
                    self.report['automatic_recovery_cleanup']=deepcopy(auto);self.save()
            return s
        def close(self):
            if not self.owned:return
            self.state()
            if self.auto_cleanup is not None and not self.auto_cleanup['accepted']:
                # Read-only cleanup allowance, independent of exhausted business window.
                OwnedSession.wait(self,lambda s:self.auto_cleanup['accepted'],timeout=40)
            # Once adopted, stop the watcher so the normal owned logout may reach offline.
            if self.auto_cleanup is not None and self.auto_cleanup['accepted']:
                self.equip_anchor=None
            return super().close()
        def asset_gate(self,s,label):
            if self.initial is None:return
            evidence=assets.asset_observation(self.initial,self.previous,s,self.receipt,known_equip_receipt=KNOWN_EQUIP_RECEIPT)
            self.report.setdefault('root_assets',[]).append(dict(stage=label,evidence=evidence));self.previous=deepcopy(s);self.save()
        def pet_unequip_boundary(self,stage,before,after):
            if stage=='fresh':
                require(self.initial is None,'One fresh beginning only');super().npc300_boundary('fresh',before,after)
                flow.current(after);flow.unequip_selection(after)
                self.initial=deepcopy(after);self.previous=deepcopy(after)
            elif stage=='recovered':
                require(self.receipt is not None,'No recovery before completed equipment');super().npc300_boundary('post_resync',before,after)
            else:
                require(stage in ('cancelled','before_confirm','confirmed','reloaded','before_resync','before_close'),'Unknown equipment boundary')
                self.exact(after)
                if before is not None:self.exact(before)
                if stage=='confirmed':
                    proof=self.report['pet_unequip_proof']['receipt']
                    require(self.receipt is None and proof['status']=='confirmed' and proof['epoch']==after['epoch']
                        and strict_equal(proof,after['pet_unequip_operation'])
                        and proof['pocket_slot']==5 and proof['equipment_slot']==0
                        and proof['expected_bag_slot']==flow.unequip_selection(self.initial)['expected_bag_slot'],'Exact full one-source equipment receipt required')
                    self.receipt=deepcopy(proof)
            self.asset_gate(after,stage);return True
        def npc300_boundary(self,stage,before,after):
            # Existing close may adopt an already proven owned identity/recovery
            # after a flow failure. Asset review does not prevent own logout.
            if stage in ('fresh','post_resync'):return super().npc300_boundary(stage,before,after)
            raise AssertionError('No NPC/transition in equipment flow')
        def prewrite(self,path,body,s,*,dispatch=False):
            require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(LEASE)==a.lease_sha256,'Frozen wrapper/lease changed')
            require(path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout',flow.UNEQUIP_PATH,'/api/resync'),'Out of scope action')
            counts=lambda p:sum(q['path']==p for q in self.report['requests'])
            require(not counts('/api/logout') and not counts('/api/characters/cancel'),'Close already may have dispatched')
            require(not self.cleanup_only or path in ('/api/logout','/api/characters/cancel'),'Automatic recovery permits exact cleanup only')
            if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):
                return super().prewrite(path,body,s,dispatch=dispatch)
            require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])
                and not self.report['errors'] and self.recovery is None,'Expired/uncertain operation; close only')
            self.exact(s);flow.current(s)
            require(self.initial is not None,'Current owned baseline required');self.asset_gate(s,('dispatch_' if dispatch else 'before_')+path)
            if path==flow.UNEQUIP_PATH:
                require(not counts(path) and not counts('/api/resync') and self.receipt is None,'One equipment operation only')
                expected=flow.unequip_selection(s)
                require(set(body)==set(expected)|({'request_id'} if dispatch else set())
                    and strict_equal({k:v for k,v in body.items() if k!='request_id'},expected),'Exact full current source/target required')
                if dispatch:
                    rid=body['request_id'];require(type(rid) is str and str(uuid.UUID(rid))==rid,'Canonical normal UI UUID required')
                before=next(q['state'] for q in reversed(self.report['steps']) if q['step']=='pet_unequip_before_confirm')
                require(strict_equal(flow.unequip_selection(before),expected),'Frozen preview changed before dispatch')
                if dispatch:
                    self.equip_anchor=dict(before=deepcopy(s),offset=m.complete_offset(self.journal),request_body=deepcopy(body),
                        origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
            else:
                require(self.receipt is not None and counts(flow.UNEQUIP_PATH)==1 and not counts(path)
                    and not self.resync_stages and strict_equal(body,dict(epoch=s['epoch'])),'One completed recovery only')
                require(strict_equal(s['pet_unequip_operation'],self.receipt),'Current completed receipt required')
                if dispatch:
                    self.resync_stages.add('post_resync')
                    self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},
                        origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
    return EquipOwned

def main():
    require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode required')
    m.metadata=partial(module('t1149_metadata',META).metadata,max_bytes=16*1024*1024)
    extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    if sys.argv[1:]==['--prepare']:
        r=read(DEPLOY);s=attest(r)
        require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Loaded product source changed')
        now=dt.datetime.now(dt.timezone.utc)
        r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
        put(RUNTIME,r);put(LEASE,dict(owner='root',status='active',character=m.CHARACTER,slot=0,phase='equipment',purpose=PURPOSE,**BUDGET,
            source_commit=head,script_sha256=sha(ROOT/ENVELOPE),wrapper_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),
            issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),
            before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],gateway_pid=r['gateway_pid'],
            expected_end='One actual85/BC/4C/BC, completed recovery, own normal close; never replay uncertain unequip'))
        print(json.dumps(dict(status='prepared',offline_epoch=s['epoch'],game_POSTs=0)));return 0
    runtime,lease=read(RUNTIME),read(LEASE);now=dt.datetime.now(dt.timezone.utc)
    require(not OUT.exists() and lease['owner']=='root' and lease['status']=='active' and lease['purpose']==PURPOSE
        and lease['character']==m.CHARACTER and lease['phase']=='equipment' and type(lease['slot']) is int and lease['slot']==0 and type(lease['gateway_pid']) is int
        and lease['gateway_pid']==runtime['gateway_pid'],'Fresh owned lease required')
    require(all(type(lease[k]) is int and lease[k]==v for k,v in BUDGET.items()),'Exact finite budget required')
    require(lease['source_commit']==runtime['execution_source_commit']==head and runtime['driver_source_sha256']==source
        and lease['wrapper_sha256']==sha(ROOT/SELF) and lease['script_sha256']==sha(ROOT/ENVELOPE)
        and lease['runtime_sha256']==sha(RUNTIME) and runtime['deployment_sha256']==sha(DEPLOY),'Frozen source/deployment changed')
    issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
    require(lease['issued_at_utc']==runtime['attested_at_utc'] and issued.utcoffset()==dt.timedelta(0)
        and expires.utcoffset()==dt.timedelta(0) and (expires-issued).total_seconds()==600
        and 0<=(now-issued).total_seconds()<120 and now<expires,'Fresh exact600-second runtime required')
    s=attest(runtime)
    require(all(strict_equal(s[k],runtime['offline_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport'))
        and type(lease['before_offline_epoch']) is int and type(s['epoch']) is int
        and lease['before_offline_epoch']==s['epoch'] and strict_equal(lease['before_last_close'],s['transport']['last_close']),'Offline predecessor changed')
    raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);OUT.mkdir()
    report=dict(tool='T1149',status='running',actual_game_server=True,synthetic_events=False,source_commit=head,
        gateway_pid_attested=runtime['gateway_pid'],ended_offline=False,normal_close_verified=False,
        observed_start_utc=now.isoformat(),limits=BUDGET)
    Root=build_session(runtime,lease)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        report['browser']=browser.version;x=Root(browser.new_page(viewport={'width':1440,'height':1100}),OUT,report,extra_sources=extra)
        try:
            x.page.goto(ORIGIN,wait_until='domcontentloaded');x.page.wait_for_function('()=>window.worldPreview?.live&&window.petUnequipUI',timeout=20000)
            x.select_owned_character(0,m.CHARACTER);x.wait(flow.complete)
            flow.run_unequip(x,raw,offset);report['status']='observed_pet_unequip_recovery_requires_root_review'
        except Exception as error:
            report.update(status='failed',failure=dict(type=type(error).__name__,message=str(error)[:500] if isinstance(error,AssertionError) else ''))
            try:x.snapshot('root_failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as error:report.update(status='failed_cleanup',cleanup_error=dict(type=type(error).__name__,message=str(error)[:500] if isinstance(error,AssertionError) else ''))
            report['root_action_required']=not report.get('normal_close_verified',False)
            report['observed_end_utc']=dt.datetime.now(dt.timezone.utc).isoformat();x.save()
            try:
                end=m.complete_offset(raw);require(offset<=end and end-offset<=32*1024*1024,'Bounded complete raw archive')
                with raw.open('rb') as f:f.seek(offset);data=f.read(end-offset)
                (OUT/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest()
                report['source_hashes_stable']=sources()[1]==source;x.save()
            finally:browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False))
    return 0 if report['status']=='observed_pet_unequip_recovery_requires_root_review' and report['normal_close_verified'] and report['source_hashes_stable'] else 1
if __name__=='__main__':raise SystemExit(main())
