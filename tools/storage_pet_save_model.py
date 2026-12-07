"""T532 fixed slot2 selected pet-save plan and pure comparison; no I/O.

The caller must validate tables/schema, then identity_before (including shard)
BEFORE executing either fixed _1 table query. Stop on failure; never scan shards.
The caller owns current account/selected-character, complete transport frames,
fresh actual public/catalog provenance and normal close/offline verification.
"""
import re

import storage_save_model as storage
from storage_save_model import require, rows, uint

NAME, SLOT, TARGET, ACCOUNT, OWNER = (
    storage.NAME, storage.SLOT, storage.TARGET, storage.ACCOUNT, storage.OWNER)
COLUMNS = {
    'u_hero': ('id_idx', 'hero_order', 'hero_type', 'serial', 'name'),
    'u_hench_1': ('id_idx', 'hero_order', 'serial', 'position', 'hench_order', 'monster_type'),
    'u_store_hench_1': ('id_idx', 'serial', 'hench_order', 'monster_type'),
}
TABLE_TAGS = {table: i for i, table in enumerate(COLUMNS, 1)}
TYPES = storage.TYPES
INTEGER_BITS = dict(zip(TYPES[:5], (8, 16, 24, 32, 64)))
TABLE_QUERY = ('SELECT CASE BINARY TABLE_NAME ' + ' '.join(
    "WHEN '" + table + "' THEN " + str(tag) for table, tag in TABLE_TAGS.items())
    + " END,BINARY TABLE_TYPE='BASE TABLE' FROM information_schema.TABLES "
    "WHERE BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME IN ("
    + ','.join("'" + table + "'" for table in COLUMNS) + ') LIMIT 4;')


def metadata_query(tables):
    """Same numeric metadata protocol as storage, with local pet column tags."""
    require(type(tables) is tuple and tables in (('u_hero',), ('u_hench_1', 'u_store_hench_1')),
            'Fixed schema groups required')
    choices = ["WHEN BINARY TABLE_NAME='" + table + "' AND BINARY COLUMN_NAME='"
               + column + "' THEN " + str(TABLE_TAGS[table] * 100 + i)
               for table in tables for i, column in enumerate(COLUMNS[table], 1)]
    return ('SELECT CASE ' + ' '.join(choices) + ' END,ORDINAL_POSITION,CASE DATA_TYPE '
        + ' '.join("WHEN '" + dtype + "' THEN " + str(i) for i, dtype in enumerate(TYPES, 1))
        + " ELSE 0 END,(COLUMN_TYPE LIKE '%unsigned%'),(IS_NULLABLE='YES') "
        'FROM information_schema.COLUMNS WHERE ' + ' OR '.join(
            "(BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='" + table
            + "' AND BINARY COLUMN_NAME IN (" + ','.join("'" + c + "'" for c in COLUMNS[table]) + '))'
            for table in tables)
        + ' LIMIT ' + str(sum(len(COLUMNS[t]) for t in tables) + 1) + ';')


IDENTITY_QUERY = ('SELECT 4750,COUNT(*),COUNT(DISTINCT id_idx),'
    'SUM(id_idx IS NULL OR id_idx<=0 OR id_idx>4294967295),'
    'COUNT(DISTINCT serial),MIN(serial),MIN(hero_order),MIN(hero_type),MIN(MOD(id_idx,10)=1) '
    'FROM (SELECT id_idx,serial,hero_order,hero_type FROM gamedata.u_hero WHERE '
    + TARGET + ' LIMIT 2) fixed_identity;')
POCKET_OWNER = OWNER + ' AND hero_order=2'
COUNT_QUERY = ('SELECT 5321,COUNT(*) FROM gamedata.u_hench_1 WHERE ' + POCKET_OWNER
    + ' UNION ALL SELECT 5322,COUNT(*) FROM gamedata.u_store_hench_1 WHERE ' + OWNER + ';')
POCKET_QUERY = ('SELECT serial,position,hench_order,monster_type FROM gamedata.u_hench_1 WHERE '
    + POCKET_OWNER + ' ORDER BY position,hench_order,serial LIMIT 24;')
STORED_QUERY = ('SELECT serial,hench_order,monster_type FROM gamedata.u_store_hench_1 WHERE '
    + OWNER + ' ORDER BY hench_order,serial LIMIT 61;')
QUERY_PLAN = (('tables', TABLE_QUERY), ('role_schema', metadata_query(('u_hero',))),
    ('pet_schema', metadata_query(('u_hench_1', 'u_store_hench_1'))),
    ('identity_before', IDENTITY_QUERY), ('counts_before', COUNT_QUERY),
    ('pocket', POCKET_QUERY), ('stored', STORED_QUERY),
    ('counts_after', COUNT_QUERY), ('identity_after', IDENTITY_QUERY))
