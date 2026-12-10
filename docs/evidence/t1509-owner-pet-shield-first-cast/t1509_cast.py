"""Root composition for the existing one-shot owner7lv5->pet mode; root installed composition. No import actions."""
from pathlib import Path
from types import SimpleNamespace
from functools import partial
from copy import deepcopy
import datetime as dt,hashlib,importlib.util,json,subprocess,sys,uuid
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
base=module('t1509_existing_root_envelope','var/t1411_web.py')
from live_owned_session import OwnedSession,require,source_hashes,ORIGIN
from test_pet_heal_live import complete
import test_self_effect_family_live as flow
SELF='var/t1509_cast.py';HELPER='var/t1505/predecessor.py';BRIDGE='var/t1482/completed_assets.py';ASSET='tests/browser/owner_pet_positive_assets.py'
PINS=ROOT/'var/t1509-pins.json';DEPLOY=ROOT/'var/t1507-deployment01.json';ENVELOPE=base.ENVELOPE;META=base.META
cfg=SimpleNamespace(mode='owner_pet_positive',start_slot=3,business=0,runtime=ROOT/'var/t1509-runtime01.json',lease=ROOT/'var/t1509-lease01-active.json',released=ROOT/'var/t1509-lease01.json',out=ROOT/'var/t1509-cast01')
PURPOSE='T1509 one owner7lv5 cast on existing active0/543; no summon or allocation'
DEPLOY_PURPOSE='T1507 reviewed owner7 level5 to own active pet; own loopback only'
BUDGET=dict(max_logins=1,max_business=1,max_seconds=180,max_moves=0,max_resync=0,max_economics=0,max_owner_mp=50)
sha,read,put=base.sha,base.read,base.put

def predecessor():
 pins=read(PINS)
 required={HELPER,BRIDGE,ASSET,'tests/browser/test_self_effect_family_live.py','docs/tasks/T1499-owner-pet-shield-contract.md',
  'var/t1489-completed01/report.json','var/t1489-completed01/packets.ndjson','var/t1489-completed01/root-audit.json',
  'var/t1489-completed01/execution-sources.tar.gz','var/t1489-lease01.json','var/t1494/audit.json','var/t1477-cast01/report.json',
  'var/t1507-deployment01.json','var/t1507-stop-after.json','var/t1507-stop-before.json'}
 require(type(pins)is dict and required<=set(pins) and all(type(p)is str and type(h)is str and len(h)==64 and sha(ROOT/p)==h for p,h in pins.items()),'Exact frozen current source and885 evidence pins')
 reference_module=module('t1509_pure_predecessor',HELPER)
 require(set(reference_module.EVIDENCE_PINS)<=set(pins),'Complete accepted reference pins')
 bridge=module('t1509_unchanged_completed_bridge',BRIDGE)
 return reference_module.load_reference(ROOT,bridge)

def sources():
 extra=tuple(str(p.relative_to(ROOT))for p in(ROOT/'tests/browser').glob('*.py'))+(SELF,ASSET,HELPER,BRIDGE,
  'var/t1475/owner_pet_positive_assets.py','var/t1411_web.py',str(PINS.relative_to(ROOT)),ENVELOPE,META,
  base.loading.ENVELOPE,'var/t1082_observe_slot2.py',base.m.AUTH,base.m.FILTER,'var/t1201_cross_entry.py',
  'var/t1413/asset_guard.py','var/t1416/stationarity_scope.py','var/t1417/partial_assets_budget_bridge.py',
  'docs/tasks/T1468-owner-pet-positive-contract.md','docs/tasks/T1499-owner-pet-shield-contract.md',*read(PINS))
 return extra,source_hashes(extra)

def attest(runtime):
 reference=predecessor();helper=module('t1509_deployment_boundary',HELPER);deployment=read(DEPLOY)
 helper.deployment_boundary(deployment,read(ROOT/'var/t1507-stop-before.json'),read(ROOT/'var/t1507-stop-after.json'),before_sha256=sha(ROOT/'var/t1507-stop-before.json'),after_sha256=sha(ROOT/'var/t1507-stop-after.json'),reference=reference)
 require(runtime['predecessor_stop_sha256']==deployment['predecessor_stop_sha256'],'Runtime must retain exact deployment predecessor')
 s=base.loading.local(runtime,expected_purpose=DEPLOY_PURPOSE)
 require(all(base.equal(s[k],deployment['offline_state'][k])for k in helper.OFFLINE_KEYS),'Exact new deployment startup offline; no intervening entry')
 return s

