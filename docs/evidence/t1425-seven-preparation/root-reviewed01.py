"""Root finite slot2 ordinary return prerequisite; reuse frozen T1419 adapter.
Import is offline; explicit prepare/execute only. No additional login stack.
"""
from pathlib import Path
from types import SimpleNamespace
from functools import partial
import datetime as dt,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
from live_owned_session import require,source_hashes
from pet_summon_session import strict_equal
import test_quest2_return_submit_live as recovery
SELF='var/t1422_return.py';ENVELOPE='var/t1060_root_runner.py';META='var/t1091_metadata.py'
ADAPTER='var/t1419/return-root.py';ASSETS='var/t1419/return_assets.py'
m=module('t1422_return_envelope',ENVELOPE);m.SLOT=2;m.CHARACTER='1707120702';m.CHARACTER_PROFILE='slot2-learning7-return'
loading=module('t1422_return_loading','var/t1082_observe_slot2.py');adapter=module('t1422_return_adapter',ADAPTER);assets=module('t1422_return_assets',ASSETS)
DEPLOY=ROOT/'var/t1400-deployment01.json';PURPOSE='T1400 reviewed ordinary808 purchase and olive color; own loopback only'
PREFIX='var/t1422-return01';RUNTIME=ROOT/(PREFIX+'-runtime.json');LEASE=ROOT/(PREFIX+'-lease-active.json');RELEASED=ROOT/(PREFIX+'-lease.json');OUT=ROOT/PREFIX
LEASE_PURPOSE='T1422 slot2 one ordinary8593 return prerequisite only; no learning or movement'
BUDGET=adapter.BUDGET.copy()
PRIOR_PINS={}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,v):
 require(not p.exists(),'Exclusive output exists');p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def attest(r):return loading.local(r,expected_purpose=PURPOSE)
def prior_reference():
 require(PRIOR_PINS and all(sha(ROOT/p)==h for p,h in PRIOR_PINS.items()),'Pinned reviewed808/save evidence changed')
 r=read(ROOT/'var/t1400-dye808-actual01/report.json');audit=read(ROOT/'var/t1400-dye808-actual01/root-audit.json');ind=read(ROOT/'var/t1404/audit.json');rel=read(ROOT/'var/t1400-lease01.json')
 rh=sha(ROOT/'var/t1400-dye808-actual01/report.json');raw=sha(ROOT/'var/t1400-dye808-actual01/packets.ndjson')
 require(r['status']=='passed' and r['normal_close_verified'] is True and r['source_hashes_stable'] is True and r['ended_offline'] is True and not r['errors'],'Accepted808 predecessor')
 require(audit['status']=='root808_actual_verified' and ind['status']=='independent808_actual_verified' and rel['status']=='released'
   and all(x['report_sha256']==rh and x['raw_sha256']==raw for x in (audit,ind,rel)) and r['raw_sha256']==raw,'Full808 root/independent/release bindings')
 save=read(ROOT/'var/t1405-selected-save01.json');released=read(ROOT/'var/t1405-selected-save01-lease.json')
 require(save['complete'] is True and save['console_logged_out'] is True and save['source_hashes_stable'] is True and save['evidence_stable'] is True and save['offline_unchanged'] is True and released['status']=='released' and released['result_sha256']==sha(ROOT/'var/t1405-selected-save01.json'),'Accepted selected808 save/release')
 states=[q['state']for q in r['steps']if q['step']=='root_final808'];require(len(states)==1,'Complete808 final');before=states[0]
 require(before['world']['map']=='111' and before['world']['player']['name']==m.CHARACTER and before['world']['player']['color']==22176 and before['world']['player']['gold']==7982624,'Latest slot2 predecessor')
 return before

def prior_guard(s,rows):return assets.prior_mapping(prior_reference(),s,rows)
def sources():
 extra=tuple(str(p.relative_to(ROOT))for p in (ROOT/'tests/browser').glob('*.py'))+(SELF,ENVELOPE,META,ADAPTER,ASSETS,'var/t1082_observe_slot2.py',loading.ENVELOPE,m.AUTH,m.FILTER,'var/t1422-return-pins.json','docs/tasks/T1422-first-learning-seven.md',*PRIOR_PINS)
 return extra,source_hashes(extra)
