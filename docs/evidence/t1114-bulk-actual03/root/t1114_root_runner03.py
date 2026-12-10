"""T1114 root envelope: existing slot2 auth/close; one normal C7 and recovery.
No action on import. Root alone owns bounded writes, metadata and release.
"""
from copy import deepcopy
from functools import partial
from pathlib import Path
from types import SimpleNamespace
import datetime as dt
import hashlib,importlib.util,json,subprocess,sys,uuid
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
loading=module('t1114_loading','var/t1082_observe_slot2.py');m=loading.m
from live_owned_session import OwnedSession,source_hashes,npc,navigation,require,ORIGIN
from pet_summon_session import strict_equal
import pet_revive_all_flow as flow
import test_quest2_return_submit_live as recovery
SELF='var/t1114_root_runner03.py';META='var/t1091_metadata.py'
DEPLOY=ROOT/'var/t1123-deployment01.json';RUNTIME=ROOT/'var/t1114-runtime03.json';LEASE=ROOT/'var/t1114-lease03-active.json'
OUT=ROOT/'var/t1114-actual03'
PURPOSE='T1114 one C7 for fresh slot2 two Lv38 pocket pets; max45396GP/12moves/600seconds; one completed recovery'
DEPLOY_PURPOSE='T1123 load bounded bulk HTTP backend, own loopback only'
BUDGET=dict(max_logins=1,max_payment=1,max_moves=12,max_gp=45396,max_resync=1,max_seconds=600)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,r):
    require(not p.exists(),'Exclusive output already exists');p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
def sources():
    extra=flow.EXTRA+(SELF,META,loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER)
    return extra,source_hashes(extra)
def build_session(runtime,lease):
    a=SimpleNamespace(lease=LEASE,lease_sha256=sha(LEASE),runtime_sha256=sha(RUNTIME))
    auth=m.load('t1114_auth',m.AUTH,m.AUTH_SHA);filt=m.load('t1114_filter',m.FILTER,m.FILTER_SHA)
    Base=m.make_session(OwnedSession,auth,filt,recovery,a,runtime,lease)
    class BulkOwned(Base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.initial=None;self.previous=None;self.revived=False;self.spent=0
            self.report.update(root_scope=PURPOSE,root_script_sha256=sha(ROOT/SELF),metadata_max_bytes=16*1024*1024)
        def asset_gate(self,s,label):
            if self.initial is None:return
            evidence=flow.asset_observation(self.initial,self.previous,s,revived=self.revived,spent=self.spent)
            self.report.setdefault('root_assets',[]).append(dict(stage=label,evidence=evidence));self.previous=deepcopy(s);self.save()
        def bulk_revive_boundary(self,stage,before,after):
            if stage=='fresh':
                require(self.initial is None,'One fresh beginning only');super().npc300_boundary('fresh',before,after)
                flow.current(after);old=flow.baseline()
                self.report['root_fresh_vs_prior']=flow.asset_observation(old,old,after,historical=True)
                self.initial=deepcopy(after);self.previous=deepcopy(after)
            elif stage=='recovered':
                require(self.revived,'No recovery before completed payment');super().npc300_boundary('post_resync',before,after)
            else:
                require(stage in ('approach','before_open','after_open','cancelled','before_confirm','confirmed','closed','reloaded','before_resync','before_close'),'Unknown bulk boundary')
                self.exact(after)
                if before is not None:self.exact(before)
                if stage=='confirmed':
                    proof=self.report['bulk_proof']['receipt']
                    require(proof['status']=='confirmed' and proof['epoch']==after['epoch']
                        and strict_equal(proof,after['pet_revive_all_operation'])
                        and [r['pocket_slot'] for r in proof['targets']]==[3,4]
                        and all(r['status']=='confirmed' for r in proof['targets']), 'Full exact per-target result required')
                    require(type(proof['confirmed_total_fee']) is int and 0<=proof['confirmed_total_fee']<=45396,'Bounded actual debit required')
                    self.revived=True;self.spent=proof['confirmed_total_fee']
            self.asset_gate(after,stage);return True
        def npc300_boundary(self,stage,before,after):
            # Existing Base.close uses only this ownership hook after a failed
            # flow. Asset differences must not prevent closing our own context.
            if stage in ('fresh','post_resync'):return super().npc300_boundary(stage,before,after)
            raise AssertionError('No NPC300/transition in this flow')
        def prewrite(self,path,body,s,*,dispatch=False):
            require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(LEASE)==a.lease_sha256,'Frozen wrapper/lease changed')
            require(path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout','/api/move',flow.OPEN,flow.PAY,flow.CLOSE,'/api/resync'),'Out of scope action')
            counts=lambda p:sum(q['path']==p for q in self.report['requests'])
            require(not counts('/api/logout') and not counts('/api/characters/cancel'),'Close already may have dispatched')
            if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):
                return super().prewrite(path,body,s,dispatch=dispatch)
            require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])
                and not self.report['errors'] and self.recovery is None,'Expired/uncertain operation; close only')
            self.exact(s);flow.current(s,revived=self.revived)
            require(self.initial is not None,'Current owned baseline required');self.asset_gate(s,('dispatch_' if dispatch else 'before_')+path)
            base={k:v for k,v in body.items() if k!='request_id'}
            if dispatch and path in (flow.OPEN,flow.PAY):
                rid=body.get('request_id');require(type(rid) is str and str(uuid.UUID(rid))==rid,'Canonical normal UI UUID required')
            if path=='/api/move':
                require(not counts(flow.OPEN) and not counts(flow.PAY) and counts(path)<12 and not self.revived,'Only bounded NPC28 approach')
                owner=next(v for v in s['latest'] if v['slot']==0)
                visible=[n for n in s['world']['entities'].values() if n.get('kind')==5 and n.get('resource')==28]
                require(len(visible)<=1,'Ambiguous revival NPC');target=npc(s,28) if visible else {'cell':[119,108]}
                plan=navigation(s,target)
                require(plan['remaining_ms']==0 and strict_equal(body,dict(epoch=s['epoch'],actors=[dict(slot=0,generation=owner['generation'],target=plan['target'])])),'Exact current owner navigation required')
            elif path==flow.OPEN:
                require(not counts(path) and not counts(flow.PAY) and not self.revived,'One current service open')
                merchant=npc(s,28,near=True)
                require(strict_equal(base,dict(epoch=s['epoch'],npc_key=merchant['key'],expected_resource=28)),'Exact fresh NPC28 required')
            elif path==flow.PAY:
                require(counts(flow.OPEN)==1 and not counts(path) and not counts(flow.CLOSE) and not self.revived,'One C7 only')
                expected=flow.selection(s)
                require(strict_equal(base,expected),'Exact complete20 body/quote/budget required')
                before=next(q['state'] for q in reversed(self.report['steps']) if q['step']=='bulk_before_confirm')
                require(strict_equal(flow.selection(before),expected),'Frozen preview changed before dispatch')
            elif path==flow.CLOSE:
                service=s['pet_revive_service']['service']
                require(self.revived and counts(flow.PAY)==1 and not counts(path)
                    and strict_equal(body,dict(epoch=s['epoch'],request_id=service['request_id'])),'One close after complete result')
            else:
                require(self.revived and counts(flow.PAY)==counts(flow.CLOSE)==1 and not counts(path)
                    and not self.resync_stages and strict_equal(body,dict(epoch=s['epoch'])),'One completed recovery only')
                require(strict_equal(s['pet_revive_all_operation'],self.report['bulk_proof']['receipt']),'Current completed receipt required')
                if dispatch:
                    self.resync_stages.add('post_resync')
                    self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},
                        origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
    return BulkOwned

