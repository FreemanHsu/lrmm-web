"""T247 fixed uid1/slot1 post-reward SELECT plan and pure comparisons.

No CLI, I/O, credentials, SQL executor or game connection. The caller owns
normal-close/source/lease/transport guards; supplied JSON cannot prove them.
Current schema must pass before the caller executes DATA_QUERIES. SQL values
are numeric only; all 64-bit evidence leaves this module as decimal strings.
"""
import hashlib
from collections import Counter
from types import MappingProxyType

from starter_reward_snapshot import normalize_snapshot
from research_item_duration import verify as verify_item_duration


SERIAL = 7716319698333339649
SERVER_SHA256 = '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
TABLES = ('u_hero', 'u_item', 'u_hench_1', 'u_hero_quest', 'u_HeroSkill')
OWNERS = (('id_idx', 'hero_order'),) * 4 + (('heroIndex', 'heroSocketNum'),)
HERO_COLUMNS = ('id_idx', 'hero_order', 'serial', 'hero_type', 'nickname',
                'now_zone_idx', 'now_zone_x', 'now_zone_y', 'revive_zone_idx',
                'gold', 'skill_point')
ITEM_COLUMNS = ('id_idx', 'hero_order', 'serial', 'item_idx', 'socket_type',
                'socket_num', 'count', 'opt', 'opt_level', 'duration',
                'synergy', 'synergy_level')
# Only fields explicitly written by MakeUHenchQuery, not cached/derived
# maxhp/maxmp/ap/dp/hc/hd or speed columns merely present in the loader.
PET_COLUMNS = ('id_idx', 'hero_order', 'serial', 'position', 'hench_order',
               'monster_type', 'sex', 'state', 'mixnum', 'baselevel',
               'max_baselevel', 'exp', 'str', 'dex', 'aim', 'luck', 'hp', 'mp',
               'growthtype', 'race_val', 'enchant_grade', 'item_slot_total',
               'item_idx_0', 'item_serial_0', 'item_duration_0',
               'item_idx_1', 'item_serial_1', 'item_duration_1',
               'item_idx_2', 'item_serial_2', 'item_duration_2', 'duration')
QUEST_COLUMNS = ('id_idx', 'hero_order', 'switch_number', 'success_count')
SKILL_COLUMNS = ('heroIndex', 'heroSocketNum', 'skillIndex', 'skillLevel', 'skillPoint')
COLUMNS = MappingProxyType(dict(zip(TABLES, (HERO_COLUMNS, ITEM_COLUMNS,
                                           PET_COLUMNS, QUEST_COLUMNS, SKILL_COLUMNS))))
CAPACITIES = MappingProxyType(dict(zip(TABLES, (1, 95, 23, 1865, 32))))
MARKERS = MappingProxyType({table: 2470 + i for i, table in enumerate(TABLES)})
INTEGER_BITS = MappingProxyType(dict(tinyint=8, smallint=16, mediumint=24, int=32, bigint=64))
TABLE_QUERY = ("SELECT BINARY TABLE_TYPE='BASE TABLE',CONCAT('NPC_COL_',TABLE_NAME) "
               "FROM information_schema.TABLES WHERE BINARY TABLE_SCHEMA='gamedata' "
               "AND BINARY TABLE_NAME IN (" + ','.join("'" + t + "'" for t in TABLES)
               + ') LIMIT 6;')
METADATA_QUERIES = MappingProxyType({table:
    "SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',TABLE_NAME,'__',COLUMN_NAME,'__',"
    "DATA_TYPE,'__',(COLUMN_TYPE LIKE '%unsigned%'),'__',(IS_NULLABLE='YES')) "
    "FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='gamedata' "
    "AND BINARY TABLE_NAME='" + table + "' AND BINARY COLUMN_NAME IN ("
    + ','.join("'" + c + "'" for c in COLUMNS[table] + (('name',) if table == 'u_hero' else ()))
    + ') ORDER BY ORDINAL_POSITION LIMIT ' + str(len(COLUMNS[table]) + (2 if table == 'u_hero' else 1)) + ';'
    for table in TABLES})
