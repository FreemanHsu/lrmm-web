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

class CurrentActiveEntry:
 arrived=True
 def __init__(self,fresh,rows):
  self.fresh=deepcopy(fresh);self.rows=deepcopy(rows)
 def observe(self,s,rows):
  return entry_after.entry_after_fresh(self.fresh,self.rows,s,rows)
