import sys,json,copy,tempfile,importlib.util,ast,datetime as dt
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1074-route-continuation-review');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
spec=importlib.util.spec_from_file_location('r',ROOT/'var/t1060_root_runner.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r);r.CHARACTER='arlen1707';r.SLOT=0;r.CHARACTER_PROFILE='slot0-pocket8'
read=lambda p:json.loads((ROOT/p).read_text());route=read('var/t1068-route01/report.json');review=read('var/t1068-route01/root-audit.json');prepared=read('var/t1068-preparation03/report.json')
def ref(folder):return dict(report_path=str(folder/'report.json'),report_sha256=r.sha(ROOT/folder/'report.json'),audit_path=str(folder/'root-audit.json'),audit_sha256=r.sha(ROOT/folder/'root-audit.json'))
actual=dict(ref(Path('var/t1068-preparation03')),route=ref(Path('var/t1068-route01')))
s=r.preparation_baseline(actual,route['terminal_state']);assert s['epoch']==751 and s['world']['map']=='057'
results=[dict(case='actual_reference',accepted=True,returned_epoch=s['epoch'],map=s['world']['map'])]
def trial(name,fn,expected):
 try:fn();row=dict(case=name,accepted=True)
 except Exception as e:row=dict(case=name,accepted=False,error=type(e).__name__,message=str(e))
 results.append(row);assert row['accepted']==expected,row
with tempfile.TemporaryDirectory(dir=OUT) as temp:
 root=Path(temp);p=root/'var/t1068-preparation03';p.mkdir(parents=True)
 for file in ('report.json','root-audit.json'):(p/file).write_bytes((ROOT/'var/t1068-preparation03'/file).read_bytes())
 q=root/'var/t1068-route01';q.mkdir()
 def material(change=lambda x:None,alter=lambda x:None):
  doc=copy.deepcopy(route);change(doc);(q/'report.json').write_text(json.dumps(doc));a=copy.deepcopy(review);a['report_sha256']=r.sha(q/'report.json');(q/'root-audit.json').write_text(json.dumps(a));ref=copy.deepcopy(actual);ref['route'].update(report_sha256=a['report_sha256'],audit_sha256=r.sha(q/'root-audit.json'));alter(ref);return ref
 def last(doc):return next(x['state'] for x in doc['steps'] if x['step']=='root_failed_current')
 with patch.object(r,'ROOT',root):
  trial('wrong_route_report_sha',lambda:r.preparation_baseline(material(alter=lambda x:x['route'].update(report_sha256='0'*64)),route['terminal_state']),False)
  trial('wrong_route_audit_sha',lambda:r.preparation_baseline(material(alter=lambda x:x['route'].update(audit_sha256='0'*64)),route['terminal_state']),False)
  trial('extra_NPC',lambda:r.preparation_baseline(material(lambda x:x['requests'].insert(-1,dict(path='/api/npc/open',body={}))),route['terminal_state']),False)
  trial('wrong_map',lambda:r.preparation_baseline(material(lambda x:last(x)['world'].update(map='003')),route['terminal_state']),False)
  trial('wrong_close',lambda:r.preparation_baseline(material(lambda x:x['terminal_state'].update(epoch=754)),route['terminal_state']),False)
class Base:
 def save(self):pass
lease=dict(phase='route',script_sha256='pin',expires_at_utc='2099-01-01T00:00:00+00:00')
Owned=r.make_session(Base,None,None,None,SimpleNamespace(lease='fake-lease',lease_sha256='pin'),{},lease)
def owner():
 o=Owned.__new__(Owned);o.root_offline=route['terminal_state'];o.preparation=actual;o.prior_route_moves=4;o.resume=None;o.context=None;o.report=dict(requests=[dict(path='/api/characters/select')],errors=[])
 fresh=copy.deepcopy(s);fresh.update(epoch=753,entry_generation=s['entry_generation']+1,bridge_ms=s['bridge_ms']+10000,transport=dict(s['transport'],last_close=route['terminal_state']['transport']['last_close']))
 o.selections=[dict(context=dict(epoch=753,retry=0,last_close=fresh['transport']['last_close']))];return o,fresh
o,fresh=owner();trial('fresh057',lambda:o.npc300_boundary('fresh',None,fresh),True)
o,bad=owner();bad['world']['map']='003';trial('fresh_wrong003',lambda:o.npc300_boundary('fresh',None,bad),False)
o,fresh=owner();o.npc300_boundary('fresh',None,fresh);body=dict(epoch=753,actors=[dict(slot=0,generation=0,target=[175,82])]);original_sha=r.sha
with patch.object(r,'sha',side_effect=lambda p:'pin' if str(p) in (str(ROOT/'var/t1060_root_runner.py'),'fake-lease') else original_sha(p)):
 o.report['requests']=[dict(path='/api/move',body=body) for _ in range(135)]
 trial('140th_total_move',lambda:o.prewrite('/api/move',body,fresh,dispatch=True),True)
 o.report['requests'].append(dict(path='/api/move',body=body));trial('141st_total_move',lambda:o.prewrite('/api/move',body,fresh,dispatch=True),False)
 o.report['requests']=[];lease['expires_at_utc']='2000-01-01T00:00:00+00:00';trial('expired_total_time_before_write',lambda:o.prewrite('/api/move',body,fresh,dispatch=True),False)
# Execute only the exact main continuation-budget If AST, never main/preparer.
module=ast.parse((ROOT/'var/t1060_root_runner.py').read_text());main=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='main');block=next(n for n in main.body if isinstance(n,ast.If) and 'prior_route_elapsed_seconds' in ast.unparse(n));code=compile(ast.fix_missing_locations(ast.Module(body=[block],type_ignores=[])),'<exact-main-budget-block>','exec')
duration=(dt.datetime.fromisoformat(route['observed_end_utc'])-dt.datetime.fromisoformat(route['observed_start_utc'])).total_seconds();issued=dt.datetime(2026,12,9,tzinfo=dt.timezone.utc)
def budget(extra=0,claimed=None):
 env=dict(a=SimpleNamespace(phase='route'),runtime=dict(preparation=actual),ROOT=ROOT,read=r.read,dt=dt,require=r.require,lease=dict(prior_route_elapsed_seconds=duration if claimed is None else claimed,issued_at_utc=issued.isoformat(),expires_at_utc=(issued+dt.timedelta(seconds=1800-duration+extra)).isoformat()));exec(code,env)
trial('exact_remaining_time',lambda:budget(),True);trial('over_total1800',lambda:budget(1),False);trial('wrong_prior_duration',lambda:budget(claimed=0),False)
results.append(dict(case='budget_values',prior_seconds=duration,remaining_seconds=1800-duration))
print(json.dumps(results,indent=2))
