"""Read-only root adapter audit with actual804 evidence and synthetic future state."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
import ast,hashlib,importlib.util,json
from copy import deepcopy
from datetime import datetime,timedelta
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[ROOT/'var/t1201_cross_entry.py',ROOT/'var/t1201_root_runner01.py',ROOT/'var/t1176-prepared02/report.json',ROOT/'var/t1176-prepared02/root-audit.json',ROOT/'var/t1176-prepared02/packets.ndjson']
pins={str(p.relative_to(ROOT)):sha(p) for p in inputs}
spec=importlib.util.spec_from_file_location('cross',inputs[0]);cross=importlib.util.module_from_spec(spec);spec.loader.exec_module(cross)
r=json.loads(inputs[2].read_text());a=json.loads(inputs[3].read_text());fresh=deepcopy(cross.unique(r,'root_failed_current'))
fresh['epoch']=807;fresh['entry_generation']=1;fresh['world']['skill_effects']['epoch']=807;fresh['world']['skill_effects']['known_absent']=[]
from test_self_effect_family_live import EXISTING_TIMERS
for group,rs in fresh['world']['inventory'].items():
 for row in rs.values():
  if (group,row['item']) in EXISTING_TIMERS:row['duration']-=3600 if group=='pocket' else 2
start=datetime.fromisoformat(r['observed_end_utc'])+timedelta(hours=2)
kw=dict(current_start=dict(utc=start.isoformat(),monotonic_ms=1000),current_fresh=dict(utc=(start+timedelta(seconds=5)).isoformat(),monotonic_ms=6000))
checks=[]
def check(name,fn,reject=False):
 try:result=fn()
 except (AssertionError,ValueError,KeyError) as e:
  assert reject,(name,str(e));checks.append(dict(name=name,rejected=True,reason=str(e)));return
 assert not reject,name
 checks.append(dict(name=name,accepted=True));return result
before=json.dumps([r,a,fresh,kw],sort_keys=True)
proof=check('actual804_from876_with_synthetic_long_offline_fresh',lambda:cross.from_876(r,a,fresh,**kw))
assert before==json.dumps([r,a,fresh,kw],sort_keys=True)
for name,edit in [
 ('raw_sha',lambda r,a,s,k:r.__setitem__('raw_sha256','0'*64)),
 ('audit_status',lambda r,a,s,k:a.__setitem__('status','unreviewed')),
 ('normal_close',lambda r,a,s,k:a.__setitem__('normal_close_verified',False)),
 ('wrong_failure',lambda r,a,s,k:r['failure'].__setitem__('message','other')),
 ('old_tail_changed_inventory',lambda r,a,s,k:cross.unique(r,'root_failed_current')['world']['inventory']['pocket']['15'].__setitem__('count',8)),
 ('fresh_old876',lambda r,a,s,k:s['world']['inventory']['pocket']['15'].__setitem__('count',8)),
 ('fresh_old201',lambda r,a,s,k:s['world']['inventory']['pocket']['19'].__setitem__('option',4)),
 ('fresh_old8593',lambda r,a,s,k:s['world']['inventory']['pocket']['1'].__setitem__('count',92)),
 ('fresh_GP',lambda r,a,s,k:s['world']['player'].__setitem__('gold',0)),
 ('fresh_budget',lambda r,a,s,k:s['world']['player'].__setitem__('budget',7)),
 ('fresh_effect',lambda r,a,s,k:s['world']['player'].__setitem__('effects',[dict(kind=29,slot=14)])),
 ('timer_expired',lambda r,a,s,k:s['world']['inventory']['pocket']['0'].__setitem__('duration',0)),
 ('equipped_spends_offline',lambda r,a,s,k:s['world']['inventory']['equipment']['1'].__setitem__('duration',1)),
 ('UTC_drift',lambda r,a,s,k:k['current_fresh'].__setitem__('monotonic_ms',2000)),
]:
 rr,aa,ss,kk=map(deepcopy,(r,a,fresh,kw));edit(rr,aa,ss,kk)
 check(name,lambda:cross.from_876(rr,aa,ss,**kk),True)
# Review the actual outer report/audit SHA gate without importing any wrapper
# attestation/transport. Only reviewed_predecessor AST is executed, with reads
# redirected in memory for deliberate corruptions; no file mutation.
tree=ast.parse(inputs[1].read_text());fn=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='reviewed_predecessor')
code=compile(ast.Module(body=[fn],type_ignores=[]),str(inputs[1]),'exec')
for name,edit in [('valid_outer_pins',None),('wrong_audit_report_sha',lambda rr,aa:aa.__setitem__('report_sha256','0'*64)),('wrong_audit_raw_sha',lambda rr,aa:aa.__setitem__('raw_sha256','0'*64)),('changed_report_without_updated_audit',lambda rr,aa:rr.__setitem__('normal_close_verified',False))]:
 rr,aa=deepcopy(r),deepcopy(a)
 if edit:edit(rr,aa)
 def read(path):return deepcopy(rr if path.name=='report.json' else aa)
 ns=dict(ROOT=ROOT,read=read,sha=sha,require=cross.require);exec(code,ns)
 check(name,ns['reviewed_predecessor'],edit is not None)
# Generalized entry->last comparison allows ONLY the separate audited business
# poststate to be baseline; modifying an entry timer still fails before compare.
entry=deepcopy(cross.unique(r,'refined_recovered'));last=deepcopy(cross.unique(r,'root_failed_current'));entry['world']['inventory']['pocket']['0']['duration']+=1
check('entry_timer_value_mismatch',lambda:cross.compare_fresh(last,entry,fresh,anchor_68_received_ms=proof['timer_origin']['raw68_received_ms'],historical_intervals=[dict(start=r['observed_start_utc'],end=r['observed_end_utc'],source='actual')],**kw),True)
assert all(sha(ROOT/p)==v for p,v in pins.items())
out=dict(status='finite_root_adapter_review_passed',scope='actual804 + synthetic future; no actual877 acquisition or fresh observed',source_sha256=pins,positive=proof,checks=checks,inputs_unchanged=True)
(ROOT/'var/t1200/root-adapter-result.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(dict(status=out['status'],checks=len(checks),adapter_sha256=pins['var/t1201_cross_entry.py'])))
