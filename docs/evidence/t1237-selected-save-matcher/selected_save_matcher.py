"""T1237 fixed selected1018/9004 SQL matcher. Import performs no I/O.

Caller supplies independently audited expected wire records and performs the
existing root-owned query. This module neither authenticates nor queries.
"""
QUERY = "SELECT h.id_idx,h.hero_order,h.hero_type,h.gold,(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=0),(SELECT COUNT(*) FROM gamedata.u_item j WHERE j.id_idx=h.id_idx AND j.hero_order=h.hero_order AND j.item_idx IN (1018,9004)),(SELECT COUNT(*) FROM gamedata.u_item j WHERE j.id_idx=h.id_idx AND j.hero_order=h.hero_order AND j.item_idx=1018),(SELECT COALESCE(SUM(j.`count`),0) FROM gamedata.u_item j WHERE j.id_idx=h.id_idx AND j.hero_order=h.hero_order AND j.item_idx=1018),(SELECT COUNT(*) FROM gamedata.u_item j WHERE j.id_idx=h.id_idx AND j.hero_order=h.hero_order AND j.socket_type=i.socket_type AND j.socket_num=i.socket_num),COALESCE(i.`socket_type`,-1),COALESCE(i.`socket_num`,-1),COALESCE(i.`item_idx`,-1),COALESCE(i.`count`,-1),COALESCE(i.`opt`,-1),COALESCE(i.`opt_level`,-1),COALESCE(i.`duration`,-1),COALESCE(i.`synergy`,-1),COALESCE(i.`synergy_level`,-1),COALESCE(i.`serial`,-1) FROM gamedata.u_hero h JOIN gamedata.u_item i ON i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx IN (1018,9004) WHERE h.id_idx=1 AND h.hero_order=0 AND h.hero_type=0 AND BINARY h.name=BINARY 'arlen1707' ORDER BY i.item_idx,i.socket_type,i.socket_num,i.serial LIMIT 3;"
COLUMNS = ('owner_id', 'hero_order', 'hero_type', 'carried_gold', 'hero_count', 'selected_rows', 'item1018.rows', 'item1018.total_count', 'socket_rows', 'socket_type', 'socket_num', 'item_idx', 'count', 'opt', 'opt_level', 'duration', 'synergy', 'synergy_level', 'serial')
ALLOWED_QUERIES = (QUERY,)
FIELDS = ('item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')
_BOUNDS = (65535, 65535, 255, 255, 0xffffffff, 255, 255)
_UINT64_MAX = (1 << 64) - 1


def _integer(value, high, low=0):
    return type(value) is int and low <= value <= high


def _record(record, *, material):
    if type(record) is not dict or set(record) != {'slot', *FIELDS}:
        return False
    if not _integer(record['slot'], 79 if material else 6):
        return False
    if not all(_integer(record[key], high) for key, high in zip(FIELDS, _BOUNDS)):
        return False
    if material:
        return (record['item'] == 1018 and record['count'] > 0
                and all(record[key] == 0 for key in FIELDS[2:]))
    return (record['slot'] == 6 and record['item'] == 9004
            and record['count'] == 1 and record['duration'] == 0
            and 1 <= record['synergy_level'] <= 25)


def matching_rows(rows, expected):
    """Match one/two numeric SQL rows; malformed, extra or mismatched => False.

    expected has exactly final_gold, material (eight fields or None), target
    (eight equipment6 fields). Serial is uint64 newly observed, never predicted.
    Neither input is modified. SQL order is not treated as identity.
    """
    if type(expected) is not dict or set(expected) != {'final_gold', 'material', 'target'}:
        return False
    if not _integer(expected['final_gold'], 0xffffffff):
        return False
    material, target = expected['material'], expected['target']
    if not _record(target, material=False):
        return False
    if material is not None and not _record(material, material=True):
        return False
    wanted = {(2, 6): target}
    if material is not None:
        wanted[(0, material['slot'])] = material
    size = len(wanted)
    if type(rows) is not list or len(rows) != size:
        return False
    prefix = [1, 0, 0, expected['final_gold'], 1, size,
              int(material is not None), material['count'] if material is not None else 0, 1]
    found = set()
    for row in rows:
        if (type(row) is not list or len(row) != len(COLUMNS)
                or any(type(value) is not int for value in row)):
            return False
        if row[:9] != prefix or not _integer(row[18], _UINT64_MAX):
            return False
        address = (row[9], row[10])
        if address in found or address not in wanted:
            return False
        if row[11:18] != [wanted[address][key] for key in FIELDS]:
            return False
        found.add(address)
    return found == set(wanted)


def serial_observations(rows, expected):
    """Return matched actual serials as exact decimal text, without continuity claims."""
    if not matching_rows(rows, expected):
        raise ValueError('Selected rows do not match audited expectation')
    return [dict(socket_type=row[9], socket_num=row[10], item=row[11],
                 serial_decimal=str(row[18]), provenance='newly_observed_no_wire_preimage')
            for row in sorted(rows, key=lambda value: (value[9], value[10]))]
