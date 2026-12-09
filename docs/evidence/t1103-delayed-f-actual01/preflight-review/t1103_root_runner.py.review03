"""T1103 root envelope: existing slot2 auth/normal close, one delayed F use.
No actions on import. The flow owns normal UI; this layer owns the finite lease.
"""
from copy import deepcopy
from functools import partial
from pathlib import Path
from types import SimpleNamespace
import datetime as dt
import hashlib
import importlib.util
import json
import subprocess
import sys
import uuid
from urllib.parse import urlsplit
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
loading=module('t1103_loading','var/t1082_observe_slot2.py');m=loading.m
from live_owned_session import OwnedSession,source_hashes,npc,navigation,require,ORIGIN
from pet_summon_session import strict_equal
import quickbar_member_item_flow as flow
import test_quest2_return_submit_live as recovery
from test_pet_heal_live import writes
SELF='var/t1103_root_runner.py';META='var/t1091_metadata.py'
DEPLOY=ROOT/'var/t1103-deployment01.json';RUNTIME=ROOT/'var/t1103-runtime01.json';LEASE=ROOT/'var/t1103-lease01-active.json'
OUT=ROOT/'var/t1103-actual01';PRIOR='var/t1090-pet18-other-actual02/report.json'
PRIOR_SHA='582ce126a017a4f24ce7565adfa316032cfe427204b1a9eac409543e273b6954'
MODE='slot2-owner4376';PURPOSE='T1103 one owner F4376; absent source buy1 <=500GP; max12 moves; one completed recovery'
DEPLOY_PURPOSE='T1103 delayed F4376 static refresh; unchanged T1091 backend; own loopback only'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,r):
    require(not p.exists(),'Exclusive output already exists');p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
def sources():
    extra=tuple(str(p.relative_to(ROOT)) for p in (ROOT/'tests/browser').glob('*.py'))+(SELF,META,loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER,PRIOR)
    return extra,source_hashes(extra)
def prior():
    require(sha(ROOT/PRIOR)==PRIOR_SHA,'Previous actual baseline changed');r=read(ROOT/PRIOR)
    require(r['normal_close_verified'] is True and r['ended_offline'] is True and not r.get('cleanup_error'),'Prior close required')
    return deepcopy(next(q['state'] for q in r['steps'] if q['step']=='final_assets'))