# Independent fixed table tags let the grouped transport retain and cross-check
# the original owner encoded by MySQL. Keep the standalone queries as evidence.
METADATA_TAGS = MappingProxyType({table: str(2620 + i) for i, table in enumerate(TABLES)})
METADATA_ROW_COUNT = sum(len(COLUMNS[t]) + (t == 'u_hero') for t in TABLES)
METADATA_GROUP_QUERY = (
    "SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',CASE BINARY TABLE_NAME "
    + ' '.join("WHEN '" + t + "' THEN '" + METADATA_TAGS[t] + "'" for t in TABLES)
    + " END,'__',TABLE_NAME,'__',COLUMN_NAME,'__',DATA_TYPE,'__',"
      "(COLUMN_TYPE LIKE '%unsigned%'),'__',(IS_NULLABLE='YES')) "
      "FROM information_schema.COLUMNS WHERE "
    + ' OR '.join("(BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='" + t
        + "' AND BINARY COLUMN_NAME IN ("
        + ','.join("'" + c + "'" for c in COLUMNS[t] + (('name',) if t == 'u_hero' else ()))
        + '))' for t in TABLES)
    + ' ORDER BY BINARY TABLE_NAME,ORDINAL_POSITION LIMIT ' + str(METADATA_ROW_COUNT + 1) + ';')
COUNT_QUERY = ' UNION ALL '.join(
    f'SELECT {2480+i},COUNT(*) FROM gamedata.{table} WHERE {owner}=1 AND {slot}=1'
    for i, (table, (owner, slot)) in enumerate(zip(TABLES, OWNERS))) + ';'
DATA_QUERIES = MappingProxyType({table:
    f'SELECT {MARKERS[table]},'
    + ("COALESCE(BINARY name=BINARY '1707120701',0)," if table == 'u_hero' else '')
    + ','.join('`' + c + '`' for c in COLUMNS[table])
    + f' FROM gamedata.{table} WHERE {owner}=1 AND {slot}=1 ORDER BY '
    + (('serial', 'socket_type,socket_num,serial', 'position,hench_order,serial',
        'switch_number', 'skillIndex')[i])
    + f' LIMIT {CAPACITIES[table]+1};'
    for i, (table, (owner, slot)) in enumerate(zip(TABLES, OWNERS))})


def _require(ok, label):
    if not ok:
        raise ValueError(label)


def _uint(value, bits=64):
    return type(value) is int and 0 <= value < 2 ** bits


def validate_tables(rows):
    _require(type(rows) is list and len(rows) == len(TABLES), 'Missing base tables')
    seen = set()
    for row in rows:
        _require(type(row) is dict and set(row) == {'ordinal', 'name'}, 'Invalid table metadata')
        _require(type(row['ordinal']) is int and row['ordinal'] == 1
                 and type(row['name']) is str and row['name'] in TABLES
                 and row['name'] not in seen, 'Unexpected/non-base/duplicate table')
        seen.add(row['name'])
    return list(TABLES)


def validate_metadata(metadata):
    """Exact helper npc_columns groups, including unsigned/nullable metadata.

    Static SQL establishes column names, not present DB type declarations.
    Accept only supported integer columns (bigint for serial/exp), then bind
    each actual value to this observed type's signed/unsigned range as well.
    """
    _require(type(metadata) is dict and set(metadata) == set(TABLES), 'Missing schema groups')
    result = {}
    for table in TABLES:
        columns = COLUMNS[table] + (('name',) if table == 'u_hero' else ())
        rows, seen, ordinals = metadata[table], {}, set()
        _require(type(rows) is list and len(rows) == len(columns), 'Missing selected columns')
        for row in rows:
            _require(type(row) is dict and set(row) == {'ordinal', 'name'}, 'Invalid schema row')
            ordinal, encoded = row['ordinal'], row['name']
            _require(type(ordinal) is int and 1 <= ordinal <= 4096
                     and ordinal not in ordinals and type(encoded) is str
                     and len(encoded) <= 160, 'Invalid metadata encoding/ordinal')
            parts = encoded.split('__')
            _require(len(parts) == 5, 'Invalid metadata encoding')
            owner, column, dtype, unsigned, nullable = parts
            _require(owner == table and column in columns and column not in seen
                     and unsigned in ('0', '1') and nullable in ('0', '1'), 'Unexpected metadata')
            allowed = ('char', 'varchar', 'binary', 'varbinary') if column == 'name' else INTEGER_BITS
            _require(dtype in allowed, 'Unsupported selected-column type')
            if 'serial' in column or column == 'exp':
                _require(dtype == 'bigint', '64-bit column requires bigint')
            seen[column] = dict(type=dtype, unsigned=unsigned == '1',
                                nullable=nullable == '1', ordinal=ordinal)
            ordinals.add(ordinal)
        result[table] = seen
    return result


