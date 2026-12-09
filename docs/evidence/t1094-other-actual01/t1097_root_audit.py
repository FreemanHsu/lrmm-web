from pathlib import Path
from types import SimpleNamespace
import sys,json,hashlib
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')];import test_pet_target_live as d
p=root/'var/t1090-pet18-other-actual01/report.json';r=json.loads(p.read_text());steps={q['step']:q['state'] for q in r['steps']};x=SimpleNamespace(report={},save=lambda:None)
for a,b,label in [('recall_result_target','before_recall','before_remaining_recall'),('before_recall','failed_current','tail_natural_stats')]:d.positive_other_compare(x,steps[a],steps[b],label)
assert all(not q['protected_differences'] for q in r['positive_asset_observations'].values());assert r['cancel_zero_POST'] and r['hard_refresh_zero_POST'];assert r['cast_send_delta']=={'zone:send:152':1}
req=next(q['body'] for q in r['requests'] if q['path']==d.POSITIVE_PATH);body={k:v for k,v in req.items() if k!='request_id'}
raw=root/'var/t1090-pet18-other-actual01/packets.ndjson';rows=d.read_rows(raw,0);proof=d.positive_proof(steps['before_cast'],body,req['request_id'],rows,r['cast_receipt'],other_pet=True)
assert d.positive_verify(r['cast_receipt'],body,req['request_id'],proof,other_pet=True)=='result_observed'
audit=d.positive_other_mp_window(steps['before_cast'],steps['hard_refreshed'],rows,r['cast_receipt']);assert not audit['anomalies']
for before,after,field,index in [('before_summon','summon_result','summon_proofs',0),('before_summon_target','summon_result_target','summon_proofs',1),('before_recall_target','recall_result_target','recall_proofs',0)]:
 q=r[field][index];assert q['before_pets_sha256']==d.positive_digest(steps[before]['world']['pets']) and q['after_pets_sha256']==d.positive_digest(steps[after]['world']['pets']) and q['receipt']['status']=='confirmed'
result=dict(status='root_finite_other_cast_and_target_recall_verified',original_report_status=r['status'],report_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),cast_result='result_observed',raw_result=1,mp_window=audit,tail_assets=x.report,normal_close=r['normal_close_verified'],ended_offline=r['ended_offline'],remaining='active0 caster recall then recovery; no second cast',effect_claim=False,benefit_claim=False,save_claim=False,visual='Root viewed original normal-page other-pet-cast-result.png: target1/caster0 and MP16 result; no claimed pet effect',audit_correction='Initial ad-hoc audit expected integer cast_send_delta and stopped; actual schema is per-opcode dict, now checked exactly. No source/report changes or repeated game operation.')
q=root/'var/t1097-root-audit01.json';assert not q.exists();q.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('mp_window','tail_assets')},ensure_ascii=False))
