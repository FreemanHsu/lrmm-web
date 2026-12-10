"""Root composition for the existing one-shot owner2->pet mode. No import actions."""
from pathlib import Path
from types import SimpleNamespace
from functools import partial
from copy import deepcopy
import datetime as dt,hashlib,importlib.util,json,subprocess,sys,uuid
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
base=module('t1477_existing_root_envelope','var/t1411_web.py')
from live_owned_session import OwnedSession,require,source_hashes,ORIGIN
from test_pet_heal_live import complete
import test_self_effect_family_live as flow
SELF='var/t1477_cast.py';HELPER='var/t1436/continuation.py';ASSET='var/t1475/owner_pet_positive_assets.py'
PINS=ROOT/'var/t1477-pins.json';DEPLOY=ROOT/'var/t1478-deployment01.json';ENVELOPE=base.ENVELOPE;META=base.META
cfg=SimpleNamespace(mode='owner_pet_positive',start_slot=3,business=0,runtime=ROOT/'var/t1477-runtime01.json',lease=ROOT/'var/t1477-lease01-active.json',released=ROOT/'var/t1477-lease01.json',out=ROOT/'var/t1477-cast01')
PURPOSE='T1477 one owner2lv7 cast on existing active0/543; no summon or allocation'
DEPLOY_PURPOSE='T1478 reviewed owner2 level7 to own active pet; own loopback only'
BUDGET=dict(max_logins=1,max_business=1,max_seconds=240,max_moves=0,max_resync=0,max_economics=0,max_owner_mp=60)
sha,read,put=base.sha,base.read,base.put

def predecessor():
 pins=read(PINS);require(all(sha(ROOT/p)==h for p,h in pins.items()),'Reviewed source/evidence pins changed')
 a=read(ROOT/'var/t1472/no-intervening-slot0.json');require(a['status']=='local_metadata_no_intervening_slot0_entry','Reviewed local metadata required')
 journal=ROOT/'var/standalone-events.ndjson'
 with journal.open('rb')as f:
  f.seek(a['offset']);b=f.read(a['end']-a['offset']);tail=f.read(16*1024*1024+1)
 require(hashlib.sha256(b).hexdigest()==a['sha256'] and len(tail)<=16*1024*1024 and (not tail or tail.endswith(b'\n')),'Bounded complete metadata changed')
 require(not any(json.loads(v).get('type')in('entry','snapshot')for v in tail.splitlines()),'New unreviewed entry since root metadata check')
 for p in ('var/t1444-lease01.json','var/t1449-selected-save01-lease.json','var/t1411-resume_pets02-lease.json','var/t1411-native01/lease.json'):
  require(read(ROOT/p)['status']=='released','Old own operation must be released')

def sources():
 extra=tuple(str(p.relative_to(ROOT))for p in(ROOT/'tests/browser').glob('*.py'))+(SELF,ASSET,'var/t1411_web.py',HELPER,'var/t1436/pins.json',str(PINS.relative_to(ROOT)),ENVELOPE,META,base.loading.ENVELOPE,'var/t1082_observe_slot2.py',base.m.AUTH,base.m.FILTER,'var/t1201_cross_entry.py','var/t1413/asset_guard.py','var/t1416/stationarity_scope.py','var/t1417/partial_assets_budget_bridge.py','var/t1414/analyze-budget.py','var/t1414/duration-source.py','var/t1414/duration-source.json','docs/tasks/T1477-owner-pet-positive-first-cast.md',*read(PINS),*read(ROOT/'var/t1436/pins.json'))
 return extra,source_hashes(extra)

def attest(runtime):
 predecessor();return base.loading.local(runtime,expected_purpose=DEPLOY_PURPOSE)

