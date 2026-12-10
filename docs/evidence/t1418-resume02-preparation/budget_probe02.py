"""Pure arm/dispatch scope probe; no auth, browser, gateway or lifecycle claim."""
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
import importlib.util,json,datetime as dt
root=Path('/Users/jun/Repos/lrmm-web')
s=importlib.util.spec_from_file_location('t1418_scope_probe',root/'var/t1411_web.py');w=importlib.util.module_from_spec(s);s.loader.exec_module(w)
w.m.load=lambda *a:SimpleNamespace()
class Base:pass
w.m.make_session=lambda *a:Base
cfg=w.config('resume_pets');cfg.lease=root/'var/t1411-prepare_pets01-lease-active.json';cfg.runtime=root/'var/t1411-prepare_pets01-runtime.json'
lease=dict(wrapper_sha256=w.sha(root/w.SELF),expires_at_utc=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=180)).isoformat())
cls=w.build({},lease,cfg,SimpleNamespace());x=cls.__new__(cls)
x.cleanup_only=False;x.report=dict(requests=[],errors=[]);x.stage=1;x.check_assets=lambda *a:None
report=w.read(root/'var/t1411-prepare_pets01/report.json');state=deepcopy(next(q['state']for q in report['steps']if q['step']=='root_failed_current'))
path='/api/pets/summon';checks=[]
def body(slot):
 p=(0,6,7)[slot]
 return dict(epoch=state['epoch'],active_slot=slot,pocket_slot=p,expected_source=deepcopy(state['world']['pets']['1:'+str(p)]),expected_target=None)
b=body(1);x.intent=deepcopy(b);x.prewrite(path,b,state);x.prewrite(path,dict(b,request_id='11111111-1111-4111-8111-111111111111'),state,dispatch=True);checks.append('active1 arm+dispatch')
x.report['requests'].append(dict(path=path,body=b));x.stage=2;b=body(2);x.intent=deepcopy(b);x.prewrite(path,b,state);x.prewrite(path,dict(b,request_id='22222222-2222-4222-8222-222222222222'),state,dispatch=True);checks.append('active2 arm+dispatch')
def rejected(label,fn):
 try:fn()
 except AssertionError:checks.append(label);return
 raise AssertionError('Expected rejection: '+label)
x.stage=0;rejected('active0 replay rejected',lambda:x.prewrite(path,b,state))
x.stage=2;bad=deepcopy(b);bad['expected_source']['resource']=543;rejected('changed source rejected',lambda:x.prewrite(path,bad,state))
x.report['requests'].append(dict(path=path,body=b));x.stage=3;rejected('third summon rejected',lambda:x.prewrite(path,b,state))
result=dict(status='pure_scope_passed',checks=checks,wrapper_sha256=w.sha(root/w.SELF),game_POSTs=0,assets_tested_separately=True)
(root/'var/t1418/budget-probe02.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
