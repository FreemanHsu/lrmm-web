"""Root finite ownership envelope for existing single7 flow. No action on import."""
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
from live_owned_session import OwnedSession,source_hashes,require,ORIGIN,npc,stable_assets
from pet_summon_session import strict_equal
from storage_pet import matches_transfer_record
from quickbar_member_item_flow import packet_rows
import test_learning_playable_live as flow
import test_quest2_return_submit_live as recovery
SELF='var/t1422_learning.py';ENVELOPE='var/t1060_root_runner.py';META='var/t1091_metadata.py'
m=module('t1422_envelope',ENVELOPE);m.SLOT=2;m.CHARACTER='1707120702';m.CHARACTER_PROFILE='slot2-counter-learning7'
loading=module('t1422_loading','var/t1082_observe_slot2.py')
DEPLOY=ROOT/'var/t1400-deployment01.json';RUNTIME=ROOT/'var/t1422-runtime01.json';LEASE=ROOT/'var/t1422-lease01-active.json';OUT=ROOT/'var/t1422-learning01'
PURPOSE='T1400 reviewed ordinary808 purchase and olive color; own loopback only'
LEASE_PURPOSE='T1422 single7 lv0 ordinary NPC267; no allocation/cast'
BUDGET=dict(max_seconds=600,max_moves=12,max_learn=1,max_gp=4000,max_sp=0,max_resync=1)
CAPS={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/move':12,'/api/npc/open':1,'/api/npc/select':4,'/api/npc/close':1,'/api/skills/learn':1,'/api/resync':1}
PRIOR='var/t1422-return01/report.json'
REFERENCE=ROOT/'var/t1422-learning-reference.json'
PRIOR_PINS={}  # Filled only from root-reviewed actual return evidence at main; never on import.

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,r):
 require(not p.exists(),'Exclusive output exists');p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
def sources():
 from counter_learning_assets import EXTRA as COUNTER_EXTRA
 extra=tuple(str(p.relative_to(ROOT)) for p in (ROOT/'tests/browser').glob('*.py'))+(SELF,ENVELOPE,META,loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER,PRIOR,'var/t1422-return01/packets.ndjson','var/t1422-return01-lease.json',str(REFERENCE.relative_to(ROOT)),'docs/tasks/T1356-counter-learning-three-contract.md','docs/tasks/T1422-first-learning-seven.md',*flow.EXTRA_SOURCES,*COUNTER_EXTRA,*PRIOR_PINS)
 return extra,source_hashes(extra)
def attest(r):
 return loading.local(r,expected_purpose=PURPOSE)
def prior_reference():
 require(PRIOR_PINS and all(sha(ROOT/n)==h for n,h in PRIOR_PINS.items()),'Pinned root-reviewed actual return evidence changed')
 ref=read(REFERENCE);p=read(ROOT/PRIOR);audit=read(ROOT/'var/t1422-return01/root-audit.json');released=read(ROOT/'var/t1422-return01-lease.json')
 require(audit['status']=='root_return_precondition_verified' and audit['report_sha256']==released['report_sha256']==sha(ROOT/PRIOR)
   and audit['raw_sha256']==p['raw_sha256']==sha(ROOT/'var/t1422-return01/packets.ndjson') and audit['normal_close_verified'] is True
   and p['normal_close_verified'] is True and p['source_hashes_stable'] is True and p['ended_offline'] is True and not p['errors']
   and released['status']=='released' and released['normal_close_verified'] is True,'Actual return root acceptance/release required before learning login')
 rows=[q['state'] for q in p['steps'] if q['step']==ref['final_step']];require(len(rows)==1,'One actual complete returned preimage');before=rows[0]
 require(before['world']['map']=='057' and before['world']['player']['name']==m.CHARACTER
   and not any(q['skill']==7 for q in before['world']['skills']),'Actual returned057 and unlearned7 predecessor')
 terminal=p['terminal_state']
 require(terminal['phase']=='offline' and terminal['world'] is None and not terminal['connected'] and not terminal['ready']
   and not terminal['latest'] and terminal['pending'] is None and terminal['transport']['zone_connections']==0
   and terminal['transport']['last_close']['complete'] is True,'Complete accepted predecessor close')
 return p,before

