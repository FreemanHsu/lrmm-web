"""Root zero-business continuation after accepted888 skill7; preserve original ownerMP gap; explicit modes only."""
from pathlib import Path
from copy import deepcopy
from functools import partial
import datetime as dt,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
old=module('t1516_owned_cleanup','var/t1422_learning.py')
from live_owned_session import OwnedSession,require,source_hashes,ORIGIN
from pet_summon_session import strict_equal
from test_pet_heal_live import complete
SELF='var/t1516_completed.py';ASSET='var/t1513/completed_assets.py';ENVELOPE=old.ENVELOPE;META=old.META
DEPLOY=ROOT/'var/t1507-deployment01.json';RUNTIME=ROOT/'var/t1516-runtime01.json';LEASE=ROOT/'var/t1516-lease01-active.json';OUT=ROOT/'var/t1516-completed01';PINS=ROOT/'var/t1516-pins.json'
LEASE_PURPOSE='T1516 completed owner7-pet zero-business reentry and one recovery'
BUDGET=dict(max_seconds=180,max_moves=0,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=1)
CAPS={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/resync':1}
m=old.m;m.SLOT=0;m.CHARACTER='arlen1707';m.CHARACTER_PROFILE='slot0-owner7-pet-completed-recovery';old.SELF=SELF;old.RUNTIME=RUNTIME;old.LEASE=LEASE
sha,read,put=old.sha,old.read,old.put
cross=module('t1516_clock','var/t1201_cross_entry.py')
REFERENCE='var/t1513/predecessor.py'
reference=module('t1516_fixed_current_predecessor',REFERENCE)
def attest(r):
 s=old.loading.local(r,expected_purpose='T1507 reviewed owner7 level5 to own active pet; own loopback only');predecessor_offline(s);return s
def sources():
 pins=read(PINS);opaque={p:h for p,h in pins.items()if p.endswith('.tar.gz')}
 require(all(sha(ROOT/p)==h for p,h in opaque.items()),'Opaque historical archives changed; checked but not recursively packed')
 for path,digest in reference.IMPORTED_TOOLS.items():
  require(sha(ROOT/path)==digest and hashlib.sha256(subprocess.check_output(['git','show','HEAD:'+path],cwd=ROOT)).hexdigest()==digest,'Reviewed transitive tool must equal current Git source')
 execution_pins=tuple(p for p in pins if not p.endswith('.tar.gz'))
 extra=tuple(reference.IMPORTED_TOOLS)+tuple(str(p.relative_to(ROOT))for p in(ROOT/'tests/browser').glob('*.py'))+(SELF,REFERENCE,ASSET,'var/t1475/owner_pet_positive_assets.py','var/t1422_learning.py',ENVELOPE,META,old.loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER,'var/t1201_cross_entry.py','var/t1413/asset_guard.py','var/t1417/partial_assets_budget_bridge.py',str(PINS.relative_to(ROOT)),'docs/tasks/T1499-owner-pet-shield-contract.md','var/t1513/README.md','var/t1482/completed_assets.py','tests/browser/owner_pet_positive_assets.py',*execution_pins)
 return extra,source_hashes(extra)
def prior_reference():
 pins=read(PINS);required=set(reference.EVIDENCE_SHA)|set(reference.CODE_SHA)|{REFERENCE,'var/t1512/audit.json'}
 require(required<=set(pins)and all(sha(ROOT/p)==h for p,h in pins.items()),'Fixed888 predecessor/helper evidence changed')
 return reference.load_reference()['report']

def predecessor_offline(s):
 r=prior_reference();require(all(reference.equal(s[k],r['terminal_state'][k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Reviewed offline889 required');return s

def build_session(runtime,lease):
 assets=module('t1516_completed_assets',ASSET);Parent=old.build_session(runtime,lease);AuthBase=Parent.__bases__[0]
 class CompletedOwned(Parent):
  def state(self):
   s=super().state();r=self.recovery
   if r is not None and self.report.get('recovery_close_boundary')is None:
    before=r['before'];closed=s['transport']['last_close']
    pre66=(s['epoch']==before['epoch']and s['phase']=='reconnecting')or(s['epoch']>before['epoch']and s['world']is None and s['packet_counts'].get('zone:receive:102',0)==0)
    if strict_equal(closed,r['origin_close'])and pre66:
     anchor=self.report['clock_start'];stamp=s['bridge_ms'];utc=dt.datetime.fromisoformat(anchor['utc'])+dt.timedelta(milliseconds=stamp-anchor['monotonic_ms'])
     self.report['recovery_close_boundary']=dict(state=deepcopy(s),clock=dict(utc=utc.isoformat(),monotonic_ms=stamp),source='first_observed_complete_old_close_before_new66_not_exact_socket_close');self.save()
   return s
  def snapshot(self,label,state=None):
   s=self.state()if state is None else state
   if label in('fresh_entry','recovered'):AuthBase.snapshot(self,label+'_candidate_unvalidated',s)
   if label=='fresh_entry':
    require(self.assets is None,'One initial completed entry');AuthBase.npc300_boundary(self,'fresh',None,s);self.anchor(s)
    start=self.report['clock_start'];fresh=cross.clock();self.report['fresh_clock']=fresh
    prior=reference.load_reference();self.report['retained_owner_mp_gap']=deepcopy(prior['retained_owner_mp_gap']);self.report['current_predecessor_reference']=deepcopy(prior['reference_sha256']);self.save()
    self.assets=assets.CompletedOwnerPetAssets(**prior['constructor'])
    self.report['completed_predecessor_mapping']=self.assets.bridge(s,self.rows(),current_start=start,current_fresh=fresh);self.asset_gate(s,label)
   elif label=='recovered':
    require(self.assets is not None and self.recovery is not None,'Existing completed recovery only')
    boundary=self.report.get('recovery_close_boundary');require(boundary is not None,'No actual complete-close/pre66 observation; stop')
    current=cross.clock();self.report['recovered_clock']=current;old_epoch=self.recovery['before']['epoch'];all_rows=self.rows();old_rows=[v for v in all_rows if v['epoch']==old_epoch];new_rows=[v for v in all_rows if v['epoch']==s['epoch']]
    AuthBase.npc300_boundary(self,'post_resync',self.recovery['before'],s);self.anchor(s)
    self.report['completed_recovery_mapping']=self.assets.recover(s,new_rows,old_rows=old_rows,old_end=boundary['clock'],current_start=boundary['clock'],current_fresh=current,requests=self.report['requests']);self.asset_gate(s,label)
   return AuthBase.snapshot(self,label,s)
  def prewrite(self,path,body,s,*,dispatch=False):
   count=lambda p:sum(q['path']==p for q in self.report['requests'])
   require(path in CAPS and count(path)<CAPS[path]and not count('/api/logout')and not count('/api/characters/cancel'),'Only one auth and completed recovery; zero business')
   require(sha(ROOT/SELF)==lease['wrapper_sha256']and sha(LEASE)==runtime['active_lease_sha256'],'Frozen root wrapper/lease')
   if path in('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):
    if path in('/api/login','/api/characters/select'):require(sources()[1]==runtime['driver_source_sha256']and dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']),'Source/lease before auth')
    return AuthBase.prewrite(self,path,body,s,dispatch=dispatch)
   require(path=='/api/resync'and not self.cleanup_only and self.recovery is None and not self.report['errors']and dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])and sources()[1]==runtime['driver_source_sha256'],'Uncertain/expired permits cleanup only')
   self.exact(s);self.asset_gate(s,'dispatch_recovery'if dispatch else'arm_recovery')
   require(body=={'epoch':s['epoch']}and not self.resync_stages and self.report.get('completed_refresh_zero_POST')is True,'One completed recovery after refresh')
   if dispatch:self.resync_stages.add('post_resync');self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
 return CompletedOwned

def run_completed(x,raw):
 p=x.page;p.goto(ORIGIN,wait_until='domcontentloaded');p.wait_for_function('!!window.ownerPetPositiveUI');x.select_owned_character(0,'arlen1707');s=x.snapshot('fresh_entry',x.wait(complete));entry=s['epoch']
 x.asset_gate(s,'fresh_complete');x.panel('skills');x.shot('owner-pet-completed-fresh')
 posted=len(x.report['requests']);p.reload(wait_until='domcontentloaded');p.wait_for_function('() => window.worldPreview?.live.ready && !!window.ownerPetPositiveUI')
 s=x.snapshot('completed_reloaded');x.exact(s);x.asset_gate(s,'refreshed');require(len(x.report['requests'])==posted,'Hard refresh sent POST');x.report['completed_refresh_zero_POST']=True;x.save()
 s=x.snapshot('completed_before_recovery');x.asset_gate(s,'before_recovery');x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>window.worldPreview.live.post("/api/resync",{epoch:e})',entry))
 s=x.wait(lambda q:complete(q)and q['epoch']>entry,timeout=60);x.snapshot('recovered',s);x.asset_gate(s,'recovered_complete');x.shot('owner-pet-completed-recovered')
 s=x.snapshot('completed_before_close');x.asset_gate(s,'before_close');x.close()
 require([q['path']for q in x.report['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout']and all(q['http_status']==200 for q in x.report['requests']),'Four zero-business POSTs')
 require(not x.report['errors']and x.report.get('normal_close_verified')is True and x.report.get('ended_offline')is True,'Complete owned normal close')
 x.report.update(status='observed_requires_root_review',completed_reentry_verified=True,completed_recovery_verified=True,zero_business=True,effect_observed=False,persistence_verified=False,old_owner_mp_gap_retained=True,global_pet_vital_rollback_resolved=False);x.save()

from types import SimpleNamespace
PURPOSE=LEASE_PURPOSE
cfg=SimpleNamespace(out=OUT,runtime=RUNTIME,lease=LEASE,released=ROOT/'var/t1516-lease01.json',mode='completed_owner_pet')

def main():
 require(sys.argv[1:]in(['--prepare'],['--execute']),'Explicit root command required')
 extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 m.metadata=partial(module('t1516_metadata',META).metadata,max_bytes=16*1024*1024)
 if sys.argv[1:]==['--prepare']:
  require(not any(p.exists()for p in(cfg.out,cfg.runtime,cfg.lease,cfg.released)),'Exclusive unused execution')
  r=read(DEPLOY);s=attest(r);require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'New loaded product required')
  now=dt.datetime.now(dt.timezone.utc);r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
  put(cfg.runtime,r);put(cfg.lease,dict(owner='root',status='active',character='arlen1707',slot=0,phase='completed_owner_pet',mode=cfg.mode,purpose=PURPOSE,**BUDGET,source_commit=head,wrapper_sha256=sha(ROOT/SELF),script_sha256=sha(ROOT/ENVELOPE),runtime_sha256=sha(cfg.runtime),issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=180)).isoformat(),gateway_pid=r['gateway_pid'],before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],expected_end='Zero business completed reentry, one recovery, full assets and exact owned normal close; no replay'))
  print(json.dumps(dict(status='prepared',game_POSTs=0,offline_epoch=s['epoch'])));return 0
 runtime,lease=read(cfg.runtime),read(cfg.lease);now=dt.datetime.now(dt.timezone.utc)
 require(not cfg.out.exists()and lease['owner']=='root'and lease['status']=='active'and type(lease['slot'])is int and lease['slot']==0 and lease['character']=='arlen1707'and lease['mode']==cfg.mode and lease['purpose']==PURPOSE and lease['phase']=='completed_owner_pet','Exact unused owned scope')
 require(all(type(lease[k])is int and lease[k]==v for k,v in BUDGET.items())and type(lease['gateway_pid'])is int and lease['gateway_pid']==runtime['gateway_pid'],'Exact finite budget/process')
 require(lease['source_commit']==runtime['execution_source_commit']==head and runtime['driver_source_sha256']==source and lease['wrapper_sha256']==sha(ROOT/SELF)and lease['script_sha256']==sha(ROOT/ENVELOPE)and lease['runtime_sha256']==sha(cfg.runtime)and runtime['deployment_sha256']==sha(DEPLOY),'Frozen source/runtime')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==runtime['attested_at_utc']and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0)and 0<=(now-issued).total_seconds()<120 and now<expires and (expires-issued).total_seconds()==180,'Fresh finite root lease')
 s=attest(runtime);require(all(reference.equal(s[k],runtime['offline_state'][k])for k in('mode','phase','epoch','retry','world','pending','transport')),'Offline context changed')
 runtime['active_lease_sha256']=sha(cfg.lease);Session=build_session(runtime,lease)
 raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);cfg.out.mkdir();clock=cross.clock()
 report=dict(prior_execution_transitive_import_runtime_pin_verified=False,opaque_evidence_sha256={p:h for p,h in read(PINS).items()if p.endswith('.tar.gz')},tool='T1516',status='running',raw_offset=offset,actual_game_server=True,synthetic_events=False,clock_start=clock,observed_start_utc=clock['utc'],source_commit=head,gateway_pid_attested=runtime['gateway_pid'],ended_offline=False,normal_close_verified=False)
 # Freeze actual execution bytes before touching the browser. No credential/config files.
 import io,tarfile
 with tarfile.open(cfg.out/'execution-sources.tar.gz','w:gz')as tf:
  for name,h in sorted(source.items()):
   b=(ROOT/name).read_bytes();require(hashlib.sha256(b).hexdigest()==h,'Source changed while freezing archive')
   member=tarfile.TarInfo(name);member.size=len(b);tf.addfile(member,io.BytesIO(b))
 from playwright.sync_api import sync_playwright
 with sync_playwright()as pw:
  browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);report['browser']=browser.version;x=None
  try:
   x=Session(browser.new_page(viewport={'width':1440,'height':1100}),cfg.out,report,extra_sources=extra);run_completed(x,raw)
  except Exception as e:
   report.update(status='failed',failure=dict(type=type(e).__name__,message=str(e)[:500]if isinstance(e,AssertionError)else''))
   if x is not None:
    try:x.snapshot('root_failed_current')
    except Exception:pass
  finally:
   try:
    if x is not None:
     try:x.close()
     except Exception as e:report.update(status='failed_cleanup',cleanup_error=dict(type=type(e).__name__,message=str(e)[:500]if isinstance(e,AssertionError)else''))
    report['clock_end']=cross.clock();report['observed_end_utc']=report['clock_end']['utc'];report['root_action_required']=not report.get('normal_close_verified',False)
    def save():(cfg.out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    save()
    try:
     end=m.complete_offset(raw);require(offset<=end and end-offset<=32*1024*1024,'Bounded original raw capture')
     with raw.open('rb')as f:f.seek(offset);b=f.read(end-offset)
     (cfg.out/'packets.ndjson').write_bytes(b);report['raw_sha256']=hashlib.sha256(b).hexdigest()
    except Exception as e:report['raw_archive_error']=type(e).__name__;report['status']='failed_archive'
    try:report['source_hashes_stable']=sources()[1]==source
    except Exception as e:report['source_hashes_stable']=False;report['source_audit_error']=type(e).__name__
    report['within_root_budget']=cross.clock()['monotonic_ms']-report['clock_start']['monotonic_ms']<=180000;save()
   finally:browser.close()
 print(json.dumps({k:report.get(k)for k in('status','failure','normal_close_verified','ended_offline','source_hashes_stable','within_root_budget')}))
 return 0 if report['status']=='observed_requires_root_review'and report.get('normal_close_verified')and report.get('source_hashes_stable')and report.get('within_root_budget')else 1
if __name__=='__main__':raise SystemExit(main())
