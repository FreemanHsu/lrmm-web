"""T299 fixed post-T292 selected-field SQL comparison; pure, with no executor.

Caller supplies exact archived report bytes, a fresh passive public projection,
and independently read T247 numeric rows. No file, clock, journal, snapshot
barrier, game connection or SQL execution is constructed here. Historical SQL
is a prior observation, never a new save measurement or wire identity proof.
"""
import copy
import hashlib
import json
import re

import starter_reward_save_model as save
from pet_view import PetView

# Re-export the existing plan/validators; no new SQL or widened field scope.
TABLES = save.TABLES
COLUMNS = save.COLUMNS
CAPACITIES = save.CAPACITIES
MARKERS = save.MARKERS
TABLE_QUERY = save.TABLE_QUERY
METADATA_QUERIES = save.METADATA_QUERIES
METADATA_GROUP_QUERY = save.METADATA_GROUP_QUERY
COUNT_QUERY = save.COUNT_QUERY
DATA_QUERIES = save.DATA_QUERIES
validate_tables = save.validate_tables
validate_metadata = save.validate_metadata
validate_counts = save.validate_counts
validate_rows = save.validate_rows
split_metadata_group = save.split_metadata_group

OLD_SQL_SHA256 = '5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e'
MOVE_SHA256 = 'bb4ca5094e6c14df0637dfda150de0b17ddbb60b59846000f1a5072410edbe96'
SOURCE_PET_SERIAL = '7716366045677772801'
PUBLIC_FIELDS = {'map', 'player', 'inventory', 'pets', 'skills', 'skill_points',
                 'quests', 'pets_snapshot_complete', 'skills_snapshot_complete',
                 'quests_snapshot_complete', 'epoch'}
PLAYER_FIELDS = {'entity_id', 'name', 'type', 'cell', 'level', 'gold', 'nickname',
                 'budget', 'stats', 'color', 'appearance', 'guild', 'effects',
                 'hp', 'max_hp'}
SESSION_FIELDS = ('epoch', 'player.entity_id', 'pets.*.generation')
ITEM_FIELDS = (('item_idx', 'item'), ('count', 'count'), ('opt', 'option'),
               ('opt_level', 'option_level'), ('duration', 'duration'),
               ('synergy', 'synergy'), ('synergy_level', 'synergy_level'))


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _uint(value, maximum=(1 << 53) - 1, minimum=0):
    return type(value) is int and minimum <= value <= maximum


def _bounded(value, depth=0, budget=None):
    if budget is None:
        budget = [10000]
    budget[0] -= 1
    _require(budget[0] >= 0 and depth <= 12, 'Public projection exceeds bounds')
    if value is None or type(value) is bool:
        return
    if type(value) is int:
        _require(_uint(value), 'Public integer outside exact range')
        return
    if type(value) is str:
        _require(len(value) <= 1024, 'Public string exceeds bounds')
        return
    _require(type(value) in (dict, list) and len(value) <= 128,
             'Bounded native JSON public projection required')
    if type(value) is dict:
        _require(all(type(k) is str and len(k) <= 128 for k in value), 'Invalid public key')
    for child in value.values() if type(value) is dict else value:
        _bounded(child, depth + 1, budget)


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      allow_nan=False, separators=(',', ':'))


def _equal(left, right):
    # JSON comparison distinguishes bool from int; _bounded rejects tuples.
    return _canonical(left) == _canonical(right)


def _report(raw, sha):
    _require(type(raw) is bytes and 0 < len(raw) <= 4 * 1024 * 1024,
             'Exact bounded historical report bytes required')
    _require(hashlib.sha256(raw).hexdigest() == sha, 'Historical report SHA differs')
    return json.loads(raw)


def _public(value, slots):
    """Validate actual public packet rows without inventing owner/barrier data."""
    _bounded(value)
    _require(type(value) is dict and set(value) == PUBLIC_FIELDS, 'Exact public fields required')
    _require(_uint(value['epoch'], minimum=1), 'Public epoch required')
    player = value['player']
    _require(type(player) is dict and set(player) == PLAYER_FIELDS, 'Exact player fields required')
    _require(_uint(player['entity_id'], 8191), 'Current player entity ID required')
    _require(type(player['cell']) is list and len(player['cell']) == 2
             and all(_uint(v, 255) for v in player['cell']), 'Invalid current cell')
    _require(all(value[k] is True for k in ('pets_snapshot_complete',
             'skills_snapshot_complete', 'quests_snapshot_complete')), 'Incomplete public assets')
    pets = value['pets']
    _require(type(pets) is dict and set(pets) == {f'1:{s}' for s in slots},
             'Fixed six pocket addresses required')
    generations = set()
    for key, row in pets.items():
        _require(type(row) is dict and _uint(row.get('generation'), minimum=1),
                 'Current pet generation required')
        generation = row['generation']
        _require(generation not in generations, 'Duplicate pet generation')
        generations.add(generation)
        raw = row.get('record_hex')
        _require(type(raw) is str and re.fullmatch('[0-9a-f]{240}', raw),
                 'Actual complete 120-byte pet record required')
        parsed = PetView.from_packet(b'\x67' + bytes.fromhex(raw)).public()
        expected = dict(parsed['view'], generation=generation, origin=parsed['origin'],
                        projection_revision=parsed['revision'], provenance=parsed['provenance'],
                        stats_current=parsed['stats_current'], record_hex=raw,
                        raw_hash=parsed['origin']['raw_hash'])
        # T619 schema addition: retain exact validation of pre-growth archived rows.
        growth_fields=('experience','base_experience','next_experience')
        if not any(field in row for field in growth_fields):
            for field in growth_fields:expected.pop(field)
        _require(_equal(expected, row), 'Pet row differs from actual complete record')
        _require(key == f"1:{row['slot']}" and row['storage'] == 1
                 and row['variant'] == 1 and row['equipment_slots'] == 0,
                 'Only dormant unequipped pocket pets supported')
    return copy.deepcopy(value)