def split_metadata_group(rows):
    """Strict grouped npc_columns -> original metadata API, with no defaults.

    Tags and embedded table names must agree; all original schema checks run
    before the caller may issue any data SELECT. Repeated ordinals are legal
    across tables, never within one table.
    """
    _require(type(rows) is list and len(rows) == METADATA_ROW_COUNT,
             'Missing/extra grouped metadata')
    owners = {tag: table for table, tag in METADATA_TAGS.items()}
    grouped = {table: [] for table in TABLES}
    for row in rows:
        _require(type(row) is dict and set(row) == {'ordinal', 'name'}
                 and type(row['name']) is str and len(row['name']) <= 166,
                 'Invalid grouped metadata row')
        parts = row['name'].split('__', 1)
        _require(len(parts) == 2 and parts[0] in owners, 'Unknown metadata tag')
        table = owners[parts[0]]
        grouped[table].append(dict(ordinal=row['ordinal'], name=parts[1]))
    validate_metadata(grouped)
    return grouped


def validate_counts(rows):
    _require(type(rows) is list and len(rows) == len(TABLES), 'Missing owner counts')
    found = {}
    for row in rows:
        _require(type(row) is list and len(row) == 2 and all(_uint(v) for v in row)
                 and 2480 <= row[0] <= 2484 and row[0] not in found, 'Invalid owner count')
        found[row[0]] = row[1]
    result = {table: found[2480 + i] for i, table in enumerate(TABLES)}
    _require(result['u_hero'] == 1 and all(result[t] <= CAPACITIES[t] for t in TABLES),
             'Unsupported owner cardinality')
    return result


def _supported_bits(table, column):
    if 'serial' in column or column == 'exp':
        return 64
    if column in ('id_idx', 'heroIndex', 'gold', 'duration') or column.startswith('item_duration_'):
        return 32
    if column in ('hero_order', 'heroSocketNum', 'hero_type', 'socket_type', 'socket_num',
                  'opt', 'opt_level', 'synergy', 'synergy_level', 'position', 'hench_order',
                  'sex', 'state', 'max_baselevel', 'growthtype', 'enchant_grade', 'item_slot_total'):
        return 8
    # No mapping of quest success_count to public state is asserted. Its
    # database type supplies the bound, since this first profile expects empty.
    return 64 if table == 'u_hero_quest' else 16


def validate_rows(metadata, rows, counts_before, counts_after):
    schema = validate_metadata(metadata)
    before, after = validate_counts(counts_before), validate_counts(counts_after)
    _require(before == after, 'Owner cardinality changed during read')
    _require(type(rows) is dict and set(rows) == set(TABLES), 'Missing row groups')
    result = {}
    for table, (owner, slot) in zip(TABLES, OWNERS):
        group = rows[table]
        _require(type(group) is list and len(group) == before[table], 'Row count/transport mismatch')
        records = []
        for row in group:
            extra = 2 if table == 'u_hero' else 1
            _require(type(row) is list and len(row) == len(COLUMNS[table]) + extra
                     and all(_uint(v) for v in row) and row[0] == MARKERS[table], 'Invalid numeric row')
            if table == 'u_hero':
                _require(row[1] == 1, 'Stored hero name differs')
            record = dict(zip(COLUMNS[table], row[extra:]))
            for column, value in record.items():
                meta = schema[table][column]
                bits = INTEGER_BITS[meta['type']] - (not meta['unsigned'])
                _require(_uint(value, min(bits, _supported_bits(table, column))),
                         'Stored value exceeds supported/observed type')
            _require(record[owner] == record[slot] == 1, 'Wrong stored owner/slot')
            records.append(record)
        if table == 'u_hero':
            _require(records[0]['serial'] == SERIAL and records[0]['hero_type'] == 0,
                     'Wrong stored fixed character')
        if table == 'u_item':
            _require(all(r['socket_type'] in (0, 2)
                         and r['socket_num'] < (80 if r['socket_type'] == 0 else 15)
                         and r['item_idx'] > 0 and r['count'] > 0 for r in records), 'Invalid item address/count')
            keys = [(r['socket_type'], r['socket_num']) for r in records]
        elif table == 'u_hench_1':
            _require(all(r['position'] in (0, 1)
                         and r['hench_order'] < (3 if r['position'] == 0 else 20)
                         and r['monster_type'] > 0 for r in records), 'Invalid pet address/resource')
            keys = [(r['position'], r['hench_order']) for r in records]
        else:
            key = 'switch_number' if table == 'u_hero_quest' else 'skillIndex' if table == 'u_HeroSkill' else 'serial'
            keys = [r[key] for r in records]
        _require(len(set(keys)) == len(keys), 'Duplicate stored address/key')
        # T113 stacking can store serial0 or repeated item serials; only pet
        # serials carry this demonstrated uniqueness/nonzero identity rule.
        if table == 'u_hench_1':
            serials = [r['serial'] for r in records]
            _require(all(serials) and len(set(serials)) == len(serials), 'Invalid/duplicate serial')
        # Preserve precise numeric evidence in JSON/JS consumers.
        for record in records:
            for column in record:
                if 'serial' in column or column == 'exp' or record[column] > (1 << 53) - 1:
                    record[column] = str(record[column])
        result[table] = sorted(records, key=lambda r: tuple(int(r[c]) for c in COLUMNS[table]))
    return result


