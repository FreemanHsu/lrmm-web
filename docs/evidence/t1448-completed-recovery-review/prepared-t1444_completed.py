"""Zero-business fresh/recovery after confirmed874; never allocate or cast again."""
from pathlib import Path
from copy import deepcopy
from functools import partial
import datetime as dt,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
old=module('t1444_previous_state_cleanup','var/t1422_learning.py')
from live_owned_session import OwnedSession,require,source_hashes,ORIGIN
from pet_summon_session import strict_equal
import test_self_effect_family_live as flow
SELF='var/t1444_completed.py';ASSET='var/t1444_completed_assets.py';ENVELOPE=old.ENVELOPE;META=old.META
DEPLOY=old.DEPLOY;RUNTIME=ROOT/'var/t1444-runtime01.json';LEASE=ROOT/'var/t1444-lease01-active.json';OUT=ROOT/'var/t1444-completed01';PINS=ROOT/'var/t1444-pins.json'
LEASE_PURPOSE='T1444 zero-business completed7 reentry and one recovery only'
BUDGET=dict(max_seconds=180,max_moves=0,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=1)
CAPS={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/resync':1}
m=old.m;m.CHARACTER_PROFILE='slot2-completed7-readonly-recovery';old.SELF=SELF;old.RUNTIME=RUNTIME;old.LEASE=LEASE
sha,read,put,attest=old.sha,old.read,old.put,old.attest

def sources():
 from single7_assets import EXTRA as EXTRA
 from counter_learning_assets import EXTRA as CEXTRA
 from dye807_assets import EXTRA as DEXTRA
 extra=tuple(str(p.relative_to(ROOT))for p in(ROOT/'tests/browser').glob('*.py'))+(SELF,ASSET,'var/t1422_learning.py',ENVELOPE,META,old.loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER,str(PINS.relative_to(ROOT)),*EXTRA,*CEXTRA,*DEXTRA,'tests/unit/test_single7_owner_bc.py','docs/tasks/T1444-completed-seven-recovery.md',*read(PINS))
 return extra,source_hashes(extra)

def prior_reference():
 pins=read(PINS);required={'var/t1433-single7-02/report.json','var/t1433-single7-02/packets.ndjson','var/t1433-single7-02/root-audit.json','var/t1433-lease02.json','var/t1443/audit.json'}
 require(required<=set(pins)and all(sha(ROOT/p)==h for p,h in pins.items()),'Complete actual874 evidence pins required')
 d=ROOT/'var/t1433-single7-02';r=read(d/'report.json');a=read(d/'root-audit.json');l=read(ROOT/'var/t1433-lease02.json');ind=read(ROOT/'var/t1443/audit.json')
 require(r['status']=='failed'and r['failure']==dict(type='AssertionError',message='Unknown/forbidden transaction or movement RX')and not r['errors']and r['normal_close_verified']is True and r['ended_offline']is True and r['source_hashes_stable']is True,'Original actual874 failed boundary must remain')
 require(a['status']=='root_first7_allocation_cast_end_verified_original_failed'and a['one_allocation']is a['one_cast']is a['server_effect_end']is a['owner_BC_exact_repeat']is True and a['completed_recovery']is False,'Root actual partial acceptance')
 require(a['report_sha256']==l['report_sha256']==sha(d/'report.json')and a['raw_sha256']==l['raw_sha256']==r['raw_sha256']==sha(d/'packets.ndjson')and l['status']=='released'and l['normal_close_verified']is True,'Exact actual report/raw/released binding')
 require(ind['status']=='independent_local_evidence_verified_with_original_run_failed'and ind['report_sha256']==a['report_sha256']and ind['raw_sha256']==a['raw_sha256'],'Independent original actual874 acceptance')
 states=[q['state']for q in r['steps']if q['step']=='root_failed_current'];require(len(states)==1,'One actual last complete candidate');last=states[0]
 require(last['epoch']==874 and r['terminal_state']['epoch']==875 and last['world']['skill_points']==3 and [q for q in last['world']['skills']if q['skill']==7]==[dict(skill=7,level=1,allocated_sp=5)],'Never allocate/learn/cast again')
 rows=[json.loads(v)for v in(d/'packets.ndjson').read_text().splitlines()];return r,last,rows

def predecessor_offline(s):
 r,_,_=prior_reference();require(all(strict_equal(s[k],r['terminal_state'][k])for k in('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')),'Same reviewed offline875 before zero-business reentry');return s

def build_session(runtime,lease):
 assets=module('t1444_complete_assets',ASSET);Parent=old.build_session(runtime,lease);AuthBase=Parent.__bases__[0]
 class CompletedOwned(Parent):
  def snapshot(self,label,state=None):
   s=self.state()if state is None else state
   if label in ('fresh_entry','recovered'):AuthBase.snapshot(self,label+'_candidate_unvalidated',s)
   if label=='fresh_entry':
    require(self.assets is None,'One initial completed entry');AuthBase.npc300_boundary(self,'fresh',None,s);self.anchor(s)
    _,prior,rows=prior_reference();self.assets=assets.CompletedSevenAssets(prior,rows,s,self.rows());self.report['completed_predecessor_mapping']=deepcopy(self.assets.mapping);self.asset_gate(s,label)
   elif label=='recovered':
    require(self.assets is not None and self.recovery is not None,'Only existing completed7 recovery');AuthBase.npc300_boundary(self,'post_resync',self.recovery['before'],s);self.anchor(s);self.asset_gate(s,label)
   return AuthBase.snapshot(self,label,s)
  def prewrite(self,path,body,s,*,dispatch=False):
   count=lambda p:sum(q['path']==p for q in self.report['requests'])
   require(path in CAPS and count(path)<CAPS[path]and not count('/api/logout')and not count('/api/characters/cancel'),'Only one auth and completed recovery, no business')
   require(sha(ROOT/SELF)==lease['wrapper_sha256']and sha(LEASE)==runtime['active_lease_sha256'],'Frozen source/lease')
   if path in('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):
    if path in('/api/login','/api/characters/select'):require(sources()[1]==runtime['driver_source_sha256'],'Source drift before auth')
    return AuthBase.prewrite(self,path,body,s,dispatch=dispatch)
   require(path=='/api/resync'and not self.cleanup_only and self.recovery is None and not self.report['errors']and dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])and sources()[1]==runtime['driver_source_sha256'],'Exact cleanup only if uncertain/expired')
   self.exact(s);self.asset_gate(s,'dispatch_recovery'if dispatch else'arm_recovery')
   require(body=={'epoch':s['epoch']}and not self.resync_stages and self.report.get('completed_refresh_zero_POST')is True,'One completed recovery after zero-POST refresh')
   if dispatch:
    self.resync_stages.add('post_resync');self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
 return CompletedOwned