def _stable(public):
    value = copy.deepcopy(public)
    del value['epoch'], value['player']['entity_id']
    for row in value['pets'].values():
        del row['generation']
        raw = bytes.fromhex(row['record_hex'])
        for field, offset in (('experience', 37), ('base_experience', 45), ('next_experience', 53)):
            row.setdefault(field, str(int.from_bytes(raw[offset:offset+8], 'little')))
    return value


def _differences(path, expected, actual, result):
    if type(expected) is dict and type(actual) is dict:
        for key in sorted(expected.keys() | actual.keys()):
            if key not in expected or key not in actual:
                result.append(dict(path=path + '.' + key, expected=expected.get(key),
                                   actual=actual.get(key), reason='missing_or_extra_field'))
            else:
                _differences(path + '.' + key, expected[key], actual[key], result)
    elif not _equal(expected, actual):
        result.append(dict(path=path, expected=copy.deepcopy(expected), actual=copy.deepcopy(actual)))


def _indexed(stored):
    return {table: {
        (str(row['socket_type']) + ':' + str(row['socket_num']) if table == 'u_item'
         else row['serial'] if table in ('u_hench_1', 'u_hero')
         else str(row['switch_number'] if table == 'u_hero_quest' else row['skillIndex'])): row
        for row in stored[table]} for table in TABLES}


def _mapped(public, stored, *, coordinates=True):
    """T247 proven mappings; duration stays raw, with no time interpretation."""
    differences = []
    def check(path, expected, actual):
        _differences(path, expected, actual, differences)
    hero = stored['u_hero'][0]
    wanted = dict(nickname=public['player']['nickname'], now_zone_idx=int(public['map']),
                  gold=public['player']['gold'], skill_point=public['skill_points'])
    if coordinates:
        wanted.update(now_zone_x=public['player']['cell'][0], now_zone_y=public['player']['cell'][1])
    for column, value in wanted.items():
        check('hero.' + column, value, hero[column])
    items = {(r['socket_type'], r['socket_num']): r for r in stored['u_item']}
    visible = {(kind, int(slot)): row for name, kind in (('pocket', 0), ('equipment', 2))
               for slot, row in public['inventory'][name].items()}
    check('items.addresses', sorted(visible), sorted(items))
    for address in items.keys() & visible.keys():
        for column, field in ITEM_FIELDS:
            check(f'items.{address[0]}:{address[1]}.{column}', visible[address][field], items[address][column])
    pets = {f"{r['position']}:{r['hench_order']}": r for r in stored['u_hench_1']}
    check('pets.addresses', sorted(public['pets']), sorted(pets))
    for address in pets.keys() & public['pets'].keys():
        row, sql = public['pets'][address], pets[address]
        raw = bytes.fromhex(row['record_hex'])
        wanted = dict(monster_type=row['resource'], sex=row['sex'], state=row['variant'],
            mixnum=int.from_bytes(raw[31:33], 'little'), baselevel=row['level'],
            exp=str(int.from_bytes(raw[37:45], 'little')), hp=row['stats'][10], mp=row['stats'][11],
            growthtype=raw[90], enchant_grade=raw[91], item_slot_total=row['equipment_slots'])
        for i in range(3):
            wanted[f'item_idx_{i}'] = row['equipment_items'][i]
            wanted[f'item_duration_{i}'] = row['equipment_durations'][i]
        for column, value in wanted.items():
            check(f'pets.{address}.{column}', value, sql[column])
    check('quests.public', {}, public['quests'])
    check('skills.public', [], public['skills'])
    check('quests.stored', [], stored['u_hero_quest'])
    check('skills.stored', [], stored['u_HeroSkill'])
    return differences


