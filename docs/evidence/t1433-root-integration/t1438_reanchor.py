"""Root zero-business W1 baseline for a new native comparison; explicit commands only."""
from pathlib import Path
from types import SimpleNamespace
from functools import partial
from copy import deepcopy
import datetime as dt,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
base=module('t1438_previous_envelope','var/t1411_web.py')
from live_owned_session import OwnedSession,require,source_hashes,ORIGIN
from test_pet_heal_live import complete
SELF='var/t1438_reanchor.py';HELPER='var/t1436/continuation.py';PINS=ROOT/'var/t1438-pins.json'
DEPLOY=base.DEPLOY;ENVELOPE=base.ENVELOPE;META=base.META
cfg=SimpleNamespace(mode='reanchor_three_active',start_slot=3,business=0,
 runtime=ROOT/'var/t1438-runtime01.json',lease=ROOT/'var/t1438-lease01-active.json',
 released=ROOT/'var/t1438-lease01.json',out=ROOT/'var/t1438-reanchor01')
BUDGET=dict(max_logins=1,max_business=0,max_seconds=180,max_moves=0,max_resync=0,max_economics=0)
PURPOSE='T1438 zero-business fresh three-active native baseline; no summon or recall'
sha,read,put=base.sha,base.read,base.put

def predecessor():
 pins=read(PINS)
 required={'var/t1422-learning01/report.json','var/t1427/audit.json','var/t1428-selected-save01.json','var/t1428-selected-save01-lease.json','var/t1438-metadata-preflight01.json','var/t1422-lease01.json','var/t1411-resume_pets02-lease.json','var/t1411-native01/lease.json'}
 require(required<=set(pins) and all(sha(ROOT/p)==h for p,h in pins.items()),'Pinned complete reviewed evidence changed')
 r=read(ROOT/'var/t1422-learning01/report.json');a=read(ROOT/'var/t1427/audit.json')
 save=read(ROOT/'var/t1428-selected-save01.json');released=read(ROOT/'var/t1428-selected-save01-lease.json')
 require(r['status']=='passed' and not r['errors'] and r['normal_close_verified'] is True and r['source_hashes_stable'] is True
  and a['status']=='independent_single7_actual_verified' and a['report_sha256']==sha(ROOT/'var/t1422-learning01/report.json'),'Reviewed latest game close')
 require(save['complete'] is True and save['console_logged_out'] is True and save['offline_unchanged'] is True
  and released['status']=='released' and released['result_sha256']==sha(ROOT/'var/t1428-selected-save01.json'),'Latest selected query released')
 metadata=read(ROOT/'var/t1438-metadata-preflight01.json')
 journal=ROOT/'var/standalone-events.ndjson'
 require(metadata['no_intervening_local_slot0_entry_observed']is True,'Historical slot0 exclusion must be reviewed')
 with journal.open('rb')as f:
  f.seek(metadata['offset']);data=f.read(metadata['end']-metadata['offset']);tail=f.read(1024*1024+1)
 require(hashlib.sha256(data).hexdigest()==metadata['sha256'] and len(tail)<=1024*1024 and (not tail or tail.endswith(b'\n')),'Bounded reviewed metadata changed')
 require(not any(json.loads(line).get('type')in('entry','snapshot')for line in tail.splitlines()),'New unreviewed entry since metadata preflight')
 for path in ('var/t1422-lease01.json','var/t1411-resume_pets02-lease.json','var/t1411-native01/lease.json'):
  require(read(ROOT/path)['status']=='released','Earlier own lease must be released')
 return r['terminal_state']

def sources():
 extra=tuple(str(p.relative_to(ROOT)) for p in (ROOT/'tests/browser').glob('*.py'))+(SELF,'var/t1411_web.py',HELPER,'var/t1436/pins.json',str(PINS.relative_to(ROOT)),ENVELOPE,META,base.loading.ENVELOPE,'var/t1082_observe_slot2.py',base.m.AUTH,base.m.FILTER,'var/t1201_cross_entry.py','var/t1413/asset_guard.py','var/t1416/stationarity_scope.py','var/t1417/partial_assets_budget_bridge.py','var/t1414/analyze-budget.py','var/t1414/duration-source.py','var/t1414/duration-source.json','docs/tasks/T1438-native-three-active-continuation.md',*read(PINS),*read(ROOT/'var/t1436/pins.json'))
 return extra,source_hashes(extra)

