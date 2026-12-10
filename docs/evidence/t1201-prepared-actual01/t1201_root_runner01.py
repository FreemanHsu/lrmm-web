"""T1201 root-owned finite acquisition or prepared877; no import action."""
from copy import deepcopy
from functools import partial
from pathlib import Path
from types import SimpleNamespace
import datetime as dt
import hashlib,importlib.util,json,subprocess,sys,uuid
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
loading=module('t1201_loading','var/t1082_observe_slot2.py')
ENVELOPE='var/t1060_root_runner.py'
m=module('t1201_envelope',ENVELOPE);m.SLOT=0;m.CHARACTER='arlen1707';m.CHARACTER_PROFILE='slot0-refined-evasion'
from live_owned_session import OwnedSession,source_hashes,require,ORIGIN,npc
from pet_summon_session import strict_equal
import test_equipment_enchant_live as flow
import test_quest2_return_submit_live as recovery
import refined_attack_assets as assets
from quickbar_member_item_flow import packet_rows
from test_pet_target_live import snapshot_rx_prefix,safe_rows
SELF='var/t1201_root_runner01.py';META='var/t1091_metadata.py'
DEPLOY=ROOT/'var/t1199-deployment01.json'
DEPLOY_PURPOSE='T1199 load reviewed refined evasion877 profile; own loopback only'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,r):
 require(not p.exists(),'Exclusive output already exists');p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
