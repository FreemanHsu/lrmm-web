"""Build pure evidence/query design. Does not call a query tool."""
import json,hashlib,subprocess
from pathlib import Path
root=Path('/Users/jun/Repos/lrmm-web');out=root/'var/t1209'
r=json.loads((root/'var/t1201-prepared01/report.json').read_text());steps=[x for x in r['steps']if x['step']=='refined_recovered'];assert len(steps)==1
s=steps[0]['state'];inv=s['world']['inventory'];assert s['epoch']==810
assert not any(x['item']==8114 for x in inv['pocket'].values())
assert inv['pocket']['14']==dict(slot=14,item=1018,count=94,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
a=json.loads((out/'candidate-rows.json').read_text());src=next(x for x in a['rows']if x['item']==8114);fields=[f for f in src['fields']if f!='name'];assert len(fields)==49
query=('SELECT '+','.join('COALESCE(i.`'+f+'`,-1)'for f in fields)+',(SELECT COUNT(*) FROM S_Data.s_item d WHERE d.idx=8114),(SELECT COUNT(*) FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=8114),COALESCE((SELECT e.effective_type FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=8114 LIMIT 1),-1),COALESCE((SELECT e.effective_sub_type FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=8114 LIMIT 1),-1),COALESCE((SELECT e.effective_value FROM S_Data.s_ItemEffectiveData e WHERE e.item_idx=8114 LIMIT 1),-1) FROM S_Data.s_item i WHERE i.idx=8114 ORDER BY i.idx LIMIT 2;')
assert len(query.encode())<12000 and '\n'not in query
(out/'future-fixed-query.sql').write_text('-- DESIGN ONLY; root deferred this query. Not executed or implementation authorization.\n'+query+'\n')
obj=dict(status='offline_dependency_review_only',main_head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),config_query_deferred_by_root=True,fields=fields+['item_count','effect8114_count','effect8114_type','effect8114_sub_type','effect8114_value'],expected=[[int(src['fields'][f])for f in fields]+[1,1,9,3,110]],source_item_offset=src['offset'],source_effect_offset=src['effects'][0]['offset'],query_sha256=hashlib.sha256(query.encode()).hexdigest(),current_evidence=dict(path='var/t1201-prepared01/report.json',sha256=hashlib.sha256((root/'var/t1201-prepared01/report.json').read_bytes()).hexdigest(),step='refined_recovered',epoch=s['epoch'],inventory8114=[],candidate1018=inv['pocket']['14'],excluded1027=inv['pocket']['13'],source_scope='root accepted report snapshot; no new login or independent full live audit'))
(out/'dependency-facts.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
print('PASS exact8114 original54 fields, query design only, actual810 source absence and ordinary1018x94')