def build(runtime,lease):
 asset=module('t1477_full_assets',ASSET);legacy_asset=module('t1477_existing_pet_assets','var/t1413/asset_guard.py')
 base.SELF=SELF;base.m.CHARACTER_PROFILE='slot0-owner2-own-active-pet'
 Parent=base.build(runtime,lease,cfg,legacy_asset)
 class CastOwned(Parent):
  def __init__(self,*a,**kw):
   super().__init__(*a,**kw);self.assets=None;self.dispatch_before=None
  def scope(self,s):
      op=(s.get('world')or{}).get('skill_operation')
      candidate=s
      if isinstance(op,dict) and op.get('kind')=='owner_pet_positive' and op.get('status')=='result_observed':
          proof=getattr(self.assets,'cast',None)
          require(isinstance(proof,dict) and not op.get('prior_session')
              and op.get('epoch')==s['epoch']
              and proof['before']['epoch']==proof['after']['epoch']==s['epoch']
              and proof['before']['entry_generation']==proof['after']['entry_generation']==s['entry_generation']
              and proof['body']['request_id']==op.get('request_id')
              and base.equal(op,proof['receipt']), 'Only current independently proved owner-pet terminal receipt')
          candidate=deepcopy(s);candidate['world']['skill_operation']=None
      return super().scope(candidate)
  def check_assets(self,s,label):
   self.scope(s);require(self.assets is not None,'Full fresh assets required')
   proof=self.assets.observe(s,self.rows(),requests=self.report['requests'])
   self.report.setdefault('asset_checks',[]).append(dict(label=label,proof=proof));self.save()
  def prewrite(self,path,body,s,*,dispatch=False):
   cleanup=path in('/api/characters/cancel','/api/logout')
   if path in('/api/login','/api/characters/select')or cleanup:
    if not cleanup:require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])and sources()[1]==runtime['driver_source_sha256'],'Expired or source drift permits cleanup only')
    return super().prewrite(path,body,s,dispatch=dispatch)
   require(path=='/api/skill/owner-pet-positive' and not self.cleanup_only and not self.report['errors'] and not any(q['path']in(path,'/api/logout','/api/characters/cancel')for q in self.report['requests']),'Only one owned cast; no retries')
   require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(cfg.lease)==runtime['active_lease_sha256'] and sources()[1]==runtime['driver_source_sha256'] and dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']),'Frozen unexpired source/lease required')
   self.check_assets(s,'dispatch_cast'if dispatch else'arm_cast')
   wanted=dict(epoch=s['epoch'],expected=dict(skill=2,level=7,mp=s['world']['player']['stats'][11]),target=flow.owner_pet_positive_target(s))
   require(base.equal({k:v for k,v in body.items()if k!='request_id'},wanted)and set(body)==set(wanted)|({'request_id'}if dispatch else set()),'Exact current owner MP/target/body')
   if dispatch:
    require(type(body['request_id'])is str and str(uuid.UUID(body['request_id']))==body['request_id'] and self.dispatch_before is None,'Fresh canonical sole request')
    self.dispatch_before=deepcopy(s);self.report['actual_dispatch_before']=deepcopy(s);self.save()
  def guard(self,route):
   if route.request.method!='POST':return super().guard(route)
   before=deepcopy(self.dispatch_before);continued=False
   class Dispatch:
    request=route.request
    def continue_(proxy,*a,**kw):
     nonlocal continued
     continued=True;return route.continue_(*a,**kw)
    def abort(proxy,*a,**kw):return route.abort(*a,**kw)
   try:return super().guard(Dispatch())
   finally:
    if not continued:self.dispatch_before=before
 return CastOwned,asset

def run(x,asset,helper,raw):
 p=x.page;p.goto(ORIGIN,wait_until='domcontentloaded');p.wait_for_function('!!window.ownerPetPositiveUI && !!window.petUI')
 x.select_owned_character(0,'arlen1707');fresh=x.snapshot('fresh_complete',x.wait(complete));clock=base.cross.clock();x.report['fresh_clock']=clock
 x.npc300_boundary('fresh',None,fresh);x.anchor(fresh);x.initial=deepcopy(fresh);x.previous=deepcopy(fresh)
 x.report['historical_three_active_mapping']=helper.historical_fresh(fresh,x.rows(),current_start=x.report['clock_start'],current_fresh=clock);x.save()
 x.assets=asset.OwnerPetPositiveAssets(fresh,x.rows());x.check_assets(fresh,'fresh')
 final=flow.run_owner_pet_positive(x,raw,assets=x.assets)
 request=next(q['body']for q in x.report['requests']if q['path']=='/api/skill/owner-pet-positive')
 require(x.dispatch_before is not None,'Actual one-shot dispatch preimage required')
 x.report['root_dispatch_receipt']=flow.owner_pet_positive_proof(x.dispatch_before,final,request,x.rows());x.save()
 count=len(x.report['requests']);p.reload(wait_until='domcontentloaded');p.wait_for_function('() => window.worldPreview?.live.ready && window.ownerPetPositiveUI?.operation?.status==="result_observed"')
 refreshed=x.snapshot('owner_pet_positive_reloaded');x.check_assets(refreshed,'refreshed')
 require(len(x.report['requests'])==count and refreshed['world']['skill_operation']['request_id']==request['request_id'],'Same-entry refresh must preserve receipt with zero POST')
 x.report['hard_refresh_zero_POST']=True;x.shot('owner-pet-positive-refreshed')
 final=x.snapshot('before_normal_close');x.check_assets(final,'final');x.close();flow.owner_pet_positive_http_budget(x.report['requests'],final=True)
 require(not x.report['errors']and x.report.get('normal_close_verified')is True and x.report.get('ended_offline')is True,'Exact own normal close required')
 x.report.update(status='observed_requires_root_review',actual_one_cast=True,effect_observed=False,completed_recovery_verified=False,persistence_verified=False);x.save()