def compare_save(snapshot, *, table_rows, metadata, rows, counts_before, counts_after,
                 untouched_starter_reward=False):
    """Compare complete T233 raw snapshot with fixed, bounded stored rows.

    This is a selected-field observation, not a reward receipt, overall ACK,
    transaction, timestamp interpretation or authentication of external data.
    Call after the driver verifies its frozen final public snapshot and close.
    untouched_starter_reward requires a proven first-grant-only operation trace
    with no item equip/use/transfer; never infer it from an empty equipment bag.
    """
    _require(type(untouched_starter_reward) is bool, 'Explicit untouched-path evidence flag required')
    duration_rule = verify_item_duration() if untouched_starter_reward else None
    tables = validate_tables(table_rows)
    stored = validate_rows(metadata, rows, counts_before, counts_after)
    current = normalize_snapshot(snapshot)
    _require(current['identity'] == dict(slot=1, name='1707120701', type=0),
             'Wrong public selected character')
    result = dict(state='incomplete', persistence='partial_field_observation',
                  snapshot_digest=current['digest'], tables=tables, stored=stored,
                  differences=[], duration_observations=[], pet_observations=[],
                  unknown=['duration_units_and_elapsed_time', 'pet_name_bytes',
                           'pet_base_stats_race_and_max_level_public_mapping',
                           'pet_serial_to_wire_permanent_identity',
                           'save_queue_atomicity_and_crash_durability'],
                  reward_target_evaluation='external_T233_manifest_comparison',
                  item_duration_rule=duration_rule)
    if duration_rule is not None:
        result['unknown'][0] = 'other_item_and_pet_duration_units_and_elapsed_time'
    if not current['complete']:
        result['missing'] = list(current['missing'])
        return result
    world, differences = current['world'], result['differences']
    def check(path, expected, actual):
        if expected != actual:
            differences.append(dict(path=path, expected=expected, actual=actual))
    hero = stored['u_hero'][0]
    for column, expected in dict(nickname=world['player']['nickname'], now_zone_idx=int(world['map']),
                                 now_zone_x=world['player']['cell'][0], now_zone_y=world['player']['cell'][1],
                                 gold=world['player']['gold'], skill_point=world['skill_points']).items():
        check('hero.' + column, expected, hero[column])
    for column, expected in dict(nickname=1, now_zone_idx=57, revive_zone_idx=57, gold=0, skill_point=0).items():
        check('reward.hero.' + column, expected, hero[column])
    public_items = {(kind, int(key)): value for name, kind in (('pocket', 0), ('equipment', 2))
                    for key, value in world['inventory'][name].items()}
    sql_items = {(r['socket_type'], r['socket_num']): r for r in stored['u_item']}
    check('items.addresses', [list(k) for k in sorted(public_items)], [list(k) for k in sorted(sql_items)])
    for address in sorted(public_items.keys() & sql_items.keys()):
        public, sql = public_items[address], sql_items[address]
        for col, field in (('item_idx', 'item'), ('count', 'count'), ('opt', 'option'),
                           ('opt_level', 'option_level'), ('synergy', 'synergy'), ('synergy_level', 'synergy_level')):
            check(f'items.{address[0]}:{address[1]}.{col}', public[field], sql[col])
        interpretation = 'unresolved'
        if duration_rule is not None and address[0] == 0 and public['item'] == sql['item_idx'] == 8326:
            expected = duration_rule['new_internal_duration']
            check(f'items.{address[0]}:{address[1]}.public_duration', expected, public['duration'])
            check(f'items.{address[0]}:{address[1]}.stored_duration', expected, sql['duration'])
            interpretation = 'T252_type1_untouched_pocket_seconds_no_elapsed_deduction'
        result['duration_observations'].append(dict(kind='item', address=list(address),
            serial=sql['serial'], public_raw=public['duration'], stored_raw=sql['duration'],
            raw_equal=public['duration'] == sql['duration'], interpretation=interpretation))
    public_pets = {(p['storage'], p['slot']): p for p in world['pets'].values()}
    sql_pets = {(r['position'], r['hench_order']): r for r in stored['u_hench_1']}
    check('pets.addresses', [list(k) for k in sorted(public_pets)], [list(k) for k in sorted(sql_pets)])
    check('reward.pet_resources', [[208, 3], [278, 1], [327, 1], [341, 1]],
          [list(v) for v in sorted(Counter(r['monster_type'] for r in stored['u_hench_1']).items())])
    for address in sorted(public_pets.keys() & sql_pets.keys()):
        public, sql = public_pets[address], sql_pets[address]
        raw = bytes.fromhex(public['origin']['record_hex'])
        values = dict(monster_type=public['resource'], sex=public['sex'], state=public['variant'],
                      baselevel=public['level'], mixnum=int.from_bytes(raw[31:33], 'little'),
                      exp=str(int.from_bytes(raw[37:45], 'little')), hp=public['stats'][10],
                      mp=public['stats'][11], growthtype=raw[90], enchant_grade=raw[91],
                      item_slot_total=public['equipment_slots'])
        for i in range(3):
            values[f'item_idx_{i}'] = public['equipment_items'][i]
        for column, expected in values.items():
            check(f'pets.{address[0]}:{address[1]}.{column}', expected, sql[column])
        check(f'reward.pets.{address[0]}:{address[1]}.position', 1, sql['position'])
        check(f'reward.pets.{address[0]}:{address[1]}.state', 1, sql['state'])
        result['pet_observations'].append(dict(address=list(address), serial=sql['serial'],
            origin_raw_hash=public['origin']['raw_hash'], origin_record_hex=raw.hex(),
            base_stats={c: sql[c] for c in ('str', 'dex', 'aim', 'luck', 'race_val', 'max_baselevel')},
            comparison='same_observed_address_not_permanent_wire_identity'))
        result['duration_observations'].append(dict(kind='pet', address=list(address), serial=sql['serial'],
            public_record92=int.from_bytes(raw[92:96], 'little'),
            public_record96=int.from_bytes(raw[96:100], 'little'), stored_raw=sql['duration'],
            public_equipment=list(public['equipment_durations']),
            stored_equipment=[sql[f'item_duration_{i}'] for i in range(3)], interpretation='unresolved'))
    # Initial empty quests/skills are a scoped, unambiguous comparison. Do not
    # silently map DB success_count to public state for an unsupported profile.
    check('reward.quests.public', {}, world['quests'])
    check('reward.quests.stored', [], stored['u_hero_quest'])
    check('reward.skills.public', [], world['skills'])
    check('reward.skills.stored', [], stored['u_HeroSkill'])
    result['state'] = 'mismatch' if differences else 'compared_fields_match'
    return result