def run_completed(x,raw):
 p=x.page;p.goto(ORIGIN,wait_until='domcontentloaded');p.wait_for_function('!!window.selfEvasionUI && !!window.skillAllocationUI')
 x.select_owned_character(2,'1707120702');s=x.snapshot('fresh_entry',x.wait(flow.existing_ready));entry=s['epoch']
 x.asset_gate(s,'fresh_complete');p.locator('#skills-toggle').focus();p.keyboard.press('i');require(p.locator('#skills-panel').is_visible(),'Normal skill panel missing');x.shot('completed7-fresh')
 posted=len(x.report['requests']);p.reload(wait_until='domcontentloaded');p.wait_for_function('() => window.worldPreview?.live.ready && window.selfEvasionUI?.bound() && window.skillAllocationUI')
 s=x.snapshot('completed_reloaded');x.exact(s);x.asset_gate(s,'refreshed');require(len(x.report['requests'])==posted,'Refresh must send zero POST');x.report['completed_refresh_zero_POST']=True;x.save()
 s=x.snapshot('completed_before_recovery');x.asset_gate(s,'before_recovery')
 x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>window.worldPreview.live.post("/api/resync",{epoch:e})',entry))
 s=x.wait(lambda q:flow.existing_ready(q)and q['epoch']>entry,timeout=60);x.snapshot('recovered',s);x.asset_gate(s,'recovered_complete');x.shot('completed7-recovered')
 s=x.snapshot('completed_before_close');x.asset_gate(s,'before_close');x.close()
 require([q['path']for q in x.report['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout']and all(q['http_status']==200 for q in x.report['requests']),'Four completed-only POSTs')
 require(not x.report['errors']and x.report.get('normal_close_verified')is True and x.report.get('ended_offline')is True,'Complete owned normal close')
 x.report.update(status='passed',completed_reentry_verified=True,completed_recovery_verified=True,zero_business=True,selected_save_verified=False);x.save()

def main():
 require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode')
 extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 m.metadata=partial(module('t1444_metadata',META).metadata,max_bytes=16*1024*1024)
 if sys.argv[1:] == ['--prepare']:
  require(not any(p.exists() for p in (OUT,RUNTIME,LEASE)),'Fresh root execution only')
  prior_reference()
  r=read(DEPLOY);s=attest(r);predecessor_offline(s);now=dt.datetime.now(dt.timezone.utc)
  require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Loaded product changed')
  r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
  put(RUNTIME,r);put(LEASE,dict(owner='root',status='active',slot=2,character=m.CHARACTER,phase='completed7',purpose=LEASE_PURPOSE,script_sha256=sha(ROOT/ENVELOPE),wrapper_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),source_commit=head,gateway_pid=r['gateway_pid'],issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=180)).isoformat(),**BUDGET,before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],expected_end='Complete owned normal close with full actual evidence, no replay'))
  print(json.dumps(dict(status='prepared',offline_epoch=s['epoch'],game_POSTs=0)));return 0
 r,lease=read(RUNTIME),read(LEASE);now=dt.datetime.now(dt.timezone.utc)
 require(not OUT.exists() and lease['owner']=='root' and lease['status']=='active' and type(lease['slot']) is int and lease['slot']==2 and lease['character']==m.CHARACTER and lease['phase']=='completed7' and lease['purpose']==LEASE_PURPOSE,'Exact unused ownership')
 require(lease['source_commit']==r['execution_source_commit']==head and lease['wrapper_sha256']==sha(ROOT/SELF) and lease['script_sha256']==sha(ROOT/ENVELOPE) and lease['runtime_sha256']==sha(RUNTIME) and r['deployment_sha256']==sha(DEPLOY) and r['driver_source_sha256']==source,'Frozen code/runtime')
 require(all(type(lease[k]) is int and lease[k]==v for k,v in BUDGET.items()) and type(lease['gateway_pid']) is int and lease['gateway_pid']==r['gateway_pid'],'Exact root budget and process')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==r['attested_at_utc'] and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0) and 0<=(now-issued).total_seconds()<120 and now<expires and (expires-issued).total_seconds()==180,'Fresh finite lease')
 prior_reference()
 s=attest(r);predecessor_offline(s);require(all(s[k]==r['offline_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport')) and type(lease['before_offline_epoch']) is int and lease['before_offline_epoch']==s['epoch'] and strict_equal(lease['before_last_close'],s['transport']['last_close']),'Fresh offline changed')
 raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);OUT.mkdir()
 report=dict(tool='T1444',status='running',actual_game_server=True,synthetic_events=False,raw_offset=offset,source_commit=head,gateway_pid_attested=r['gateway_pid'],ended_offline=False,normal_close_verified=False,observed_start_utc=now.isoformat(),limits=['Only completed7 zero-business reentry and one recovery','No replay of actual874 allocation/cast; no combat benefit/Windows claim'])
 from playwright.sync_api import sync_playwright
 r['active_lease_sha256']=sha(LEASE)
 Session=build_session(r,lease)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);report['browser']=browser.version
  x=None
  try:
   x=Session(browser.new_page(viewport={'width':1440,'height':1050}),OUT,report,extra_sources=extra)
   run_completed(x,raw)
  except Exception as e:
   report.update(status='failed',failure=dict(type=type(e).__name__,message=str(e)[:500] if isinstance(e,AssertionError) else ''))
   if x is not None:
    try:x.snapshot('root_failed_current')
    except Exception:pass
  finally:
   try:
    if x is not None:
     try:x.close()
     except Exception as e:report.update(status='failed_cleanup',cleanup_error=dict(type=type(e).__name__,message=str(e)[:500] if isinstance(e,AssertionError) else ''))
    report['root_action_required']=not report.get('normal_close_verified',False);report['observed_end_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
    def save_report():(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    save_report()
    try:
     end=m.complete_offset(raw);require(offset<=end and end-offset<=32*1024*1024,'Bounded actual raw')
     with raw.open('rb') as f:f.seek(offset);data=f.read(end-offset)
     (OUT/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest()
    except Exception as e:
     report['raw_archive_error']=type(e).__name__
     if report['status']=='passed':report['status']='failed_archive'
    try:report['source_hashes_stable']=sources()[1]==source
    except Exception as e:report['source_hashes_stable']=False;report['source_audit_error']=type(e).__name__
    save_report()
   finally:browser.close()
 print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')}));return 0 if report['status']=='passed' and report['normal_close_verified'] and report['source_hashes_stable'] else 1
if __name__=='__main__':raise SystemExit(main())