def build_session(runtime,lease):
    a=SimpleNamespace(lease=LEASE,lease_sha256=sha(LEASE),runtime_sha256=sha(RUNTIME))
    auth=m.load('t1103_auth',m.AUTH,m.AUTH_SHA);filt=m.load('t1103_filter',m.FILTER,m.FILTER_SHA)
    Base=m.make_session(OwnedSession,auth,filt,recovery,a,runtime,lease)
    class DelayedOwned(Base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            self.initial=None;self.previous=None;self.purchase_allowed=False;self.bought=0;self.spent=0;self.item=None;self.consumed=False
            self.report.update(root_scope=PURPOSE,root_script_sha256=sha(ROOT/SELF),metadata_max_bytes=16*1024*1024)
        def asset_gate(self,s,label):
            if self.initial is None:return
            item=self.item or dict(slot=0,item=4376,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
            e=flow.asset_observation(self.initial,self.previous,s,item,consumed=self.consumed,mode=MODE,
                bought=self.bought,spent=self.spent,max_seconds=600)
            self.report.setdefault('root_assets',[]).append(dict(stage=label,evidence=e));self.save()
            require(not e['protected_differences'],'Complete protected assets changed')
            self.previous=deepcopy(s)
        def quick_item_boundary(self,stage,before,after):
            if stage=='fresh':
                super().npc300_boundary('fresh',before,after);flow.current(after,mode=MODE)
                self.initial=deepcopy(after);self.previous=deepcopy(after)
                self.purchase_allowed=not any(v.get('item')==4376 for v in after['world']['inventory']['pocket'].values())
                if not self.purchase_allowed:self.item=flow.choose(after,mode=MODE)
                old=prior()
                # The previous six-pocket state is independently audited. Preserve
                # full fields, allowing only the already bounded inventory timer.
                from test_map113_live import assets
                from test_fireball_live import differences
                left,right=assets(old['world']),assets(after['world'])
                elapsed=(after['bridge_ms']-old['bridge_ms'])/1000
                require(elapsed>=0,'Baseline clock regressed')
                changes=[]
                from test_self_effect_family_live import EXISTING_TIMERS
                for group,rows in right['inventory'].items():
                    for slot,row in rows.items():
                        prev=left['inventory'][group].get(slot)
                        if prev and prev['duration']!=row['duration']:
                            require((group,row['item']) in EXISTING_TIMERS and type(row['duration']) is int
                                and 0<row['duration']<=prev['duration'] and prev['duration']-row['duration']<=elapsed+5,'Historical timer differs')
                            changes.append(dict(group=group,slot=slot,before=prev['duration'],after=row['duration']));row['duration']=prev['duration']
                raw_changes=[]
                require(old['world']['pets'].keys()==after['world']['pets'].keys(),'Historical pet roster changed')
                for key,p in old['world']['pets'].items():
                    q=after['world']['pets'][key];a,b=bytes.fromhex(p['record_hex']),bytes.fromhex(q['record_hex'])
                    require(len(a)==len(b)==120 and hashlib.sha256(a).hexdigest()==p['raw_hash']
                        and hashlib.sha256(b).hexdigest()==q['raw_hash']
                        and q['origin']['record_hex']==q['record_hex'] and q['origin']['raw_hash']==q['raw_hash'],'Complete historical/current pet origin required')
                    changed=[i for i,(u,v) in enumerate(zip(a,b)) if u!=v]
                    require(set(changed)<=set(range(96,100)),'Historical non-connection pet bytes changed')
                    raw_changes.append(dict(key=key,offsets=changed,before=a.hex(),after=b.hex(),before_sha256=p['raw_hash'],after_sha256=q['raw_hash']))
                diff=differences(left,right);self.report['fresh_vs_prior']=dict(differences=diff,timers=changes,pet_raw_changes=raw_changes)
                self.save();require(not diff,'Fresh assets differ from reviewed prior state')
            elif stage=='recovered':
                super().npc300_boundary('post_resync',before,after)
            else:
                require(stage in ('before_move','after_move','before_open','after_open','before_buy','after_buy','after_shop_close',
                    'before_use','after_use','after_reload','before_resync','before_close'),'Unknown boundary')
                self.exact(after);self.exact(before)
                if stage=='after_buy':
                    proof=self.report.get('purchase_proof',{}).get('receipt',{})
                    require(proof.get('status')=='confirmed' and proof.get('quantity')==1,'Full purchase proof missing')
                    self.item=flow.choose(after,mode=MODE);self.bought=1;self.spent=proof['total_price']
                if stage=='after_use':
                    require(self.report.get('quick_item_proof',{}).get('receipt',{}).get('status')=='confirmed','Full use proof missing')
                    self.consumed=True
            self.asset_gate(after,stage);self.save();return True
        def npc300_boundary(self,stage,before,after):
            # Existing Base.close uses these hooks solely to adopt a proved own
            # fresh/recovered context before normal logout after a flow failure.
            if stage in ('fresh','post_resync'):
                return super().npc300_boundary(stage,before,after)
            raise AssertionError('No route/NPC300 transitions in this flow')
        def prewrite(self,path,body,s,*,dispatch=False):
            require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(LEASE)==a.lease_sha256,'Frozen wrapper/lease changed')
            require(path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout','/api/move',
                '/api/shop/open','/api/shop/buy','/api/shop/close',flow.PATH,'/api/resync'),'Out of scope action')
            counts=lambda p:sum(q['path']==p for q in self.report['requests'])
            require(not counts('/api/logout') and not counts('/api/characters/cancel'),'Close already may have dispatched')
            if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):
                return super().prewrite(path,body,s,dispatch=dispatch)
            require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']) and not self.report['errors']
                and self.recovery is None,'Expired/uncertain operation; close only')
            self.exact(s);flow.current(s,mode=MODE)
            require(s['world']['map']=='057' and self.initial is not None,'Current owned map required')
            self.asset_gate(s,'dispatch_'+path if dispatch else 'before_'+path)
            base={k:v for k,v in body.items() if k!='request_id'}
            if dispatch and path in ('/api/shop/open','/api/shop/buy',flow.PATH):
                rid=body.get('request_id');require(type(rid) is str and str(uuid.UUID(rid))==rid,'Canonical UI UUID required')
            if path=='/api/move':
                require(self.purchase_allowed and not counts('/api/shop/open') and counts(path)<12 and not self.bought,'Optional bounded approach only')
                require(set(base)=={'epoch','actors'} and base['epoch']==s['epoch'] and len(base['actors'])==1,'Owner-only motion envelope')
                actor=base['actors'][0];owner=next(v for v in s['latest'] if v['slot']==0)
                require(set(actor)=={'slot','generation','target'} and actor['slot']==0 and actor['generation']==owner['generation'],'Exact current owner motion')
                visible=[n for n in s['world']['entities'].values() if n.get('kind')==5 and n.get('resource')==90]
                require(len(visible)<=1,'Ambiguous merchant')
                target=npc(s,90) if visible else {'cell':[100,104]}
                plan=navigation(s,target)
                require(actor['target']==plan['target'] and plan['remaining_ms']==0,'Exact current bounded navigation plan')
            elif path=='/api/shop/open':
                require(self.purchase_allowed and not counts(path) and not self.bought,'One absent-source shop only')
                merchant=npc(s,90,near=True)
                require(strict_equal(base,dict(epoch=s['epoch'],npc_key=merchant['key'],expected_resource=90)),'Exact current NPC90')
            elif path=='/api/shop/buy':
                require(self.purchase_allowed and counts('/api/shop/open')==1 and not counts(path) and not self.bought,'One optional purchase')
                row,item,expected=flow.purchase_plan(s);c=s['shop_session']['catalog'];merchant=npc(s,90,near=True)
                require(strict_equal(base,dict(epoch=s['epoch'],npc_key=merchant['key'],expected_resource=90,revision=c['revision'],slot=row['slot'],expected=expected)),'Exact current single-item quote')
                before=next(q['state'] for q in reversed(self.report['steps']) if q['step']=='quick_item_before_buy')
                require(flow.purchase_plan(before)==(row,item,expected) and before['shop_session']['catalog']==c,'Quote/source/empty slot changed')
            elif path=='/api/shop/close':
                c=s['shop_session']['catalog']
                require(self.bought==1 and counts('/api/shop/buy')==1 and not counts(path)
                    and strict_equal(body,dict(epoch=s['epoch'],request_id=c['request_id'])),'One confirmed shop close')
            elif path==flow.PATH:
                require(not counts(path) and (not self.purchase_allowed or self.bought==1 and counts('/api/shop/close')==1),'One F use after confirmed acquisition')
                item=flow.choose(s,mode=MODE);flow.delayed_ready(s)
                require(strict_equal(base,dict(epoch=s['epoch'],source_slot=item['slot'],expected=item)) and item==self.item,'Frozen exact first source')
                flow.check_selection(flow.normal_selection(self.page),s,mode=MODE,frozen=self.report['normal_selection'])
            else:
                require(strict_equal(body,dict(epoch=s['epoch'])) and not counts(path) and counts(flow.PATH)==1 and self.consumed
                    and not self.resync_stages,'One completed F recovery')
                used=next(q for q in self.report['requests'] if q['path']==flow.PATH)
                op=s['world'].get('inventory_operation') or {};proof=self.report['quick_item_proof']['receipt']
                require(strict_equal(op,proof) and op.get('request_id')==used['body']['request_id'] and op.get('status')=='confirmed','Current confirmed receipt')
                if dispatch:
                    self.resync_stages.add('post_resync')
                    self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},
                        origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
        def close(self):
            # Base handles only authenticated owned selection/entry/recovery.
            return super().close()
    return DelayedOwned