def build(runtime,lease):
 asset=module('t1509_full_assets',ASSET);legacy_asset=module('t1509_existing_pet_assets','var/t1413/asset_guard.py')
 base.SELF=SELF;base.m.CHARACTER_PROFILE='slot0-owner7-own-active-pet'
 reference=predecessor();Parent=base.build(runtime,lease,cfg,legacy_asset)
 class CastOwned(Parent):
  def __init__(self,*a,**kw):
   super().__init__(*a,**kw);self.assets=None;self.dispatch_before=None
  def scope(self,s):
      op=(s.get('world')or{}).get('skill_operation')
      candidate=s
      if op is not None and base.equal(op,dict(reference['receipt'],prior_session=True)):
          candidate=deepcopy(s);candidate['world']['skill_operation']=None
      elif isinstance(op,dict) and op.get('kind')=='owner_pet_positive' and op.get('status')=='result_observed':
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
   wanted=dict(epoch=s['epoch'],expected=dict(skill=7,level=5,mp=s['world']['player']['stats'][11]),target=flow.owner_pet_positive_target(s,skill=7,level=5))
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
 reference=predecessor();bridge=module('t1509_fresh_compare',BRIDGE)
 x.report['accepted885_fresh_mapping']=helper.bridge_fresh(reference,fresh,x.rows(),current_start=x.report['clock_start'],current_fresh=clock,bridge=bridge);x.save()
 x.assets=asset.OwnerPetPositiveAssets(fresh,x.rows(),skill=7,level=5);x.check_assets(fresh,'fresh')
 # Normal media UI only; failure remains separate and cannot replay a skill.
 music_count=len(x.report['requests'])
 try:
  p.locator('#bgm-enabled').check(timeout=5000)
  p.wait_for_function('window.mapBGMUI?.mode==="playing" && mapBGMUI.record.audio.currentTime>.2',timeout=8000)
  music=p.evaluate("()=>{const u=mapBGMUI,a=u.record.audio;return {mode:u.mode,currentTime:a.currentTime,duration:a.duration,paused:a.paused,readyState:a.readyState,src:a.getAttribute('src'),loop:a.loop,playbackRate:a.playbackRate,epoch:u.context.state.epoch,entry_generation:u.context.state.entry_generation,generation:u.context.generation}}")
  require(music['src']=='map-bgm/101.mp3' and music['loop']is False and music['playbackRate']==1 and 79<music['duration']<81 and music['paused']is False and music['epoch']==fresh['epoch'] and music['entry_generation']==fresh['entry_generation'],'Actual current057 original music decoding/advancing')
  x.report['map057_bgm']=dict(status='actual_current_entry_playback_observed',original_sha256='85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62',observation=music,full_track_or_windows_verified=False)
 except Exception as exc:
  x.report['map057_bgm']=dict(status='not_verified',error_type=type(exc).__name__,full_track_or_windows_verified=False)
 require(len(x.report['requests'])==music_count,'Music UI must create zero game POST')
 x.check_assets(x.snapshot('after_music_ui'),'after_music_ui');x.save()
 final=flow.run_owner_pet_positive(x,raw,assets=x.assets,skill=7,level=5)
 request=next(q['body']for q in x.report['requests']if q['path']=='/api/skill/owner-pet-positive')
 require(x.dispatch_before is not None,'Actual one-shot dispatch preimage required')
 x.report['root_dispatch_receipt']=flow.owner_pet_positive_proof(x.dispatch_before,final,request,x.rows(),skill=7,level=5);x.save()
 count=len(x.report['requests']);p.reload(wait_until='domcontentloaded');p.wait_for_function('(rid) => window.worldPreview?.live.ready && window.ownerPetPositiveUI?.operation?.status==="result_observed" && !window.ownerPetPositiveUI.operation.prior_session && window.ownerPetPositiveUI.operation.request_id===rid',arg=request['request_id'])
 refreshed=x.snapshot('owner_pet_positive_reloaded');x.check_assets(refreshed,'refreshed')
 require(len(x.report['requests'])==count and refreshed['world']['skill_operation']['request_id']==request['request_id'],'Same-entry refresh must preserve receipt with zero POST')
 x.report['hard_refresh_zero_POST']=True;x.shot('owner-pet-positive-refreshed')
 final=x.snapshot('before_normal_close');x.check_assets(final,'final');x.close();flow.owner_pet_positive_http_budget(x.report['requests'],final=True)
 require(not x.report['errors']and x.report.get('normal_close_verified')is True and x.report.get('ended_offline')is True,'Exact own normal close required')
 x.report.update(status='observed_requires_root_review',actual_one_cast=True,effect_observed=False,completed_recovery_verified=False,persistence_verified=False,vital_rollback_resolved=False,old_owner_mp_gap_retained=True);x.save()