def main():
 require(sys.argv[1:]in(['--prepare'],['--execute']),'Explicit root command required')
 helper=module('t1477_historical_bridge',HELPER);extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 base.m.metadata=partial(module('t1477_metadata',META).metadata,max_bytes=16*1024*1024)
 if sys.argv[1:]==['--prepare']:
  require(not any(p.exists()for p in(cfg.out,cfg.runtime,cfg.lease,cfg.released)),'Exclusive unused execution')
  r=read(DEPLOY);s=attest(r);require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'New loaded product required')
  now=dt.datetime.now(dt.timezone.utc);r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
  put(cfg.runtime,r);put(cfg.lease,dict(owner='root',status='active',character='arlen1707',slot=0,phase='owner_pet_positive',mode=cfg.mode,purpose=PURPOSE,**BUDGET,source_commit=head,wrapper_sha256=sha(ROOT/SELF),script_sha256=sha(ROOT/ENVELOPE),runtime_sha256=sha(cfg.runtime),issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=240)).isoformat(),gateway_pid=r['gateway_pid'],before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],expected_end='One existing skill cast, same-entry refresh, full assets and exact owned normal close; no retry'))
  print(json.dumps(dict(status='prepared',game_POSTs=0,offline_epoch=s['epoch'])));return 0
 runtime,lease=read(cfg.runtime),read(cfg.lease);now=dt.datetime.now(dt.timezone.utc)
 require(not cfg.out.exists()and lease['owner']=='root'and lease['status']=='active'and type(lease['slot'])is int and lease['slot']==0 and lease['character']=='arlen1707'and lease['mode']==cfg.mode and lease['purpose']==PURPOSE and lease['phase']=='owner_pet_positive','Exact unused owned scope')
 require(all(type(lease[k])is int and lease[k]==v for k,v in BUDGET.items())and type(lease['gateway_pid'])is int and lease['gateway_pid']==runtime['gateway_pid'],'Exact finite budget/process')
 require(lease['source_commit']==runtime['execution_source_commit']==head and runtime['driver_source_sha256']==source and lease['wrapper_sha256']==sha(ROOT/SELF)and lease['script_sha256']==sha(ROOT/ENVELOPE)and lease['runtime_sha256']==sha(cfg.runtime)and runtime['deployment_sha256']==sha(DEPLOY),'Frozen source/runtime')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==runtime['attested_at_utc']and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0)and 0<=(now-issued).total_seconds()<120 and now<expires and (expires-issued).total_seconds()==240,'Fresh finite root lease')
 s=attest(runtime);require(all(base.equal(s[k],runtime['offline_state'][k])for k in('mode','phase','epoch','retry','world','pending','transport')),'Offline context changed')
 runtime['active_lease_sha256']=sha(cfg.lease);Session,asset=build(runtime,lease)
 raw=ROOT/'var/transition-packets.ndjson';offset=base.m.complete_offset(raw);cfg.out.mkdir();clock=base.cross.clock()
 report=dict(tool='T1477',status='running',raw_offset=offset,actual_game_server=True,synthetic_events=False,clock_start=clock,observed_start_utc=clock['utc'],source_commit=head,gateway_pid_attested=runtime['gateway_pid'],ended_offline=False,normal_close_verified=False)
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
   x=Session(browser.new_page(viewport={'width':1440,'height':1100}),cfg.out,report,extra_sources=extra);run(x,asset,helper,raw)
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
    report['clock_end']=base.cross.clock();report['observed_end_utc']=report['clock_end']['utc'];report['root_action_required']=not report.get('normal_close_verified',False)
    def save():(cfg.out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    save()
    try:
     end=base.m.complete_offset(raw);require(offset<=end and end-offset<=32*1024*1024,'Bounded original raw capture')
     with raw.open('rb')as f:f.seek(offset);b=f.read(end-offset)
     (cfg.out/'packets.ndjson').write_bytes(b);report['raw_sha256']=hashlib.sha256(b).hexdigest()
    except Exception as e:report['raw_archive_error']=type(e).__name__;report['status']='failed_archive'
    try:report['source_hashes_stable']=sources()[1]==source
    except Exception as e:report['source_hashes_stable']=False;report['source_audit_error']=type(e).__name__
    report['within_root_budget']=base.cross.clock()['monotonic_ms']-report['clock_start']['monotonic_ms']<=240000;save()
   finally:browser.close()
 print(json.dumps({k:report.get(k)for k in('status','failure','normal_close_verified','ended_offline','source_hashes_stable','within_root_budget')}))
 return 0 if report['status']=='observed_requires_root_review'and report.get('normal_close_verified')and report.get('source_hashes_stable')and report.get('within_root_budget')else 1
if __name__=='__main__':raise SystemExit(main())
