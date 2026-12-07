"""T488 fixed expansion save fields, bounded SELECT plan, and pure validation."""
from storage_save_model import require, rows, uint

NAME, SLOT = 'arlen1707', 0
GOLD, STORED_GOLD, STORE_STATE, CAPACITY = 4171724835, 4200000000, 4, 50
REQUEST_ID = '3d3c2e79-9a7e-4061-8673-e620d0f443fc'
TARGET = "BINARY name=BINARY 'arlen1707' AND hero_order=0 AND hero_type=0"
ACCOUNT = '(SELECT id_idx FROM gamedata.u_hero WHERE ' + TARGET + ')'
OWNER = 'id_idx=' + ACCOUNT
COLUMNS = dict(u_store=('id_idx', 'store_gold', 'store_state'),
               u_store_item=('id_idx',),
               u_hero=('id_idx', 'hero_order', 'hero_type', 'serial', 'name', 'gold'))
TABLE_TAGS = {table: index for index, table in enumerate(COLUMNS, 1)}
TYPES = ('tinyint', 'smallint', 'mediumint', 'int', 'bigint', 'char', 'varchar')
TABLE_QUERY = ('SELECT CASE BINARY TABLE_NAME ' + ' '.join(
    "WHEN '" + table + "' THEN " + str(tag) for table, tag in TABLE_TAGS.items())
    + " END,BINARY TABLE_TYPE='BASE TABLE' FROM information_schema.TABLES "
    "WHERE BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME IN ("
    + ','.join("'" + table + "'" for table in COLUMNS) + ') LIMIT 4;')
METADATA_QUERY = ('SELECT CASE ' + ' '.join(
    "WHEN BINARY TABLE_NAME='" + table + "' AND BINARY COLUMN_NAME='" + column
    + "' THEN " + str(TABLE_TAGS[table]*100 + index)
    for table in COLUMNS for index, column in enumerate(COLUMNS[table], 1))
    + ' END,ORDINAL_POSITION,CASE DATA_TYPE ' + ' '.join(
        "WHEN '" + dtype + "' THEN " + str(index) for index, dtype in enumerate(TYPES, 1))
    + " ELSE 0 END,(COLUMN_TYPE LIKE '%unsigned%'),(IS_NULLABLE='YES') "
    'FROM information_schema.COLUMNS WHERE ' + ' OR '.join(
        "(BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='" + table
        + "' AND BINARY COLUMN_NAME IN (" + ','.join("'" + c + "'" for c in columns) + '))'
        for table, columns in COLUMNS.items()) + ' LIMIT 11;')
IDENTITY_QUERY = ('SELECT 4880,COUNT(*),COUNT(DISTINCT id_idx),'
    'SUM(id_idx IS NULL OR id_idx<=0 OR id_idx>4294967295),COUNT(DISTINCT serial),'
    'MIN(serial),MIN(hero_order),MIN(hero_type) FROM '
    '(SELECT id_idx,serial,hero_order,hero_type FROM gamedata.u_hero WHERE ' + TARGET
    + ' LIMIT 2) fixed_identity;')
COUNT_QUERY = ('SELECT 4881,COUNT(*) FROM gamedata.u_store WHERE ' + OWNER
    + ' UNION ALL SELECT 4882,COUNT(*) FROM gamedata.u_store_item WHERE ' + OWNER + ';')
STORE_QUERY = 'SELECT store_gold,store_state FROM gamedata.u_store WHERE ' + OWNER + ' LIMIT 2;'
HERO_QUERY = 'SELECT serial,hero_order,hero_type,gold FROM gamedata.u_hero WHERE ' + TARGET + ' LIMIT 2;'
QUERY_PLAN = (('tables', TABLE_QUERY), ('schema', METADATA_QUERY),
    ('identity_before', IDENTITY_QUERY), ('counts_before', COUNT_QUERY),
    ('store', STORE_QUERY), ('hero', HERO_QUERY),
    ('counts_after', COUNT_QUERY), ('identity_after', IDENTITY_QUERY))
QUERIES = tuple(sql for _, sql in QUERY_PLAN)


def validate_tables(value):
    rows(value, 2, 3)
    require(len(value) == 3 and {tuple(r) for r in value} == {(t, 1) for t in TABLE_TAGS.values()},
            'Exact three base tables required')


def validate_metadata(value):
    expected = {TABLE_TAGS[t]*100+i: (t, c)
                for t in COLUMNS for i, c in enumerate(COLUMNS[t], 1)}
    rows(value, 5, len(expected))
    require(len(value) == len(expected), 'Incomplete metadata')
    seen, positions, result = set(), set(), []
    for tag, ordinal, kind, unsigned, nullable in value:
        require(tag in expected and tag not in seen and 1 <= ordinal <= 1024
                and 1 <= kind <= len(TYPES) and unsigned in (0, 1) and nullable in (0, 1), 'Metadata bounds')
        table, column = expected[tag]
        require((table, ordinal) not in positions, 'Duplicate metadata ordinal')
        dtype = TYPES[kind-1]
        if column == 'name':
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
    require((marker, count, owners, nulls, serials, slot, kind) == (4880, 1, 1, 0, 1, SLOT, 0)
            and uint(serial, 64) and serial > 0, 'Unique fixed-role identity required')
    return str(serial)


