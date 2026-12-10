"""T1340 candidate eight-row wisdom881 selected-save matcher. Import performs no IO.

Only root may supply fresh-reviewed actual expectations and invoke the existing
private query transport. Matching synthetic rows is never save verification.
"""
QUERY = "SELECT h.id_idx,h.hero_order,h.hero_type,h.gold,(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=0),(SELECT COUNT(*) FROM gamedata.u_item j WHERE j.id_idx=h.id_idx AND j.hero_order=h.hero_order AND j.item_idx IN (201,876,878,879,880,881,8593)),(SELECT COUNT(*) FROM gamedata.u_item j WHERE j.id_idx=h.id_idx AND j.hero_order=h.hero_order AND j.item_idx IN (878,879,880,881)),(SELECT COALESCE(SUM(j.`count`),0) FROM gamedata.u_item j WHERE j.id_idx=h.id_idx AND j.hero_order=h.hero_order AND j.item_idx IN (878,879,880,881)),(SELECT COUNT(*) FROM gamedata.u_item j WHERE j.id_idx=h.id_idx AND j.hero_order=h.hero_order AND j.socket_type=i.socket_type AND j.socket_num=i.socket_num),COALESCE(i.`socket_type`,-1),COALESCE(i.`socket_num`,-1),COALESCE(i.`item_idx`,-1),COALESCE(i.`count`,-1),COALESCE(i.`opt`,-1),COALESCE(i.`opt_level`,-1),COALESCE(i.`duration`,-1),COALESCE(i.`synergy`,-1),COALESCE(i.`synergy_level`,-1),COALESCE(i.`serial`,-1) FROM gamedata.u_hero h JOIN gamedata.u_item i ON i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx IN (201,876,878,879,880,881,8593) WHERE h.id_idx=1 AND h.hero_order=0 AND h.hero_type=0 AND BINARY h.name=BINARY 'arlen1707' ORDER BY i.item_idx,i.socket_type,i.socket_num,i.serial LIMIT 9;"
COLUMNS = ('owner_id', 'hero_order', 'hero_type', 'carried_gold', 'hero_count', 'selected_rows', 'items878879880881.rows', 'items878879880881.total_count', 'socket_rows', 'socket_type', 'socket_num', 'item_idx', 'count', 'opt', 'opt_level', 'duration', 'synergy', 'synergy_level', 'serial')
ALLOWED_QUERIES = (QUERY,)
FIELDS = ('item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')
_BOUNDS = (65535, 65535, 255, 255, 0xffffffff, 255, 255)
_UINT64_MAX = (1 << 64) - 1
_FIXED = {
    '0:1': (1, 8593, 93, 0, 0, 0, 0, 0),
    '0:15': (15, 876, 9, 0, 0, 0, 0, 0),
    '0:19': (19, 201, 1, 2, 1, 0, 0, 0),
    '0:20': (20, 201, 1, 4, 1, 0, 0, 0),
    '0:21': (21, 201, 1, 8, 1, 0, 0, 0),
    '0:22': (22, 201, 1, 16, 1, 0, 0, 0),
    '0:23': (23, 201, 1, 32, 1, 0, 0, 0),
}


def _integer(value, high, low=0):
    return type(value) is int and low <= value <= high


def _expected(value):
    if type(value) is not dict or set(value) != {'final_gold', 'expected_by_socket'}:
        return False
    if not _integer(value['final_gold'], 0xffffffff):
        return False
    records = value['expected_by_socket']
    if type(records) is not dict or len(records) != 8 or not set(_FIXED) <= set(records):
        return False
    for key, record in records.items():
        if type(key) is not str:
            return False
        if type(record) is not dict or set(record) != {'slot', *FIELDS}:
            return False
        if not _integer(record['slot'], 79):
            return False
        if not all(_integer(record[name], high) for name, high in zip(FIELDS, _BOUNDS)):
            return False
        if key != '0:' + str(record['slot']):
            return False
        values = tuple(record[name] for name in ('slot', *FIELDS))
        if key in _FIXED:
            if values != _FIXED[key]:
                return False
        elif values != (record['slot'], 201, 1, 64, 1, 0, 0, 0):
            return False
    return True


def matching_rows(rows, expected):
    """Exactly eight complete19-column rows, matching all selected wire fields.

    All sockets contribute to SQL item counts; wanted rows are exact pocket
    addresses plus one root-provided new64/1 pocket address. Serial is solely a newly observed uint64, never a wire claim.
    Ordering is not identity. Both inputs remain unchanged.
    """
    if not _expected(expected) or type(rows) is not list or len(rows) != 8:
        return False
    prefix = [1, 0, 0, expected['final_gold'], 1, 8, 0, 0, 1]
    found = set()
    for row in rows:
        if (type(row) is not list or len(row) != len(COLUMNS)
                or any(type(v) is not int for v in row)):
            return False
        if row[:9] != prefix or row[9] != 0 or not _integer(row[10], 79):
            return False
        if not _integer(row[18], _UINT64_MAX):
            return False
        key = '0:' + str(row[10])
        if key in found or key not in expected['expected_by_socket']:
            return False
        record = expected['expected_by_socket'][key]
        if row[11:18] != [record[name] for name in FIELDS]:
            return False
        found.add(key)
    return found == set(expected['expected_by_socket'])


def serial_observations(rows, expected):
    """Only after matching, return exact decimal new observations, no continuity."""
    if not matching_rows(rows, expected):
        raise ValueError('Selected rows do not match fresh-reviewed expectation')
    return [dict(socket_type=row[9], socket_num=row[10], item=row[11],
                 serial_decimal=str(row[18]), provenance='newly_observed_no_wire_preimage')
            for row in sorted(rows, key=lambda r: (r[9], r[10]))]
