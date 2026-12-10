"""T1232 offline fixed query design only. No tool import, credentials or SQL IO."""
from pathlib import Path
import hashlib,json
OUT=Path(__file__).resolve().parent
owner='j.id_idx=h.id_idx AND j.hero_order=h.hero_order'
columns=['owner_id','hero_order','hero_type','carried_gold','hero_count','selected_rows','item1018.rows','item1018.total_count','socket_rows','socket_type','socket_num','item_idx','count','opt','opt_level','duration','synergy','synergy_level','serial']
parts=['h.id_idx','h.hero_order','h.hero_type','h.gold',
 '(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=0)',
 '(SELECT COUNT(*) FROM gamedata.u_item j WHERE '+owner+' AND j.item_idx IN (1018,9004))',
 '(SELECT COUNT(*) FROM gamedata.u_item j WHERE '+owner+' AND j.item_idx=1018)',
 '(SELECT COALESCE(SUM(j.`count`),0) FROM gamedata.u_item j WHERE '+owner+' AND j.item_idx=1018)',
 '(SELECT COUNT(*) FROM gamedata.u_item j WHERE '+owner+' AND j.socket_type=i.socket_type AND j.socket_num=i.socket_num)']
parts+=['COALESCE(i.`'+k+'`,-1)'for k in columns[9:]]
query='SELECT '+','.join(parts)+" FROM gamedata.u_hero h JOIN gamedata.u_item i ON i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx IN (1018,9004) WHERE h.id_idx=1 AND h.hero_order=0 AND h.hero_type=0 AND BINARY h.name=BINARY 'arlen1707' ORDER BY i.item_idx,i.socket_type,i.socket_num,i.serial LIMIT 3;"
assert len(columns)==len(parts)==19 and len(query.encode())<=12000
assert query.startswith('SELECT ') and query.count(';')==1 and not any(c in query for c in '\n\r\0')
assert 'u_store'not in query and 'LIMIT 3;'in query
(OUT/'query.sql').write_text(query+'\n')
result=dict(design_only=True,query_executed=False,columns=columns,query=query,
 query_utf8_bytes=len(query.encode()),query_sha256=hashlib.sha256(query.encode()).hexdigest(),
 maximum_result_rows=3,accepted_result_rows=[1,2],fixed_identity=dict(id_idx=1,hero_order=0,hero_type=0,name='arlen1707'),
 actual_expected=None,actual_outcome=None,limits=['No actual1018 receipt has been consumed by this design.','Report data never enters SQL text.','Serial is a newly observed SQL value, with no wire preimage.'])
(OUT/'query-design.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({k:result[k]for k in ('query_executed','query_utf8_bytes','query_sha256','maximum_result_rows','accepted_result_rows')}))
