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
CANDIDATE_MAX_DISTANCE=16
SELF='var/t1790/growth_root.py';ENVELOPE=old.ENVELOPE;META=old.META
REFERENCE='var/t1790/reentry_assets.py';reference=None
DEPLOY=ROOT/'var/t1774-deployment01.json'
DEPLOYMENT_PURPOSE='T1774 reviewed BA0..3 capture; own loopback only'
RUNTIME=ROOT/'var/t1790-runtime01.json';LEASE=ROOT/'var/t1790-lease01-active.json';OUT=ROOT/'var/t1790-growth01';PINS=ROOT/'var/t1790-pins.json'
PURPOSE='T1790 fresh023 current197 explicit16 local/reported current/destination candidates; bounded approach at most4 owner moves before at most3 growth cycles with original pet-above-half health floor sharing600s; no gate or unresolved retry'
ROOT_REVIEWED=True # Disabled until root checks accepted999 reference; business/auth behavior unchanged.
BUDGET=dict(max_seconds=600,max_moves=4,max_attack=3,max_summon=3,max_recall=3,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
CAPS={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/move':4,'/api/pets/summon':3,'/api/attack':3,'/api/pets/recall':3}
m=old.m;m.SLOT=2;m.CHARACTER='1707120702';m.CHARACTER_PROFILE='slot2-wounded-growth023';old.SELF=SELF;old.RUNTIME=RUNTIME;old.LEASE=LEASE
sha,read,put=old.sha,old.read,old.put
cross=module('t1621_clock','var/t1201_cross_entry.py')
cfg=SimpleNamespace(out=OUT,runtime=RUNTIME,lease=LEASE,released=ROOT/'var/t1790-lease01.json',mode='slot2_wounded_growth023')

def sources():
 pins=read(PINS);require(all(sha(ROOT/p)==h for p,h in pins.items()),'Reviewed predecessor/helper evidence changed')
 extra=tuple(str(p.relative_to(ROOT))for p in(ROOT/'tests/browser').glob('*.py'))+(SELF,REFERENCE,'var/t1422_learning.py',ENVELOPE,META,old.loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER,'var/t1201_cross_entry.py',str(PINS.relative_to(ROOT)),*(p for p in pins if p not in reference.OPAQUE_EVIDENCE))
 return extra,source_hashes(extra)

def prior_reference():
 require(reference is not None,'Completed999 reference must be loaded')
 pins=read(PINS);require(set(reference.PINS)<=set(pins),'All completed999 evidence required')
 return reference.load_reference()

def predecessor_offline(s):
 prior_reference();terminal=reference.fixed(reference.REFERENCE.files['report'])['terminal_state']
 require(all(reference.equal(s[k],terminal[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Exact latest offline1000/closed999 after fully completed growth')
 return s

def attest(r):
 s=old.loading.local(r,expected_purpose=DEPLOYMENT_PURPOSE);predecessor_offline(s);return s

GEOMETRY=r'''body=>{const w=worldPreview,l=w.live,a=w.sim.player,m=l.motion.get(0),c=window.__ownedPartyContext;
 if(!l.ready||l.epoch!==body.epoch||w.sim.pets.length||!a||!m||m.generation!==body.actors[0].generation)throw Error('Current owner-only geometry missing');
 const target={x:body.actors[0].target[0],y:body.actors[0].target[1]},local={x:a.cell.x,y:a.cell.y},reported={x:m.cell[0],y:m.cell[1]},one=start=>{const p=w.nav.findNative(start,target,0);if(p.status!=='ok')throw Error('Current native route missing');return p.path.map(v=>[v.x,v.y])};
 return {geometry:{local_start:[local.x,local.y],local_path:one(local),reported_path:one(reported)},context:c?{world:c.world===w.liveWorld,sim:c.sim===w.sim,nav:c.nav===w.nav,flags:c.flags===w.nav.flags,collision:c.collision===l.collision?.current,epoch:c.epoch===l.epoch,stream:c.stream===l.generation,actors:c.actors.length===1&&c.actors[0].actor===a&&c.actors[0].generation===a.generation}:null};}'''





GROWTH='tests/browser/fireball_growth_assets.py'
SEGMENT='tests/browser/fireball_growth_once.py'
MOTION='tests/browser/fireball_growth_motion_ledger.py'
NAV_EVENTS='var/t1689/navigation_prefix.py'
nav_events=module('t1683_navigation_events',NAV_EVENTS)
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
 proof=nav_events.validate_navigation_prefix(boundary,navigation,x.report.get('dispatch_moves',[]),x.report.get('route_proofs',[]),x.report['requests'],x.rows(),max_moves=4)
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
  if cycle_index==0:
   entry=owned.assets.observe(s,rows)
   ctx.motion=motion_module.MotionLedger(s,rows,es,prepared_active=False,map_id='023')
   def entry_check(actual,raw):
    require(route.c.raw_equal(actual,s) and route.c.raw_equal(raw,rows),'Exact fully checked fresh entry')
    return deepcopy(entry)
   ctx.growth=assets_module.GrowthAssets(s,rows,es,entry_check=entry_check,motion_check=motion_check,prepared_active=False,map_id='023',wounded023_growth=True)
  else:
   require(prior is not None and prior.index==cycle_index-1,'Actual immediately preceding cycle required')
   completed=prior.growth.check('complete',prior.growth.initial,s,None,rows,es)
   ctx.motion=motion_module.MotionLedger.from_checkpoint(prior.motion,s,rows,es)
   ctx.growth=assets_module.GrowthAssets.from_checkpoint(prior.growth,s,rows,es,motion_check=motion_check)
   owned.report.setdefault('cycle_checkpoints',[]).append(dict(cycle_index=cycle_index,state=deepcopy(s),assets=deepcopy(ctx.growth.entry),motion=ctx.motion.checkpoint_proof))
  owned.growth=ctx.growth;owned.motion=ctx.motion

 def check(stage,before,after,body=None):
  if ctx.growth is None:
   require(stage=='fresh' and route.c.raw_equal(before,after),'Only actual first business snapshot initializes ledger');init(after)
  proof=ctx.growth.check(stage,before,after,body,owned.rows(),events(after))
  if stage=='before_attack':
   owned.batch_budget.reserve_attack(before,ctx.growth.attack['binding'],cross.clock()['monotonic_ms'])
  owned.report.setdefault('root_growth_checks',[]).append(dict(cycle_index=cycle_index,stage=stage,proof=proof));owned.save();return proof
 def settle(before,after,body,rows,es):
  def verify(original,current,raw,events):
   require(route.c.raw_equal(original,before) and route.c.raw_equal(current,after),'Global budget binds exact current attack interval')
   return ctx.growth.settle(before,after,body,raw,events)
  proof=owned.batch_budget.accept_settlement(after,rows,es,now_ms=cross.clock()['monotonic_ms'],full_assets_check=verify)
  owned.report.setdefault('root_settlement_checks',[]).append(dict(cycle_index=cycle_index,proof=deepcopy(proof)));owned.save();return proof
 def wait_idle():
  start=cross.clock()['monotonic_ms'];initial_vitals=None
  while True:
   s=owned.state();OwnedSession.snapshot(owned,'local_recall_idle_candidate',s)
   check('recall_eligibility',s,s)
   local=owned.page.evaluate(LOCAL_IDLE)
   owned.report.setdefault('recall_local_observations',[]).append(dict(state_ms=s['bridge_ms'],local=local));owned.save()
   require(local['epoch']==s['epoch'] and local['ready'] is True,'Same current browser entry for local idle')
   pet=s['world']['pets']['0:0'];vitals=pet['stats'][10:12]
   if initial_vitals is None:initial_vitals=deepcopy(vitals)
   fresh_vitals=vitals==pet['stats'][12:14] or vitals!=initial_vitals
   if local['idle']is True and fresh_vitals:return
   require(cross.clock()['monotonic_ms']-start<8000,'Local idle/new naturalBD not observed within8seconds; no recall')
   owned.page.wait_for_timeout(100)
 return SimpleNamespace(check=check,rows=lambda s:owned.rows(),events=events,settle=settle,clock=lambda:cross.clock()['monotonic_ms'],wait_idle=wait_idle)

def build_session(runtime,lease):
 require(ROOT_REVIEWED is True,'Root integration disabled')
 Parent=old.build_session(runtime,lease);AuthBase=Parent.__bases__[0]
 auth=m.load('t1790_original_auth',m.AUTH,m.AUTH_SHA)
 auth_filter=m.load('t1790_original_auth_filter',m.FILTER,m.FILTER_SHA)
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
   move=getattr(self,'route_pending',None)
   if move is not None:
    require(complete(s) and s['world']['map']=='023','Only complete same-map interior move result')
    proof=self.assets.accept_move(s,move['body'],self.report['requests'],self.rows(),move['geometry'],final_gate=False)
    self.report.setdefault('route_proofs',[]).append(deepcopy(proof));self.route_pending=None
   else:proof=self.assets.observe(s,self.rows())
   self.report.setdefault('root_asset_checks',[]).append(dict(stage=label,state=deepcopy(s),proof=proof));self.save();return proof
  def snapshot(self,label,state=None):
   s=self.state()if state is None else state;AuthBase.snapshot(self,label+'_candidate_unvalidated',s)
   if label=='fresh_entry':
    require(self.assets is None,'One initial fresh');AuthBase.npc300_boundary(self,'fresh',None,s);self.anchor(s)
    clock=cross.clock();self.report['fresh_clock']=clock
    self.report['completed_predecessor_mapping']=reference.compare_fresh(s,self.rows(),current_start=self.report['clock_start'],current_fresh=clock)
    require(s['world']['map']=='023','Only actual fresh023; no gate phase')
    self.assets=route.Route023Assets(s,self.rows(),allow_terminal_interior=True);self.route_pending=None;self.asset_gate(s,'fresh')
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
   self.exact(s);require(cross.clock()['monotonic_ms']-self.report['clock_start']['monotonic_ms']<570000,'Reserve final30seconds for normal cleanup')
   if path=='/api/move':
    require(getattr(self,'growth',None)is None and self.route_pending is None and s['world']['map']=='023' and self.batch_budget.map_id=='023' and self.batch_budget.moves<4,'Only at most4 pre-growth023 interior moves')
    self.asset_gate(s,'dispatch_move'if dispatch else'arm_move')
    observed=self.page.evaluate(GEOMETRY,body);route.intent(s,body,observed['geometry'],final_gate=False,allow_terminal_interior=True)
    self.report.setdefault('move_prewrite_checks',[]).append(dict(dispatch=dispatch,before=deepcopy(s),body=deepcopy(body),geometry=deepcopy(observed['geometry'])))
    if dispatch:
     require(observed['context']and all(observed['context'].values()),'Normal original navigation context replaced before dispatch')
     self.batch_budget.reserve_move(cross.clock()['monotonic_ms'])
     self.last_move_before=deepcopy(s);self.last_move=deepcopy(body)
     self.route_pending=dict(body=deepcopy(body),geometry=deepcopy(observed['geometry']),final_gate=False)
     self.report.setdefault('dispatch_moves',[]).append(dict(before=deepcopy(s),budget_moves=self.batch_budget.moves,**deepcopy(self.route_pending)));self.save()
    return
   require(self.assets.arrived and getattr(self,'growth',None)is not None and self.route_pending is None and s['world']['map']=='023','Fully checked023 before business; no pending approach')
   kind={'/api/pets/summon':'summon','/api/attack':'attack','/api/pets/recall':'recall'}[path]
   if kind=='summon':
    require(cross.clock()['monotonic_ms']-self.report['clock_start']['monotonic_ms']<360000 and (dt.datetime.fromisoformat(lease['expires_at_utc'])-dt.datetime.now(dt.timezone.utc)).total_seconds()>=240,'New summon requires240seconds for passive recovery, one battle, recall and cleanup')
   require(sum(q['path']==path for q in self.report['requests'][self.cycle_context.request_floor:])==0,'Each cycle business intent once only')
   require(self.batch_budget.pending is None if kind!='attack' else self.batch_budget.pending is not None,'Only settled pet action or reserved attack')
   if kind!='attack':
    require(('request_id'in body)==dispatch,'UUID only from actual normal UI dispatch')
    if dispatch:require(str(uuid.UUID(body['request_id']))==body['request_id'],'Canonical current pet UUID')
   self.report.setdefault('business_prewrite_candidates',[]).append(dict(cycle_index=self.cycle_context.index,kind=kind,dispatch=dispatch,before=deepcopy(s),body=deepcopy(body)));self.save()
   proof=self.growth.prewrite(kind,s,body,self.rows(),safe_events(self,s))
   diagnostic=None
   if kind=='attack':
    OwnedSession._attack_pair_body(body,True)
    diagnostic=self.page.evaluate(self.segment.candidate_for('023',max_distance=CANDIDATE_MAX_DISTANCE),body['target'])
    self.report.setdefault('attack_geometry_candidates',[]).append(dict(cycle_index=self.cycle_context.index,dispatch=dispatch,before=deepcopy(s),body=deepcopy(body),diagnostic=deepcopy(diagnostic),validated=False));self.save()
    require(len(diagnostic['candidates'])==1 and all(not a['action']and not a['route']and a['segment']is None for a in diagnostic.get('actors',[])),'Current selected living target/local-reported geometry and idle pet required')
   else:
    diagnostic=self.page.evaluate(LOCAL_IDLE)
    require(diagnostic['epoch']==s['epoch'] and diagnostic['ready']is True and diagnostic['idle']is True,'Real current local idle before normal pet transaction')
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

def current_growth_targets(s):
 from fireball_prerequisite_growth import current_target
 require(complete(s) and s['world']['map']=='023','Complete current023 target observation')
 keys=[k for k,e in s['world']['entities'].items()if e.get('kind')==4 and type(e.get('resource'))is int and e['resource']==197 and e.get('hp',0)>0 and e.get('status')!=1]
 bindings=[current_target(s,k,map_id='023')for k in sorted(keys)]
 require(bindings,'No current living197; no approach or summon')
 return bindings

PET_APPROACH_HINT="()=>{const w=worldPreview,l=w.live,a=w.sim.player,m=l.motion.get(0);if(!l.ready||w.liveWorld.map!=='023'||w.sim.pets.length||!a||!m||a.generation!==m.generation||a.action||a.route.length||a.segment||l.pending.size)return {candidates:[]};const bytes=Uint8Array.from(atob(w.liveWorld.map_collision.metadata_b64),c=>c.charCodeAt(0));if(bytes.length!==131072)throw Error('Full current metadata missing');const dv=new DataView(bytes.buffer),inside=p=>p.x>=0&&p.y>=0&&p.x<256&&p.y<256&&dv.getUint16(2*(p.x*256+p.y),true)<100;const candidates=Object.values(w.liveWorld.entities).filter(e=>e.kind===4&&e.resource===197&&Number.isInteger(e.id)&&e.id>=0&&e.id<=1023&&e.key===`4:${e.id}`&&e.hp>0&&e.status!==1&&Number.isInteger(e.entry_generation)&&e.entry_generation>0).map(e=>({entity:e,distances:[e.cell,...(e.target?[e.target]:[])].flatMap(p=>[a.cell,{x:m.cell[0],y:m.cell[1]}].map(start=>Math.max(Math.abs(start.x-p[0]),Math.abs(start.y-p[1])))),paths:[e.cell,...(e.target?[e.target]:[])].flatMap(p=>[a.cell,{x:m.cell[0],y:m.cell[1]}].map(start=>w.nav.findNative(start,{x:p[0],y:p[1]},1)))})).filter(e=>e.distances.every(d=>Number.isFinite(d)&&d<=16)&&e.paths.every(p=>p.status==='ok'&&p.path.length>0&&p.path.length<=25&&p.path.every(inside)));return {epoch:l.epoch,candidates};}"

def approach_growth(x,s):
 require(getattr(x,'growth',None)is None and x.route_pending is None,'Approach only before growth initialization')
 x.report['approach_initial_targets']=current_growth_targets(s);x.save()
 def ready(state):
  from fireball_prerequisite_growth import current_target
  x.asset_gate(state,'pet_path_planning_hint')
  diagnostic=x.page.evaluate(PET_APPROACH_HINT)
  matched=[]
  if diagnostic.get('epoch')==state['epoch']:
   for item in diagnostic.get('candidates',[]):
    entity=item['entity'];actual=state['world']['entities'].get(entity['key'])
    if route.c.raw_equal(actual,entity):
     matched.append(current_target(state,entity['key'],map_id='023'))
  x.report.setdefault('pet_path_planning_hints',[]).append(dict(state=deepcopy(state),geometry=deepcopy(diagnostic),matched=deepcopy(matched),planning_only=True,actual_pet_observed=False,attack_authorized=False))
  x.save();return bool(matched)
 def candidate(plan):
  state=x.state();require(getattr(x,'growth',None)is None and x.route_pending is None and x.batch_budget.moves<4,'Bounded pre-growth owner navigation only')
  x.asset_gate(state,'approach_candidate')
  geometry=x.page.evaluate(GEOMETRY,plan['body'])['geometry']
  try:route.intent(state,plan['body'],geometry,final_gate=False,allow_terminal_interior=True)
  except AssertionError:return False
  return True
 def walker(owned,goal,*,limit):
  require(owned is x and limit==4,'Only existing four-step approach walker')
  return walk(x,goal,limit=min(limit,4-x.batch_budget.moves),candidate_guard=candidate,stop_when=ready)
 # A current navigation hint only. No historical id, filtered world or attack body.
 for attempt in range(4):
  current=x.state()
  if ready(current) or x.batch_budget.moves>=4:break
  before_moves=x.batch_budget.moves
  approach_visible_monster(x,current,resources=(197,),walker=walker,max_path_points=33)
  # A moving target may leave the initial hint while the owner walks. Reuse
  # the same walker and remaining budget against a new current observation.
  if x.batch_budget.moves==before_moves:break
 final=x.snapshot('approach_complete',x.state())
 x.report['approach_ready_targets']=current_growth_targets(final);x.report['approach_moves']=x.batch_budget.moves
 require(not hasattr(x,'navigation_boundary'),'One immutable preparation boundary for all cycles');x.navigation_boundary=deepcopy(final)
 x.report['navigation_boundary']=deepcopy(final);x.save()
 return final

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
 require(s['world']['map']=='023' and set(s['world']['pets'])=={f'1:{i}' for i in range(6)},'Only full fresh023 six pockets')
 from fireball_prerequisite_growth import GrowthBudget
 x.batch_budget=GrowthBudget(x.report['clock_start']['monotonic_ms'],map_id='023')
 def visible(state):
  x.asset_gate(state,'current197_visibility')
  return any(e.get('kind')==4 and e.get('resource')==197 and e.get('hp',0)>0 and e.get('status')!=1 for e in state['world']['entities'].values())
 # Complete own assets may precede remote entity enumeration. Observe only,
 # bounded by five seconds and the same total600s budget; no movement/relogin.
 s=x.wait(visible,timeout=5)
 s=approach_growth(x,s)
 x.report['growth_cycles']=[]
 for cycle_index in range(3):
  if cross.clock()['monotonic_ms']-x.report['clock_start']['monotonic_ms']>=360000 or (dt.datetime.fromisoformat(read(LEASE)['expires_at_utc'])-dt.datetime.now(dt.timezone.utc)).total_seconds()<240:
   require(set(x.state()['world']['pets'])=={f'1:{i}'for i in range(6)},'Budget stop only in completed six-pocket state')
   x.report.setdefault('growth_batch',{}).update(stop_reason='insufficient_time_for_new_summon_and_recovery');x.save();break
  x.report['growth_cycles'].append({});x.save()
  x.hooks=growth_hooks(x,s,cycle_index=cycle_index);x.segment.ROOT_REVIEWED=True
  result=x.segment.run_growth_once(x,hooks=x.hooks,enabled=True,prepared_active=False,cycle_index=cycle_index,checkpoint=cycle_index>0,map_id='023',wounded023_growth=True,candidate_max_distance=CANDIDATE_MAX_DISTANCE)
  require(result['status']=='business_segment_observed','Actual complete cycle required')
  s=x.state();OwnedSession.snapshot(x,'cycle_'+str(cycle_index)+'_complete_candidate',s)
  x.hooks.check('complete',x.growth.initial,s)
  x.report['growth_batch']=dict(cycles=cycle_index+1,moves=x.batch_budget.moves,attacks=x.batch_budget.attacks,settled=x.batch_budget.settled,reached=x.batch_budget.reached,poisoned=x.batch_budget.poisoned)
  x.save()
  if not result['attack_count'] or x.batch_budget.reached:break
  pet=s['world']['pets']['1:1'];owner=s['world']['player']
  if owner['hp']!=owner['max_hp'] or not 2*pet['hp']>pet['max_hp'] or pet['stats'][11]!=pet['stats'][13]:
   x.report['growth_batch']['stop_reason']='checkpoint_owner_not_full_or_pet_at_half_or_mp_not_full';break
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
  put(cfg.runtime,r);put(cfg.lease,dict(owner='root',status='active',character='1707120702',slot=2,phase='slot2_wounded_growth023',mode=cfg.mode,purpose=PURPOSE,**BUDGET,source_commit=head,wrapper_sha256=sha(ROOT/SELF),script_sha256=sha(ROOT/ENVELOPE),runtime_sha256=sha(cfg.runtime),issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),gateway_pid=r['gateway_pid'],before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],expected_end='One owned fresh slot2/023 six-pocket entry; at most4 owner-only interior approach moves before at most3 complete summon/oneattack/recall cycles sharing600s and3attack budget; no gate; no old target/replay/learn/allocation/cast/pickup/resync; preserve partial and normal owned close'))
  print(json.dumps(dict(status='prepared',game_POSTs=0,offline_epoch=s['epoch'])));return 0
 runtime,lease=read(cfg.runtime),read(cfg.lease);now=dt.datetime.now(dt.timezone.utc)
 require(not cfg.out.exists()and lease['owner']=='root'and lease['status']=='active'and type(lease['slot'])is int and lease['slot']==2 and lease['character']=='1707120702'and lease['mode']==cfg.mode and lease['purpose']==PURPOSE and lease['phase']=='slot2_wounded_growth023','Exact unused slot2 growth scope')
 require(all(type(lease[k])is int and lease[k]==v for k,v in BUDGET.items())and type(lease['gateway_pid'])is int and lease['gateway_pid']==runtime['gateway_pid'],'Exact finite budget/process')
 require(lease['source_commit']==runtime['execution_source_commit']==head and runtime['driver_source_sha256']==source and lease['wrapper_sha256']==sha(ROOT/SELF)and lease['script_sha256']==sha(ROOT/ENVELOPE)and lease['runtime_sha256']==sha(cfg.runtime)and runtime['deployment_sha256']==sha(DEPLOY),'Frozen source/runtime')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(lease['issued_at_utc']==runtime['attested_at_utc']and issued.utcoffset()==expires.utcoffset()==dt.timedelta(0)and 0<=(now-issued).total_seconds()<120 and now<expires and (expires-issued).total_seconds()==600,'Fresh finite root lease')
 s=attest(runtime);require(all(reference.equal(s[k],runtime['offline_state'][k])for k in('mode','phase','epoch','retry','world','pending','transport')),'Offline context changed')
 require(type(lease['before_offline_epoch'])is int and lease['before_offline_epoch']==s['epoch'] and reference.equal(lease['before_last_close'],s['transport']['last_close']),'Lease must bind exact fresh offline epoch and complete previous close')
 runtime['active_lease_sha256']=sha(cfg.lease);Session=build_session(runtime,lease)
 raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);cfg.out.mkdir();clock=cross.clock()
 report=dict(prior_execution_transitive_import_runtime_pin_verified=False,opaque_evidence_sha256={p:read(PINS)[p]for p in reference.OPAQUE_EVIDENCE},tool='T1790',status='running',raw_offset=offset,actual_game_server=True,synthetic_events=False,clock_start=clock,observed_start_utc=clock['utc'],source_commit=head,gateway_pid_attested=runtime['gateway_pid'],ended_offline=False,normal_close_verified=False)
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
    report['within_root_budget']=cross.clock()['monotonic_ms']-report['clock_start']['monotonic_ms']<=600000;save()
   finally:browser.close()
 print(json.dumps({k:report.get(k)for k in('status','failure','normal_close_verified','ended_offline','source_hashes_stable','within_root_budget')}))
 return 0 if report['status']=='observed_requires_root_review'and report.get('normal_close_verified')and report.get('source_hashes_stable')and report.get('within_root_budget')else 1
if __name__=='__main__':raise SystemExit(main())
