"""Prepare fixed807 text artifacts from repository evidence; no live imports."""
import ast,hashlib,json
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1367'
paths=['var/t1366/REVIEW.md','var/t1366/evidence.json','docs/CONTRACTS.md','docs/evidence/t783-dye-item-source.json','docs/evidence/t784-dye-config-01.json','tools/check_dye_configuration.py','tools/check_ordinary_purchase_configuration.py','tools/owned_console_query.py','docs/evidence/t1331-current-configuration01/t1331_current_configuration.py','docs/evidence/t1331-current-configuration01/t1331-current-configuration01.json']
sha=lambda x:hashlib.sha256(x).hexdigest()
pins={p:sha((R/p).read_bytes()) for p in paths}
assert pins['var/t1366/REVIEW.md']=='03b9473930dc180530a02af6370fe20d8a07d4718bcf8a8d2e17d1b28daa3bd7'
assert pins['var/t1366/evidence.json']=='f80b2c1bf3df54a3f0908a6a883b86ae8a42062162e2ed7cbf97232d44944dc5'
e=json.loads((R/'var/t1366/evidence.json').read_text());src=json.loads((R/'docs/evidence/t783-dye-item-source.json').read_text());row=next(x for x in src['rows'] if x['item']==807)
t=ast.parse((R/'tools/check_ordinary_purchase_configuration.py').read_text());fields=next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='FIELDS' for x in n.targets))
assert len(fields)==22
original=[int(row['item_row'][f]) for f in fields];assert dict(zip(fields,original))==e['original807']['purchase_fields22']
assert row['effect_row'][2:5]==['5','200','23017']
columns=fields+('item_count','effect_count','effect_type','effect_sub_type','effect_value')
expected=original+[1,1,5,200,23017]
select=['COALESCE(i.'+f+',-1)' for f in fields]+['(SELECT COUNT(*) FROM S_Data.s_item ic WHERE ic.idx=807)','(SELECT COUNT(*) FROM S_Data.s_ItemEffectiveData ec WHERE ec.item_idx=807)','COALESCE(e.effective_type,-1)','COALESCE(e.effective_sub_type,-1)','COALESCE(e.effective_value,-1)']
query='SELECT '+','.join(select)+' FROM S_Data.s_item i LEFT JOIN S_Data.s_ItemEffectiveData e ON e.item_idx=i.idx WHERE i.idx=807 LIMIT 2;'
assert len(columns)==len(expected)==27 and len(query.encode())<=12000 and '\n' not in query
module='''"""Fixed807 current configuration matcher. Pure; never executes a query."""\n'''
module+='FIELDS = '+repr(columns)+'\nEXPECTED = '+repr(tuple(expected))+'\nQUERY = '+repr(query)+'\nALLOWED_QUERIES = (QUERY,)\n\n'
module+='''def expected_rows():
    return [list(EXPECTED)]

def classify_rows(rows):
    return (type(rows) is list and len(rows)==1 and type(rows[0]) is list
            and len(rows[0])==27 and all(type(v) is int for v in rows[0])
            and tuple(rows[0])==EXPECTED)
'''
(O/'matcher.py').write_text(module);(O/'query.sql').write_text(query+'\n');(O/'expected.json').write_text(json.dumps([expected],indent=2)+'\n')
schema=dict(item=807,columns=[dict(ordinal=i+1,name=f,expected=v) for i,(f,v) in enumerate(zip(columns,expected))],expected_row_count=1,sql_limit=2,query_string_sha256=sha(query.encode()),scope='S_Data fixed807 item and effect configuration only',current_configuration_verified=False,provider_approved=False,live_catalog_verified=False)
(O/'schema.json').write_text(json.dumps(schema,indent=2)+'\n')
assert pins=={p:sha((R/p).read_bytes()) for p in paths}
(O/'source-sha256.json').write_text(json.dumps(pins,indent=2)+'\n')
print(json.dumps(dict(status='fixed807_prepared_not_executed',columns=len(columns),rows=1,limit=2,query_bytes=len(query.encode()),query_string_sha256=sha(query.encode())),indent=2))