def main():
 global PRIOR_PINS
 require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode')
 PRIOR_PINS=read(ROOT/'var/t1422-return-pins.json')
 require(set(PRIOR_PINS)=={'var/t1400-dye808-actual01/report.json','var/t1400-dye808-actual01/packets.ndjson','var/t1400-dye808-actual01/root-audit.json','var/t1400-lease01.json','var/t1404/audit.json','var/t1405-selected-save01.json','var/t1405-selected-save01-lease.json'},'Exact808 prior set')
 prior_reference();extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 m.metadata=partial(module('t1422_return_metadata',META).metadata,max_bytes=16*1024*1024)
 if sys.argv[1:]==['--prepare']:
  require(not any(p.exists()for p in (OUT,RUNTIME,LEASE,RELEASED)),'Fresh unused root attempt only')
  r=read(DEPLOY);s=attest(r);now=dt.datetime.now(dt.timezone.utc)
  require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Loaded product changed')
  r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
  put(RUNTIME,r);put(LEASE,dict(owner='root',status='active',slot=2,character=m.CHARACTER,phase='return7_precondition',purpose=LEASE_PURPOSE,script_sha256=sha(ROOT/ENVELOPE),wrapper_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),source_commit=head,gateway_pid=r['gateway_pid'],issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=180)).isoformat(),**BUDGET,before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],expected_end='At most one ordinary return; full actual entry/asset evidence and complete own normal close; no replay'))
  print(json.dumps(dict(status='prepared',offline_epoch=s['epoch'],game_POSTs=0)));return 0
 r,lease=read(RUNTIME),read(LEASE);now=dt.datetime.now(dt.timezone.utc)
 require(not OUT.exists() and not RELEASED.exists() and lease['owner']=='root' and lease['status']=='active' and lease['slot']==2 and lease['character']==m.CHARACTER and lease['purpose']==LEASE_PURPOSE and lease['phase']=='return7_precondition','Exact unused root scope')
 require(lease['source_commit']==r['execution_source_commit']==head and lease['wrapper_sha256']==sha(ROOT/SELF) and lease['script_sha256']==sha(ROOT/ENVELOPE) and lease['runtime_sha256']==sha(RUNTIME) and r['deployment_sha256']==sha(DEPLOY) and r['driver_source_sha256']==source,'Frozen source/runtime/lease')
 require(all(type(lease[k]) is int and lease[k]==v for k,v in BUDGET.items()) and lease['gateway_pid']==r['gateway_pid'],'Exact budget/source process')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==r['attested_at_utc'] and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0) and 0<=(now-issued).total_seconds()<120 and now<expires and (expires-issued).total_seconds()==180,'Fresh finite lease')
 s=attest(r);require(all(strict_equal(s[k],r['offline_state'][k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')) and lease['before_offline_epoch']==s['epoch'] and strict_equal(lease['before_last_close'],s['transport']['last_close']),'Current offline unchanged')
 a=SimpleNamespace(lease=LEASE,lease_sha256=sha(LEASE),runtime_sha256=sha(RUNTIME))
 def source_guard():require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(LEASE)==a.lease_sha256 and sources()[1]==source,'Frozen root/helper/source/lease changed')
 auth=m.load('t1422_return_auth',m.AUTH,m.AUTH_SHA);filt=m.load('t1422_return_filter',m.FILTER,m.FILTER_SHA)
 raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);OUT.mkdir()
 report=dict(tool='T1422_return',status='running',actual_game_server=True,synthetic_events=False,raw_offset=offset,source_commit=head,gateway_pid_attested=r['gateway_pid'],ended_offline=False,normal_close_verified=False,observed_start_utc=now.isoformat(),root_script_sha256=sha(ROOT/SELF),limits=['One ordinary8593 precondition only; no destination assumption or retry','No learning/resync/movement/economics beyond one return source','No selected SQL save or Windows claim'])
 from playwright.sync_api import sync_playwright
 Session=adapter.build_session(m,auth,filt,recovery,a,r,lease,raw_path=raw,assets=assets,source_guard=source_guard,prior_guard=prior_guard)
 with sync_playwright()as pw:
  browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);report['browser']=browser.version;x=None
  try:
   x=Session(browser.new_page(viewport={'width':1440,'height':1050}),OUT,report,extra_sources=extra);x.run_prerequisite()
  except Exception as e:
   report.update(status='failed',failure=dict(type=type(e).__name__,message=str(e)[:500] if isinstance(e,AssertionError)else''))
   if x is not None:
    try:x.snapshot('root_failed_current')
    except Exception:pass
  finally:
   try:
    if x is not None:
     try:x.close()
     except Exception as e:report.update(status='failed_cleanup',cleanup_error=dict(type=type(e).__name__,message=str(e)[:500]if isinstance(e,AssertionError)else''))
    report['root_action_required']=not report.get('normal_close_verified',False);report['observed_end_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
    def save_report():(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    save_report()
    try:
     end=m.complete_offset(raw);require(offset<=end and end-offset<=16*1024*1024,'Bounded full raw')
     with raw.open('rb')as f:f.seek(offset);data=f.read(end-offset)
     (OUT/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest()
    except Exception as e:
     report['raw_archive_error']=type(e).__name__
     if report['status'].startswith('observed_'):report['status']='failed_archive'
    try:report['source_hashes_stable']=sources()[1]==source
    except Exception as e:report['source_hashes_stable']=False;report['source_audit_error']=type(e).__name__
    save_report()
   finally:browser.close()
 print(json.dumps({k:report.get(k)for k in ('status','failure','ended_offline','cleanup_error')}));return 0 if report['status'] in ('observed_return057_requires_root_review','observed_already057_requires_root_review') and report['normal_close_verified'] and report['source_hashes_stable'] else 1
if __name__=='__main__':raise SystemExit(main())
