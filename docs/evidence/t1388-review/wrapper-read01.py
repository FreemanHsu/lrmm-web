"""Root finite807 envelope; reuse existing authentication, capture and cleanup."""
from pathlib import Path
from copy import deepcopy
from functools import partial
import datetime as dt
import hashlib,importlib.util,json,subprocess,sys,uuid
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
from live_owned_session import OwnedSession,source_hashes,require,ORIGIN,npc,stable_assets
from test_pet_heal_live import complete
from pet_summon_session import strict_equal
from storage_pet import matches_transfer_record
legacy=module('t1387_existing_envelope','var/t1360_counter_learning.py');m=legacy.m
import test_dye_item_live as flow
SELF='var/t1387_dye807_prepared.py';ENVELOPE=legacy.ENVELOPE;META=legacy.META
DEPLOY=ROOT/'var/t1377-deployment01.json';RUNTIME=ROOT/'var/t1387-runtime01.json';LEASE=ROOT/'var/t1387-lease01-active.json';OUT=ROOT/'var/t1387-dye807-prepared01'
PURPOSE='T1377 reviewed ordinary807 purchase and different color; own loopback only'
LEASE_PURPOSE='T1387 slot2 consume existing807 slot13 once; no acquisition or route'
BUDGET=dict(max_seconds=300,max_moves=0,max_purchase=0,max_dye=1,max_gp=0,max_resync=1)
CAPS={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/inventory/use-dye':1,'/api/resync':1}
PRIOR='var/t1377-dye807-actual01/report.json'
PRIOR_PINS={'var/t1377-dye807-actual01/report.json': 'abc0c97a08c9196bda44a638be6459b03f34d4ea001c9a4e4946fe57c70c3517', 'var/t1377-dye807-actual01/packets.ndjson': 'ee6fc18d53655eae7acfdb09eb373ebd12b91fb5ecd500c202724a4ea475dae4', 'var/t1377-dye807-actual01/root-failure-audit.json': 'e82b534228f0acaada872b5f22828d667f51ecabab08a3ff354bf7adc81ccd77', 'var/t1377-lease01.json': '86269df76b878b3bf66029bd250acb23c640e436e2acbf1b6f742ad76f36d227', 'var/t1384/evidence.json': '55ec17cd04e96b5611375cf83625025d9d0c40ce44fac5e057c7cb8a707581df'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,r):require(not p.exists(),'Exclusive output exists');p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
def same(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def sources():
 from dye807_assets import EXTRA
 extra=tuple(str(p.relative_to(ROOT)) for p in (ROOT/'tests/browser').glob('*.py'))+(SELF,'var/t1360_counter_learning.py',ENVELOPE,META,legacy.loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER,'docs/tasks/T1371-dye807-shared-contract.md','docs/tasks/T1377-dye807-root-flow.md','docs/tasks/T1385-dye807-prepared-contract.md','docs/tasks/T1387-dye807-prepared-root.md',*flow.EXTRA807,*EXTRA,*PRIOR_PINS)
 return extra,source_hashes(extra)
def attest(r):return legacy.loading.local(r,expected_purpose=PURPOSE)
def predecessor_offline(s):
 require(all(sha(ROOT/p)==h for p,h in PRIOR_PINS.items()),'Frozen predecessor pins changed')
 prior=read(ROOT/PRIOR);release=read(ROOT/'var/t1377-lease01.json')
 require(prior['normal_close_verified'] and release['status']=='released' and release['report_sha256']==sha(ROOT/PRIOR),'Released prior close required')
 require(all(s[k]==prior['terminal_state'][k] for k in ('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Current offline no longer matches reviewed failed attempt')
 require(s['epoch']==854 and s['transport']['last_close']==dict(epoch=852,complete=True,roles=['login','manager','zone']),'Exact854/close852 required')

def prior_fresh(s):
 from gameplay import inventory_delta
 from shop import gold_update
 from shop_purchase import OrdinaryPurchase
 from shop_purchase_profile import ordinary_purchase_profile
 require(all(sha(ROOT/p)==h for p,h in PRIOR_PINS.items()),'Frozen failed actual and independent review required')
 r=read(ROOT/PRIOR);release=read(ROOT/'var/t1377-lease01.json');audit=read(ROOT/'var/t1377-dye807-actual01/root-failure-audit.json')
 require(r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Exactly one transaction write required') and r['normal_close_verified'] and r['source_hashes_stable'] and not r['errors'],'Exact preserved failure required')
 require(release['status']=='released' and release['report_sha256']==sha(ROOT/PRIOR) and release['no_repurchase'] is True and audit['report_sha256']==sha(ROOT/PRIOR),'Failed attempt must be released without replay')
 old=[v['state'] for v in r['steps'] if v['step']=='dye807_before_buy'];require(len(old)==1,'One complete actual purchase before state');before=old[0]
 buys=[q for q in r['requests'] if q['path']=='/api/shop/buy'];require(len(buys)==1 and buys[0]['http_status']==200 and buys[0]['body']['expected']['total']==100,'One prior actual100 purchase')
 require(not any(q['path'] in ('/api/inventory/use-dye','/api/resync') for q in r['requests']),'No prior dye/recovery can be replayed')
 rows=[json.loads(x) for x in (ROOT/'var/t1377-dye807-actual01/packets.ndjson').read_text().splitlines()]
 tail=[q for q in rows if q['received_ms']>before['bridge_ms']];require([q['data'] for q in tail]==['850d01270301000000000000000000','be84ce7900'] and all(q['epoch']==before['epoch'] for q in tail),'Exact last original85/BE only')
 slot,item=inventory_delta(bytes.fromhex(tail[0]['data']));gold=gold_update(bytes.fromhex(tail[1]['data']));require(slot==13 and gold==7982724,'Frozen actual acquired slot/gold')
 pocket=deepcopy(before['world']['inventory']['pocket']);require('13'not in pocket,'Original source was first empty');pocket['13']=item
 model=OrdinaryPurchase(buys[0]['body']['request_id'],before['world']['inventory']['pocket'],before['world']['player']['gold'],0,profile=ordinary_purchase_profile(807),quantity=1,unit_price=100)
 model.observe_inventory(pocket,13,1);model.observe_gold(gold,2);require(model.public()['status']=='confirmed','Actual raw model mapping required')
 expected=stable_assets(before['world']);expected['inventory']['pocket']=pocket;expected['player']['gold']=gold
 require(same(expected,stable_assets(s['world'])) and same(before['world']['synthesis_techniques'],s['world']['synthesis_techniques']),'Fresh protected assets differ from actual preimage plus85/BE')
 require(s['world']['map']=='111' and same(s['world']['player']['cell'],before['latest'][0]['target']) and same(s['world']['player']['stats'],before['world']['player']['stats']) and same(s['world']['player']['budget'],before['world']['player']['budget']),'Fresh saved position/full stats/budget changed')
 require(set(before['world']['pets'])==set(s['world']['pets']),'Fresh full pet roster differs')
 for key,p in before['world']['pets'].items():require(matches_transfer_record(p['record_hex'],s['world']['pets'][key]['record_hex']),'Fresh pet original record changed')
 return dict(prior_failed_report_sha256=sha(ROOT/PRIOR),prior_raw_sha256=sha(ROOT/'var/t1377-dye807-actual01/packets.ndjson'),source_slot=13,gold=gold,fresh_epoch=s['epoch'],original_failure_preserved=True,raw_derived_purchase_mapping_not_archived_public_after=True)

def build_session(runtime,lease):
 from dye807_assets import Dye807Assets,dye_proof
 legacy.LEASE=LEASE;legacy.RUNTIME=RUNTIME;legacy.SELF=SELF
 m.CHARACTER_PROFILE='slot2-dye807-prepared';lease_sha=sha(LEASE);Base=legacy.build_session(runtime,lease)
 class DyeOwned(Base):
  def __init__(self,*args,**kwargs):
   super().__init__(*args,**kwargs);self.dye_before=None
   self.report.update(root_scope=LEASE_PURPOSE,root_script_sha256=sha(ROOT/SELF))
  def asset_gate(self,s,label):
   require(self.assets is not None,'Fresh rooted prepared807 baseline required')
   op=s['world'].get('inventory_operation');requests=[q['body'] for q in self.report['requests'] if q['path']=='/api/inventory/use-dye']
   if self.dye_before is not None and self.assets.dye is None and op and op.get('status')=='confirmed' and not op.get('prior_session'):
    require(len(requests)==1 and op.get('request_id')==requests[0]['request_id'],'One current dye result')
    proof=dye_proof(self.dye_before,s,requests[0],self.rows());self.assets.dye=deepcopy(proof);self.report['root_dye_proof']=deepcopy(proof)
   proof=self.assets.observe(s,self.rows(),requests=self.report['requests']);self.report.setdefault('root_asset_checks',[]).append(dict(stage=label,proof=proof));self.save()
  def dye807_boundary(self,stage,before,after):
   self.report.setdefault('dye807_boundary_states',[]).append(dict(stage=stage,before=deepcopy(before),after=deepcopy(after),request_count=len(self.report['requests'])))
   self.save()
   if stage=='fresh':
    require(self.assets is None,'One initial prepared807 baseline');self.npc300_boundary('fresh',None,after);self.anchor(after)
    self.report['prior_slot2_mapping']=prior_fresh(after);self.assets=Dye807Assets(after,self.rows(),prepared=True)
   elif stage=='resync_before':
    self.npc300_boundary('post_resync_before',before,after);require(self.assets.dye is not None,'Only fully confirmed807 recovery')
   elif stage=='recovered':self.npc300_boundary('post_resync',before,after);self.anchor(after)
   else:raise AssertionError('Prepared807 forbids transfer or other boundary')
   self.exact(after);self.asset_gate(after,stage);return True
  def snapshot(self,label,state=None):
   s=self.state() if state is None else state
   # Preserve actual candidates even when subsequent proof fails; not accepted evidence by itself.
   OwnedSession.snapshot(self,label,s)
   if self.assets is not None and self.context and s['ready'] and s['epoch']==self.context['epoch'] and self.recovery is None:
    self.exact(s);self.asset_gate(s,label)
   return s
  def prewrite(self,path,body,s,*,dispatch=False):
   count=lambda p:sum(q['path']==p for q in self.report['requests'])
   require(path in CAPS and count(path)<CAPS[path] and not count('/api/logout') and not count('/api/characters/cancel'),'Prepared807 forbids acquisition/route/extra actions')
   require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(LEASE)==lease_sha,'Frozen root wrapper or lease changed')
   if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):return super().prewrite(path,body,s,dispatch=dispatch)
   require(not self.cleanup_only and self.recovery is None and not self.report['errors'] and dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']),'Expired or uncertain prepared scope permits cleanup only')
   self.exact(s);self.asset_gate(s,('dispatch_' if dispatch else 'arm_')+path)
   require(s['world']['map']=='111' and s['shop_session']['catalog'] is None and not s['shop_session']['pending'] and not s['shop_session']['uncertain'],'Only fresh111 no shop')
   if path=='/api/inventory/use-dye':
    require(self.assets.purchase is None and self.assets.dye is None,'Existing source only, one dye')
    clean={k:v for k,v in body.items() if k!='request_id'}
    require(set(body)==set(clean)|({'request_id'} if dispatch else set()),'Exact UI UUID envelope')
    if dispatch:require(type(body['request_id']) is str and str(uuid.UUID(body['request_id']))==body['request_id'],'Canonical UI UUID')
    item=s['world']['inventory']['pocket'].get('13')
    require(same(item,dict(slot=13,item=807,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)) and s['world']['player']['color']==8569 and s['world']['player']['gold']==7982724,'Exact acquired source/color/gold')
    require(strict_equal(clean,dict(epoch=s['epoch'],source_slot=13,expected=item,expected_color=8569)),'Exact existing807 intent')
    if dispatch:self.dye_before=deepcopy(s)
   elif path=='/api/resync':
    require(self.assets.dye is not None and not self.resync_stages and strict_equal(body,dict(epoch=s['epoch'])),'One completed dye807 recovery')
    if dispatch:self.resync_stages.add('post_resync');self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
  def guard(self,route):
   if route.request.method!='POST':return super().guard(route)
   previous=deepcopy(self.dye_before);continued=False
   class Dispatch:
    request=route.request
    def continue_(proxy,*args,**kwargs):
     nonlocal continued
     continued=True;return route.continue_(*args,**kwargs)
    def abort(proxy,*args,**kwargs):return route.abort(*args,**kwargs)
   try:return super().guard(Dispatch())
   finally:
    if not continued:self.dye_before=previous
 return DyeOwned

def main():
 require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode')
 extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 m.metadata=partial(module('t1387_metadata',META).metadata,max_bytes=16*1024*1024)
 if sys.argv[1:] == ['--prepare']:
  require(not any(p.exists() for p in (OUT,RUNTIME,LEASE)),'Fresh root execution only')
  r=read(DEPLOY);s=attest(r);predecessor_offline(s);now=dt.datetime.now(dt.timezone.utc)
  require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Loaded product changed')
  r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
  put(RUNTIME,r);put(LEASE,dict(owner='root',status='active',slot=2,character=m.CHARACTER,phase='dye807-prepared',purpose=LEASE_PURPOSE,script_sha256=sha(ROOT/ENVELOPE),wrapper_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),source_commit=head,gateway_pid=r['gateway_pid'],issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=300)).isoformat(),**BUDGET,before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],expected_end='Complete owned normal close with full actual evidence, no replay'))
  print(json.dumps(dict(status='prepared',offline_epoch=s['epoch'],game_POSTs=0)));return 0
 r,lease=read(RUNTIME),read(LEASE);now=dt.datetime.now(dt.timezone.utc)
 require(not OUT.exists() and lease['owner']=='root' and lease['status']=='active' and type(lease['slot']) is int and lease['slot']==2 and lease['character']==m.CHARACTER and lease['phase']=='dye807-prepared' and lease['purpose']==LEASE_PURPOSE,'Exact unused ownership')
 require(lease['source_commit']==r['execution_source_commit']==head and lease['wrapper_sha256']==sha(ROOT/SELF) and lease['script_sha256']==sha(ROOT/ENVELOPE) and lease['runtime_sha256']==sha(RUNTIME) and r['deployment_sha256']==sha(DEPLOY) and r['driver_source_sha256']==source,'Frozen code/runtime')
 require(all(type(lease[k]) is int and lease[k]==v for k,v in BUDGET.items()) and type(lease['gateway_pid']) is int and lease['gateway_pid']==r['gateway_pid'],'Exact root budget and process')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==r['attested_at_utc'] and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0) and 0<=(now-issued).total_seconds()<120 and now<expires and (expires-issued).total_seconds()==300,'Fresh finite lease')
 s=attest(r);predecessor_offline(s);require(all(s[k]==r['offline_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport')) and type(lease['before_offline_epoch']) is int and lease['before_offline_epoch']==s['epoch'] and strict_equal(lease['before_last_close'],s['transport']['last_close']),'Fresh offline changed')
 raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);OUT.mkdir()
 report=dict(tool='T1387',status='running',actual_game_server=True,synthetic_events=False,raw_offset=offset,source_commit=head,gateway_pid_attested=r['gateway_pid'],ended_offline=False,normal_close_verified=False,observed_start_utc=now.isoformat(),prepared_existing807=True,source_slot=13,target_color=23017,limits=['Existing slot13 ordinary807 consumed once; zero purchase/route/other economics','Completed recovery only; no full persistence or Windows claim'])
 from playwright.sync_api import sync_playwright
 Session=build_session(r,lease)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);report['browser']=browser.version
  x=None
  try:
   x=Session(browser.new_page(viewport={'width':1440,'height':1050}),OUT,report,extra_sources=extra)
   x.page.goto(ORIGIN+'/',wait_until='domcontentloaded');x.page.wait_for_function('!!window.dyeItemUI')
   x.select_owned_character(2,'1707120702');x.wait(complete);flow.run807_prepared(x,raw)
   require(x.assets.purchase is None and x.assets.dye is not None and len(x.resync_stages)==1 and x.recovery is None and not report['errors'],'Complete prepared807 flow required')
   x.snapshot('root_final807');report['status']='passed';x.save()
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