def json_equal(a,b):
 # Full snapshots contain finite bridge-clock floats. Keep exact JSON types/values.
 def valid(v):
  if v is None or type(v) in (bool,int,str):return True
  if type(v) is float:return __import__('math').isfinite(v)
  if type(v) is list:return all(valid(x) for x in v)
  if type(v) is dict:return all(type(k) is str and valid(x) for k,x in v.items())
  return False
 return valid(a) and valid(b) and json.dumps(a,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))==json.dumps(b,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def config(mode):
 require(mode in ('acquire','prepared'),'Explicit finite mode')
 prefix='var/t1201-'+mode+'01'
 budget=dict(max_logins=1,max_moves=24 if mode=='acquire' else 0,max_gp=5002500 if mode=='acquire' else 0,
  max_return=0,max_buy=2 if mode=='acquire' else 0,max_enchant=1 if mode=='prepared' else 0,
  max_resync=1 if mode=='prepared' else 0,max_seconds=600)
 return SimpleNamespace(mode=mode,runtime=ROOT/(prefix+'-runtime.json'),lease=ROOT/(prefix+'-lease-active.json'),
  out=ROOT/prefix,budget=budget,purpose='T1201 '+mode+' slot0 fixed877; two ordinary purchases or one prepared cast; no return/gate')
def attest(r):
 s=loading.local(r,expected_purpose=DEPLOY_PURPOSE)
 for kind in ('gateway','ssh'):
  argv=subprocess.check_output(['ps','-p',str(r[kind+'_pid']),'-o','command='],text=True)
  require('gateway/standalone.py' in argv if kind=='gateway' else 'ssh -fNT -M -S /tmp/lrmm-web-ssh.' in argv,'Known owned process required')
 listeners=subprocess.check_output(['lsof','-nP','-a','-p',str(r['ssh_pid']),'-iTCP','-sTCP:LISTEN'],text=True).splitlines()
 require(len(listeners)==5 and all(any(f'127.0.0.1:{port} (LISTEN)' in line for line in listeners[1:]) for port in (34005,33286,33167,33168)),'Exact owned loopback forwards')
 return s
PROFILE='refined-evasion-stone-877-v1'
CROSS='var/t1201_cross_entry.py'
CONFIG='docs/evidence/t1191-current877-01/t1191-current877-01.json'
def sources(mode):
 extra=tuple(str(p.relative_to(ROOT)) for p in (ROOT/'tests/browser').glob('*.py'))+flow.EVASION_EXTRA+assets.EXTRA+(SELF,META,ENVELOPE,CROSS,
  loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER,CONFIG,'docs/tasks/T1201-refined-evasion-root-flow.md',
  'var/t1176-prepared02/report.json','var/t1176-prepared02/root-audit.json',
  'docs/evidence/t1188-selected-save01/t1188-selected-save01.json')
 if mode=="prepared":extra+=("var/t1201-acquire01/report.json","var/t1201-acquire01/root-audit.json","var/t1201-acquire01/packets.ndjson")
 return extra,source_hashes(extra)

def reviewed_predecessor():
 prior=ROOT/'var/t1176-prepared02';r=read(prior/'report.json');a=read(prior/'root-audit.json')
 require(r['normal_close_verified'] is True and r['source_hashes_stable'] is True
  and a['status']=='root_prepared_enchant_verified' and a['report_sha256']==sha(prior/'report.json')
  and a['raw_sha256']==r['raw_sha256']==sha(prior/'packets.ndjson'),'Exact reviewed876 predecessor, never repeat')
 return r,a,dict(report_path='var/t1176-prepared02/report.json',report_sha256=sha(prior/'report.json'),
  audit_sha256=sha(prior/'root-audit.json'),raw_sha256=r['raw_sha256'])

def build_session(runtime,lease,cfg):
 a=SimpleNamespace(lease=cfg.lease,lease_sha256=sha(cfg.lease),runtime_sha256=sha(cfg.runtime))
 auth=m.load('t1201_auth',m.AUTH,m.AUTH_SHA);filt=m.load('t1201_filter',m.FILTER,m.FILTER_SHA)
 Base=m.make_session(OwnedSession,auth,filt,recovery,a,runtime,lease)
 class RefinedOwned(Base):
  def __init__(self,*args,**kwargs):
   super().__init__(*args,**kwargs);self.initial=None;self.previous=None;self.receipts=[]
   self.ownership_anchor=None;self.auto_cleanup=None;self.cleanup_only=False
   self.raw_offset=self.report['raw_offset']
   self.report.update(root_scope=cfg.purpose,root_script_sha256=sha(ROOT/SELF),mode=cfg.mode)
  def anchor(self,s):
   self.ownership_anchor=dict(before=deepcopy(s),offset=m.complete_offset(self.journal),
    origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
  def state(self):
   s=super().state();anchor=self.ownership_anchor
   if anchor and self.recovery is None and not any(q['path']=='/api/logout' for q in self.report['requests']):
    before=anchor['before']
    if s['retry']!=before['retry'] or s['phase']!='online' or self.auto_cleanup is not None:
     if self.auto_cleanup is None:
      self.auto_cleanup=dict(closes={},accepted=False);self.cleanup_only=True
      self.report['errors'].append(dict(type='AutomaticRecoveryCleanupOnly'))
     auto=self.auto_cleanup;rows=m.metadata(self.journal,anchor['offset'],before['last_event_id'],s)
     proof=recovery.auth_progress(s,rows,auto['closes'],start_epoch=before['epoch']+1,start_retry=before['retry']+1,
      origin_close=anchor['origin_close'],extra_available=True,expected_map=before['world']['map'],expected_character=m.CHARACTER)
     auto['proof']=deepcopy(proof)
     if proof['accepted']:
      require(s['entry_generation']>before['entry_generation'],'Automatic recovery needs new entry');self.adopt(s,proof['epoch']);auto['accepted']=True
     self.report['automatic_recovery_cleanup']=deepcopy(auto);self.save()
   return s
  def asset_gate(self,s,label):
   if self.initial is None:return
   if label.startswith(('arm_','dispatch_')):
    self.report.setdefault('root_write_preimages',[]).append(dict(stage=label,state=deepcopy(s)))
   require(type(s['world']['player']['budget']) is int and 0<=s['world']['player']['budget']<=255
    and s['world']['player']['budget']==self.initial['world']['player']['budget'],'877 owner budget changed; retain original and root packet review required')
   evidence=assets.asset_observation(self.initial,self.previous,s,self.receipts,mode="acquisition" if cfg.mode=="acquire" else "prepared",profile_id=PROFILE)
   self.report.setdefault('root_assets',[]).append(dict(stage=label,evidence=evidence));self.previous=deepcopy(s);self.save()
  def refined_attack_boundary(self,stage,before,after):
   if stage=='fresh':
    require(self.initial is None,'One fresh entry');super().npc300_boundary('fresh',None,after)
    require(after['world']['map']=='057','Fresh057 only')
    rows=packet_rows(ROOT/'var/transition-packets.ndjson',self.raw_offset,m.complete_offset(ROOT/'var/transition-packets.ndjson'))
    entry=flow.refined_entry_proof(rows,after)
    require(json_equal(entry,self.report['refined_fresh_raw']),'Root independently read fresh full entry differs')
    self.report['root_fresh_raw']=entry
    cross=module('t1201_cross',CROSS)
    if cfg.mode=='acquire':
     observed,audit,ref=reviewed_predecessor()
     require(json_equal(runtime['predecessor_reference'],ref),'Reviewed predecessor changed')
     self.report['predecessor_fresh_mapping']=cross.from_876(observed,audit,after,current_start=self.report["clock_start"],current_fresh=cross.clock())
    else:
     prior=config('acquire');observed=read(prior.out/'report.json');audit=read(prior.out/'root-audit.json')
     ref=runtime['acquisition_reference']
     require(sha(prior.out/'report.json')==ref['report_sha256'] and sha(prior.out/'root-audit.json')==ref['audit_sha256'],'Reviewed acquisition changed')
     self.report['acquisition_fresh_mapping']=cross.from_acquisition(observed,audit,after,current_start=self.report["clock_start"],current_fresh=cross.clock())
    self.initial=deepcopy(after);self.previous=deepcopy(after)
   elif stage=='recovered':
    require(cfg.mode=='prepared' and len(self.receipts)==1,'Completed enchant recovery only');super().npc300_boundary('post_resync',before,after)
   else:require(stage in ('purchase_confirmed','enchant_confirmed','cancelled','reloaded','before_resync','before_close'),'Unknown refined boundary')
   self.exact(after)
   entries=self.report.get('refined_attack_receipts',[])
   require(json_equal(entries[:len(self.receipts)],self.receipts),'Completed receipts changed')
   new=entries[len(self.receipts):]
   kind={'purchase_confirmed':'purchase','enchant_confirmed':'enchant'}.get(stage)
   require(len(new)==(1 if kind else 0),'Exactly one receipt at completed boundary')
   if kind:
    e=new[0];op=e['receipt'];field={'return_scroll':'return_scroll_operation','purchase':'shop_operation','enchant':'inventory_operation'}[kind]
    current=after.get(field) if kind=='return_scroll' else after['world'].get(field)
    path={'return_scroll':'/api/inventory/use-return-scroll','purchase':'/api/shop/buy','enchant':'/api/inventory/enchant'}[kind]
    requests=[q for q in self.report['requests'] if q['path']==path and q['body'].get('request_id')==op['request_id']]
    require(e['kind']==kind and json_equal(e['before'],before) and json_equal(e['after'],after)
     and strict_equal(op,current) and op['status']=='confirmed' and not op.get('prior_session')
     and len(requests)==1 and op['request_id']==requests[0]['body']['request_id'],'Actual same-request full receipt required')
    rows=packet_rows(ROOT/'var/transition-packets.ndjson',self.raw_offset,m.complete_offset(ROOT/'var/transition-packets.ndjson'))
    if kind=='enchant':
     proof=flow.refined_enchant_proof(before,after,requests[0]['body'],rows,profile_id=PROFILE)
    else:
     catalog=before['shop_session']['catalog']
     quote,row=flow.RefinedFlow.purchase_quote(SimpleNamespace(evasion=True),catalog,op['item'])
     wanted=dict(epoch=before['epoch'],npc_key=f"5:{catalog['npc']}",expected_resource=catalog['resource'],
      revision=catalog['revision'],slot=row['slot'],expected=quote,request_id=op['request_id'])
     require(strict_equal(requests[0]['body'],wanted),'Root purchase proof requires the exact dispatched full quote/body')
     flow.one_command(before,after,157)
     checker=object.__new__(flow.RefinedFlow);checker.evasion=True;checker.last_result=(before,after,op)
     checker.rows=lambda offset:rows;checker.x=SimpleNamespace(report={},save=lambda:None)
     slot=op['slot'];flow.RefinedFlow.prove(checker,'root_purchase',self.raw_offset,
      gold=after['world']['player']['gold'],slots={slot:after['world']['inventory']['pocket'][str(slot)]})
     proof=checker.x.report['raw_proofs']['root_purchase']
    self.report.setdefault('root_transaction_raw',[]).append(dict(kind=kind,request_id=op['request_id'],proof=proof))
    self.receipts=deepcopy(entries)
   self.asset_gate(after,stage);self.anchor(after);return True
  def npc300_boundary(self,stage,before,after):
   if stage in ('fresh','post_resync'):return super().npc300_boundary(stage,before,after)
   raise AssertionError('No NPC300 business')
  def close(self):
   if not self.owned:return
   s=self.state()
   if self.auto_cleanup is not None and not self.auto_cleanup['accepted']:
    s=OwnedSession.wait(self,lambda s:self.auto_cleanup['accepted'],timeout=40)
   if self.auto_cleanup is not None and self.auto_cleanup['accepted']:self.ownership_anchor=None
   return super().close()
  def prewrite(self,path,body,s,*,dispatch=False):
   require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(cfg.lease)==a.lease_sha256,'Frozen wrapper/lease changed')
   caps={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1}
   caps.update({'/api/move':24,'/api/shop/open':4,'/api/shop/close':4,'/api/shop/buy':2} if cfg.mode=='acquire' else {'/api/inventory/enchant':1,'/api/resync':1})
   count=lambda p:sum(q['path']==p for q in self.report['requests'])
   require(path in caps and count(path)<caps[path] and not count('/api/logout') and not count('/api/characters/cancel'),'Finite action scope/exactly once')
   require(not self.cleanup_only or path in ('/api/logout','/api/characters/cancel'),'Automatic recovery allows cleanup only')
   if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):return super().prewrite(path,body,s,dispatch=dispatch)
   require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']) and not self.report['errors'] and self.recovery is None,'Expired/uncertain; close only')
   self.exact(s);flow.refined_current(s,maps=('057',))
   require(self.initial is not None,'Fresh full baseline');self.asset_gate(s,('dispatch_' if dispatch else 'arm_')+path)
   clean={k:v for k,v in body.items() if k!='request_id'}
   if path not in ('/api/move','/api/shop/close','/api/resync'):
    require(set(body)==set(clean)|({'request_id'} if dispatch else set()),'Exact UUID envelope')
    if dispatch:require(type(body['request_id']) is str and str(uuid.UUID(body['request_id']))==body['request_id'],'Normal UI UUID')
   if path=='/api/move':
    require(cfg.mode=='acquire' and s['world']['map']=='057' and len(self.receipts)<2
     and count('/api/shop/buy')==len(self.receipts)
     and count('/api/shop/open')==count('/api/shop/close')
     and 2*len(self.receipts)<=count('/api/shop/close')<=2*len(self.receipts)+1
     and set(body)=={'epoch','actors'} and body['epoch']==s['epoch']
     and type(body['actors']) is list and len(body['actors'])==1 and body['actors'][0]['slot']==0,'Bounded owner-only navigation')
    prior_buys=[i for i,q in enumerate(self.report['requests']) if q['path']=='/api/shop/buy']
    start=prior_buys[-1]+1 if prior_buys else 0
    require(sum(q['path']==path for q in self.report['requests'][start:])<12,'Twelve moves per merchant')
    return super().prewrite(path,body,s,dispatch=dispatch)
   elif path.startswith('/api/shop/'):
    require(cfg.mode=='acquire' and len(self.receipts)<=2,'Acquisition only')
    # Closing the second catalog belongs to its just-confirmed purchase.
    phase=count('/api/shop/buy')-(1 if path.endswith('/close') and count('/api/shop/close')%2==1 else 0)
    require(phase in (0,1),'Only two fixed merchants')
    item,resource=(201,33) if phase==0 else (877,57)
    n=npc(s,resource,near=True)
    if path.endswith('/open'):
     require(len(self.receipts)==phase and count('/api/shop/open') in (phase*2,phase*2+1)
      and strict_equal(clean,dict(epoch=s['epoch'],npc_key=n['key'],expected_resource=resource)),'Fresh fixed merchant open')
    else:
     c=s['shop_session']['catalog'];require(c and c['npc']==n['id'] and c['resource']==resource and not s['shop_session']['pending'] and not s['shop_session']['uncertain'],'Current owned catalog')
     if path.endswith('/close'):require(strict_equal(body,dict(epoch=s['epoch'],request_id=c['request_id'])),'Exact current catalog close')
     else:
      quote,row=flow.RefinedFlow.purchase_quote(SimpleNamespace(evasion=True),c,item)
      from enchant_profiles import enchant_target
      bag=s['world']['inventory']['pocket']
      require(count('/api/shop/open')==2*(phase+1) and count('/api/shop/close')==2*phase+1
       and len(self.receipts)==phase and [v['receipt']['item'] for v in self.receipts]==[201,877][:phase]
       and s['world']['player']['gold']>=quote['total'] and len(bag)<80
       and not any(v['item']==item and (item==877 or enchant_target(v,v['slot'],877)) for v in bag.values())
       and strict_equal(clean,dict(epoch=s['epoch'],npc_key=n['key'],expected_resource=resource,revision=c['revision'],slot=row['slot'],expected=quote)),'One each201 then877, current full ordinary quote')
   elif path=='/api/inventory/enchant':
    require(not self.receipts and not count('/api/resync') and strict_equal(clean,flow.refined_selection(s,profile_id=PROFILE)),'One fresh full877/201 intent')
   else:
    require(len(self.receipts)==1 and self.receipts[0]['kind']=='enchant' and count('/api/inventory/enchant')==1 and not self.resync_stages
     and strict_equal(body,dict(epoch=s['epoch'])) and strict_equal(s['world']['inventory_operation'],self.receipts[0]['receipt']),'One completed recovery')
    if dispatch:
     self.resync_stages.add('post_resync');self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},
      origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
 return RefinedOwned

