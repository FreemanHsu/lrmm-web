"""Finite UI ordering tests; no browser, HTTP, lifecycle ACK, or live acceptance."""
import ast, copy, hashlib, json, sys
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_pet_target_live import preparation_lifecycle
from pet_summon_session import strict_equal
D=ROOT/'var/t1705'
r=json.loads((ROOT/'var/t1703-growth01/report.json').read_text())
rows=[json.loads(v) for v in (ROOT/'var/t1703-growth01/packets.ndjson').read_text().splitlines()]
states={v['step']:v['state'] for v in r['steps']}
old=states['growth_cycle_0_before_recall_candidate_unvalidated']
fresh=states['root_failed_current_candidate_unvalidated']
# Actual full six-pet lifecycle reconstruction, including real BD, no edited state.
for s in (old,fresh):preparation_lifecycle(s,rows)
assert old['world']['pets']['0:0']['hp']==178 and fresh['world']['pets']['0:0']['hp']==180
bd=[v for v in rows if old['bridge_ms']<v['received_ms']<=fresh['bridge_ms'] and v['data']=='bd000ab400']
assert len(bd)==1

def require(v,m):
    if not v:raise AssertionError(m)

def extract(path,name,nested=False):
    tree=ast.parse(path.read_text())
    return next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name)

def run(path,*,kind='recall',read_state=None,arm_change=False,dispatch_change=False,hook_error=False):
    start=copy.deepcopy(old)
    if kind=='summon':
        start=copy.deepcopy(r['growth_cycles'][0]['summon']['before'])
    observed=copy.deepcopy(read_state or (fresh if kind=='recall' else start))
    trace=[]; records=[];checks=[];result={};writes=[];armed=[]
    class Page:
        def locator(self,selector):
            class Locator:
                def select_option(self,value):trace.append(('select',selector,value))
                def text_content(self):trace.append(('preview',selector));return '当前首空口袋槽 1'
            return Locator()
    class X:
        report={'requests':[]}
        def panel(self,name):trace.append(('panel',name))
        def state(self):trace.append(('state',));return copy.deepcopy(observed)
        def save(self):pass
        def click(self,selector,path,expected,**kw):
            armed.append(copy.deepcopy(expected));trace.append(('arm',))
            target='0:0' if kind=='recall' else '1:1'
            current=copy.deepcopy(observed['world']['pets'][target])
            if arm_change:current['hp']+=1;current['stats'][10]+=1
            require(strict_equal(expected['expected_source'],current),'Current full pet prewrite selection differs')
            if dispatch_change:
                current['projection_revision']+=1
                require(strict_equal(expected['expected_source'],current),'Current full pet dispatch selection differs')
            writes.append(copy.deepcopy(expected))
            body=dict(copy.deepcopy(expected),request_id='synthetic-http-only')
            self.report['requests'].append(dict(path=path,body=body,http_status=200))
            return {'synthetic_transport_only':True}
    x=X()
    def record(label,s):records.append((label,copy.deepcopy(s)))
    def checked(stage,before,after,body):
        checks.append((stage,copy.deepcopy(before),copy.deepcopy(after),copy.deepcopy(body)))
        if hook_error:raise AssertionError('synthetic full-assets rejection')
        assert before==after==(start if path.name.endswith('.before.py') else observed)
        if kind=='recall':preparation_lifecycle(after,rows)
        return after
    env=dict(deepcopy=copy.deepcopy,require=require,strict_equal=strict_equal,x=x,p=Page(),record=record,
             checked=checked,initial=start,map_id='023',SUMMON='/api/pets/summon',RECALL='/api/pets/recall',result=result,
             wait_operation=lambda *a:copy.deepcopy(observed))
    for name in ['context','pet_action']:
        node=extract(path,name);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),str(path),'exec'),env)
    error=None
    try:env['pet_action'](kind,start)
    except AssertionError as e:error=str(e)
    return dict(error=error,trace=trace,records=records,checks=checks,writes=writes,armed=armed,result=result)

base=D/'fireball_growth_once.before.py';candidate=D/'fireball_growth_once.py'
# Original callback accepts the actually valid older snapshot; the strict arm
# then rejects its entire source against the observed post-UI state.
a=run(base)
assert a['error']=='Current full pet prewrite selection differs' and not a['writes'] and len(a['armed'])==1
(D/'original-reproduction.json').write_text(json.dumps(dict(error=a['error'],expected_hp=a['armed'][0]['expected_source']['hp'],current_hp=fresh['world']['pets']['0:0']['hp'],writes=0),indent=2)+'\n')
b=run(candidate)
assert b['error'] is None and len(b['writes'])==1
assert b['writes'][0]['expected_source']==fresh['world']['pets']['0:0']
assert b['records'][0][1]==old and b['records'][1][1]==fresh
assert b['trace'].index(('state',))>b['trace'].index(('preview','#pet-recall-preview'))
assert b['result']['recall']['before']==fresh and old['world']['pets']['0:0']['hp']==178
checks=['original_exact_full_source_arm_failure','actual_old_and_new_full_lifecycle_and_unique_BD','candidate_refreshes_entire_source_after_UI_and_preserves_old']
for change in ('arm_change','dispatch_change','hook_error'):
    v=run(candidate,**{change:True});assert v['error'] and not v['writes'] and len(v['armed'])<=1
    checks.append(change+'_zero_write_no_retry')
bad=copy.deepcopy(fresh);bad['epoch']+=1
v=run(candidate,read_state=bad);assert v['error'] and not v['armed']
checks.append('new_context_rejected_before_arm')
v=run(candidate,kind='summon');assert v['error'] is None and len(v['writes'])==1
assert v['trace'].index(('state',))>max(i for i,t in enumerate(v['trace']) if t[0]=='select')
checks.append('summon_uses_same_post_select_observation_order')
# Exactly one function changed; no wait/HTTP binding, stage caller, root registration changes.
a=ast.parse(base.read_text());b=ast.parse(candidate.read_text())
for tree in (a,b):
    node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='pet_action');node.body=[]
assert ast.dump(a)==ast.dump(b)
checks.append('only_pet_action_changed')
output=dict(status='finite_offline_passed',checks=checks,actual=dict(epoch=old['epoch'],before_ms=old['bridge_ms'],after_ms=fresh['bridge_ms'],hp_before=178,hp_after=180,bd=bd[0]),
            synthetic_ui_transport=True,actual_recall_sent=False,whole_assets_callback_not_reimplemented=True,
            source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (base,candidate,ROOT/'var/t1703-growth01/report.json',ROOT/'var/t1703-growth01/packets.ndjson')})
(D/'check-result.json').write_text(json.dumps(output,indent=2)+'\n');print(json.dumps(dict(status=output['status'],checks=len(checks))))