def counts(value):
    rows(value, 2, 2)
    require(len(value) == 2 and len({r[0] for r in value}) == 2, 'Count tags')
    result = dict(value)
    require(set(result) == {4881, 4882} and result[4881] == 1
            and 0 <= result[4882] <= 60, 'Count bounds')
    return dict(store=result[4881], items=result[4882])


def compare(data):
    serial = identity(data['identity_before'])
    require(serial == identity(data['identity_after']), 'Role identity changed')
    before = counts(data['counts_before'])
    require(before == counts(data['counts_after']), 'Counts changed')
    store, hero = rows(data['store'], 2, 1), rows(data['hero'], 4, 1)
    require(len(store) == before['store'] and len(hero) == 1, 'Count/data mismatch')
    gold, state = store[0]
    require(uint(gold) and uint(state, 8) and state <= 5, 'Store bounds')
    role_serial, slot, kind, role_gold = hero[0]
    require(uint(role_serial, 64) and str(role_serial) == serial and slot == SLOT and kind == 0
            and uint(role_gold), 'Role fields')
    checks = dict(empty_item_warehouse=before['items'] == 0, stored_gold=gold == STORED_GOLD,
                  capacity_state=state == STORE_STATE, role_gp=role_gold == GOLD)
    return dict(state='compared_fields_match' if all(checks.values()) else 'mismatch', checks=checks,
        persistence='partial_field_observation', empty_item_warehouse_observed=before['items'] == 0,
        item_details_sql_verified=False, pet_storage_sql_verified=False, shared_account_warehouse=True,
        character=dict(name=NAME, slot=SLOT, type=0, serial=serial, gold=role_gold),
        store=dict(stored_gold=gold, store_state=state), expected_capacity=CAPACITY, counts=before)


def baseline(report, proof):
    require(report['tool'] == 'T483' and report['status'] == 'observed'
            and report['actual_game_server'] is True and report['synthetic_events'] is False
            and report['ended_offline'] is True, 'Actual T483 normal result')
    close = dict(epoch=115, complete=True, roles=['login', 'manager', 'zone'])
    require(report['closes'] == [close] and proof['normal_close'] == close
            and proof['offline_epoch'] == report['last_terminal_state']['epoch'] == 116,
            'Baseline normal close')
    require(report['commit_start'] == report['commit_end'] == proof['source_commit']
            and proof['status'] == 'verified_single_normal_expansion', 'Root verified source')
    player = report['last_public']['player']
    require((player['name'], player['type'], player['gold']) == (NAME, 0, GOLD), 'Fixed role and GP')
    require(len([r for r in report['listed_full_rows']
                 if (r['name'], r['slot'], r['type']) == (NAME, SLOT, 0)]) == 1, 'Fixed slot roster')
    receipt = report['receipts']['purchase']
    require(receipt['request_id'] == proof['request_id'] == REQUEST_ID
            and receipt['quote'] == dict(current_state=3, price=500000)
            and receipt['status'] == 'confirmed' and receipt['reply_observed'] is True
            and receipt['gold_observed'] is True and receipt['gold_received'] is True
            and receipt['raw_result'] == 1
            and receipt['gold_before'] == proof['gold_before'] == GOLD+500000
            and receipt['expected_gold_after'] == proof['gold_after'] == GOLD
            and proof['price'] == 500000 and proof['purchase_confirmed'] is True
            and report['post_counts']['/api/storage/purchase'] == 1, 'Unique dual-confirmed expansion')
    catalog = dict(unowned=0, pet_capacity=CAPACITY, pets={}, item_capacity=CAPACITY,
                   items={}, stored_gold=STORED_GOLD)
    require(report['warehouse_after']['state']['complete'] is True
            and report['warehouse_after']['state']['catalog'] == catalog
            and report['last_storage']['storage_session']['state']['catalog'] == catalog
            and proof['new_capacity'] == CAPACITY and proof['old_capacity'] == 40
            and proof['stored_gold'] == STORED_GOLD and proof['items_empty'] is True,
            'Explicit refreshed capacity and selected fields')
    return dict(source_status='observed', root_verified=True, expansion_request_id=REQUEST_ID,
                expansion_confirmed=True, single_price=500000, store_state=STORE_STATE,
                capacity=CAPACITY, stored_gold=STORED_GOLD, empty_item_warehouse=True, gold=GOLD,
                normal_close=close, offline_epoch=116)
