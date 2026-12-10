"""Root explicit learned7 allocation and one self cast; import performs no game action."""
from copy import deepcopy
from functools import partial
from pathlib import Path
import datetime as dt,hashlib,importlib.util,json,subprocess,sys,uuid
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
old=module('t1433_existing_owned_learning','var/t1422_learning.py')
from live_owned_session import OwnedSession,source_hashes,require,stable_assets
from pet_summon_session import strict_equal
from storage_pet import matches_transfer_record
import test_self_effect_family_live as flow
SELF='var/t1433_single7.py';ENVELOPE=old.ENVELOPE;META=old.META
DEPLOY=old.DEPLOY;RUNTIME=ROOT/'var/t1433-runtime01.json';LEASE=ROOT/'var/t1433-lease01-active.json';OUT=ROOT/'var/t1433-single7-01'
PINS=ROOT/'var/t1433-pins.json';OFFLINE_REFERENCE=ROOT/'var/t1433-offline-reference.json'
LEASE_PURPOSE='T1433 learned7 allocate5SP then one self7lv1; no learning'
BUDGET=dict(max_seconds=180,max_moves=0,max_allocate=1,max_cast=1,max_gp=0,max_sp=5,max_resync=1)
CAPS={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/skills/allocate':1,'/api/skill/self-effect':1,'/api/resync':1}
m=old.m;m.CHARACTER_PROFILE='slot2-single7-first-allocation-cast'
sha,read,put,attest=old.sha,old.read,old.put,old.attest
# Existing authentication/state/cleanup implementation is reused, with this finite scope.
old.SELF=SELF;old.RUNTIME=RUNTIME;old.LEASE=LEASE;old.CAPS=CAPS

def sources():
 from single7_assets import EXTRA as ASSET_EXTRA
 from counter_learning_assets import EXTRA as COUNTER_EXTRA
 from dye807_assets import EXTRA as DYE_EXTRA
 extra=tuple(str(p.relative_to(ROOT)) for p in (ROOT/'tests/browser').glob('*.py'))+(SELF,'var/t1422_learning.py',ENVELOPE,META,old.loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER,str(PINS.relative_to(ROOT)),str(OFFLINE_REFERENCE.relative_to(ROOT)),*flow.SINGLE7_EXTRA,*ASSET_EXTRA,*COUNTER_EXTRA,*DYE_EXTRA,'tests/unit/test_single7_assets.py',*read(PINS))
 return extra,source_hashes(extra)

def prior_reference():
 pins=read(PINS)
 required={'var/t1422-learning01/report.json','var/t1422-learning01/packets.ndjson','var/t1427/audit.json','var/t1428-selected-save01.json','var/t1428-selected-save01-lease.json'}
 require(required<=set(pins) and all(sha(ROOT/p)==h for p,h in pins.items()),'Frozen complete actual learned7 evidence changed')
 r=read(ROOT/'var/t1422-learning01/report.json');a=read(ROOT/'var/t1427/audit.json');save=read(ROOT/'var/t1428-selected-save01.json');released=read(ROOT/'var/t1428-selected-save01-lease.json')
 require(r['status']=='passed' and r['normal_close_verified'] is True and r['source_hashes_stable'] is True and not r['errors'] and a['status']=='independent_single7_actual_verified' and a['report_sha256']==sha(ROOT/'var/t1422-learning01/report.json'),'Actual7 learning independently reviewed')
 require(a['raw_sha256']==r['raw_sha256']==sha(ROOT/'var/t1422-learning01/packets.ndjson'),'Actual7 raw independent binding')
 require(save['complete'] is True and save['console_logged_out'] is True and save['offline_unchanged'] is True and released['status']=='released' and released['result_sha256']==sha(ROOT/'var/t1428-selected-save01.json'),'Selected full skills/GP/SP saved and released')
 rows=[q['state']for q in r['steps']if q['step']=='recovered'];require(len(rows)==1,'Unique complete7 predecessor')
 before=rows[0];require([q for q in before['world']['skills']if q['skill']==7]==[dict(skill=7,level=0,allocated_sp=0)] and before['world']['skill_points']==8,'Learned7 zero-level preimage')
 return r,before

def predecessor_offline(s):
 prior_reference();ref=read(OFFLINE_REFERENCE)
 require(ref['owner']=='root' and ref['status']=='reviewed_released_offline' and ref['game_character_next']=='1707120702','Explicit latest root offline reference')
 require(all(sha(ROOT/p)==h for p,h in ref['source_sha256'].items()),'Latest offline evidence changed')
 require(all(strict_equal(s[k],ref['state'][k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')),'Latest offline changed')
 require(s['phase']=='offline' and s['world']is None and not s['connected'] and s['pending']is None and s['transport']['zone_connections']==0 and s['transport']['last_close']['complete']is True,'Complete released offline only')
 return s

def prior_fresh(s):
 _,before=prior_reference()
 require(s['world']['map']==before['world']['map']=='057' and s['world']['player']['name']=='1707120702','Exact owned slot2 map')
 require(strict_equal(stable_assets(before['world']),stable_assets(s['world'])) and strict_equal(before['world']['synthesis_techniques'],s['world']['synthesis_techniques']),'Full learned7 current assets changed')
 require(set(before['world']['pets'])==set(s['world']['pets']),'Six pocket roster changed')
 for key,pet in before['world']['pets'].items():require(matches_transfer_record(pet['record_hex'],s['world']['pets'][key]['record_hex']),'Full pocket raw changed')
 require(strict_equal(s['world']['player']['stats'],before['world']['player']['stats']) and strict_equal(s['world']['player']['budget'],before['world']['player']['budget']) and strict_equal(s['world']['player']['cell'],before['latest'][0]['target']),'Owner stats/budget/location changed')
 return dict(prior_report_sha256=sha(ROOT/'var/t1422-learning01/report.json'),prior_epoch=before['epoch'],fresh_epoch=s['epoch'],scope='complete learned7 preimage after selected save')

def build_session(runtime,lease):
 from single7_assets import SingleSevenAssets,allocation_proof,cast_proof
 Parent=old.build_session(runtime,lease);AuthBase=Parent.__bases__[0]
 class SingleSevenOwned(Parent):
  def __init__(self,*a,**kw):
   super().__init__(*a,**kw);self.allocate_before=None;self.cast_before=None;self.allocation_receipt=None;self.cast_receipt=None
  def snapshot(self,label,state=None):
   s=self.state()if state is None else state
   if label=='fresh_entry':
    AuthBase.snapshot(self,label+'_candidate_unvalidated',s)
    require(self.assets is None,'One complete fresh entry');AuthBase.npc300_boundary(self,'fresh',None,s);self.anchor(s)
    self.report['prior_slot2_mapping']=prior_fresh(s);self.assets=SingleSevenAssets(s,self.rows());self.asset_gate(s,label)
   elif label in ('single7_allocation_result','single7_cast_result'):
    AuthBase.snapshot(self,label+'_candidate_unvalidated',s)
    self.exact(s);allocate=label=='single7_allocation_result';path='/api/skills/allocate'if allocate else'/api/skill/self-effect'
    before=self.allocate_before if allocate else self.cast_before;requests=[q['body']for q in self.report['requests']if q['path']==path]
    require(before is not None and len(requests)==1,'Unique root dispatched business preimage')
    proof=(allocation_proof if allocate else cast_proof)(before,s,requests[0],self.rows())
    if allocate:
     require(self.allocation_receipt is None,'No duplicate allocation receipt');self.allocation_receipt=deepcopy(proof);self.assets.allocation=deepcopy(proof)
    else:
     require(self.allocation_receipt is not None and self.cast_receipt is None,'Cast follows sole confirmed allocation');self.cast_receipt=deepcopy(proof);self.assets.cast=deepcopy(proof)
    self.report['root_'+('allocation'if allocate else'cast')+'_receipt']=deepcopy(proof);self.asset_gate(s,label)
   elif label=='recovered':
    AuthBase.snapshot(self,label+'_candidate_unvalidated',s)
    require(self.cast_receipt is not None and self.recovery is not None,'Only completed cast recovery')
    AuthBase.npc300_boundary(self,'post_resync',self.recovery['before'],s);self.anchor(s);self.asset_gate(s,label)
   return AuthBase.snapshot(self,label,s)
  def prewrite(self,path,body,s,*,dispatch=False):
   count=lambda p:sum(q['path']==p for q in self.report['requests'])
   require(path in CAPS and count(path)<CAPS[path] and not count('/api/logout') and not count('/api/characters/cancel'),'Finite no-replay scope')
   require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(LEASE)==runtime['active_lease_sha256'],'Frozen wrapper/lease')
   if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):
    if path in ('/api/login','/api/characters/select'):require(sources()[1]==runtime['driver_source_sha256'],'Source drift before login/select')
    return AuthBase.prewrite(self,path,body,s,dispatch=dispatch)
   require(not self.cleanup_only and self.recovery is None and not self.report['errors'] and dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']) and sources()[1]==runtime['driver_source_sha256'],'Expired/uncertain/source drift permits cleanup only')
   self.exact(s);require(s['world']['map']=='057','No map change');self.asset_gate(s,('dispatch_'if dispatch else'arm_')+path)
   clean={k:v for k,v in body.items()if k!='request_id'}
   if path in ('/api/skills/allocate','/api/skill/self-effect'):
    require(set(body)==set(clean)|({'request_id'}if dispatch else set()),'Exact UUID envelope')
    if dispatch:require(type(body['request_id'])is str and str(uuid.UUID(body['request_id']))==body['request_id'],'Canonical UI UUID')
   if path=='/api/skills/allocate':
    require(self.allocation_receipt is None and not count('/api/skill/self-effect') and strict_equal(clean,flow.single7_allocation_intent(s)) and s['world']['skill_points']==8,'Unique7 fiveSP allocation from actual fresh')
    if dispatch:self.allocate_before=deepcopy(s)
   elif path=='/api/skill/self-effect':
    require(self.allocation_receipt is not None and self.cast_receipt is None and [q for q in s['world']['skills']if q['skill']==7]==[dict(skill=7,level=1,allocated_sp=5)] and s['world']['skill_points']==3,'Confirmed allocation before sole cast')
    mp=s['world']['player']['stats'][11];require(type(mp)is int and mp>=10 and strict_equal(clean,dict(epoch=s['epoch'],expected=dict(skill=7,level=1,mp=mp))),'Current exact self7lv1 MP envelope')
    effects=s['world']['skill_effects'];require(effects['complete']is True and effects['effects']==[],'No existing effect override')
    if dispatch:self.cast_before=deepcopy(s)
   elif path=='/api/resync':
    require(self.cast_receipt is not None and self.report.get('single7_server_effect_end_verified')is True and body=={'epoch':s['epoch']} and not self.resync_stages and s['world']['skill_effects']['effects']==[] and 5 in s['world']['skill_effects']['known_absent'],'One recovery after real server45 end')
    if dispatch:
     self.resync_stages.add('post_resync');self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
  def guard(self,route):
   if route.request.method!='POST':return AuthBase.guard(self,route)
   before=(deepcopy(self.allocate_before),deepcopy(self.cast_before));continued=False
   class Dispatch:
    request=route.request
    def continue_(proxy,*a,**kw):
     nonlocal continued
     continued=True;return route.continue_(*a,**kw)
    def abort(proxy,*a,**kw):return route.abort(*a,**kw)
   try:return AuthBase.guard(self,Dispatch())
   finally:
    if not continued:self.allocate_before,self.cast_before=before
 return SingleSevenOwned

def main():
 require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode')
 extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 m.metadata=partial(module('t1433_metadata',META).metadata,max_bytes=16*1024*1024)
 if sys.argv[1:] == ['--prepare']:
  require(not any(p.exists() for p in (OUT,RUNTIME,LEASE)),'Fresh root execution only')
  prior_reference()
  r=read(DEPLOY);s=attest(r);predecessor_offline(s);now=dt.datetime.now(dt.timezone.utc)
  require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Loaded product changed')
  r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
  put(RUNTIME,r);put(LEASE,dict(owner='root',status='active',slot=2,character=m.CHARACTER,phase='single7',purpose=LEASE_PURPOSE,script_sha256=sha(ROOT/ENVELOPE),wrapper_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),source_commit=head,gateway_pid=r['gateway_pid'],issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=180)).isoformat(),**BUDGET,before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],expected_end='Complete owned normal close with full actual evidence, no replay'))
  print(json.dumps(dict(status='prepared',offline_epoch=s['epoch'],game_POSTs=0)));return 0
 r,lease=read(RUNTIME),read(LEASE);now=dt.datetime.now(dt.timezone.utc)
 require(not OUT.exists() and lease['owner']=='root' and lease['status']=='active' and type(lease['slot']) is int and lease['slot']==2 and lease['character']==m.CHARACTER and lease['phase']=='single7' and lease['purpose']==LEASE_PURPOSE,'Exact unused ownership')
 require(lease['source_commit']==r['execution_source_commit']==head and lease['wrapper_sha256']==sha(ROOT/SELF) and lease['script_sha256']==sha(ROOT/ENVELOPE) and lease['runtime_sha256']==sha(RUNTIME) and r['deployment_sha256']==sha(DEPLOY) and r['driver_source_sha256']==source,'Frozen code/runtime')
 require(all(type(lease[k]) is int and lease[k]==v for k,v in BUDGET.items()) and type(lease['gateway_pid']) is int and lease['gateway_pid']==r['gateway_pid'],'Exact root budget and process')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==r['attested_at_utc'] and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0) and 0<=(now-issued).total_seconds()<120 and now<expires and (expires-issued).total_seconds()==180,'Fresh finite lease')
 prior_reference()
 s=attest(r);predecessor_offline(s);require(all(s[k]==r['offline_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport')) and type(lease['before_offline_epoch']) is int and lease['before_offline_epoch']==s['epoch'] and strict_equal(lease['before_last_close'],s['transport']['last_close']),'Fresh offline changed')
 raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);OUT.mkdir()
 report=dict(tool='T1433',status='running',actual_game_server=True,synthetic_events=False,raw_offset=offset,source_commit=head,gateway_pid_attested=r['gateway_pid'],ended_offline=False,normal_close_verified=False,observed_start_utc=now.isoformat(),limits=['Only allocate5SP to learned7 and one self7lv1 cast','Actual45 end and completed recovery; no combat benefit/Windows claim'])
 from playwright.sync_api import sync_playwright
 r['active_lease_sha256']=sha(LEASE)
 Session=build_session(r,lease)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);report['browser']=browser.version
  x=None
  try:
   x=Session(browser.new_page(viewport={'width':1440,'height':1050}),OUT,report,extra_sources=extra)
   flow.run_single7(x,raw)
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