def main():
    require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode required')
    m.metadata=partial(module('t1103_metadata',META).metadata,max_bytes=16*1024*1024)
    extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    if sys.argv[1:]==['--prepare']:
        prior();r=read(DEPLOY);s=loading.local(r,expected_purpose=DEPLOY_PURPOSE)
        require(r['static_source_commit']==head or subprocess.call(['git','diff','--quiet',r['static_source_commit'],head,'--','web'],cwd=ROOT)==0,'Static source changed')
        now=dt.datetime.now(dt.timezone.utc)
        r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
        put(RUNTIME,r)
        put(LEASE,dict(owner='root',status='active',character=m.CHARACTER,slot=2,purpose=PURPOSE,
            max_logins=1,max_use=1,max_moves=12,max_buy=1,max_gp=500,max_resync=1,max_seconds=600,
            source_commit=head,script_sha256=sha(ROOT/loading.ENVELOPE),wrapper_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),
            issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),
            before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],gateway_pid=r['gateway_pid'],
            expected_end='Confirmed single F use, one completed recovery, exact own normal close; no ambiguous retries'))
        print(json.dumps(dict(status='prepared',offline_epoch=s['epoch'],game_POSTs=0)));return 0
    runtime,lease=read(RUNTIME),read(LEASE);now=dt.datetime.now(dt.timezone.utc)
    require(not OUT.exists() and lease['owner']=='root' and lease['status']=='active' and lease['purpose']==PURPOSE
        and lease['character']==m.CHARACTER and lease['slot']==2
        and type(lease['gateway_pid']) is int and lease['gateway_pid']==runtime['gateway_pid'],'Fresh owned lease')
    require(all(type(lease[k]) is int and lease[k]==v for k,v in dict(max_logins=1,max_use=1,max_moves=12,max_buy=1,max_gp=500,max_resync=1,max_seconds=600).items()),'Frozen finite budget')
    require(lease['source_commit']==runtime['execution_source_commit']==head and runtime['driver_source_sha256']==source
        and lease['wrapper_sha256']==sha(ROOT/SELF) and lease['script_sha256']==sha(ROOT/loading.ENVELOPE)
        and lease['runtime_sha256']==sha(RUNTIME) and runtime['deployment_sha256']==sha(DEPLOY),'Frozen sources changed')
    issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
    require(lease['issued_at_utc']==runtime['attested_at_utc'] and issued.utcoffset()==dt.timedelta(0)
        and expires.utcoffset()==dt.timedelta(0) and (expires-issued).total_seconds()==600
        and 0<=(now-issued).total_seconds()<120 and now<expires,'Fresh exact600-second runtime')
    s=loading.local(runtime,expected_purpose=DEPLOY_PURPOSE)
    require(all(s[k]==runtime['offline_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport'))
        and lease['before_offline_epoch']==s['epoch'] and lease['before_last_close']==s['transport']['last_close'],'Offline predecessor changed')
    raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);OUT.mkdir()
    report=dict(tool='T1103',status='running',actual_game_server=True,synthetic_events=False,source_commit=head,
        gateway_pid_attested=runtime['gateway_pid'],ended_offline=False,normal_close_verified=False,
        observed_start_utc=now.isoformat(),limits=dict(use=1,buy=1,gp=500,moves=12,resync=1,seconds=600))
    Root=build_session(runtime,lease)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        report['browser']=browser.version
        x=Root(browser.new_page(viewport={'width':1440,'height':1100}),OUT,report,extra_sources=extra)
        try:
            x.page.goto(ORIGIN,wait_until='domcontentloaded');x.page.wait_for_function('()=>window.worldPreview?.live && window.quickbarIntegration',timeout=20000)
            x.select_owned_character(2,m.CHARACTER);x.wait(flow.complete)
            flow.run(x,raw,offset,mode=MODE);report['status']='observed_delayed_F_item_recovery_requires_root_review'
        except Exception as error:
            report.update(status='failed',failure=dict(type=type(error).__name__,message=str(error)[:500] if isinstance(error,AssertionError) else ''))
            try:x.snapshot('root_failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as error:report.update(status='failed_cleanup',cleanup_error=dict(type=type(error).__name__,message=str(error)[:500] if isinstance(error,AssertionError) else ''))
            report['root_action_required']=not report.get('normal_close_verified',False);report['observed_end_utc']=dt.datetime.now(dt.timezone.utc).isoformat();x.save()
            try:
                end=m.complete_offset(raw);require(offset<=end and end-offset<=32*1024*1024,'Bounded complete raw archive')
                with raw.open('rb') as f:f.seek(offset);data=f.read(end-offset)
                (OUT/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest()
                report['source_hashes_stable']=sources()[1]==source;x.save()
            finally:browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False))
    return 0 if report['status']=='observed_delayed_F_item_recovery_requires_root_review' and report['normal_close_verified'] and report['source_hashes_stable'] else 1
if __name__=='__main__':raise SystemExit(main())