def main():
 require(sys.argv[1:]in(['--prepare'],['--execute']),'Explicit root command required')
 predecessor();helper=module('t1509_historical_bridge',HELPER);extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 base.m.metadata=partial(module('t1509_metadata',META).metadata,max_bytes=16*1024*1024)
 if sys.argv[1:]==['--prepare']:
  require(not any(p.exists()for p in(cfg.out,cfg.runtime,cfg.lease,cfg.released)),'Exclusive unused execution')
  r=read(DEPLOY);s=attest(r);require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'New loaded product required')
  now=dt.datetime.now(dt.timezone.utc);r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
  put(cfg.runtime,r);put(cfg.lease,dict(owner='root',status='active',character='arlen1707',slot=0,phase='owner_pet_positive',mode=cfg.mode,purpose=PURPOSE,**BUDGET,source_commit=head,wrapper_sha256=sha(ROOT/SELF),script_sha256=sha(ROOT/ENVELOPE),runtime_sha256=sha(cfg.runtime),issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=180)).isoformat(),gateway_pid=r['gateway_pid'],before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],expected_end='One existing skill cast, same-entry refresh, full assets and exact owned normal close; no retry'))
  print(json.dumps(dict(status='prepared',game_POSTs=0,offline_epoch=s['epoch'])));return 0
 runtime,lease=read(cfg.runtime),read(cfg.lease);now=dt.datetime.now(dt.timezone.utc)
 require(not cfg.out.exists()and lease['owner']=='root'and lease['status']=='active'and type(lease['slot'])is int and lease['slot']==0 and lease['character']=='arlen1707'and lease['mode']==cfg.mode and lease['purpose']==PURPOSE and lease['phase']=='owner_pet_positive','Exact unused owned scope')
 require(all(type(lease[k])is int and lease[k]==v for k,v in BUDGET.items())and type(lease['gateway_pid'])is int and lease['gateway_pid']==runtime['gateway_pid'],'Exact finite budget/process')
 require(lease['source_commit']==runtime['execution_source_commit']==head and runtime['driver_source_sha256']==source and lease['wrapper_sha256']==sha(ROOT/SELF)and lease['script_sha256']==sha(ROOT/ENVELOPE)and lease['runtime_sha256']==sha(cfg.runtime)and runtime['deployment_sha256']==sha(DEPLOY),'Frozen source/runtime')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==runtime['attested_at_utc']and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0)and 0<=(now-issued).total_seconds()<120 and now<expires and (expires-issued).total_seconds()==180,'Fresh finite root lease')
 s=attest(runtime);require(all(base.equal(s[k],runtime['offline_state'][k])for k in('mode','phase','epoch','retry','world','pending','transport')),'Offline context changed')
 runtime['active_lease_sha256']=sha(cfg.lease);Session,asset=build(runtime,lease)
 raw=ROOT/'var/transition-packets.ndjson';offset=base.m.complete_offset(raw);cfg.out.mkdir();clock=base.cross.clock()
 report=dict(tool='T1509',status='running',raw_offset=offset,actual_game_server=True,synthetic_events=False,clock_start=clock,observed_start_utc=clock['utc'],source_commit=head,gateway_pid_attested=runtime['gateway_pid'],ended_offline=False,normal_close_verified=False)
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
    report['within_root_budget']=base.cross.clock()['monotonic_ms']-report['clock_start']['monotonic_ms']<=180000;save()
   finally:browser.close()
 print(json.dumps({k:report.get(k)for k in('status','failure','normal_close_verified','ended_offline','source_hashes_stable','within_root_budget')}))
 return 0 if report['status']=='observed_requires_root_review'and report.get('normal_close_verified')and report.get('source_hashes_stable')and report.get('within_root_budget')else 1
if __name__=='__main__':raise SystemExit(main())
