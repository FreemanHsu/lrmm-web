from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
import sys,json,hashlib
root=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')];import test_pet_target_live as d
p=root/'var/t1090-pet18-other-actual02/report.json';r=json.loads(p.read_text());steps={z['step']:z['state'] for z in r['steps']};rows=d.read_rows(root/'var/t1090-pet18-other-actual02/packets.ndjson',0)
assert not r['errors'] and r['source_hashes_stable'] and r['ended_offline'] and r['normal_close_verified']
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/recall','/api/resync','/api/logout']
request=r['requests'][2]['body'];body={k:v for k,v in request.items() if k!='request_id'};before=steps['before_recall'];after=steps['recall_result']
life=d.preparation_lifecycle(before,rows);proof=d.positive_lifecycle(before,after,body,request['request_id'],life,rows,summon=False);assert proof==r['recall_proof']
for label in ('before_recall','recall_result','recovered','final_assets'):d.preparation_lifecycle(steps[label],rows)
x=SimpleNamespace(report={},save=lambda:None);d.positive_other_compare(x,after,steps['recovered'],'recovered');d.positive_other_compare(x,steps['recovered'],steps['final_assets'],'final')
assert d.full_assets(after['world'])==d.full_assets(steps['final_assets']['world'])
result=dict(status='root_remaining_recall_recovery_verified',source_commit=r['source_commit'],report_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),original_other_cast_repeated=False,request_counts=dict(login=1,select=1,recall=1,resync=1,logout=1,cast=0,summon=0),recall_receipt=proof['receipt'],comparisons=x.report,complete_decoded_assets_equal=True,fresh_caster_vitals=steps['fresh_entry']['world']['pets']['0:0']['stats'][10:14],pre_recall_vitals=before['world']['pets']['0:0']['stats'][10:14],final_pocket5_vitals=steps['final_assets']['world']['pets']['1:5']['stats'][10:14],normal_close=r['terminal_state']['transport']['last_close'],offline_epoch=r['terminal_state']['epoch'],global_active_vital_debt_resolved=False,sql_claim=False)
q=root/'var/t1101-root-audit01.json';assert not q.exists();q.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='comparisons'},ensure_ascii=False))