QUERIES = tuple(sql for _, sql in QUERY_PLAN)


def validate_tables(value):
    rows(value, 2, 3)
    require(len(value) == 3 and {tuple(r) for r in value} == {(tag, 1) for tag in TABLE_TAGS.values()},
            'Exact three base tables required')


def validate_metadata(value, tables):
    require(tables in (('u_hero',), ('u_hench_1', 'u_store_hench_1')), 'Fixed schema groups required')
    expected = {TABLE_TAGS[t]*100+i: (t, c) for t in tables for i, c in enumerate(COLUMNS[t], 1)}
    rows(value, 5, len(expected))
    require(len(value) == len(expected), 'Incomplete metadata')
    seen, positions, result = set(), set(), {}
    for tag, ordinal, kind, unsigned, nullable in value:
        require(tag in expected and tag not in seen and 1 <= ordinal <= 1024
                and 1 <= kind <= len(TYPES) and unsigned in (0, 1) and nullable in (0, 1),
                'Metadata bounds')
        table, column = expected[tag]
        require((table, ordinal) not in positions, 'Duplicate metadata ordinal')
        dtype = TYPES[kind - 1]
        if column == 'name':
            require(dtype in ('char', 'varchar') and unsigned == 0, 'Name schema')
        else:
            require(dtype in INTEGER_BITS, 'Integer schema')
            if column == 'serial':
                require(dtype == 'bigint' and unsigned == 1, 'Unsigned u64 serial schema')
        # Nullable DDL is recorded, never permission for a NULL actual row.
        result[(table, column)] = dict(type=dtype, unsigned=unsigned, nullable=nullable)
        seen.add(tag); positions.add((table, ordinal))
    return result


def identity(value):
    rows(value, 9, 1)
    require(len(value) == 1 and value[0][8] == 1, 'Fixed account shard 1 required')
    return storage.identity([value[0][:8]])


def counts(value):
    rows(value, 2, 2)
    require(len(value) == 2 and {r[0] for r in value} == {5321, 5322}, 'Count tags')
    found = dict(value)
    require(0 <= found[5321] <= 23 and 0 <= found[5322] <= 60, 'Count bounds')
    return dict(pocket=found[5321], stored=found[5322])


def _schema_value(schema, table, column, value):
    meta = schema[(table, column)]
    require(uint(value, INTEGER_BITS[meta['type']] - (not meta['unsigned'])),
            'Value exceeds observed integer schema')


def _selected(data, schema):
    serial = identity(data['identity_before'])
    require(serial == identity(data['identity_after']), 'Role identity changed')
    before = counts(data['counts_before'])
    require(before == counts(data['counts_after']), 'Counts changed')
    result = {}
    seen_serials = set()
    for group, table, width, maximum in (('pocket', 'u_hench_1', 4, 23),
                                         ('stored', 'u_store_hench_1', 3, 60)):
        values = rows(data[group], width, maximum)
        require(len(values) == before[group], 'Count/data mismatch')
        selected, addresses = [], set()
        for row in values:
            pet_serial, position, slot, resource = row if group == 'pocket' else (row[0], 2, *row[1:])
            require(uint(pet_serial, 64) and pet_serial > 0 and uint(position, 8)
                    and uint(slot, 8) and uint(resource, 16) and resource > 0, 'Pet bounds')
            require((position in (0, 1) and slot < (3 if position == 0 else 20))
                    if group == 'pocket' else position == 2 and slot < 60, 'Pet address')
            for column, value in zip(('serial', 'position', 'hench_order', 'monster_type')
                                     if group == 'pocket' else ('serial', 'hench_order', 'monster_type'), row):
                _schema_value(schema, table, column, value)
            require((position, slot) not in addresses, 'Duplicate pet address')
            require(pet_serial not in seen_serials, 'Duplicate pet serial across containers')
            addresses.add((position, slot)); seen_serials.add(pet_serial)
            selected.append(dict(serial=str(pet_serial), storage=position, slot=slot, resource=resource))
        result[group] = sorted(selected, key=lambda r: (r['storage'], r['slot']))
    return dict(character=dict(name=NAME, slot=SLOT, type=0, serial=serial), counts=before, **result)


def _public_pets(public):
    require(type(public) is dict and type(public.get('player')) is dict, 'Public player required')
    player = public['player']
    require(player.get('name') == NAME and type(player.get('type')) is int and player['type'] == 0,
            'Fixed public character required')
    require(public.get('pets_snapshot_complete') is True and type(public.get('pets')) is dict
            and len(public['pets']) <= 23, 'Complete bounded public pets required')
    result = []
    for key, pet in public['pets'].items():
        require(type(pet) is dict, 'Public pet row required')
        position, slot, resource = (pet.get(k) for k in ('storage', 'slot', 'resource'))
        require(uint(position, 8) and position in (0, 1) and uint(slot, 8)
                and slot < (3 if position == 0 else 20) and uint(resource, 16) and resource > 0,
                'Public pet address/resource')
        require(type(key) is str and key == f'{position}:{slot}', 'Public pet key/address mismatch')
        result.append(dict(storage=position, slot=slot, resource=resource))
    return sorted(result, key=lambda r: (r['storage'], r['slot']))


