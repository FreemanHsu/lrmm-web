"""T475 pure bounded SQL plan and selected-field comparisons; no I/O."""
NAME, SLOT = '1707120702', 2
TARGET = "BINARY name=BINARY '1707120702' AND hero_order=2 AND hero_type=0"
ACCOUNT = '(SELECT id_idx FROM gamedata.u_hero WHERE ' + TARGET + ')'
OWNER = 'id_idx=' + ACCOUNT
BAG_FILTER = OWNER + ' AND hero_order=2 AND (item_idx=5904 OR (socket_type=0 AND socket_num=3))'
STORE_COLUMNS = ('id_idx', 'store_gold', 'store_state', 'last_store_time')
STORE_ITEM_COLUMNS = ('id_idx', 'serial', 'item_idx', 'socket_num', 'count', 'opt',
                      'opt_level', 'duration', 'last_check_time', 'synergy', 'synergy_level')
ROLE_COLUMNS = ('id_idx', 'hero_order', 'hero_type', 'serial', 'name', 'gold')
BAG_COLUMNS = ('id_idx', 'hero_order', 'serial', 'item_idx', 'socket_type', 'socket_num',
               'count', 'opt', 'opt_level', 'duration', 'synergy', 'synergy_level')
COLUMNS = dict(u_store=STORE_COLUMNS, u_store_item=STORE_ITEM_COLUMNS,
               u_hero=ROLE_COLUMNS, u_item=BAG_COLUMNS)
TABLE_TAGS = {name: i + 1 for i, name in enumerate(COLUMNS)}
TYPES = ('tinyint', 'smallint', 'mediumint', 'int', 'bigint', 'datetime', 'timestamp', 'char', 'varchar')
TABLE_QUERY = ('SELECT CASE BINARY TABLE_NAME ' + ' '.join(
    "WHEN '" + name + "' THEN " + str(tag) for name, tag in TABLE_TAGS.items())
    + " END,BINARY TABLE_TYPE='BASE TABLE' FROM information_schema.TABLES "
    "WHERE BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME IN ("
    + ','.join("'" + name + "'" for name in COLUMNS) + ') LIMIT 5;')


def metadata_query(tables):
    """Numeric tags avoid emitting unknown names or filtering malformed lines."""
    choices = []
    for table in tables:
        for index, column in enumerate(COLUMNS[table], 1):
            choices.append("WHEN BINARY TABLE_NAME='" + table + "' AND BINARY COLUMN_NAME='"
                           + column + "' THEN " + str(TABLE_TAGS[table] * 100 + index))
    return ('SELECT CASE ' + ' '.join(choices) + ' END,ORDINAL_POSITION,CASE DATA_TYPE '
        + ' '.join("WHEN '" + dtype + "' THEN " + str(i) for i, dtype in enumerate(TYPES, 1))
        + " ELSE 0 END,(COLUMN_TYPE LIKE '%unsigned%'),(IS_NULLABLE='YES') "
        'FROM information_schema.COLUMNS WHERE ' + ' OR '.join(
            "(BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='" + table
            + "' AND BINARY COLUMN_NAME IN (" + ','.join("'" + c + "'" for c in COLUMNS[table]) + '))'
            for table in tables)
        + ' LIMIT ' + str(sum(len(COLUMNS[t]) for t in tables) + 1) + ';')


IDENTITY_QUERY = ('SELECT 4750,COUNT(*),COUNT(DISTINCT id_idx),SUM(id_idx IS NULL OR id_idx<=0 OR id_idx>4294967295),'
    'COUNT(DISTINCT serial),MIN(serial),MIN(hero_order),MIN(hero_type) FROM '
    '(SELECT id_idx,serial,hero_order,hero_type FROM gamedata.u_hero WHERE ' + TARGET
    + ' LIMIT 2) fixed_identity;')
COUNT_QUERY = ('SELECT 4751,COUNT(*) FROM gamedata.u_store WHERE ' + OWNER
    + ' UNION ALL SELECT 4752,COUNT(*) FROM gamedata.u_store_item WHERE ' + OWNER
    + ' UNION ALL SELECT 4753,COUNT(*) FROM gamedata.u_item WHERE ' + BAG_FILTER + ';')
STORE_QUERY = ('SELECT store_gold,store_state,last_store_time IS NULL,'
    'COALESCE(UNIX_TIMESTAMP(last_store_time),-1) FROM gamedata.u_store WHERE ' + OWNER + ' LIMIT 2;')
ITEM_QUERY = ('SELECT serial,item_idx,socket_num,count,opt,opt_level,duration,'
    'last_check_time IS NULL,COALESCE(UNIX_TIMESTAMP(last_check_time),-1),synergy,synergy_level '
    'FROM gamedata.u_store_item WHERE ' + OWNER + ' ORDER BY socket_num,serial LIMIT 61;')