def predecessor_offline(s):
 p,before=prior_reference()
 require(all(strict_equal(s[k],p['terminal_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')),'Offline must still be the reviewed return close before learning login')
 return before

def prior_fresh(s):
 p,before=prior_reference()
 require(before['world']['map']==s['world']['map']=='057' and not any(q['skill']==7 for q in s['world']['skills']),'Actual returned057 and unlearned7 required')
 require(strict_equal(stable_assets(before['world']),stable_assets(s['world'])) and strict_equal(before['world']['synthesis_techniques'],s['world']['synthesis_techniques']),'Fresh full post-return assets differ')
 require(set(before['world']['pets'])==set(s['world']['pets']),'Fresh six-pocket ownership differs')
 for key,pet in before['world']['pets'].items():require(matches_transfer_record(pet['record_hex'],s['world']['pets'][key]['record_hex']),'Fresh pet raw changed outside reviewed entry fields')
 require(strict_equal(s['world']['player']['stats'],before['world']['player']['stats']) and strict_equal(s['world']['player']['budget'],before['world']['player']['budget']) and strict_equal(s['world']['player']['cell'],before['latest'][0]['target']),'Fresh owner stats/budget/location differ')
 return dict(prior_report_sha256=sha(ROOT/PRIOR),prior_epoch=before['epoch'],fresh_epoch=s['epoch'],scope='complete actual returned preimage; not SQL persistence')

def build_session(runtime,lease):
 from counter_learning_assets import CounterLearningAssets,learning_proof
 a=SimpleNamespace(lease=LEASE,lease_sha256=sha(LEASE),runtime_sha256=sha(RUNTIME))
 auth=m.load('t1422_auth',m.AUTH,m.AUTH_SHA);filt=m.load('t1422_filter',m.FILTER,m.FILTER_SHA)
 Base=m.make_session(OwnedSession,auth,filt,recovery,a,runtime,lease)
 class LearningOwned(Base):
  def __init__(self,*args,**kwargs):
   super().__init__(*args,**kwargs);self.assets=None;self.learn_before=None;self.receipt=None;self.anchor_state=None;self.auto_cleanup=None;self.cleanup_only=False
   self.report.update(root_scope=lease['purpose'],root_script_sha256=sha(ROOT/SELF),root_envelope_sha256=sha(ROOT/ENVELOPE))
  def rows(self):
   raw=ROOT/'var/transition-packets.ndjson';end=m.complete_offset(raw)
   require(end-self.report['raw_offset']<=32*1024*1024,'Bounded full raw required')
   return packet_rows(raw,self.report['raw_offset'],end)
  def anchor(self,s):
   self.anchor_state=dict(before=deepcopy(s),offset=m.complete_offset(self.journal),origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
  def state(self):
   s=super().state();anchor=self.anchor_state
   if anchor and self.recovery is None and not any(q['path']=='/api/logout' for q in self.report['requests']):
    before=anchor['before']
    if s['retry']!=before['retry'] or s['phase']!='online' or self.auto_cleanup is not None:
     if self.auto_cleanup is None:
      self.auto_cleanup=dict(closes={},accepted=False);self.cleanup_only=True;self.report['errors'].append(dict(type='AutomaticRecoveryCleanupOnly'))
     auto=self.auto_cleanup;rows=m.metadata(self.journal,anchor['offset'],before['last_event_id'],s)
     proof=recovery.auth_progress(s,rows,auto['closes'],start_epoch=before['epoch']+1,start_retry=before['retry']+1,origin_close=anchor['origin_close'],extra_available=True,expected_map=before['world']['map'],expected_character=m.CHARACTER)
     auto['proof']=deepcopy(proof)
     if proof['accepted']:
      require(s['entry_generation']>before['entry_generation'],'Automatic recovery needs new entry');self.adopt(s,proof['epoch']);auto['accepted']=True
     self.report['automatic_recovery_cleanup']=deepcopy(auto);self.save()
   if getattr(self,'in_close',False) and self.auto_cleanup is not None:
    if not self.auto_cleanup['accepted'] and not getattr(self,'waiting_close',False):
     self.waiting_close=True
     try:s=OwnedSession.wait(self,lambda q:self.auto_cleanup['accepted'],timeout=40)
     finally:self.waiting_close=False
    if self.auto_cleanup['accepted']:self.anchor_state=None
   return s
  def asset_gate(self,s,label):
   require(self.assets is not None,'Fresh complete owned assets required')
   proof=self.assets.observe(s,self.rows(),requests=self.report['requests'])
   self.report.setdefault('root_asset_checks',[]).append(dict(stage=label,proof=proof));self.save()
  def snapshot(self,label,state=None):
   s=self.state() if state is None else state
   if label=='fresh_entry':
    require(self.assets is None,'One initial entry');super().npc300_boundary('fresh',None,s);self.anchor(s)
    self.report['prior_slot2_mapping']=prior_fresh(s)
    self.assets=CounterLearningAssets(s,self.rows(),skill=7);self.asset_gate(s,label)
   elif label=='learning_result_7':
    self.exact(s);req=[q['body'] for q in self.report['requests'] if q['path']=='/api/skills/learn']
    require(len(req)==1 and self.learn_before is not None and self.receipt is None,'One root learning result')
    proof=learning_proof(self.learn_before,s,req[0],self.rows(),skill=7);self.receipt=deepcopy(proof);self.assets.receipt=deepcopy(proof)
    self.report['root_learning_receipt']=deepcopy(proof);self.asset_gate(s,label)
   elif label=='recovered':
    require(self.receipt is not None and self.recovery is not None,'Completed learning recovery required')
    super().npc300_boundary('post_resync',self.recovery['before'],s);self.anchor(s);self.asset_gate(s,label)
   return super().snapshot(label,s)
  def prewrite(self,path,body,s,*,dispatch=False):
   count=lambda p:sum(q['path']==p for q in self.report['requests'])
   require(path in CAPS and count(path)<CAPS[path] and not count('/api/logout') and not count('/api/characters/cancel'),'Finite scope, no retry after close')
   require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(LEASE)==a.lease_sha256,'Frozen wrapper or lease changed')
   if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):return super().prewrite(path,body,s,dispatch=dispatch)
   require(not self.cleanup_only and self.recovery is None and not self.report['errors'] and dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']),'Uncertain/expired permits exact cleanup only')
   self.exact(s);require(s['world']['map']=='057','No map transition');self.asset_gate(s,('dispatch_' if dispatch else 'arm_')+path)
   clean={k:v for k,v in body.items() if k!='request_id'}
   if path in ('/api/npc/open','/api/npc/select','/api/skills/learn'):
    require(set(body)==set(clean)|({'request_id'} if dispatch else set()),'Exact normal UUID envelope')
    if dispatch:require(type(body['request_id']) is str and str(uuid.UUID(body['request_id']))==body['request_id'],'Canonical UI UUID')
   if path=='/api/move':
    require(not count('/api/npc/open') and not count('/api/skills/learn') and set(body)=={'epoch','actors'} and body['epoch']==s['epoch'] and type(body['actors']) is list and len(body['actors'])==1,'Only bounded initial owner approach')
    actor=body['actors'][0];require(set(actor)=={'slot','generation','target'} and type(actor['slot']) is int and actor['slot']==0 and type(actor['generation']) is int and actor['generation']==s['latest'][0]['generation'] and type(actor['target']) is list and len(actor['target'])==2 and all(type(v) is int and 0<=v<=255 for v in actor['target']),'Current owner actor')
    if dispatch:self.last_move=deepcopy(body);self.last_move_before=deepcopy(s)
   elif path in ('/api/npc/open','/api/npc/select'):
    require(self.receipt is None and not count('/api/skills/learn'),'Menus before sole learning only')
    n=npc(s,267,near=True);wanted=dict(epoch=s['epoch'],npc_key=n['key'],expected_resource=267)
    if path.endswith('/select'):
     d=s['npc_session']['dialog'];choice=(53,72,88,121)[count(path)]
     require(count('/api/npc/open')==1 and d and d['resource']==267 and d['npc']==n['id'] and sum(o['id']==choice for o in d['options'])==1,'Exact current forward option')
     wanted.update(choice=choice,revision=d['revision'])
    else:require(s['npc_session']['dialog'] is None,'No prior dialog')
    require(strict_equal(clean,wanted) and not s['npc_session']['pending'] and not s['npc_session']['uncertain'],'Current NPC envelope')
   elif path=='/api/skills/learn':
    candidate=s['skill_learning']['candidate'];require(candidate and candidate['skill']==7 and strict_equal(candidate['cost'],dict(gold=4000,skill_points=0)) and count('/api/npc/select')==4 and self.receipt is None,'Unique7 current cost and path')
    require(strict_equal(clean,{k:v for k,v in candidate.items() if k!='cost'}),'Exact current candidate')
    if dispatch:self.learn_before=deepcopy(s)
   elif path=='/api/npc/close':
    d=s['npc_session']['dialog'];n=npc(s,267,near=True);require(self.receipt is not None and d and d['resource']==267 and d['npc']==n['id'] and d['request_id']==self.receipt['body']['request_id'] and not s['npc_session']['pending'] and not s['npc_session']['uncertain'] and body==dict(epoch=s['epoch'],request_id=d['request_id']),'Close confirmed owned learning dialog only')
   elif path=='/api/resync':
    require(self.receipt is not None and count('/api/npc/close')==1 and body=={'epoch':s['epoch']} and not self.resync_stages and s['npc_session']['dialog'] is None and not s['npc_session']['pending'] and not s['npc_session']['uncertain'],'One completed recovery after closed dialog only')
    if dispatch:
     self.resync_stages.add('post_resync');self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
  def guard(self,route):
   if route.request.method!='POST':return super().guard(route)
   before=deepcopy(self.learn_before);continued=False
   class Dispatch:
    request=route.request
    def continue_(proxy,*args,**kwargs):
     nonlocal continued
     continued=True;return route.continue_(*args,**kwargs)
    def abort(proxy,*args,**kwargs):return route.abort(*args,**kwargs)
   try:return super().guard(Dispatch())
   finally:
    if not continued:self.learn_before=before
  def close(self):
   if not self.owned:return
   self.in_close=True
   require(not any(q['path'] in ('/api/logout','/api/characters/cancel') for q in self.report['requests']),'Close already attempted')
   self.armed=None;s=self.state()
   if self.recovery is not None and not self.recovery.get('latest_proof',{}).get('accepted'):
    s=OwnedSession.wait(self,lambda q:self.recovery.get('latest_proof',{}).get('accepted') is True,timeout=40)
   if self.auto_cleanup is not None and not self.auto_cleanup['accepted']:
    s=OwnedSession.wait(self,lambda q:self.auto_cleanup['accepted'],timeout=40)
   if self.auto_cleanup is not None and self.auto_cleanup['accepted']:self.anchor_state=None
   if s['phase']=='selecting' and self.context is None:
    proof=self.initial_auth(s,True);body=dict(epoch=s['epoch'],selection_id=proof['selection_id'])
    self.write('/api/characters/cancel',body,lambda:self.page.evaluate('b=>window.worldPreview.live.disconnect(b)',body))
   else:
    if self.context is None:super().npc300_boundary('fresh',None,s);self.anchor(s)
    elif self.recovery is not None and self.recovery.get('latest_proof',{}).get('accepted'):super().npc300_boundary('post_resync',self.recovery['before'],s);self.anchor(s)
    self.exact(s,False);self.write('/api/logout',{},lambda:self.page.evaluate('()=>window.worldPreview.live.disconnect()'))
   s=OwnedSession.wait(self,lambda q:q['phase']=='offline' and not q['connected']);c=self.closing
   self.report['terminal_state']=deepcopy(s);self.save()
   require(s['epoch']==c['public']+1 and s['retry']==c['retry'] and s['world'] is None and s['latest']==[] and not s['ready'] and s['pending'] is None and s['transport']['zone_connections']==0 and not s['transport']['handoffs'] and s['transport']['last_close']==dict(epoch=c['attempt'],complete=True,roles=c['roles']),'Full normal close required')
   self.owned=False;self.report.update(ended_offline=True,normal_close_verified=True);self.save()
 return LearningOwned

def main():
 global PRIOR_PINS
 ref=read(REFERENCE);PRIOR_PINS=ref['source_sha256']
 require(set(PRIOR_PINS)=={PRIOR,'var/t1422-return01/packets.ndjson','var/t1422-return01/root-audit.json','var/t1422-return01-lease.json'},'Exact root-reviewed prerequisite reference')
 require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode')
 extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 m.metadata=partial(module('t1422_metadata',META).metadata,max_bytes=16*1024*1024)
 if sys.argv[1:] == ['--prepare']:
  require(not any(p.exists() for p in (OUT,RUNTIME,LEASE)),'Fresh root execution only')
  prior_reference()
  r=read(DEPLOY);s=attest(r);predecessor_offline(s);now=dt.datetime.now(dt.timezone.utc)
  require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Loaded product changed')
  r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
  put(RUNTIME,r);put(LEASE,dict(owner='root',status='active',slot=2,character=m.CHARACTER,phase='learning7',purpose=LEASE_PURPOSE,script_sha256=sha(ROOT/ENVELOPE),wrapper_sha256=sha(ROOT/SELF),runtime_sha256=sha(RUNTIME),source_commit=head,gateway_pid=r['gateway_pid'],issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),**BUDGET,before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],expected_end='Complete owned normal close with full actual evidence, no replay'))
  print(json.dumps(dict(status='prepared',offline_epoch=s['epoch'],game_POSTs=0)));return 0
 r,lease=read(RUNTIME),read(LEASE);now=dt.datetime.now(dt.timezone.utc)
 require(not OUT.exists() and lease['owner']=='root' and lease['status']=='active' and type(lease['slot']) is int and lease['slot']==2 and lease['character']==m.CHARACTER and lease['phase']=='learning7' and lease['purpose']==LEASE_PURPOSE,'Exact unused ownership')
 require(lease['source_commit']==r['execution_source_commit']==head and lease['wrapper_sha256']==sha(ROOT/SELF) and lease['script_sha256']==sha(ROOT/ENVELOPE) and lease['runtime_sha256']==sha(RUNTIME) and r['deployment_sha256']==sha(DEPLOY) and r['driver_source_sha256']==source,'Frozen code/runtime')
 require(all(type(lease[k]) is int and lease[k]==v for k,v in BUDGET.items()) and type(lease['gateway_pid']) is int and lease['gateway_pid']==r['gateway_pid'],'Exact root budget and process')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==r['attested_at_utc'] and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0) and 0<=(now-issued).total_seconds()<120 and now<expires and (expires-issued).total_seconds()==600,'Fresh finite lease')
 prior_reference()
 s=attest(r);predecessor_offline(s);require(all(s[k]==r['offline_state'][k] for k in ('mode','phase','epoch','retry','world','pending','transport')) and type(lease['before_offline_epoch']) is int and lease['before_offline_epoch']==s['epoch'] and strict_equal(lease['before_last_close'],s['transport']['last_close']),'Fresh offline changed')
 raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);OUT.mkdir()
 report=dict(tool='T1422',status='running',actual_game_server=True,synthetic_events=False,raw_offset=offset,source_commit=head,gateway_pid_attested=r['gateway_pid'],ended_offline=False,normal_close_verified=False,observed_start_utc=now.isoformat(),learning_targets=[7],limits=['Only single7 learning lv0; no allocation/cast','Completed recovery only; no full persistence or Windows claim'])
 from playwright.sync_api import sync_playwright
 Session=build_session(r,lease)
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);report['browser']=browser.version
  x=None
  try:
   x=Session(browser.new_page(viewport={'width':1440,'height':1050}),OUT,report,extra_sources=extra)
   flow.run_target_learning(x,raw,(7,))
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