def _catalog_pets(state):
    require(type(state) is dict and state.get('complete') is True
            and state.get('invalid_reason') is None, 'Complete valid storage state required')
    catalog = state.get('catalog')
    require(type(catalog) is dict and set(catalog) == {
        'unowned', 'pet_capacity', 'pets', 'item_capacity', 'items', 'stored_gold'},
        'Complete catalog required')
    require(type(catalog['unowned']) is int and catalog['unowned'] == 0, 'Owned warehouse required')
    require(all(uint(catalog[k], 8) and catalog[k] <= 60 for k in ('pet_capacity', 'item_capacity'))
            and uint(catalog['stored_gold']) and type(catalog['pets']) is dict
            and len(catalog['pets']) <= 60 and type(catalog['items']) is dict
            and len(catalog['items']) <= 60, 'Catalog bounds')
    result = []
    for key, pet in catalog['pets'].items():
        fields = {'slot', 'resource', 'name', 'name_hex', 'name_text_valid',
                  'level', 'sex', 'raw52', 'raw53', 'raw54', 'variant'}
        require(type(pet) is dict and set(pet) == fields, 'Complete stored pet summary required')
        for field, bits in (('slot', 8), ('resource', 16), ('level', 16), ('sex', 8),
                            ('raw52', 8), ('raw53', 8), ('raw54', 16), ('variant', 8)):
            require(uint(pet[field], bits), 'Stored pet summary bounds')
        require(pet['slot'] < 60 and pet['resource'] > 0 and type(key) is str
                and key == str(pet['slot']), 'Stored pet key/address/resource')
        require(type(pet['name_hex']) is str and re.fullmatch(r'(?:[0-9a-f]{2}){0,24}', pet['name_hex'])
                is not None and type(pet['name_text_valid']) is bool, 'Stored pet name bytes')
        raw_name = bytes.fromhex(pet['name_hex'])
        require(b'\0' not in raw_name, 'Stored pet name terminator')
        try:
            name, valid = raw_name.decode('gb18030', errors='strict'), True
        except UnicodeDecodeError:
            name, valid = None, False
        require(pet['name_text_valid'] is valid and pet['name'] == name, 'Stored pet name projection')
        result.append(dict(storage=2, slot=pet['slot'], resource=pet['resource']))
    # Catalog is whole, even though item contents/gold are not compared to SQL.
    for key, item in catalog['items'].items():
        require(type(item) is dict and set(item) == {'slot', 'item', 'count'}
                and uint(item.get('slot'), 8) and item['slot'] < 60
                and type(key) is str and key == str(item['slot'])
                and uint(item.get('item'), 16) and item['item'] > 0
                and uint(item.get('count'), 16) and item['count'] > 0, 'Stored item summary')
    return sorted(result, key=lambda r: r['slot'])


def compare(data, public, storage_state):
    """Compare numeric SQL rows to actual public projection and storage state.

    public is the existing world projection (top-level player/pets/completeness),
    not the gateway envelope. No expected pet set, successful report or epoch is
    pinned. Wire pet records do not provide permanent serials. Caller must apply
    full owner/selected-character/epoch and fresh complete-catalog gates first.
    """
    require(type(data) is dict and set(data) == {name for name, _ in QUERY_PLAN},
            'Exact nine query results required')
    validate_tables(data['tables'])
    schema = validate_metadata(data['role_schema'], ('u_hero',))
    schema.update(validate_metadata(data['pet_schema'], ('u_hench_1', 'u_store_hench_1')))
    selected = _selected(data, schema)
    expected_pocket, expected_stored = _public_pets(public), _catalog_pets(storage_state)
    plain = lambda values: [{k: v for k, v in row.items() if k != 'serial'} for row in values]
    checks = dict(pocket_layout_resources=plain(selected['pocket']) == expected_pocket,
                  stored_layout_resources=plain(selected['stored']) == expected_stored)
    match = all(checks.values())
    return dict(state='compared_fields_match' if match else 'mismatch', selected_fields_match=match,
        checks=checks, persistence='partial_field_observation', shared_account_warehouse=True,
        **selected, limitations=dict(
            serials_observed_not_pinned=True, wire_permanent_serial_binding_verified=False,
            prior_serial_continuity_verified=False, all_growth_equipment_duration_fields_verified=False,
            other_assets_sql_verified=False, execution_and_normal_close_verified=False,
            atomic_snapshot_verified=False, save_queue_barrier_verified=False,
            crash_durability_verified=False))