def main():
    require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode required')
    m.metadata=partial(module('t1114_metadata',META).metadata,max_bytes=16*1024*1024)
    extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    if sys.argv[1:]==['--prepare']:
        flow.baseline();r=read(DEPLOY);s=loading.local(r,expected_purpose=DEPLOY_PURPOSE)
        require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Loaded product source changed')
        now=dt.datetime.now(dt.timezone.utc)
        r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
        put(RUNTIME,r);put(LEASE,dict(owner='root',status='active',character=m.CHARACTER,slot=2,purpose=PURPOSE,**BUDGET,
            source_commit=head,script_sha256=sha(ROOT/loading.ENVELOPE),wrapper_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),
            issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),
            before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],gateway_pid=r['gateway_pid'],
            expected_end='Two actual BE/A4 pairs, one completed recovery and own normal close; never replay uncertain C7'))
        print(json.dumps(dict(status='prepared',offline_epoch=s['epoch'],game_POSTs=0)));return 0
    runtime,lease=read(RUNTIME),read(LEASE);now=dt.datetime.now(dt.timezone.utc)
    require(not OUT.exists() and lease['owner']=='root' and lease['status']=='active' and lease['purpose']==PURPOSE
        and lease['character']==m.CHARACTER and type(lease['slot']) is int and lease['slot']==2 and type(lease['gateway_pid']) is int
        and lease['gateway_pid']==runtime['gateway_pid'],'Fresh owned lease required')
    require(all(type(lease[k]) is int and lease[k]==v for k,v in BUDGET.items()),'Exact finite budget required')
    require(lease['source_commit']==runtime['execution_source_commit']==head and runtime['driver_source_sha256']==source
        and lease['wrapper_sha256']==sha(ROOT/SELF) and lease['script_sha256']==sha(ROOT/loading.ENVELOPE)
        and lease['runtime_sha256']==sha(RUNTIME) and runtime['deployment_sha256']==sha(DEPLOY),'Frozen source/deployment changed')
    issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
    require(lease['issued_at_utc']==runtime['attested_at_utc'] and issued.utcoffset()==dt.timedelta(0)
        and expires.utcoffset()==dt.timedelta(0) and (expires-issued).total_seconds()==600
        and 0<=(now-issued).total_seconds()<120 and now<expires,'Fresh exact600-second runtime required')
    s=loading.local(runtime,expected_purpose=DEPLOY_PURPOSE)
    require(all(strict_equal(s[k],runtime['offline_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport'))
        and type(lease['before_offline_epoch']) is int and type(s['epoch']) is int
        and lease['before_offline_epoch']==s['epoch'] and strict_equal(lease['before_last_close'],s['transport']['last_close']),'Offline predecessor changed')
    raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);OUT.mkdir()
    report=dict(tool='T1114',status='running',actual_game_server=True,synthetic_events=False,source_commit=head,
        gateway_pid_attested=runtime['gateway_pid'],ended_offline=False,normal_close_verified=False,
        observed_start_utc=now.isoformat(),limits=BUDGET)
    Root=build_session(runtime,lease)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        report['browser']=browser.version;x=Root(browser.new_page(viewport={'width':1440,'height':1100}),OUT,report,extra_sources=extra)
        try:
            x.page.goto(ORIGIN,wait_until='domcontentloaded');x.page.wait_for_function('()=>window.worldPreview?.live&&window.petReviveAllUI',timeout=20000)
            x.select_owned_character(2,m.CHARACTER);x.wait(flow.complete)
            flow.run(x,raw,offset);report['status']='observed_bulk_revive_recovery_requires_root_review'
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
    return 0 if report['status']=='observed_bulk_revive_recovery_requires_root_review' and report['normal_close_verified'] and report['source_hashes_stable'] else 1
if __name__=='__main__':raise SystemExit(main())