def main():
 require(len(sys.argv)==3 and sys.argv[1] in ('--prepare','--execute'),'Explicit root command/mode')
 cfg=config(sys.argv[2]);m.metadata=partial(module('t1201_metadata',META).metadata,max_bytes=16*1024*1024)
 extra,source=sources(cfg.mode);head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 config_report=read(ROOT/CONFIG)
 require(sha(ROOT/CONFIG)=='6b056c7c0c52eab1b3eab8a9c87a048d67fb19d2aa9fdea4c40a4abd02f23989' and config_report['complete'] is True and config_report['console_logged_out'] is True and config_report['source_hashes_stable'] is True,'Reviewed current877 configuration')
 if sys.argv[1]=='--prepare':
  require(not cfg.out.exists() and not cfg.runtime.exists() and not cfg.lease.exists(),'Fresh root phase only')
  r=read(DEPLOY);s=attest(r)
  require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Loaded product changed')
  if cfg.mode=='acquire':
   r0,a0,ref=reviewed_predecessor()
   require(all(json_equal(s[k],r['offline_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')),'Fresh deployed offline predecessor required')
   r['predecessor_reference']=ref
  else:
   prior=config('acquire');r0=read(prior.out/'report.json');a0=read(prior.out/'root-audit.json')
   require(r0['status']=='observed_refined_acquire_requires_root_review' and r0['normal_close_verified'] is True
    and r0['source_hashes_stable'] is True and a0['status']=='root_acquisition_verified'
    and a0['report_sha256']==sha(prior.out/'report.json') and a0['raw_sha256']==r0['raw_sha256']==sha(prior.out/'packets.ndjson'),'Root-reviewed two purchases required')
   require(all(json_equal(s[k],r0['terminal_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')),'Prepared immediately follows reviewed acquisition close')
   r['acquisition_reference']=dict(report_path=str((prior.out/'report.json').relative_to(ROOT)),report_sha256=sha(prior.out/'report.json'),audit_sha256=sha(prior.out/'root-audit.json'))
  now=dt.datetime.now(dt.timezone.utc)
  r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
  put(cfg.runtime,r);put(cfg.lease,dict(owner='root',status='active',character=m.CHARACTER,slot=0,phase='refined',mode=cfg.mode,purpose=cfg.purpose,**cfg.budget,
   source_commit=head,script_sha256=sha(ROOT/ENVELOPE),wrapper_sha256=sha(ROOT/SELF),runtime_sha256=sha(cfg.runtime),issued_at_utc=now.isoformat(),
   expires_at_utc=(now+dt.timedelta(seconds=cfg.budget['max_seconds'])).isoformat(),before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],
   gateway_pid=r['gateway_pid'],expected_end='One finite phase, full actual evidence, own normal close; never repeat uncertain transaction'))
  print(json.dumps(dict(status='prepared',mode=cfg.mode,offline_epoch=s['epoch'],game_POSTs=0)));return 0
 runtime,lease=read(cfg.runtime),read(cfg.lease);now=dt.datetime.now(dt.timezone.utc)
 require(not cfg.out.exists() and lease['owner']=='root' and lease['status']=='active' and lease['purpose']==cfg.purpose
  and lease['character']==m.CHARACTER and lease['phase']=='refined' and lease['mode']==cfg.mode and type(lease['slot']) is int and lease['slot']==0
  and type(lease['gateway_pid']) is int and lease['gateway_pid']==runtime['gateway_pid'],'Fresh owned lease')
 require(all(type(lease[k]) is int and lease[k]==v for k,v in cfg.budget.items()),'Exact finite budget')
 require(lease['source_commit']==runtime['execution_source_commit']==head and runtime['driver_source_sha256']==source
  and lease['wrapper_sha256']==sha(ROOT/SELF) and lease['script_sha256']==sha(ROOT/ENVELOPE)
  and lease['runtime_sha256']==sha(cfg.runtime) and runtime['deployment_sha256']==sha(DEPLOY),'Frozen sources/deployment')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==runtime['attested_at_utc'] and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0)
  and (expires-issued).total_seconds()==cfg.budget['max_seconds'] and 0<=(now-issued).total_seconds()<120 and now<expires,'Fresh bounded runtime')
 s=attest(runtime)
 require(all(strict_equal(s[k],runtime['offline_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport'))
  and type(lease['before_offline_epoch']) is int and lease['before_offline_epoch']==s['epoch']
  and strict_equal(lease['before_last_close'],s['transport']['last_close']),'Offline predecessor changed')
 raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);cfg.out.mkdir()
 report=dict(clock_start=module('t1201_clock',CROSS).clock(),raw_offset=offset,tool='T1201',status='running',mode=cfg.mode,actual_game_server=True,synthetic_events=False,source_commit=head,
  gateway_pid_attested=runtime['gateway_pid'],ended_offline=False,normal_close_verified=False,observed_start_utc=now.isoformat(),limits=cfg.budget)
 Root=build_session(runtime,lease,cfg)
 from playwright.sync_api import sync_playwright
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
  report['browser']=browser.version;x=Root(browser.new_page(viewport={'width':1440,'height':1100}),cfg.out,report,extra_sources=extra)
  try:
   x.page.goto(ORIGIN,wait_until='domcontentloaded');x.page.wait_for_function('()=>window.worldPreview?.live&&window.equipmentEnchantUI&&window.returnScrollUI&&window.shopUI',timeout=20000)
   x.select_owned_character(0,m.CHARACTER);x.wait(flow.complete)
   (flow.run_refined_acquisition if cfg.mode=='acquire' else flow.run_refined_prepared)(x,raw,offset,profile_id=PROFILE)
   report['status']='observed_refined_'+cfg.mode+'_requires_root_review'
  except Exception as error:
   report.update(status='failed',failure=dict(type=type(error).__name__,message=str(error)[:500] if isinstance(error,AssertionError) else ''))
   try:x.snapshot('root_failed_current')
   except Exception:pass
  finally:
   try:x.close()
   except Exception as error:report.update(status='failed_cleanup',cleanup_error=dict(type=type(error).__name__,message=str(error)[:500] if isinstance(error,AssertionError) else ''))
   report['root_action_required']=not report.get('normal_close_verified',False)
   report['observed_end_utc']=dt.datetime.now(dt.timezone.utc).isoformat();x.save()
   try:
    end=m.complete_offset(raw);require(offset<=end and end-offset<=32*1024*1024,'Bounded full raw archive')
    with raw.open('rb') as f:f.seek(offset);data=f.read(end-offset)
    (cfg.out/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest()
    report['source_hashes_stable']=sources(cfg.mode)[1]==source;x.save()
   finally:browser.close()
 print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False))
 return 0 if report['status']=='observed_refined_'+cfg.mode+'_requires_root_review' and report['normal_close_verified'] and report['source_hashes_stable'] else 1
if __name__=='__main__':raise SystemExit(main())
