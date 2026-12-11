"""Root finite slot2 growth integration; disabled pending complete hook review.
Reuses the existing OwnedSession authentication, navigation and cleanup.
"""
from pathlib import Path
from copy import deepcopy
from functools import partial
from types import SimpleNamespace
import datetime as dt,hashlib,importlib.util,json,subprocess,sys,uuid
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
old=module('t1621_owned_cleanup','var/t1422_learning.py')
from live_owned_session import OwnedSession,require,source_hashes,ORIGIN
from test_pet_heal_live import complete
from test_fireball_live import walk,PLAN,approach_visible_monster
import slot2_route023_assets as route
SELF='var/t1776/growth_root.py';ENVELOPE=old.ENVELOPE;META=old.META
REFERENCE='var/t1775/reentry_assets.py';reference=None
DEPLOY=ROOT/'var/t1774-deployment01.json'
DEPLOYMENT_PURPOSE='T1774 reviewed BA0..3 capture; own loopback only'
RUNTIME=ROOT/'var/t1776-runtime01.json';LEASE=ROOT/'var/t1776-lease01-active.json';OUT=ROOT/'var/t1776-growth01';PINS=ROOT/'var/t1776-pins.json'
PURPOSE='T1776 strict986 saved entry then one normal existing208 recall only; no attack summon move or resync'
ROOT_REVIEWED=True # Root reviewed strict986 level22 save and sole normal recall; original missing BA and vitality debt retained.
BUDGET=dict(max_seconds=180,max_moves=0,max_attack=0,max_summon=0,max_recall=1,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
CAPS={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/pets/recall':1}
m=old.m;m.SLOT=2;m.CHARACTER='1707120702';m.CHARACTER_PROFILE='slot2-recall-only023';old.SELF=SELF;old.RUNTIME=RUNTIME;old.LEASE=LEASE
sha,read,put=old.sha,old.read,old.put
cross=module('t1621_clock','var/t1201_cross_entry.py')
cfg=SimpleNamespace(out=OUT,runtime=RUNTIME,lease=LEASE,released=ROOT/'var/t1776-lease01.json',mode='slot2_recall_only023')

def sources():
 pins=read(PINS);require(all(sha(ROOT/p)==h for p,h in pins.items()),'Reviewed predecessor/helper evidence changed')
 extra=tuple(str(p.relative_to(ROOT))for p in(ROOT/'tests/browser').glob('*.py'))+(SELF,REFERENCE,'var/t1422_learning.py',ENVELOPE,META,old.loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER,'var/t1201_cross_entry.py',str(PINS.relative_to(ROOT)),*(p for p in pins if p not in reference.OPAQUE_EVIDENCE))
 return extra,source_hashes(extra)

def prior_reference():
 require(reference is not None,'Fixed986 reference must be loaded')
 pins=read(PINS);require(set(reference.PINS)<=set(pins),'All fixed986 evidence required')
 return reference.load_reference()

def predecessor_offline(s):
 prior_reference();prior=reference.fixed('var/t1772-growth01/report.json');lease=reference.fixed('var/t1772-lease01.json');deploy=read(DEPLOY)
 require(lease['status']=='released' and lease['offline_epoch']==987 and lease['normal_close_verified']is True and lease['report_sha256']==reference.PINS['var/t1772-growth01/report.json'],'Exact986 captured-state audit and released987')
 require(route.c.raw_equal(prior['terminal_state']['transport']['last_close'],dict(epoch=986,complete=True,roles=['login','manager','zone'])),'Actual original986 normal close')
 stop=read(ROOT/'var/t1774-stop-before.json');after=read(ROOT/'var/t1774-stop-after.json');startup=read(ROOT/'var/t1774-startup01.json')
 require(stop['status']=='verified_own_idle_runtime_no_users' and route.c.raw_equal(stop['offline_state']['transport'],prior['terminal_state']['transport']) and stop['offline_state']['epoch']==987,'Fresh old idle close matched before normal runtime restart')
 require(after['before_sha256']==sha(ROOT/'var/t1774-stop-before.json') and startup['predecessor_stop_sha256']==sha(ROOT/'var/t1774-stop-after.json') and deploy['startup_record_sha256']==sha(ROOT/'var/t1774-startup01.json'),'Exact normal stop/free ports/new startup chain')
 require(s['epoch']==988 and s['transport']['last_close']is None and all(reference.equal(s[k],deploy['offline_state'][k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Exact empty988 startup; no intervening login or implicit adoption')
 return s

def attest(r):
 s=old.loading.local(r,expected_purpose=DEPLOYMENT_PURPOSE);predecessor_offline(s);return s






GROWTH='tests/browser/fireball_growth_assets.py'
SEGMENT='tests/browser/fireball_growth_once.py'
MOTION='tests/browser/fireball_growth_motion_ledger.py'
ENTRY_AFTER='var/t1775/entry_after_fresh.py'
entry_after=module('t1776_same_entry',ENTRY_AFTER)
LOCAL_IDLE=r"""()=>{const w=worldPreview,l=w.live;return {epoch:l.epoch,ready:l.ready,actors:[w.sim.player,...w.sim.pets].filter(Boolean).map(a=>({slot:a.serverSlot??0,generation:a.generation,action:a.action,route:a.route,segment:a.segment})),idle:[w.sim.player,...w.sim.pets].filter(Boolean).every(a=>!a.action&&Array.isArray(a.route)&&a.route.length===0&&a.segment==null)}}"""
SAFE_EVENTS={'owner_pets','player_growth','player_stats','gold','combat','skills_state','entity_state','vitals','attack_requested','entity_removed','entity','wire_update','owner_motion_eligibility','speed','drop','drop_removed','battle_feedback','pet_operation'}
# These are existing context/entry publications, not business receipts. Their
# bodies are not copied; exact entry/assets/transport remain separately proved.
ENTRY_ONLY_EVENTS={'entry','map_leave','inventory','nickname','synthesis_techniques'}
CONTEXT_EVENTS={'phase','protocol','map_leave','entry','snapshot','inventory','nickname','map_collision','npc_blocks','update','character_selection','login_status','hero_revival','npc300_guidance','pet_positive_state','pet_revive_service','pet_synthesis_service','pet_target_state','quest_action','quest_handoff','quests_state','shop_sale_session','shop_session','skill_learning','storage_session','synthesis_techniques','starter_reward'}
def safe_events(x,s):
 end=m.complete_offset(x.journal);n=end-x.auth_offset
 require(0<=n<=32*1024*1024,'Bounded full original session journal')
 with x.journal.open('rb')as f:f.seek(x.auth_offset);data=f.read(n)
 values=[];metadata=[];unknown=[];counts={};navigation=[]
 for line in data.splitlines():
  e=json.loads(line)
  if e.get('epoch')!=s['epoch'] or e.get('id',0)>s['last_event_id']:continue
  kind=e.get('type');counts[kind]=counts.get(kind,0)+1
  meta={k:e[k]for k in ('type','id','epoch','bridge_ms')if k in e}
  if kind in ('request','attack_stopped'):navigation.append(e)
  elif kind in SAFE_EVENTS:values.append(e)
  elif kind in CONTEXT_EVENTS:
   initial=getattr(getattr(x,'growth',None),'initial',None)
   if initial is not None and kind in ENTRY_ONLY_EVENTS and e['id']>initial['last_event_id']:unknown.append(meta)
   else:metadata.append(meta)
  else:unknown.append(meta)
 audit=dict(journal=str(x.journal.relative_to(ROOT)),offset=x.auth_offset,end=end,bytes=n,sha256=hashlib.sha256(data).hexdigest(),epoch=s['epoch'],through_id=s['last_event_id'],counts=counts,context_metadata=metadata,unknown=unknown,navigation_metadata=[{k:e[k]for k in ('type','id','epoch','bridge_ms')}for e in navigation])
 x.report['growth_journal_boundary']=audit
 (x.out/'growth-safe-events.json').write_text(json.dumps(values,ensure_ascii=False,indent=2)+'\n')
 x.save();require(not unknown,'Unreviewed current event type; metadata retained, no further business')
 boundary=getattr(x,'navigation_boundary',None);require(boundary is not None,'Frozen complete pre-growth navigation boundary required')
 require(boundary['epoch']==s['epoch'] and boundary['last_event_id']<=s['last_event_id'],'Same current navigation prefix')
 require(not x.report.get('dispatch_moves') and not x.report.get('route_proofs') and not navigation,'Recall-only has no navigation')
 require(s['entry_generation']==boundary['entry_generation'] and not any(q['path']=='/api/move' for q in x.report['requests']),'Same entry and zero move HTTP')
 require(all(s['packet_counts'].get('zone:send:'+str(op),0)==0 for op in (0x72,0x73,0x74)),'No72/73/74 movement command')
 logical=route.c.logical_rows(route.c.prefix(s,x.rows()))
 require(not any(v['data'][:2] in ('75','76') for v in logical),'No owner75 or pet76 accepted in recall-only entry')
 proof=dict(kind='same_entry_zero_navigation',epoch=s['epoch'],entry_generation=s['entry_generation'],boundary_ms=boundary['bridge_ms'],through_ms=s['bridge_ms'],move_http=0,move72=0,navigation_events=0,original75_76=0,full_assets_verified=False)
 x.report['growth_navigation_boundary']=proof;x.save()
 for e in values:
  if e['type']!='pet_operation':continue
  op=e['operation'];kind={'pet_summon':'summon','pet_recall':'recall'}.get(op.get('kind'))
  require(kind is not None and op.get('status')in('pending','confirmed') and not op.get('prior_session'),'Only normal current pet receipt publications')
  requests=[q for q in x.report['requests']if q['path']=='/api/pets/'+kind and q['body'].get('request_id')==op.get('request_id')]
  require(len(requests)==1,'Pet SSE must bind actual unique forwarded request')
  body=requests[0]['body'];wanted=dict(kind='pet_'+kind,request_id=body['request_id'],epoch=body['epoch'],pocket_slot=1,active_slot=0,source_generation=body['expected_source']['generation'],status=op['status'])
  require(route.equal(op,wanted),'Full exact current pet SSE receipt')
 return values

def growth_hooks(owned,fresh,*,cycle_index):
 require(cycle_index==0 and getattr(owned,'cycle_context',None)is None,'One recall-only segment')
 if not hasattr(owned,'growth_modules'):owned.growth_modules=(module('t1621_full_growth',GROWTH),module('t1621_motion',MOTION))
 assets_module,motion_module=owned.growth_modules
 prior=getattr(owned,'cycle_context',None)
 ctx=SimpleNamespace(growth=None,motion=None,registered=set(),index=cycle_index,request_floor=len(owned.report['requests']))
 owned.cycle_context=ctx;owned.segment=module('t1621_business',SEGMENT)
 def events(s):return safe_events(owned,s)
 def sync_http():
  result=owned.report['growth_cycles'][cycle_index]
  for kind in ('summon','attack','recall'):
   operation=result.get(kind)
   if not operation or 'reply'not in operation or kind in ctx.registered:continue
   dispatch=[q for q in owned.report.get('dispatch_business',[])if q['kind']==kind and q['cycle_index']==cycle_index]
   requests=[q for q in owned.report['requests'][ctx.request_floor:]if q['path']==motion_module.PATHS[kind]]
   require(len(dispatch)==len(requests)==1,'One actual dispatch and actual HTTP reply')
   d,q=dispatch[0],requests[0]
   require(route.equal(d['body'],q['body']) and route.equal(operation['body'],q['body']),'Actual operation/dispatch/request body must agree')
   proof=ctx.motion.register(kind,d['before'],q['body'],operation['reply'],http_status=q.get('http_status'))
   ctx.registered.add(kind);owned.report.setdefault('motion_http_registration',[]).append(proof);owned.save()
 def motion_check(*args):
  sync_http();return ctx.motion.check(*args)
 def init(s):
  require(ctx.growth is None and owned.assets.arrived and s['world']['map']=='023' and owned.route_pending is None,'One full023 growth ledger after proved approach; no gate')
  rows=owned.rows();es=events(s)
  entry=owned.assets.observe(s,rows)
  ctx.motion=motion_module.MotionLedger(s,rows,es,prepared_active=True,map_id='023',recall_only=True)
  def entry_check(actual,raw):
   require(route.c.raw_equal(actual,s) and route.c.raw_equal(raw,rows),'Exact fully checked active entry')
   return deepcopy(entry)
  ctx.growth=assets_module.GrowthAssets(s,rows,es,entry_check=entry_check,motion_check=motion_check,prepared_active=True,map_id='023',recall_only=True)
  owned.growth=ctx.growth;owned.motion=ctx.motion

 def check(stage,before,after,body=None):
  require(cross.clock()['monotonic_ms']-owned.report['clock_start']['monotonic_ms']<180000,'Whole recall-only180-second deadline')
  if ctx.growth is None:
   require(stage=='fresh' and route.c.raw_equal(before,after),'Only actual first business snapshot initializes ledger');init(after)
  proof=ctx.growth.check(stage,before,after,body,owned.rows(),events(after))
  owned.report.setdefault('root_growth_checks',[]).append(dict(cycle_index=cycle_index,stage=stage,proof=proof));owned.save();return proof
 def settle(*args):raise AssertionError('Recall-only cannot settle new attack')
 def wait_idle():
  start=cross.clock()['monotonic_ms']
  while True:
   s=owned.state();OwnedSession.snapshot(owned,'local_recall_idle_candidate',s)
   check('recall_eligibility',s,s)
   local=owned.page.evaluate(LOCAL_IDLE)
   owned.report.setdefault('recall_local_observations',[]).append(dict(state_ms=s['bridge_ms'],local=local));owned.save()
   require(local['epoch']==s['epoch'] and local['ready'] is True,'Same current browser entry for local idle')
   if local['idle']is True:return
   require(cross.clock()['monotonic_ms']-start<8000,'Local animation/route did not finish; no recall')
   owned.page.wait_for_timeout(100)
 return SimpleNamespace(check=check,rows=lambda s:owned.rows(),events=events,settle=settle,clock=lambda:cross.clock()['monotonic_ms'],wait_idle=wait_idle)

def build_session(runtime,lease):
 require(ROOT_REVIEWED is True,'Root integration disabled')
 Parent=old.build_session(runtime,lease);AuthBase=Parent.__bases__[0]
 auth=m.load('t1776_original_auth',m.AUTH,m.AUTH_SHA)
 auth_filter=m.load('t1776_original_auth_filter',m.FILTER,m.FILTER_SHA)
 from owned_auth_cancel import cancel_boundary
 class GrowthOwned(Parent):
  def initial_auth(self,s,cleanup=False):
   if not cleanup:return AuthBase.initial_auth(self,s,cleanup=False)
   rows=auth_filter.root_auth_rows(auth,self.journal,self.auth_offset,self.root_offline,s)
   proof=cancel_boundary(self.root_offline,s,self.report['requests'],rows)
   boundaries=self.report.setdefault('authentication_cancel_boundaries',[])
   if not boundaries or boundaries[-1]!=proof:boundaries.append(deepcopy(proof))
   self.save();return proof
  def guard(self,incoming):
   if incoming.request.method!='POST':return super().guard(incoming)
   budget=getattr(self,'batch_budget',None);move_count=budget.moves if budget is not None else None
   pending=deepcopy(getattr(self,'route_pending',None));length=len(self.report.get('dispatch_moves',[]));business_length=len(self.report.get('dispatch_business',[]));continued=False
   class Dispatch:
    request=incoming.request
    def continue_(proxy,*args,**kwargs):
     nonlocal continued
     continued=True;return incoming.continue_(*args,**kwargs)
    def __getattr__(proxy,name):return getattr(incoming,name)
   try:return super().guard(Dispatch())
   finally:
    if not continued:
     added=self.report.get('dispatch_moves',[])[length:]
     if added:self.report.setdefault('unsent_dispatch_candidates',[]).extend(deepcopy(added))
     if 'dispatch_moves'in self.report:del self.report['dispatch_moves'][length:]
     added_business=self.report.get('dispatch_business',[])[business_length:]
     if added_business:self.report.setdefault('unsent_business_candidates',[]).extend(deepcopy(added_business))
     if 'dispatch_business'in self.report:del self.report['dispatch_business'][business_length:]
     self.route_pending=pending
     if budget is not None:
      require(self.batch_budget is budget,'Same shared GrowthBudget during unsent rollback');budget.moves=move_count
     self.save()
  def state(self):
   s=AuthBase.state(self)
   if self.auto_cleanup is None and (self.context is None or (s['epoch']==self.context['epoch']and s['retry']==self.context['retry']and s['phase']=='online')):return s
   return Parent.state(self)
  def asset_gate(self,s,label):
   require(self.assets is not None,'Fresh complete slot2 assets required')
   if getattr(self,'growth',None) is not None:
    require(self.growth.recall is not None,'Unresolved growth permits only preserved candidate and normal close')
    return self.hooks.check('complete',self.growth.initial,s)
   proof=self.assets.observe(s,self.rows())
   self.report.setdefault('root_asset_checks',[]).append(dict(stage=label,state=deepcopy(s),proof=proof));self.save();return proof
  def snapshot(self,label,state=None):
   s=self.state()if state is None else state;AuthBase.snapshot(self,label+'_candidate_unvalidated',s)
   if label=='fresh_entry':
    require(self.assets is None,'One initial fresh');AuthBase.npc300_boundary(self,'fresh',None,s);self.anchor(s)
    clock=cross.clock();self.report['fresh_clock']=clock
    self.report['completed_predecessor_mapping']=reference.compare_fresh(s,self.rows(),current_start=self.report['clock_start'],current_fresh=clock)
    require(s['world']['map']=='023','Only actual fresh023; no gate phase')
    self.assets=CurrentActiveEntry(s,self.rows());self.route_pending=None;self.navigation_boundary=deepcopy(s);self.asset_gate(s,'fresh')
   elif self.assets is not None:self.asset_gate(s,label)
   return AuthBase.snapshot(self,label,s)
  def prewrite(self,path,body,s,*,dispatch=False):
   count=lambda p:sum(q['path']==p for q in self.report['requests'])
   require(path in CAPS and count(path)<CAPS[path]and not count('/api/logout')and not count('/api/characters/cancel'),'Finite scope/no retry after close')
   require(sha(ROOT/SELF)==lease['wrapper_sha256']and sha(LEASE)==runtime['active_lease_sha256'],'Frozen root source/lease')
   if path in('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):
    if path in('/api/login','/api/characters/select'):require(sources()[1]==runtime['driver_source_sha256'] and dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']),'Source/lease before login')
    return AuthBase.prewrite(self,path,body,s,dispatch=dispatch)
   require(not self.cleanup_only and self.recovery is None and not self.report['errors']and dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])and sources()[1]==runtime['driver_source_sha256'],'Uncertain or expired: exact close only')
   self.exact(s);require(cross.clock()['monotonic_ms']-self.report['clock_start']['monotonic_ms']<30000,'Recall must start within30seconds; reserve150seconds for response and owned cleanup')
   require(self.assets.arrived and getattr(self,'growth',None)is not None and self.route_pending is None and s['world']['map']=='023','Fully checked023 before business; no pending approach')
   require(path=='/api/pets/recall','Only normal recall business');kind='recall'
   require(sum(q['path']==path for q in self.report['requests'][self.cycle_context.request_floor:])==0,'Each cycle business intent once only')
   if kind!='attack':
    require(('request_id'in body)==dispatch,'UUID only from actual normal UI dispatch')
    if dispatch:require(str(uuid.UUID(body['request_id']))==body['request_id'],'Canonical current pet UUID')
   self.report.setdefault('business_prewrite_candidates',[]).append(dict(kind=kind,dispatch=dispatch,before=deepcopy(s),body=deepcopy(body)));self.save()
   proof=self.growth.prewrite(kind,s,body,self.rows(),safe_events(self,s))
   diagnostic=self.page.evaluate(LOCAL_IDLE)
   require(diagnostic['epoch']==s['epoch'] and diagnostic['ready']is True and diagnostic['idle']is True,'Real current local idle before normal recall')
   self.report.setdefault('business_prewrite_checks',[]).append(dict(cycle_index=self.cycle_context.index,kind=kind,dispatch=dispatch,before=deepcopy(s),body=deepcopy(body),proof=proof,geometry=diagnostic))
   if dispatch:self.report.setdefault('dispatch_business',[]).append(dict(cycle_index=self.cycle_context.index,kind=kind,before=deepcopy(s),body=deepcopy(body)))
   self.save()
 return GrowthOwned



def safe_failure(error):
 # Preserve known diagnostic classes and code location without arbitrary payloads.
 known=('Current native route missing','Current owner-only geometry missing','No bounded reachable party route','Wait for normal motion','Interior move would cross an exit or lose actor context')
 text=str(error);frames=[];tb=error.__traceback__
 while tb:
  path=Path(tb.tb_frame.f_code.co_filename)
  if path.is_absolute() and path.is_relative_to(ROOT):frames.append(dict(file=str(path.relative_to(ROOT)),line=tb.tb_lineno,function=tb.tb_frame.f_code.co_name))
  tb=tb.tb_next
 return dict(type=type(error).__name__,message=text[:500]if isinstance(error,AssertionError)else'',known_browser_error=next((v for v in known if v in text),None),code_frames=frames)




class CurrentActiveEntry:
 arrived=True
 def __init__(self,fresh,rows):
  self.fresh=deepcopy(fresh);self.rows=deepcopy(rows)
 def observe(self,s,rows):
  return entry_after.entry_after_fresh(self.fresh,self.rows,s,rows)

def aligned_fresh(x,state):
 # T1593 bounded read-only readiness pattern, extended only to the observed
 # visibility generation publication boundary. Never rewrite raw or state.
 if not complete(state):return False
 x.page.wait_for_timeout(25)
 try:reference.entry(state,x.rows())
 except AssertionError as error:
  if str(error)not in('Actual lifecycle prefix differs from frozen current pets; no write','Exact current visibility generation'):raise
  attempts=x.report.setdefault('fresh_read_boundaries',[]);attempts.append(dict(state=deepcopy(state),reason=str(error)));x.save()
  require(len(attempts)<20,'Fresh projection never aligned within bounded read-only wait')
  return False
 return True


def run_growth(x,raw):
 p=x.page;p.goto(ORIGIN,wait_until='domcontentloaded');p.wait_for_function('!!window.worldPreview?.live&&!!window.memberSelectionUI')
 x.select_owned_character(2,m.CHARACTER);s=x.snapshot('fresh_entry',x.wait(lambda state:aligned_fresh(x,state),timeout=20))
 require(s['world']['map']=='023' and set(s['world']['pets'])=={'0:0','1:0','1:2','1:3','1:4','1:5'},'Only verified fresh active208 roster')
 x.report['growth_cycles']=[{}];x.save()
 x.hooks=growth_hooks(x,s,cycle_index=0);x.segment.ROOT_REVIEWED=True
 result=x.segment.run_growth_once(x,hooks=x.hooks,enabled=True,prepared_active=True,cycle_index=0,map_id='023',recall_only=True)
 require(result['status']=='business_segment_observed' and result['attack_count']==0 and not result.get('summon') and not result.get('attack') and result.get('recall'),'Exactly one normal recall with no attack or summon')
 x.snapshot('growth_before_close');x.report['status']='observed_requires_root_review';x.save()

def main():
 global reference
 require(ROOT_REVIEWED is True,'Candidate disabled pending root review/pins; no execution authorization')
 require(type(REFERENCE)is str and REFERENCE.startswith('var/')and DEPLOY is not None and DEPLOYMENT_PURPOSE,'TODO root final deployment binding and pins')
 reference=module('t1683_fixed931_predecessor',REFERENCE)
 require(sys.argv[1:]in(['--prepare'],['--execute']),'Explicit root command required')
 extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 m.metadata=partial(module('t1542_metadata',META).metadata,max_bytes=16*1024*1024)
 if sys.argv[1:]==['--prepare']:
  require(not any(p.exists()for p in(cfg.out,cfg.runtime,cfg.lease,cfg.released)),'Exclusive unused execution')
  r=read(DEPLOY);s=attest(r);require(subprocess.call(['git','diff','--quiet',r['source_commit'],head,'--','gateway'],cwd=ROOT)==0,'New loaded product required')
  now=dt.datetime.now(dt.timezone.utc);r.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY))
  put(cfg.runtime,r);put(cfg.lease,dict(owner='root',status='active',character='1707120702',slot=2,phase='slot2_recall_only023',mode=cfg.mode,purpose=PURPOSE,**BUDGET,source_commit=head,wrapper_sha256=sha(ROOT/SELF),script_sha256=sha(ROOT/ENVELOPE),runtime_sha256=sha(cfg.runtime),issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=180)).isoformat(),gateway_pid=r['gateway_pid'],before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],expected_end='One strict fresh slot2/023 existing active208 entry; one normal recall only; zero attack/summon/move/gate/learn/allocation/cast/pickup/resync; preserve partial and normal owned close within180s'))
  print(json.dumps(dict(status='prepared',game_POSTs=0,offline_epoch=s['epoch'])));return 0
 runtime,lease=read(cfg.runtime),read(cfg.lease);now=dt.datetime.now(dt.timezone.utc)
 require(not cfg.out.exists()and lease['owner']=='root'and lease['status']=='active'and type(lease['slot'])is int and lease['slot']==2 and lease['character']=='1707120702'and lease['mode']==cfg.mode and lease['purpose']==PURPOSE and lease['phase']=='slot2_recall_only023','Exact unused slot2 growth scope')
 require(all(type(lease[k])is int and lease[k]==v for k,v in BUDGET.items())and type(lease['gateway_pid'])is int and lease['gateway_pid']==runtime['gateway_pid'],'Exact finite budget/process')
 require(lease['source_commit']==runtime['execution_source_commit']==head and runtime['driver_source_sha256']==source and lease['wrapper_sha256']==sha(ROOT/SELF)and lease['script_sha256']==sha(ROOT/ENVELOPE)and lease['runtime_sha256']==sha(cfg.runtime)and runtime['deployment_sha256']==sha(DEPLOY),'Frozen source/runtime')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==runtime['attested_at_utc']and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0)and 0<=(now-issued).total_seconds()<120 and now<expires and (expires-issued).total_seconds()==180,'Fresh finite root lease')
 s=attest(runtime);require(all(reference.equal(s[k],runtime['offline_state'][k])for k in('mode','phase','epoch','retry','world','pending','transport')),'Offline context changed')
 require(type(lease['before_offline_epoch'])is int and lease['before_offline_epoch']==s['epoch'] and reference.equal(lease['before_last_close'],s['transport']['last_close']),'Lease must bind exact fresh offline epoch and complete previous close')
 runtime['active_lease_sha256']=sha(cfg.lease);Session=build_session(runtime,lease)
 raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);cfg.out.mkdir();clock=cross.clock()
 report=dict(prior_execution_transitive_import_runtime_pin_verified=False,opaque_evidence_sha256={p:read(PINS)[p]for p in reference.OPAQUE_EVIDENCE},tool='T1776',status='running',raw_offset=offset,actual_game_server=True,synthetic_events=False,clock_start=clock,observed_start_utc=clock['utc'],source_commit=head,gateway_pid_attested=runtime['gateway_pid'],ended_offline=False,normal_close_verified=False)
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
   x=Session(browser.new_page(viewport={'width':1440,'height':1100}),cfg.out,report,extra_sources=extra);run_growth(x,raw)
  except Exception as e:
   report.update(status='failed',failure=safe_failure(e))
   if x is not None:
    try:x.snapshot('root_failed_current')
    except Exception:pass
  finally:
   try:
    if x is not None:
     try:x.close()
     except Exception as e:report.update(status='failed_cleanup',cleanup_error=dict(type=type(e).__name__,message=str(e)[:500]if isinstance(e,AssertionError)else''))
    report['clock_end']=cross.clock();report['observed_end_utc']=report['clock_end']['utc'];report['root_action_required']=not report.get('normal_close_verified',False)
    def save():(cfg.out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    save()
    try:
     end=m.complete_offset(raw);require(offset<=end and end-offset<=32*1024*1024,'Bounded original raw capture')
     with raw.open('rb')as f:f.seek(offset);b=f.read(end-offset)
     (cfg.out/'packets.ndjson').write_bytes(b);report['raw_sha256']=hashlib.sha256(b).hexdigest()
    except Exception as e:report['raw_archive_error']=type(e).__name__;report['status']='failed_archive'
    try:report['source_hashes_stable']=sources()[1]==source
    except Exception as e:report['source_hashes_stable']=False;report['source_audit_error']=type(e).__name__
    report['tail_requires_root_review']=True
    report['within_root_budget']=cross.clock()['monotonic_ms']-report['clock_start']['monotonic_ms']<=180000;save()
   finally:browser.close()
 print(json.dumps({k:report.get(k)for k in('status','failure','normal_close_verified','ended_offline','source_hashes_stable','within_root_budget')}))
 return 0 if report['status']=='observed_requires_root_review'and report.get('normal_close_verified')and report.get('source_hashes_stable')and report.get('within_root_budget')else 1
if __name__=='__main__':raise SystemExit(main())