def compare_pocket_save(current_public, *, old_sql_report_bytes, move_report_bytes,
                        table_rows, metadata, rows, counts_before, counts_after):
    """Compare one passive reentry and a new fixed five-table observation.

    Invalid history, SQL structure or pet packets raise ValueError; other
    public/selected-field changes may return mismatch with actual rows.
    Only epoch/entity_id/pet generation vary
    across public entries. Cell remains exactly T292 (107,108). SHA pins identify
    historical documents, not authority, freshness, or permanent pet identities.
    The driver must separately establish source/owner/close/freshness and trace.
    """
    old_report = _report(old_sql_report_bytes, OLD_SQL_SHA256)
    move = _report(move_report_bytes, MOVE_SHA256)
    before = _public(move['before_public'], range(6))
    after = _public(move['after_public'], (1, 2, 3, 4, 5, 19))
    current = _public(current_public, (1, 2, 3, 4, 5, 19))
    _require(current['epoch'] > after['epoch'], 'A later passive public entry is required')
    # Explicitly verify the historical full record bridge. The pin is document
    # provenance; this comparison does not authenticate a later wire record.
    a, b = copy.deepcopy(before), copy.deepcopy(after)
    source, target = a['pets'].pop('1:0'), b['pets'].pop('1:19')
    _require(_equal(a, b) and bytes.fromhex(source['record_hex'])[2:]
             == bytes.fromhex(target['record_hex'])[2:]
             and target['generation'] > max(r['generation'] for r in before['pets'].values()),
             'Historical move must preserve all 118 non-address bytes and other assets')

    old = old_report['comparison']['stored']
    # Reconstitute ONLY the pinned historical normalized numeric rows, then
    # rerun existing validators. These rows are never the new SQL observation.
    old_rows = {t: [[save.MARKERS[t]] + ([1] if t == 'u_hero' else [])
                   + [int(r[c]) if 'serial' in c or c == 'exp' else r[c]
                      for c in save.COLUMNS[t]] for r in old[t]] for t in TABLES}
    old_checked = validate_rows(old_report['metadata'], old_rows,
                               old_report['counts_before'], old_report['counts_after'])
    _require(_equal(old, old_checked) and not _mapped(before, old, coordinates=False),
             'Old SQL fields do not support the fixed pre-move public profile')
    source_sql = [r for r in old['u_hench_1'] if r['position'] == 1 and r['hench_order'] == 0]
    _require(len(source_sql) == 1 and source_sql[0]['serial'] == SOURCE_PET_SERIAL,
             'Pinned source SQL serial differs')

    tables = validate_tables(table_rows)
    stored = validate_rows(metadata, rows, counts_before, counts_after)
    expected = copy.deepcopy(old)
    expected['u_hero'][0].update(now_zone_x=current['player']['cell'][0],
                               now_zone_y=current['player']['cell'][1])
    for row in expected['u_hench_1']:
        if row['serial'] == SOURCE_PET_SERIAL:
            row['hench_order'] = 19
    differences = []
    _differences('public', _stable(after), _stable(current), differences)
    _differences('sql', _indexed(expected), _indexed(stored), differences)
    # Public malformed structure already fails closed above; field drift is
    # reported before attempting dependent mapping of that unsupported shape.
    if not any(d['path'].startswith('public.') for d in differences):
        differences.extend(_mapped(current, stored))
    observations = []
    pet_sql = {f"{r['position']}:{r['hench_order']}": r for r in stored['u_hench_1']}
    for address, public in sorted(current['pets'].items()):
        if address in pet_sql:
            raw = bytes.fromhex(public['record_hex'])
            observations.append(dict(address=address, sql_serial=pet_sql[address]['serial'],
                public_record_hex=raw.hex(), public_raw_hash=public['raw_hash'],
                public_duration_raw=[int.from_bytes(raw[i:i + 4], 'little') for i in (92, 96)],
                sql_duration_raw=pet_sql[address]['duration'], interpretation='unresolved'))
    return dict(state='mismatch' if differences else 'compared_fields_match',
        persistence='partial_field_observation', tables=tables, stored=stored,
        differences=differences, pet_observations=observations,
        historical_sources=dict(old_sql_sha256=OLD_SQL_SHA256, move_sha256=MOVE_SHA256,
                                old_sql_is_new_observation=False),
        current_public_sha256=hashlib.sha256(_canonical(current).encode('ascii')).hexdigest(),
        normalized_session_fields=list(SESSION_FIELDS),
        source_sql_serial=SOURCE_PET_SERIAL, permanent_pet_identity_inferred=False,
        unknown=['pet_duration_units_and_elapsed_time_and_wire_mapping',
                 'other_item_duration_units_and_elapsed_time',
                 'pet_name_bytes_and_base_stats_race_max_level_public_mapping',
                 'unselected_SQL_fields_including_derived_stats_and_timestamps',
                 'pet_serial_to_wire_permanent_identity',
                 'save_queue_atomicity_and_crash_durability',
                 'current_owner_freshness_normal_close_and_action_trace_require_external_driver'])
