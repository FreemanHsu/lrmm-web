"""Extract prior_reference only; in-memory markers, no evidence files/query."""
import ast,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];D=ROOT/'var/t1439'
def probe(path,pins,*,wrong_raw=False):
    tree=ast.parse(path.read_text());n=next(x for x in tree.body if isinstance(x,ast.FunctionDef)and x.name=='prior_reference')
    h='0'*64
    report=dict(raw_sha256=('1'*64 if wrong_raw else h),status='passed',normal_close_verified=True,source_hashes_stable=True,errors=[],steps=[dict(step='recovered',state=dict(world=dict(skills=[dict(skill=7,level=0,allocated_sp=0)],skill_points=8)))])
    inputs={'var/t1433-pins.json':pins,'var/t1422-learning01/report.json':report,'var/t1427/audit.json':dict(status='independent_single7_actual_verified',report_sha256=h,raw_sha256=h),'var/t1428-selected-save01.json':dict(complete=True,console_logged_out=True,offline_unchanged=True),'var/t1428-selected-save01-lease.json':dict(status='released',result_sha256=h)}
    def require(v,m):
        if not v:raise AssertionError(m)
    env=dict(ROOT=ROOT,PINS=ROOT/'var/t1433-pins.json',read=lambda p:inputs[str(Path(p).relative_to(ROOT))],sha=lambda p:h,require=require)
    exec(compile(ast.Module(body=[n],type_ignores=[]),'extracted-prior-reference','exec'),env)
    try:env['prior_reference']();return 'accepted'
    except AssertionError:return 'rejected'
old=D/'root-before-pins.py';current=ROOT/'var/t1433_single7.py'
keys=('var/t1422-learning01/report.json','var/t1422-learning01/packets.ndjson','var/t1427/audit.json','var/t1428-selected-save01.json','var/t1428-selected-save01-lease.json')
pins={k:'0'*64 for k in keys}
result=dict(synthetic=True,original_empty_pins=probe(old,{}),current_empty_pins=probe(current,{}),current_complete=probe(current,pins),current_missing_each={k:probe(current,{p:h for p,h in pins.items()if p!=k})for k in keys},current_wrong_sha=probe(current,dict(pins,**{keys[0]:'2'*64})),current_wrong_report_raw=probe(current,pins,wrong_raw=True))
assert result['original_empty_pins']=='accepted' and result['current_empty_pins']=='rejected' and result['current_complete']=='accepted'
assert all(v=='rejected'for v in result['current_missing_each'].values()) and result['current_wrong_sha']==result['current_wrong_report_raw']=='rejected'
(D/'pins-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
