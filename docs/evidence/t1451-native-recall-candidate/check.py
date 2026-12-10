"""AST-only candidate checks. No wrapper/module main imports or network."""
import ast, copy, datetime as dt, hashlib, json
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1451'
p=OUT/'w2_recall_candidate.py';text=p.read_text();tree=ast.parse(text)
# Execute only explicit pure value validators/constants; never main or loaders.
allowed={'ROOT','SELF','REFERENCE','COMPOSITION','COMPOSITION_SHA','PURPOSE','KEYS','BUDGET','OFFLINE_KEYS'}
nodes=[n for n in tree.body if isinstance(n,ast.Assign) and all(isinstance(t,ast.Name)and t.id in allowed for t in n.targets) or isinstance(n,ast.FunctionDef)and n.name in {'require','reference_shape','lease_end'}]
ns={'Path':Path,'dt':dt};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),ns)
results=[]
def case(name, fn):
 fn();results.append({'name':name,'passed':True})
def rejected(fn):
 try:fn()
 except AssertionError:return
 raise AssertionError('Expected rejection')
def shape():
 v={'owner':'root','purpose':ns['PURPOSE'],'paths':{k:'/not-created/'+k for k in ns['KEYS']},'pins':{k:'a'*64 for k in ns['KEYS']}}
 before=copy.deepcopy(v);assert ns['reference_shape'](v)==before and v==before
 for k in ns['KEYS']:
  b=copy.deepcopy(v);del b['pins'][k];rejected(lambda:ns['reference_shape'](b))
 for mutate in (lambda v:v.update(extra=1),lambda v:v.update(owner='other'),lambda v:v['pins'].update(w1_raw=True),lambda v:v['paths'].update(w1_raw='relative'),lambda v:v['pins'].update(w1_raw='A'*64)):
  b=copy.deepcopy(v);mutate(b);rejected(lambda:ns['reference_shape'](b))
case('exact_seven_reference_shape_no_files_created',shape)
def times():
 now=dt.datetime(2026,1,1,tzinfo=dt.timezone.utc)
 assert ns['lease_end'](now,now+dt.timedelta(seconds=900))==now+dt.timedelta(seconds=180)
 assert ns['lease_end'](now,now+dt.timedelta(seconds=37))==now+dt.timedelta(seconds=37)
 rejected(lambda:ns['lease_end'](now,now));rejected(lambda:ns['lease_end'](now,now-dt.timedelta(seconds=1)))
 rejected(lambda:ns['lease_end'](now,now.replace(tzinfo=dt.timezone(dt.timedelta(hours=1)))))
case('W2_180_clamped_to_real_W1_900_no_reset',times)
def static_order():
 main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
 initial_evidence=next(n.lineno for n in ast.walk(main)if isinstance(n,ast.Call)and ast.unparse(n.func)=='composition.evidence')
 attest_calls=[n.lineno for n in ast.walk(main)if isinstance(n,ast.Call)and ast.unparse(n.func)=='attest']
 assert initial_evidence<min(attest_calls)
 assert not (OUT/'w2-evidence-reference.json').exists()
 calls={ast.unparse(n.func)for n in ast.walk(main)if isinstance(n,ast.Call)}
 assert 'bundle.run'in calls and 'composition.compose'in calls and 'x.select_owned_character'in calls
 assert not {'base.main','base.run_steps','base.build','x.write','x.click'}&calls
 assert "'summon'"not in text and 'base.SELF ='not in text
case('missing_real_evidence_precedes_attest_and_only_existing_composition',static_order)
def closure():
 direct=json.loads((ROOT/'var/t1441/sources.json').read_text())
 # Actual direct pins taken from frozen composition syntax, not imported module.
 ct=ast.parse((ROOT/ns['COMPOSITION']).read_text())
 pins=next(ast.literal_eval(n.value)for n in ct.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='SOURCE_PINS'for t in n.targets))
 assert hashlib.sha256((ROOT/ns['COMPOSITION']).read_bytes()).hexdigest()==ns['COMPOSITION_SHA']
 assert all(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v for k,v in pins.items())
 assert 'base.m.AUTH' in text and 'base.m.FILTER'in text and 'base.loading.ENVELOPE'in text
case('frozen_composition_and_original_base_pins_current',closure)
def completion():
 # Replay just the post-close pure checks with synthetic request metadata.
 target=next(n for n in ast.walk(tree)if isinstance(n,ast.Try)and any(isinstance(s,ast.Assign)and any(isinstance(t,ast.Subscript)and ast.unparse(t)=="report['completion_bounds_verified']"for t in s.targets)for s in n.body))
 class H:
  @staticmethod
  def pair(a,b,limit):
   assert b-a<=limit
 namespace={'composition':type('C',(),{'h':H}),'proof':{'w1':{'clock_start':0}},'require':ns['require']}
 normal={'clock_start':700,'clock_end':870,'status':'observed_three_recalls_requires_root_review','requests':[{'path':k,'http_status':200}for k in ['/api/login','/api/characters/select',*(['/api/pets/recall']*3),'/api/logout']],'errors':[]}
 code=compile(ast.Module(body=[target],type_ignores=[]),str(p),'exec')
 r=copy.deepcopy(normal);exec(code,dict(namespace,report=r));assert r['completion_bounds_verified']is True
 for mutation in (lambda r:r.update(clock_end=901),lambda r:r.update(clock_start=600),lambda r:r['requests'].append({'path':'/api/resync','http_status':200}),lambda r:r['requests'][2].update(http_status=True),lambda r:r['requests'][2].update(http_status=500)):
  r=copy.deepcopy(normal);mutation(r);exec(code,dict(namespace,report=r));assert r['completion_bounds_verified']is False
 # A cleanup/operation failure is never overwritten by a completion failure.
 r=copy.deepcopy(normal);r.update(status='failed_cleanup',clock_end=901);exec(code,dict(namespace,report=r));assert r['status']=='failed_cleanup'
case('post_close_time_and_exact_six_HTTP_chain_preserves_failures',completion)
def cleanup():
 assert text.index('x.close()')<text.index("report['clock_end']")<text.index('end = base.m.complete_offset(raw)')
 assert 'finally:\n                browser.close()'in text
 assert text.index('source_guard()\n                    report')>text.index("report['raw_archive_error']")
 compile(tree,str(p),'exec')
case('cleanup_before_independent_raw_source_final_browser_close_and_syntax',cleanup)
print(json.dumps({'status':'passed','scope':'AST/pure synthetic only; no wrapper import/main/attest/files representing future evidence','checks':results},indent=2))