def attest(runtime):
 s=base.attest(runtime);old=predecessor()
 require(all(base.equal(s[k],old[k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')),'Latest released offline changed')
 return s

def main():
 require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode only')
 helper=module('t1438_historical_assets',HELPER)
 extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 base.m.metadata=partial(module('t1438_metadata',META).metadata,max_bytes=16*1024*1024)
 base.SELF=SELF
 if sys.argv[1:]==['--prepare']:
  require(not any(p.exists() for p in (cfg.out,cfg.runtime,cfg.lease,cfg.released)),'Exclusive unused phase')
  r=read(DEPLOY);s=attest(r)
  require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Loaded product changed')
  now=dt.datetime.now(dt.timezone.utc)
  r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
  put(cfg.runtime,r);put(cfg.lease,dict(owner='root',status='active',character='arlen1707',slot=0,phase='native_comparison',mode=cfg.mode,purpose=PURPOSE,**BUDGET,source_commit=head,wrapper_sha256=sha(ROOT/SELF),script_sha256=sha(ROOT/ENVELOPE),runtime_sha256=sha(cfg.runtime),issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=180)).isoformat(),gateway_pid=r['gateway_pid'],before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],expected_end='Zero-business complete three-active baseline, normal owned close; no summon/recall'))
  print(json.dumps(dict(status='prepared',game_POSTs=0,offline_epoch=s['epoch'])));return 0
 runtime,lease=read(cfg.runtime),read(cfg.lease);now=dt.datetime.now(dt.timezone.utc)
 require(not cfg.out.exists() and lease['owner']=='root' and lease['status']=='active' and type(lease['slot'])is int and lease['slot']==0 and lease['character']=='arlen1707' and lease['mode']==cfg.mode and lease['purpose']==PURPOSE and lease['phase']=='native_comparison','Exact unused root lease')
 require(all(type(lease[k])is int and lease[k]==v for k,v in BUDGET.items()) and type(lease['gateway_pid'])is int and lease['gateway_pid']==runtime['gateway_pid'],'Exact zero-business budget/process')
 require(lease['source_commit']==runtime['execution_source_commit']==head and runtime['driver_source_sha256']==source and lease['wrapper_sha256']==sha(ROOT/SELF) and lease['script_sha256']==sha(ROOT/ENVELOPE) and lease['runtime_sha256']==sha(cfg.runtime) and runtime['deployment_sha256']==sha(DEPLOY),'Frozen sources/runtime')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==runtime['attested_at_utc'] and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0) and 0<=(now-issued).total_seconds()<120 and now<expires and (expires-issued).total_seconds()==180,'Fresh finite lease')
 s=attest(runtime);require(all(base.equal(s[k],runtime['offline_state'][k])for k in ('mode','phase','epoch','retry','world','pending','transport')),'Frozen offline changed')
 asset=module('t1438_step_assets','var/t1413/asset_guard.py');Parent=base.build(runtime,lease,cfg,asset)
 class Reanchor(Parent):
  def prewrite(self,path,body,s,*,dispatch=False):
   require(path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'),'Zero business scope')
   if path not in ('/api/characters/cancel','/api/logout'):
    require(dt.datetime.now(dt.timezone.utc)<expires and sources()[1]==source,'Expired or changed source permits cleanup only')
   return super().prewrite(path,body,s,dispatch=dispatch)
 raw=ROOT/'var/transition-packets.ndjson';offset=base.m.complete_offset(raw);cfg.out.mkdir()
 clock=base.cross.clock()
 report=dict(tool='T1438',status='running',mode=cfg.mode,raw_offset=offset,actual_game_server=True,synthetic_events=False,clock_start=clock,observed_start_utc=clock['utc'],source_commit=head,gateway_pid_attested=runtime['gateway_pid'],ended_offline=False,normal_close_verified=False)
 from playwright.sync_api import sync_playwright
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);report['browser']=browser.version;x=None
  try:
   x=Reanchor(browser.new_page(viewport={'width':1440,'height':1100}),cfg.out,report,extra_sources=extra)
   x.page.goto(ORIGIN,wait_until='domcontentloaded');x.page.wait_for_function('!!window.petUI');x.select_owned_character(0,'arlen1707')
   fresh=x.snapshot('fresh_complete',x.wait(complete));clock=base.cross.clock();report['fresh_clock']=clock
   x.npc300_boundary('fresh',None,fresh);x.anchor(fresh);x.initial=deepcopy(fresh);x.previous=deepcopy(fresh)
   report['historical_three_active_mapping']=helper.historical_fresh(fresh,x.rows(),current_start=report['clock_start'],current_fresh=clock);x.save()
   x.check_assets(fresh,'fresh');final=x.snapshot('before_normal_close');x.check_assets(final,'final')
   require({k for k,v in final['world']['pets'].items()if v['storage']==0}=={'0:0','0:1','0:2'},'Exact three active pets')
   x.panel('pets');x.shot('three_active_reanchored');report['status']='observed_reanchor_requires_root_review'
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
    report['clock_end']=base.cross.clock();report['observed_end_utc']=report['clock_end']['utc'];report['root_action_required']=not report.get('normal_close_verified')
    def save():(cfg.out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    save()
    try:
     end=base.m.complete_offset(raw);require(offset<=end and end-offset<=8*1024*1024,'Bounded raw capture')
     with raw.open('rb')as f:f.seek(offset);data=f.read(end-offset)
     (cfg.out/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest()
    except Exception as e:report['raw_archive_error']=type(e).__name__;report['status']='failed_archive'
    try:report['source_hashes_stable']=sources()[1]==source
    except Exception as e:report['source_hashes_stable']=False;report['source_audit_error']=type(e).__name__
    save()
   finally:browser.close()
 print(json.dumps({k:report.get(k)for k in ('status','failure','normal_close_verified','ended_offline','source_hashes_stable')}))
 return 0 if report['status']=='observed_reanchor_requires_root_review' and report['normal_close_verified'] and report['source_hashes_stable'] else 1
if __name__=='__main__':raise SystemExit(main())