# Exact finite non-secret SQL/field-transfer windows from the verified ELF.
STATIC_WINDOWS = {59525: '0fb6462988432e0fb6462a88432f0fb7462c668943300fb7462e668943320fb746308843348b46348b56388943380fb7467c89533c668943400fb7467e668943420fb78680000000668943440fb78682000000668943460fb78684000000668943480fb786860000006689434a0fb786880000006689434c0fb7868a0000006689434e0fb74672668943500fb74674668943520fb686a80000008843540fb7868c000000668943560fb646528843588b46588943608b465489435c',
 140571: '8b550c8b426089d1898424a40000008b425c898424a00000008b82940000008984249c0000008b828c0000008b929000000089842494000000899424980000000fb78188000000898424900000008b81840000008984248c0000008b417c8b918000000089842484000000899424880000000fb74178898424800000008b41748944247c8b416c8b517089442474895424780fb74168894424700fb641648944246c0fb64158894424680fb74156894424640fb64154894424600fb741528944245c0fb74150894424580fb74146894424540fb74144894424500fb741428944244c0fb74140894424488b41388b513c89442440895424440fb641348944243c0fb74132894424380fb74130894424340fb6412f894424300fb6412e895c24288944242c0fb7410c894424240fb64101894424200fb6018944241c8b41048b510889742408c744240404aa1208894424140fb645a389542418894424108b45108944240c8b4508890424e8ee1dfeff',
 316001: '0fb6462988431d0fb6462a88431e0fb7462c6689431f0fb74630663dc80066894321760666c74321c8000fb7462e8d4b3e8b56388dbd44fbffff668943238b46348953298943258b46448b564889432d8953318b463c8b56408943358953390fb6464c8d565e88433d8b465e89433e8b42048941048b42088941088b420c89410c8b42108941108b42148941148b42188941180fb786aa0000006689434c0fb786ac0000006689434e0fb686a800000088435a0fb6465288435b',
 922140: '73656c656374207377697463685f6e756d6265722c20737563636573735f636f756e742c20554e49585f54494d455354414d5028737563636573735f74696d65292066726f6d20755f6865726f5f71756573742077686572652069645f6964783d257520414e44206865726f5f6f726465723d256400',
 922524: '73656c6563742069645f6964782c206865726f5f6f726465722c2073657269616c2c206974656d5f6964782c20736f636b65745f747970652c20736f636b65745f6e756d2c20636f756e742c206f70742c206f70745f6c6576656c2c206475726174696f6e2c20554e49585f54494d455354414d50286c6173745f636865636b5f74696d65292c2073796e657267792c2073796e657267795f6c6576656c2c20554e49585f54494d455354414d50284e4f572829292066726f6d20755f6974656d2077686572652069645f6964783d257520414e44206865726f5f6f726465723d256420414e4420736f636b65745f7479706520213d20256400',
 923232: '73656c65637420736b696c6c496e6465782c20736b696c6c4c6576656c2c20736b696c6c506f696e742c20554e49585f54494d455354414d50286c6561726e696e6744617465292066726f6d20755f4865726f536b696c6c207768657265206865726f496e6465783d257520414e44206865726f536f636b65744e756d3d256400',
 924668: '73656c6563742069645f6964782c206865726f5f6f726465722c2073657269616c2c20706f736974696f6e2c2068656e63685f6f726465722c206d6f6e737465725f747970652c206e616d652c207365782c2073746174652c206d69786e756d2c20626173656c6576656c2c206d61785f626173656c6576656c2c206578702c2073706565645f6d6f76652c2073706565645f61747461636b2c2073706565645f736b696c6c2c207374722c206465782c2061696d2c206c75636b2c2061702c2064702c2068632c2068642c2068702c206d702c206d617868702c206d61786d702c206974656d302c206974656d312c206974656d322c2067726f777468747970652c20726163655f76616c2c2069676e5f6174745f636e742c206164645f646566656e73655f636e742c20656e6368616e745f67726164652c206974656d5f736c6f745f746f74616c2c206974656d5f6964785f302c206974656d5f73657269616c5f302c206974656d5f6475726174696f6e5f302c206974656d5f6964785f312c206974656d5f73657269616c5f312c206974656d5f6475726174696f6e5f312c206974656d5f6964785f322c206974656d5f73657269616c5f322c206974656d5f6475726174696f6e5f322c206475726174696f6e2c20554e49585f54494d455354414d50286c6173745f636865636b5f74696d65292066726f6d20755f68656e63685f25642077686572652069645f6964783d257520414e44206865726f5f6f726465723d256420414e4420706f736974696f6e20213d20256420257300',
 925352: '73656c6563742073657269616c2c20636c6173732c206e616d652c206865726f5f747970652c206e6f775f7a6f6e655f6964782c6e6f775f7a6f6e655f782c6e6f775f7a6f6e655f792c696e69745f706f735f6c617965722c7265766976655f7a6f6e655f6964782c626173656c6576656c2c676f6c642c6578702c73706565645f6d6f76652c7374722c6465782c61696d2c6c75636b2c61702c64702c68632c68642c68702c6d702c6162696c5f66726565706f696e742c6176617461725f686561642c206176617461725f626f64792c6176617461725f666f6f742c2072657475726e5f74696d652c206c696d69745f7a6f6e655f6964782c206e69636b6e616d652c20554e49585f54494d455354414d50286c6173745f6c6f676f75745f74696d65292c20736b696c6c5f706f696e742066726f6d20755f6865726f2057484552452069645f6964783d257520414e44206865726f5f6f726465723d256400',
 926960: '696e7365727420696e746f20755f4865726f536b696c6c2076616c7565732825752c25642c25642c25642c25642c2046524f4d5f554e495854494d45282575292900',
 927116: '696e7365727420696e746f20755f6974656d2076616c7565732825752c25642c256c6c752c25752c25642c25642c25642c25642c25642c25752c4e4f5728292c25642c25642900',
 927624: '696e7365727420696e746f20755f6865726f5f71756573742076616c7565732825752c25642c25642c25642c46524f4d5f554e495854494d45282575292900',
 927792: '75706461746520755f6865726f20736574207265766976655f7a6f6e655f6964783d25642c696e69745f706f735f6c617965723d25642c6e6f775f7a6f6e655f6964783d25642c6e6f775f7a6f6e655f783d25642c6e6f775f7a6f6e655f793d25642c626173656c6576656c3d25642c676f6c643d25752c6578703d256c6c752c7374723d25642c6465783d25642c61696d3d25642c6c75636b3d25642c61703d25642c64703d25642c68633d25642c68643d25642c68703d25642c6d703d25642c6162696c5f66726565706f696e743d25642c207265735f666972653d25642c207265735f7761746572203d2025642c7265735f65617274683d25642c7265735f77696e64203d2025642c7265735f646576696c203d2025642c206176617461725f686561643d25642c206176617461725f626f64793d25642c6176617461725f666f6f743d25642c2072657475726e5f74696d653d2575202c206e69636b6e616d653d25642c206c6173745f6c6f676f75745f74696d653d46524f4d5f554e495854494d45282575292c20736b696c6c5f706f696e743d25642c206c696d69745f7a6f6e655f6964783d25642077686572652069645f6964783d257520616e64206865726f5f6f726465723d256400',
 928260: '696e7365727420696e746f202573202869645f6964782c206865726f5f6f726465722c2073657269616c2c20706f736974696f6e2c2068656e63685f6f726465722c206d6f6e737465725f747970652c206e616d652c207365782c2073746174652c206d69786e756d2c20626173656c6576656c2c206d61785f626173656c6576656c2c206578702c207374722c206465782c2061696d2c206c75636b2c2068702c206d702c2067726f777468747970652c20726163655f76616c2c20656e6368616e745f67726164652c206974656d5f736c6f745f746f74616c2c206974656d5f6964785f302c206974656d5f73657269616c5f302c206974656d5f6475726174696f6e5f302c206974656d5f6964785f312c206974656d5f73657269616c5f312c206974656d5f6475726174696f6e5f312c206974656d5f6964785f322c206974656d5f73657269616c5f322c206974656d5f6475726174696f6e5f322c206475726174696f6e2c206c6173745f636865636b5f74696d65292076616c7565732825752c25642c256c6c752c25642c25642c25642c272573272c25642c25642c25642c25642c25642c256c6c752c25642c25642c25642c25642c25642c25642c25642c25642c25642c2025642c25642c256c6c752c25752c25642c256c6c752c25752c25642c256c6c752c25752c2025752c46524f4d5f554e495854494d45282575292900'}
STATIC_WINDOWS_SHA256 = 'e989e60628ab833cb73eb55fd480af1e8d19ede54870769f5d3959c5c6da14a3'


def validate_static_evidence(server_bytes=None):
    """Archive integrity, optionally exact caller-supplied ELF bytes; no I/O."""
    material = b''.join(k.to_bytes(4, 'little') + bytes.fromhex(v)
                        for k, v in sorted(STATIC_WINDOWS.items()))
    _require(hashlib.sha256(material).hexdigest() == STATIC_WINDOWS_SHA256,
             'Static window archive differs')
    if server_bytes is not None:
        _require(type(server_bytes) is bytes and len(server_bytes) <= 16 * 1024 * 1024,
                 'Invalid bounded server bytes')
        _require(hashlib.sha256(server_bytes).hexdigest() == SERVER_SHA256, 'Server SHA differs')
        for offset, encoded in STATIC_WINDOWS.items():
            window = bytes.fromhex(encoded)
            _require(server_bytes[offset:offset + len(window)] == window, 'Static source window differs')
    return {'mode': 'full_source' if server_bytes is not None else 'archive_only',
            'windows': len(STATIC_WINDOWS), 'actual_connection': False}