HERO_QUERY = 'SELECT serial,hero_order,hero_type,gold FROM gamedata.u_hero WHERE ' + TARGET + ' LIMIT 2;'
BAG_QUERY = ('SELECT serial,item_idx,socket_type,socket_num,count,opt,opt_level,duration,synergy,synergy_level '
    'FROM gamedata.u_item WHERE ' + BAG_FILTER + ' ORDER BY socket_type,socket_num,serial LIMIT 3;')
QUERY_PLAN = (('tables', TABLE_QUERY),
    ('storage_schema', metadata_query(('u_store', 'u_store_item'))),
    ('role_schema', metadata_query(('u_hero', 'u_item'))),
    ('identity_before', IDENTITY_QUERY), ('counts_before', COUNT_QUERY),
    ('store', STORE_QUERY), ('items', ITEM_QUERY), ('hero', HERO_QUERY), ('bag', BAG_QUERY),
    ('counts_after', COUNT_QUERY), ('identity_after', IDENTITY_QUERY))
QUERIES = tuple(sql for _, sql in QUERY_PLAN)
ORDINARY = dict(slot=3, item=5904, count=1, option=0, option_level=0, duration=0, synergy=0, synergy_level=0)
CATALOG = dict(unowned=0, pet_capacity=40, pets={}, item_capacity=40, items={}, stored_gold=4200000000)


def require(ok, label):
    if not ok:
        raise ValueError(label)


def uint(value, bits=32):
    return type(value) is int and 0 <= value < 2**bits


def rows(value, width, maximum):
    require(type(value) is list and len(value) <= maximum, 'Row limit or shape')
    require(all(type(r) is list and len(r) == width and all(type(n) is int for n in r)
                for r in value), 'Missing/NULL/noninteger field')
    return value


def validate_tables(value):
    rows(value, 2, 4)
    require(len(value) == 4 and {tuple(r) for r in value} == {(t, 1) for t in TABLE_TAGS.values()},
            'Exact four base tables required')


def validate_metadata(value, tables):
    expected = {TABLE_TAGS[t]*100+i: (t, c) for t in tables for i, c in enumerate(COLUMNS[t], 1)}
    rows(value, 5, len(expected))
    require(len(value) == len(expected), 'Incomplete metadata')
    seen, positions, result = set(), set(), []
    for tag, ordinal, kind, unsigned, nullable in value:
        require(tag in expected and tag not in seen and 1 <= ordinal <= 1024
            and 1 <= kind <= len(TYPES) and unsigned in (0, 1) and nullable in (0, 1), 'Metadata bounds')
        table, column = expected[tag]
        require((table, ordinal) not in positions, 'Duplicate metadata ordinal')
        dtype = TYPES[kind-1]
        if column in ('last_store_time', 'last_check_time'):
            require(dtype in ('datetime', 'timestamp') and unsigned == 0, 'Timestamp schema')
        elif column == 'name':
            require(dtype in ('char', 'varchar') and unsigned == 0, 'Name schema')
        else:
            require(dtype in TYPES[:5], 'Integer schema')
            if column == 'serial':
                require(dtype == 'bigint' and unsigned == 1, 'Unsigned u64 serial schema')
        seen.add(tag); positions.add((table, ordinal))
        result.append(dict(table=table, column=column, ordinal=ordinal, type=dtype,
                           unsigned=bool(unsigned), nullable=bool(nullable)))
    return sorted(result, key=lambda r: (r['table'], r['ordinal']))


def identity(value):
    rows(value, 8, 1)
    require(len(value) == 1, 'Identity missing')
    marker, count, owners, nulls, serials, serial, slot, kind = value[0]
    require((marker, count, owners, nulls, serials, slot, kind) == (4750, 1, 1, 0, 1, SLOT, 0)
            and uint(serial, 64) and serial > 0, 'Unique fixed-role identity required')
    return str(serial)


def counts(value):
    rows(value, 2, 3)
    require(len(value) == 3 and len({r[0] for r in value}) == 3, 'Count tags')
    result = dict(value)
    require(set(result) == {4751, 4752, 4753} and result[4751] == 1
            and 0 <= result[4752] <= 60 and 0 <= result[4753] <= 2, 'Count bounds')
    return dict(store=result[4751], items=result[4752], bag=result[4753])


def timestamp(null, value):
    require(null in (0, 1) and ((null == 1 and value == -1) or (null == 0 and uint(value))),
            'Timestamp NULL marker/conversion')
    return dict(is_null=bool(null), unix_seconds=None if null else value)


