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
legacy=module('t1377_existing_envelope','var/t1360_counter_learning.py');m=legacy.m
import test_dye_item_live as flow
SELF='var/t1377_dye807_root.py';ENVELOPE=legacy.ENVELOPE;META=legacy.META
DEPLOY=ROOT/'var/t1377-deployment01.json';RUNTIME=ROOT/'var/t1377-runtime01.json';LEASE=ROOT/'var/t1377-lease01-active.json';OUT=ROOT/'var/t1377-dye807-actual01'
PURPOSE='T1377 reviewed ordinary807 purchase and different color; own loopback only'
LEASE_PURPOSE='T1377 slot2 one ordinary807 buy then different23017; no other economics'
BUDGET=dict(max_seconds=600,max_moves=24,max_purchase=1,max_dye=1,max_gp=500,max_resync=1)
CAPS={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/move':24,'/api/npc/open':1,'/api/npc/select':1,'/api/shop/open':1,'/api/shop/buy':1,'/api/shop/close':1,'/api/inventory/use-dye':1,'/api/resync':1}
PRIOR='var/t1360-learning01/report.json'
PRIOR_PINS={'var/t1360-learning01/report.json': '61c5a04b3dfb393eb79e18e32d2eca5d61571e8e996b32d71e43321c69427baa', 'var/t1360-learning01/packets.ndjson': '34c356a23fb382d145258442866bcda0b9c6f28b64d698512f7cfe2c56d81762', 'var/t1360-learning01/root-audit.json': 'bea1af464e7643820b441a760d9ca0d64db2b50ae1649666a46f43412a9c0638', 'var/t1360-lease01.json': '5e9c9de098b947e26ea7e1b989d15d53d7048a8a79610dbfeca898a91f27cbe3', 'var/t1362/audit.json': 'dc0cbbdc36925759dce94e0c583681e8bcc38937f7f5760300fc080b6e1d9642', 'var/t1364-selected-save01.json': 'e80126f79e18646752ffa19959f240ef6bf8391345cd891c113fd193867c0d2c', 'var/t1364-selected-save01-lease.json': '5dcf5167dcb65d9f60ff8eaf23e44cadb4375172ce8c9daee5ff366a52f93c81', 'var/t1372-current-configuration01.json': 'ad32a59315a4d5cead59908c4e3533bd34b0fc03560627277ec12732b0aa1c2f', 'var/t1372-current-configuration01-lease.json': '2b730252c2773c84f10a386910b3346c3731d1d1cba03cd233d11af89473f5d0'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,r):require(not p.exists(),'Exclusive output exists');p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
def same(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def sources():
 from dye807_assets import EXTRA
 extra=tuple(str(p.relative_to(ROOT)) for p in (ROOT/'tests/browser').glob('*.py'))+(SELF,'var/t1360_counter_learning.py',ENVELOPE,META,legacy.loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER,'docs/tasks/T1371-dye807-shared-contract.md','docs/tasks/T1377-dye807-root-flow.md',*flow.EXTRA807,*EXTRA,*PRIOR_PINS)
 return extra,source_hashes(extra)
def attest(r):return legacy.loading.local(r,expected_purpose=PURPOSE)
def prior_fresh(s):
 require(PRIOR_PINS and all(sha(ROOT/p)==h for p,h in PRIOR_PINS.items()),'Frozen reviewed predecessor required')
 r=read(ROOT/PRIOR);lease=read(ROOT/'var/t1360-lease01.json');save=read(ROOT/'var/t1364-selected-save01.json');savelease=read(ROOT/'var/t1364-selected-save01-lease.json')
 require(r['status']=='passed' and r['normal_close_verified'] is True and r['source_hashes_stable'] is True and lease['status']=='released' and lease['report_sha256']==sha(ROOT/PRIOR),'Prior actual/release mismatch')
 require(save['complete'] is True and save['console_logged_out'] is True and savelease['status']=='released' and savelease['result_sha256']==sha(ROOT/'var/t1364-selected-save01.json'),'Selected save/release mismatch')
 rows=[q['state'] for q in r['steps'] if q['step']=='recovered'];require(len(rows)==1,'One prior complete recovered state')
 before=rows[0];require(same(stable_assets(before['world']),stable_assets(s['world'])) and same(before['world']['synthesis_techniques'],s['world']['synthesis_techniques']),'Fresh full decoded assets changed')
 require(s['world']['map']=='057' and same(s['world']['player']['cell'],before['world']['player']['cell']) and same(s['world']['player']['stats'],before['world']['player']['stats']) and same(s['world']['player']['budget'],before['world']['player']['budget']),'Fresh position/full stats/budget differs')
 require(set(before['world']['pets'])==set(s['world']['pets']),'Fresh full pet roster differs')
 for key,p in before['world']['pets'].items():require(matches_transfer_record(p['record_hex'],s['world']['pets'][key]['record_hex']),'Fresh pet raw changed outside entry fields')
 return dict(prior_report_sha256=sha(ROOT/PRIOR),prior_epoch=before['epoch'],fresh_epoch=s['epoch'],selected_save_sha256=sha(ROOT/'var/t1364-selected-save01.json'))
def build_session(runtime,lease):
 from dye807_assets import Dye807Assets,purchase_proof,dye_proof
 from shop_purchase import purchase_quote
 from shop_purchase_profile import ordinary_purchase_profile
 legacy.LEASE=LEASE;legacy.RUNTIME=RUNTIME;legacy.SELF=SELF
 m.CHARACTER_PROFILE='slot2-dye807';lease_sha=sha(LEASE);Base=legacy.build_session(runtime,lease)
 class DyeOwned(Base):
  def __init__(self,*args,**kwargs):
   super().__init__(*args,**kwargs);self.purchase_before=None;self.dye_before=None;self.transfer_before=None;self.transfer_done=False
   self.report.update(root_scope=LEASE_PURPOSE,root_script_sha256=sha(ROOT/SELF))
  def asset_gate(self,s,label):
   require(self.assets is not None,'Fresh rooted807 asset baseline required')
   for path,name,before,prove,op in [('/api/shop/buy','purchase',self.purchase_before,purchase_proof,s['world'].get('shop_operation')),('/api/inventory/use-dye','dye',self.dye_before,dye_proof,s['world'].get('inventory_operation'))]:
    requests=[q['body'] for q in self.report['requests'] if q['path']==path]
    if before is not None and getattr(self.assets,name) is None and op and op.get('status')=='confirmed' and not op.get('prior_session'):
     require(len(requests)==1 and op.get('request_id')==requests[0]['request_id'],'Unique actual result binding required')
     proof=prove(before,s,requests[0],self.rows());setattr(self.assets,name,deepcopy(proof));self.report['root_'+name+'_proof']=deepcopy(proof)
   proof=self.assets.observe(s,self.rows(),requests=self.report['requests']);self.report.setdefault('root_asset_checks',[]).append(dict(stage=label,proof=proof));self.save()
  def dye807_boundary(self,stage,before,after):
   self.report.setdefault('dye807_boundary_states',[]).append(dict(stage=stage,before=deepcopy(before),after=deepcopy(after),request_count=len(self.report['requests'])))
   self.save()
   if stage=='fresh':
    require(self.assets is None,'One initial807 baseline');self.npc300_boundary('fresh',None,after);self.anchor(after)
    self.report['prior_slot2_mapping']=prior_fresh(after);self.assets=Dye807Assets(after,self.rows())
   elif stage=='transfer_before':
    self.exact(before);self.exact(after);require(not self.transfer_done and self.transfer_before is None and after['world']['map']=='057','One current283 transfer')
   elif stage=='transferred':
    require(self.transfer_before is not None and not self.transfer_done and before['epoch']==self.transfer_before['epoch'],'Dispatched283 source required')
    self.transition(self.transfer_before,after);self.transfer_done=True;self.anchor(after)
   elif stage=='resync_before':
    self.npc300_boundary('post_resync_before',before,after);require(self.assets.dye is not None,'Only fully confirmed807 recovery')
   elif stage=='recovered':
    self.npc300_boundary('post_resync',before,after);self.anchor(after)
   else:raise AssertionError('Unknown807 root boundary')
   self.exact(after);self.asset_gate(after,stage);return True
  def snapshot(self,label,state=None):
   s=self.state() if state is None else state
   if self.assets is not None and self.context and s['ready'] and s['epoch']==self.context['epoch'] and self.recovery is None:
    self.exact(s);self.asset_gate(s,label)
   return OwnedSession.snapshot(self,label,s)
  def prewrite(self,path,body,s,*,dispatch=False):
   count=lambda p:sum(q['path']==p for q in self.report['requests'])
   require(path in CAPS and count(path)<CAPS[path] and not count('/api/logout') and not count('/api/characters/cancel'),'Finite807 scope or repeated close')
   require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(LEASE)==lease_sha,'Frozen root wrapper or lease changed')
   if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):
    return super().prewrite(path,body,s,dispatch=dispatch)
   require(not self.cleanup_only and self.recovery is None and not self.report['errors'] and dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']),'Expired or uncertain807 scope permits cleanup only')
   self.exact(s);self.asset_gate(s,('dispatch_' if dispatch else 'arm_')+path)
   require(s['world']['map'] in ('057','111'),'Only reviewed two-map807 route')
   clean={k:v for k,v in body.items() if k!='request_id'}
   if path in ('/api/npc/open','/api/npc/select','/api/shop/open','/api/shop/buy','/api/inventory/use-dye'):
    require(set(body)==set(clean)|({'request_id'} if dispatch else set()),'Exact UI UUID envelope')
    if dispatch:require(type(body['request_id']) is str and str(uuid.UUID(body['request_id']))==body['request_id'],'Canonical UI UUID')
   if path=='/api/move':
    require(not count('/api/shop/open') and self.assets.purchase is None and set(body)=={'epoch','actors'} and type(body['epoch']) is int and body['epoch']==s['epoch'] and type(body['actors']) is list and len(body['actors'])==1,'Only pre-shop ordinary owner approach')
    require(not count('/api/npc/open') if s['world']['map']=='057' else self.transfer_done,'Move only before283 or after proved111')
    a=body['actors'][0];require(set(a)=={'slot','generation','target'} and type(a['slot']) is int and a['slot']==0 and type(a['generation']) is int and a['generation']==s['latest'][0]['generation'] and type(a['target']) is list and len(a['target'])==2 and all(type(v)is int and 0<=v<=255 for v in a['target']),'Exact current owner move')
    require(sum(q['path']=='/api/move' and q['body']['epoch']==s['epoch'] for q in self.report['requests'])<12,'Twelve segments per ordinary approach')
    if dispatch:self.last_move=deepcopy(body);self.last_move_before=deepcopy(s)
   elif path in ('/api/npc/open','/api/npc/select'):
    require(s['world']['map']=='057' and not self.transfer_done,'Only initial283 menu')
    n=npc(s,283,near=True);wanted=dict(epoch=s['epoch'],npc_key=n['key'],expected_resource=283)
    require(not s['npc_session']['pending'] and not s['npc_session']['uncertain'],'Current bounded283 interaction')
    if path.endswith('/select'):
     d=s['npc_session']['dialog'];require(count('/api/npc/open')==1 and d and d['resource']==283 and d['npc']==n['id'] and sum(o['id']==2 for o in d['options'])==1,'Current283 unique2')
     wanted.update(choice=2,revision=d['revision'])
    else:require(s['npc_session']['dialog'] is None,'No old dialog')
    require(strict_equal(clean,wanted),'Current283 intent differs')
    if dispatch and path.endswith('/select'):
     self.last_npc=deepcopy(body);self.last_npc_before=deepcopy(s);self.transfer_before=deepcopy(s);self.anchor_state=None
   elif path in ('/api/shop/open','/api/shop/buy'):
    require(self.transfer_done and s['world']['map']=='111' and self.assets.purchase is None,'Only current111 single807 purchase')
    n=npc(s,66,near=True);wanted=dict(epoch=s['epoch'],npc_key=n['key'],expected_resource=66)
    require(not s['shop_session']['pending'] and not s['shop_session']['uncertain'],'Current bounded66 shop')
    if path.endswith('/buy'):
     c=s['shop_session']['catalog'];require(c and c['resource']==66 and c['npc']==n['id'] and c['mode']==0 and type(c['tax_ratio']) is int and c['tax_ratio']==100 and count('/api/shop/open')==1,'Fresh66 full catalog')
     rows=[q for q in c['items'] if q['slot']==body.get('slot')];require(len(rows)==1 and rows[0]['kind']==2 and rows[0]['resource']==807,'One current807 catalog row')
     row=rows[0];profile=ordinary_purchase_profile(807);quote=purchase_quote(profile,1,row['base_price'],s['world']['player']['gold']);require(type(quote['total_price'])is int and 0<quote['total_price']<=500,'807 finite current quote')
     wanted.update(revision=c['revision'],slot=row['slot'],expected=dict(kind=2,resource=807,base_price=row['base_price'],tax_ratio=100,quantity=1,total=quote['total_price'],profile_id=profile['profile_id']))
    else:require(s['shop_session']['catalog'] is None,'One fresh shop open')
    require(strict_equal(clean,wanted),'Current shop intent differs')
    if dispatch and path.endswith('/buy'):self.purchase_before=deepcopy(s)
   elif path=='/api/shop/close':
    c=s['shop_session']['catalog'];require(self.assets.purchase is not None and c and c['resource']==66 and not s['shop_session']['pending'] and not s['shop_session']['uncertain'] and strict_equal(body,dict(epoch=s['epoch'],request_id=c['request_id'])),'Close own confirmed purchase catalog')
   elif path=='/api/inventory/use-dye':
    require(self.assets.purchase is not None and self.assets.dye is None and count('/api/shop/close')==1 and s['shop_session']['catalog'] is None,'Only acquired807 after normal shop close')
    op=self.assets.purchase['receipt'];slot=op['slot'];item=s['world']['inventory']['pocket'].get(str(slot))
    require(item and item['item']==807 and item['count']==1 and all(item[k]==0 for k in ('option','option_level','duration','synergy','synergy_level')) and s['world']['player']['color']==8569,'Exact new ordinary807 and different source color')
    require(strict_equal(clean,dict(epoch=s['epoch'],source_slot=slot,expected=item,expected_color=8569)),'Exact acquired source and color required')
    if dispatch:self.dye_before=deepcopy(s)
   elif path=='/api/resync':
    require(self.assets.dye is not None and self.transfer_done and not self.resync_stages and strict_equal(body,dict(epoch=s['epoch'])) and s['shop_session']['catalog'] is None,'One completed dye807 recovery')
    if dispatch:self.resync_stages.add('post_resync');self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
  def guard(self,route):
   if route.request.method!='POST':return super().guard(route)
   fields=('purchase_before','dye_before','transfer_before','anchor_state');previous={k:deepcopy(getattr(self,k)) for k in fields};continued=False
   class Dispatch:
    request=route.request
    def continue_(proxy,*args,**kwargs):
     nonlocal continued
     continued=True;return route.continue_(*args,**kwargs)
    def abort(proxy,*args,**kwargs):return route.abort(*args,**kwargs)
   try:return super().guard(Dispatch())
   finally:
    if not continued:
     for k,v in previous.items():setattr(self,k,v)
  def close(self):
   if self.owned and self.context and self.transfer_before is not None and not self.transfer_done and self.recovery is None:
    s=self.state()
    if s.get('ready') and s['epoch']==self.context['epoch']+1 and s['world']['map']=='111':self.transition(self.transfer_before,s);self.transfer_done=True;self.anchor(s)
   return super().close()
 return DyeOwned

def main():
 require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode')
 extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 m.metadata=partial(module('t1377_metadata',META).metadata,max_bytes=16*1024*1024)
 if sys.argv[1:] == ['--prepare']:
  require(not any(p.exists() for p in (OUT,RUNTIME,LEASE)),'Fresh root execution only')
  r=read(DEPLOY);s=attest(r);now=dt.datetime.now(dt.timezone.utc)
  require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Loaded product changed')
  r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
  put(RUNTIME,r);put(LEASE,dict(owner='root',status='active',slot=2,character=m.CHARACTER,phase='dye807',purpose=LEASE_PURPOSE,script_sha256=sha(ROOT/ENVELOPE),wrapper_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),source_commit=head,gateway_pid=r['gateway_pid'],issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),**BUDGET,before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],expected_end='Complete owned normal close with full actual evidence, no replay'))
  print(json.dumps(dict(status='prepared',offline_epoch=s['epoch'],game_POSTs=0)));return 0
 r,lease=read(RUNTIME),read(LEASE);now=dt.datetime.now(dt.timezone.utc)
 require(not OUT.exists() and lease['owner']=='root' and lease['status']=='active' and type(lease['slot']) is int and lease['slot']==2 and lease['character']==m.CHARACTER and lease['phase']=='dye807' and lease['purpose']==LEASE_PURPOSE,'Exact unused ownership')
 require(lease['source_commit']==r['execution_source_commit']==head and lease['wrapper_sha256']==sha(ROOT/SELF) and lease['script_sha256']==sha(ROOT/ENVELOPE) and lease['runtime_sha256']==sha(RUNTIME) and r['deployment_sha256']==sha(DEPLOY) and r['driver_source_sha256']==source,'Frozen code/runtime')
 require(all(type(lease[k]) is int and lease[k]==v for k,v in BUDGET.items()) and type(lease['gateway_pid']) is int and lease['gateway_pid']==r['gateway_pid'],'Exact root budget and process')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==r['attested_at_utc'] and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0) and 0<=(now-issued).total_seconds()<120 and now<expires and (expires-issued).total_seconds()==600,'Fresh finite lease')
 s=attest(r);require(all(s[k]==r['offline_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport')) and type(lease['before_offline_epoch']) is int and lease['before_offline_epoch']==s['epoch'] and strict_equal(lease['before_last_close'],s['transport']['last_close']),'Fresh offline changed')
 raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);OUT.mkdir()
 report=dict(tool='T1377',status='running',actual_game_server=True,synthetic_events=False,raw_offset=offset,source_commit=head,gateway_pid_attested=r['gateway_pid'],ended_offline=False,normal_close_verified=False,observed_start_utc=now.isoformat(),purchase_item=807,target_color=23017,limits=['Only ordinary807 quantity1 purchase and different23017 color; no other economics','Completed recovery only; no full persistence or Windows claim'])
 from playwright.sync_api import sync_playwright
 Session=build_session(r,lease)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);report['browser']=browser.version
  x=None
  try:
   x=Session(browser.new_page(viewport={'width':1440,'height':1050}),OUT,report,extra_sources=extra)
   x.page.goto(ORIGIN+'/',wait_until='domcontentloaded');x.page.wait_for_function('!!window.dyeItemUI')
   x.select_owned_character(2,'1707120702');x.wait(complete);flow.run807(x,raw)
   require(x.assets.purchase is not None and x.assets.dye is not None and len(x.resync_stages)==1 and x.recovery is None and not report['errors'],'Complete reviewed807 flow required')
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
