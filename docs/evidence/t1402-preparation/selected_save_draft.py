"""T1402 unbound selected-save draft: constants/pure validation only.
No transport, report loading, credentials, query execution or query generator.
The root must audit the actual result and replace both template placeholders
with its one confirmed808 source slot, then freeze the exact SQL allowlist.
"""
BINDING_STATUS = 'unbound_no_actual808_result'
EXPECTED = None
COLUMNS = ('owner_id', 'hero_order', 'hero_type', 'hair_color', 'gold', 'hero_rows', 'socket_type', 'slot', 'item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level', 'slot_rows', 'item8326_rows', 'item8326_count', 'item808_rows', 'item808_count', 'consumed_slot', 'consumed_slot_rows', 'item807_rows', 'item807_count')
QUERY_TEMPLATE = "SELECT COALESCE(h.id_idx,-1),COALESCE(h.hero_order,-1),COALESCE(h.hero_type,-1),COALESCE(h.avatar_head,-1),COALESCE(h.gold,-1),(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=2),COALESCE(i.`socket_type`,-1),COALESCE(i.`socket_num`,-1),COALESCE(i.`item_idx`,-1),COALESCE(i.`count`,-1),COALESCE(i.`opt`,-1),COALESCE(i.`opt_level`,-1),COALESCE(i.`duration`,-1),COALESCE(i.`synergy`,-1),COALESCE(i.`synergy_level`,-1),(SELECT COUNT(*) FROM gamedata.u_item x WHERE x.id_idx=1 AND x.hero_order=2 AND x.socket_type=i.socket_type AND x.socket_num=i.socket_num),(SELECT COUNT(*) FROM gamedata.u_item x WHERE x.id_idx=1 AND x.hero_order=2 AND x.item_idx=8326),(SELECT COALESCE(SUM(x.`count`),0) FROM gamedata.u_item x WHERE x.id_idx=1 AND x.hero_order=2 AND x.item_idx=8326),(SELECT COUNT(*) FROM gamedata.u_item x WHERE x.id_idx=1 AND x.hero_order=2 AND x.item_idx=808),(SELECT COALESCE(SUM(x.`count`),0) FROM gamedata.u_item x WHERE x.id_idx=1 AND x.hero_order=2 AND x.item_idx=808),{ACTUAL_SOURCE_SLOT},(SELECT COUNT(*) FROM gamedata.u_item x WHERE x.id_idx=1 AND x.hero_order=2 AND x.socket_type=0 AND x.socket_num={ACTUAL_SOURCE_SLOT}),(SELECT COUNT(*) FROM gamedata.u_item x WHERE x.id_idx=1 AND x.hero_order=2 AND x.item_idx=807),(SELECT COALESCE(SUM(x.`count`),0) FROM gamedata.u_item x WHERE x.id_idx=1 AND x.hero_order=2 AND x.item_idx=807) FROM gamedata.u_hero h LEFT JOIN gamedata.u_item i ON i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8326 WHERE h.id_idx=1 AND h.hero_order=2 AND h.hero_type=0 AND BINARY h.name=BINARY '1707120702' LIMIT 2;"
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
    return [[1,2,0,22176,gold,1,0]+[item[k] for k in ITEM_FIELDS]+[1,1,item['count'],0,0,source,0,0,0]]


def matching_rows(rows,expected):
    try:wanted=expected_rows(expected)
    except (ValueError,TypeError,KeyError):return False
    return (type(rows)is list and len(rows)==1 and type(rows[0])is list and len(rows[0])==len(COLUMNS)
            and all(type(v)is int for v in rows[0]) and rows==wanted)