def item(serial, item_idx, slot, count, opt, opt_level, duration, synergy, synergy_level, *, maximum_slot=60):
    require(uint(serial, 64) and serial > 0 and uint(item_idx, 16) and item_idx > 0
            and uint(slot, 8) and slot < maximum_slot and uint(count, 16) and count > 0
            and all(uint(n, 8) for n in (opt, opt_level, synergy, synergy_level))
            and uint(duration), 'Item bounds')
    return dict(serial=str(serial), slot=slot, item=item_idx, count=count,
                option=opt, option_level=opt_level, duration=duration,
                synergy=synergy, synergy_level=synergy_level)


def compare(data):
    serial = identity(data['identity_before'])
    require(serial == identity(data['identity_after']), 'Role identity changed')
    before = counts(data['counts_before'])
    require(before == counts(data['counts_after']), 'Counts changed')
    store = rows(data['store'], 4, 1)
    stored = rows(data['items'], 11, 60)
    bag = rows(data['bag'], 10, 2)
    hero = rows(data['hero'], 4, 1)
    require(len(store) == before['store'] and len(stored) == before['items']
            and len(bag) == before['bag'] and len(hero) == 1, 'Count/data mismatch')
    gold, state, null, time = store[0]
    require(uint(gold) and uint(state, 8) and state <= 5, 'Store bounds')
    store_record = dict(stored_gold=gold, store_state=state, last_store_time=timestamp(null, time))
    items = []
    for r in stored:
        record = item(*r[:7], *r[9:])
        record['last_check_time'] = timestamp(r[7], r[8])
        items.append(record)
    require(len({r['slot'] for r in items}) == len(items)
            and len({r['serial'] for r in items}) == len(items), 'Duplicate storage slot/serial')
    # Canonical numeric ordering is local; MySQL fields can be string-like/order differently.
    items.sort(key=lambda r: (r['slot'], int(r['serial'])))
    bag_records = []
    for r in bag:
        require(r[2] in (0, 2), 'Bag socket type')
        record = item(r[0], r[1], r[3], *r[4:], maximum_slot=80)
        record['socket_type'] = r[2]
        require((r[2] == 0 and r[3] < 80) or (r[2] == 2 and r[3] < 15), 'Fixed bag/equipment slot')
        bag_records.append(record)
    require(len({(r['socket_type'], r['slot']) for r in bag_records}) == len(bag_records)
            and len({r['serial'] for r in bag_records}) == len(bag_records), 'Duplicate selected inventory')
    require(not ({r['serial'] for r in bag_records} & {r['serial'] for r in items}), 'Duplicate cross-domain serial')
    role_serial, slot, kind, role_gold = hero[0]
    require(uint(role_serial, 64) and str(role_serial) == serial and slot == SLOT and kind == 0
            and uint(role_gold), 'Role fields')
    plain_bag = [{k: v for k, v in r.items() if k not in ('serial', 'socket_type')}
                 for r in bag_records if r['socket_type'] == 0]
    checks = dict(empty_item_warehouse=not items, stored_gold=gold == CATALOG['stored_gold'],
                  capacity_state=state == 3, selected_bag_5904=len(bag_records) == 1 and plain_bag == [ORDINARY],
                  role_gp=role_gold == 9000)
    return dict(state='compared_fields_match' if all(checks.values()) else 'mismatch', checks=checks,
        persistence='partial_field_observation', empty_item_warehouse_observed=not items,
        nonempty_item_details_compared=False, pet_storage_sql_verified=False,
        shared_account_warehouse=True, character=dict(name=NAME, slot=SLOT, type=0, serial=serial, gold=role_gold),
        store=store_record, items=items, selected_inventory=bag_records, counts=before)


def baseline(report):
    require(report['tool'] == 'T471' and report['status'] == 'failed' and report['failed_stage'] == 'refresh'
            and report['error'] == {'type': 'TimeoutError'} and report['actual_game_server'] is True
            and report['synthetic_events'] is False and report['ended_offline'] is True,
            'Pinned T471 partial outcome')
    require(report['closes'] == [dict(epoch=101, complete=True, roles=['login', 'manager', 'zone'])],
            'Baseline normal close')
    p = report['last_public']
    require(p['player']['name'] == NAME and p['player']['type'] == 0 and p['player']['gold'] == 9000
            and p['inventory']['pocket']['3'] == ORDINARY
            and report['last_storage']['storage_session']['state']['catalog'] == CATALOG,
            'Fixed selected baseline')
    for direction, source, target in (('deposit', 3, 0), ('withdraw', 0, 3)):
        receipt = report['receipts'][direction]
        require(receipt['direction'] == direction and receipt['status'] == 'confirmed'
            and receipt['source_observed'] is True and receipt['destination_observed'] is True
            and receipt['source_slot'] == source and receipt['target_slot'] == target
            and receipt['item'] == 5904 and receipt['quantity'] == 1, 'Actual dual confirmation')
    return dict(source_status='failed', source_failed_stage='refresh', roundtrip_confirmed=True,
                catalog=CATALOG.copy(), bag=ORDINARY.copy(), gold=9000)
