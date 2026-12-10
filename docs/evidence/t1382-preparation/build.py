"""Local artifact construction only. Reads approved repository sources, no imports of tools."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
owner="h.id_idx=1 AND h.hero_order=2 AND h.hero_type=0 AND BINARY h.name=BINARY '1707120702'"
item_owner='x.id_idx=1 AND x.hero_order=2'
columns=['owner_id','hero_order','hero_type','hair_color','gold','hero_rows','socket_type','slot','item','count','option','option_level','duration','synergy','synergy_level','slot_rows','item8326_rows','item8326_count','item807_rows','item807_count','consumed_slot','consumed_slot_rows']
parts=['COALESCE(h.'+f+',-1)'for f in ('id_idx','hero_order','hero_type','avatar_head','gold')]
parts+=['(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=2)']
parts+=['COALESCE(i.`'+f+'`,-1)'for f in ('socket_type','socket_num','item_idx','count','opt','opt_level','duration','synergy','synergy_level')]
parts+=['(SELECT COUNT(*) FROM gamedata.u_item x WHERE '+item_owner+' AND x.socket_type=i.socket_type AND x.socket_num=i.socket_num)']
for item in (8326,807):
 for aggregate in ('COUNT(*)','COALESCE(SUM(x.`count`),0)'):
  parts+=['(SELECT '+aggregate+' FROM gamedata.u_item x WHERE '+item_owner+' AND x.item_idx='+str(item)+')']
parts+=['{ACTUAL_SOURCE_SLOT}','(SELECT COUNT(*) FROM gamedata.u_item x WHERE '+item_owner+' AND x.socket_type=0 AND x.socket_num={ACTUAL_SOURCE_SLOT})']
query='SELECT '+','.join(parts)+' FROM gamedata.u_hero h LEFT JOIN gamedata.u_item i ON i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8326 WHERE '+owner+' LIMIT 2;'
assert len(parts)==len(columns)==22 and query.count('{ACTUAL_SOURCE_SLOT}')==2
(OUT/'query.sql').write_text(query+'\n')
code='''"""T1382 unbound selected-save draft: constants/pure validation only.
No transport, report loading, credentials, query execution or query generator.
The root must audit the actual result and replace both template placeholders
with its one confirmed807 source slot, then freeze the exact SQL allowlist.
"""
BINDING_STATUS = 'unbound_no_actual807_result'
EXPECTED = None
COLUMNS = %r
QUERY_TEMPLATE = %r
ITEM_FIELDS = ('slot','item','count','option','option_level','duration','synergy','synergy_level')


def expected_rows(expected):
    """Validate root-reviewed selected data; this does not audit its provenance."""
    if type(expected)is not dict or set(expected)!={'final_gold','source_slot','protected8326'}:
        raise ValueError('Actual reviewed selected expectation required')
    gold,source,item=expected['final_gold'],expected['source_slot'],expected['protected8326']
    if type(gold)is not int or not 0<=gold<=4294967295 or type(source)is not int or not 0<=source<80:
        raise ValueError('Exact bounded actual GP/source slot required')
    if type(item)is not dict or set(item)!=set(ITEM_FIELDS) or any(type(v)is not int for v in item.values()):
        raise ValueError('Complete protected8326 wire fields required')
    if (not 0<=item['slot']<80 or source==item['slot'] or item['item']!=8326 or not 0<item['count']<=65535
        or not 0<=item['duration']<=4294967295 or any(not 0<=item[k]<=255 for k in ('option','option_level','synergy','synergy_level'))):
        raise ValueError('Invalid protected8326 selected record')
    return [[1,2,0,23017,gold,1,0]+[item[k] for k in ITEM_FIELDS]+[1,1,item['count'],0,0,source,0]]


def matching_rows(rows,expected):
    try:wanted=expected_rows(expected)
    except (ValueError,TypeError,KeyError):return False
    return (type(rows)is list and len(rows)==1 and type(rows[0])is list and len(rows[0])==len(COLUMNS)
            and all(type(v)is int for v in rows[0]) and rows==wanted)
'''%(tuple(columns),query)
(OUT/'selected_save_draft.py').write_text(code)
(OUT/'expected.json').write_text(json.dumps(dict(status='unbound_no_actual807_result',actual_report=None,actual_raw=None,root_audit=None,normal_close=None,lease_release=None,expected=None,actual_source_slot=None),indent=2)+'\n')
(OUT/'schema.json').write_text(json.dumps(dict(columns=[dict(ordinal=i+1,name=v)for i,v in enumerate(columns)],expected_rows=1,outer_limit=2,owner=dict(id_idx=1,hero_order=2,hero_type=0,name='1707120702'),template_marker='{ACTUAL_SOURCE_SLOT}',query_sha256=hashlib.sha256(query.encode()).hexdigest(),query_is_bound=False,serial_selected=False,actual_query_executed=False),indent=2)+'\n')
sources={
 'docs/tasks/T1371-dye807-shared-contract.md':'full contract',
 'docs/tasks/T1377-dye807-root-flow.md':'full root execution contract',
 'docs/CURRENT.md':'current execution remains pending',
 'tools/check_dye_result_save.py':'OWNER/QUERY/expected_rows: avatar_head=color; owned GP/source absence',
 'docs/evidence/t784-dye-save-01.json':'historical executed806 fixed SELECT, not807',
 'tools/check_enchant_result_save.py':'lines9-70: slot2 name/type/id/order, u_item wire field mapping, per-slot count and all-socket sums',
 'tools/check_learning_result_save.py':'slot2 identity and normal-close report expectations',
 'tools/check_equipment_save.py':'COLUMNS/DATA_QUERIES/schema: existing u_item selected schema source',
 'tools/starter_reward_save_model.py':'ITEM_COLUMNS lines23-25: established u_item field names, read as source only',
 'docs/evidence/t800-enchant-save-01.json':'historical complete slot2 SELECT executed with exact u_item eight-field mapping and source slot count',
 'tools/owned_console_query.py':'existing bounded exact allowlist console API; not imported/called',
 'docs/evidence/t1360-learning01/report.json.gz':'historical8498326 record and initial807absence only',
}
(OUT/'source-sha256.json').write_text(json.dumps({p:dict(scope=scope,bytes=(ROOT/p).stat().st_size,sha256=hashlib.sha256((ROOT/p).read_bytes()).hexdigest())for p,scope in sources.items()},indent=2)+'\n')
print(json.dumps(dict(status='unbound_template_built',columns=len(columns),query_utf8_bytes=len(query.encode()),query_sha256=hashlib.sha256(query.encode()).hexdigest(),sql_executed=False)))
