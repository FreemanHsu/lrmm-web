"""T098 opt-in fixed read-only purchase save verifier; root runs under lease.

Requires a passed live report ending offline AND a currently offline gateway.
No login/game command/SQL write. --schema-only reads only bounded column metadata.
Without --baseline capture the protected 8-pet/30-item pre-purchase baseline;
with --baseline require those identities plus exactly one new ordinary 806 and
100 fewer gold. Console credentials/output remain in the existing safe helper.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

sys.dont_write_bytecode = True
from check_inventory_save import load_credentials, run_console

ROOT = Path(__file__).resolve().parents[1]
PET_HISTORY = ROOT / 'docs/evidence/t036-core-partial-sql.json'
ITEM_HISTORY = ROOT / 'docs/evidence/t036-core-partial-inventory-sql.json'
ITEM_COLUMNS = ['id_idx', 'hero_order', 'serial', 'item_idx', 'socket_type',
                'socket_num', 'count', 'opt', 'opt_level', 'duration', 'synergy', 'synergy_level']
HERO_COLUMNS = ['id_idx', 'hero_order', 'gold']
PET_COLUMNS = ['id_idx', 'hero_order', 'position', 'hench_order', 'monster_type', 'serial']
TYPE_NAMES = {1: 'tinyint', 2: 'smallint', 3: 'mediumint', 4: 'int', 5: 'bigint'}
META_COLUMNS = list(dict.fromkeys(ITEM_COLUMNS + HERO_COLUMNS))
STATIC_SCHEMA = {
    'ZoneServer_sha256': '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb',
    'u_item.frm_sha256': 'd25887b31259cf221e8bc2ef2762780fba4d766476b53947f55f8f53b3e155fb',
    'u_hero.frm_sha256': '5e3cd6b59ecb5bf5af263c7bf335551181050590984445499f85d9ea31f92b48',
    'item_column_names_offset': 8913, 'hero_column_names_offset': 10065,
    'item_load_sql_file_offset': 0xe139c, 'hero_load_sql_file_offset': 0xe1ea8,
    'item_save_sql_file_offset': 0xe258c, 'hero_save_sql_file_offset': 0xe2830,
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def schema_query():
    # Short fixed metadata query avoids a long shell line over the old serial console.
    # Only schema names/types are read; no account values or arbitrary SQL inputs.
    return ("SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',TABLE_NAME,'__',COLUMN_NAME,'__',"
            "DATA_TYPE,'__',(COLUMN_TYPE LIKE '%unsigned%'),'__',(IS_NULLABLE='YES')) "
            "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='gamedata' "
            "AND TABLE_NAME IN ('u_item','u_hero') "
            "ORDER BY TABLE_NAME,ORDINAL_POSITION LIMIT 128;")


def schema_rows(columns):
    rows=[]
    for record in columns:
        parts=record['name'].split('__')
        require(len(parts)==5, 'Unexpected schema metadata encoding')
        table,name,dtype,unsigned,nullable=parts
        require(table in ('u_item','u_hero') and unsigned in ('0','1') and nullable in ('0','1'), 'Invalid schema metadata')
        if name not in META_COLUMNS:
            continue
        code=next((k for k,v in TYPE_NAMES.items() if v==dtype),0)
        rows.append([501,1 if table=='u_item' else 2,META_COLUMNS.index(name)+1,
                     record['ordinal'],code,int(unsigned),int(nullable)])
    return rows


DATA_QUERIES = [
    'SELECT 601,' + ','.join(ITEM_COLUMNS) + ' FROM gamedata.u_item WHERE id_idx=1 AND hero_order=0 ORDER BY socket_type,socket_num,serial LIMIT 101;',
    'SELECT 602,' + ','.join(PET_COLUMNS) + ' FROM gamedata.u_hench_1 WHERE id_idx=1 AND hero_order=0 ORDER BY position,hench_order,serial LIMIT 24;',
    'SELECT 603,id_idx,hero_order,gold FROM gamedata.u_hero WHERE id_idx=1 AND hero_order=0 LIMIT 2;',
]


def validate_schema(rows):
    result, seen = [], set()
    for row in rows:
        require(len(row) == 7 and row[0] == 501, 'Unexpected schema result shape')
        _, table, column, ordinal, dtype, unsigned, nullable = row
        require(table in (1, 2) and 1 <= column <= len(META_COLUMNS), 'Unknown schema identifier')
        name = META_COLUMNS[column - 1]
        key = (table, name)
        require(key not in seen and ordinal > 0 and unsigned in (0, 1) and nullable in (0, 1), 'Invalid/duplicate schema metadata')
        seen.add(key)
        result.append(dict(table='u_item' if table == 1 else 'u_hero', name=name,
                           ordinal=ordinal, type=TYPE_NAMES.get(dtype, 'non_integer'),
                           unsigned=bool(unsigned), nullable=bool(nullable)))
    for table, columns in ((1, ITEM_COLUMNS), (2, HERO_COLUMNS)):
        for name in columns:
            require((table, name) in seen, 'Required current column absent')
            entry = next(r for r in result if r['table'] == ('u_item' if table == 1 else 'u_hero') and r['name'] == name)
            require(entry['type'] != 'non_integer', 'Required column is not an integer type')
    require(next(r for r in result if r['table'] == 'u_item' and r['name'] == 'serial')['type'] == 'bigint', 'Item serial requires verified bigint column')
    return result


def offline_state():
    # Never send a bridge token; a fixed state GET is the only HTTP operation.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open('http://127.0.0.1:18800/api/state', timeout=5) as response:
        state = json.loads(response.read(4 * 1024 * 1024 + 1))
    require(state.get('phase') == 'offline' and state.get('connected') is False
            and state.get('ready') is False, 'Normal logout required before save inspection')
    return {'phase': 'offline', 'connected': False, 'ready': False, 'epoch': state.get('epoch')}


def live_assets(report):
    require(report.get('status') == 'passed' and report.get('ended_offline') is True,
            'Expected a passed live report ending with normal logout')
    require(report.get('actual_game_server') is True and report.get('synthetic_events') is False,
            'Expected real non-synthetic live evidence')
    step = next((s for s in reversed(report.get('steps', [])) if s.get('assets') and s.get('gold') is not None), None)
    require(step is not None, 'Report needs a final assets/gold checkpoint before logout')
    assets = step['assets']
    require(isinstance(assets.get('items'), list) and isinstance(assets.get('pets'), list), 'Expected sanitized items/pets asset tuples')
    require(type(step['gold']) is int and 0 <= step['gold'] <= 0xffffffff, 'Invalid live gold')
    require(all(isinstance(r, list) and len(r) == 4 and all(type(v) is int and v >= 0 for v in r) for r in assets['items']), 'Invalid live item tuple')
    require(all(isinstance(r, list) and len(r) == 3 and all(type(v) is int and v >= 0 for v in r) for r in assets['pets']), 'Invalid live pet tuple')
    return {'items': sorted(assets['items']), 'pets': sorted(assets['pets']), 'gold': step['gold']}


def parse_assets(rows):
    items, pets, heroes = [], [], []
    for row in rows:
        require(all(type(v) is int and v >= 0 for v in row), 'Expected nonnegative numeric asset rows')
        marker, values = row[0], row[1:]
        columns = {601: ITEM_COLUMNS, 602: PET_COLUMNS, 603: HERO_COLUMNS}.get(marker)
        require(columns is not None and len(values) == len(columns), 'Unexpected asset result shape')
        record = dict(zip(columns, values))
        require(record['id_idx'] == 1 and record['hero_order'] == 0, 'Unexpected owner')
        if marker in (601, 602):
            require(record['serial'] <= 0xffffffffffffffff, 'Invalid serial width')
            record['serial'] = str(record['serial'])  # No JSON float/JS53-bit conversion.
        (items if marker == 601 else pets if marker == 602 else heroes).append(record)
    require(30 <= len(items) <= 31 and len(pets) == 8 and len(heroes) == 1, 'Unexpected bounded asset counts')
    require(len({(r['socket_type'], r['socket_num']) for r in items}) == len(items), 'Duplicate item slot')
    require(all(r['socket_type'] in (0, 2) and r['socket_num'] < (80 if r['socket_type'] == 0 else 15) for r in items), 'Unexpected item location')
    require(all(0 < r['count'] <= 65535 and 0 < r['item_idx'] <= 65535 for r in items), 'Invalid item/count')
    require(len({r['serial'] for r in pets}) == 8 and all(int(r['serial']) > 0 for r in pets), 'Invalid pet serial identities')
    require(0 <= heroes[0]['gold'] <= 0xffffffff, 'Invalid persisted gold')
    return dict(items=items, pets=pets, gold=heroes[0]['gold'])


def verify_assets(current, expected, baseline=None):
    wanted_pets = json.loads(PET_HISTORY.read_text())['pet_rows']
    actual_pets = [[r[k] for k in PET_COLUMNS] for r in current['pets']]
    require(sorted(actual_pets) == sorted(wanted_pets), 'Protected eight pet identities differ from T036')
    item_projection = sorted([r[k] for k in ('item_idx', 'socket_type', 'socket_num', 'count')] for r in current['items'])
    pet_projection = sorted([r[k] for k in ('position', 'hench_order', 'monster_type')] for r in current['pets'])
    require(item_projection == expected['items'] and pet_projection == expected['pets'] and current['gold'] == expected['gold'], 'Persisted assets/gold differ from final live checkpoint')
    old_items = json.loads(ITEM_HISTORY.read_text())['rows']
    require(all(row in item_projection for row in old_items) and len(old_items) == 30, 'Protected thirty item locations/counts differ from T036')
    if baseline is None:
        require(len(current['items']) == 30 and current['gold'] == 4172224935, 'Expected original pre-purchase 30-item/gold baseline')
        return {'baseline_captured': True, 'protected_pet_serials': 8, 'protected_items': 30}
    require(baseline.get('status') == 'passed' and baseline.get('mode') == 'before'
            and baseline.get('read_only') is True and baseline.get('console_logged_out') is True,
            'Expected passed baseline from this verifier')
    before = baseline['assets']
    require(len(before['items']) == 30 and before['gold'] == 4172224935, 'Invalid pre-purchase baseline')
    require(current['pets'] == before['pets'], 'Pet identities/locations differ from immediate baseline')
    old = {(r['socket_type'], r['socket_num']): r for r in before['items']}
    new = {(r['socket_type'], r['socket_num']): r for r in current['items']}
    require(set(old) <= set(new) and len(new) == 31, 'Expected exactly one added item slot')
    # Original item duration may decrease with time; identity/options/count do not.
    stable = [k for k in ITEM_COLUMNS if k != 'duration']
    require(all([old[key][k] for k in stable] == [new[key][k] for k in stable] for key in old), 'An original item identity or stable field changed')
    added = new[next(iter(set(new) - set(old)))]
    require(added['socket_type'] == 0 and added['item_idx'] == 806 and added['count'] == 1,
            'Added item is not one pocket 806')
    require(all(added[k] == 0 for k in ('opt', 'opt_level', 'duration', 'synergy', 'synergy_level')), 'Added 806 is not ordinary')
    require(int(added['serial']) > 0 and added['serial'] not in {r['serial'] for r in before['items']}, 'Added 806 serial is not new')
    require(current['gold'] == before['gold'] - 100, 'Gold does not match one fixed 100 GP purchase')
    return {'baseline_captured': False, 'protected_pet_serials': 8, 'protected_item_serials': 30,
            'new_item': added, 'gold_before': before['gold'], 'gold_after': current['gold'],
            'gold_spent': 100, 'old_duration_excluded_from_equality': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--setup-doc', type=Path, required=True, help='Existing private setup document; credentials stay in memory')
    parser.add_argument('--report', type=Path, required=True, help='Passed real live report ending offline, with steps[].assets/items/pets and gold')
    parser.add_argument('--output', type=Path, required=True, help='New JSON path beneath repository var/')
    parser.add_argument('--schema-only', action='store_true', help='Only fixed metadata SELECT; no user asset rows')
    parser.add_argument('--baseline', type=Path, help='This tool before-report; enables exactly one 806/100 GP comparison')
    args = parser.parse_args()
    output = args.output.resolve()
    require(output.is_relative_to((ROOT / 'var').resolve()) and output.suffix == '.json' and not output.exists(), 'Output must be a new JSON path beneath repository var/')
    require(not (args.schema_only and args.baseline), 'Schema-only cannot compare a baseline')
    source = json.loads(args.report.read_text())
    expected = live_assets(source)
    baseline = json.loads(args.baseline.read_text()) if args.baseline else None
    sources = [Path(__file__), ROOT / 'tools/check_inventory_save.py', PET_HISTORY, ITEM_HISTORY, args.report]
    if args.baseline:
        sources.append(args.baseline)
    fingerprints = {str(p): digest(p) for p in sources}
    result = dict(status='running', tool='T098', mode='schema' if args.schema_only else 'after' if baseline else 'before',
                  read_only=True, static_schema=STATIC_SCHEMA, source_sha256_start=fingerprints,
                  observed_start_utc=datetime.now(timezone.utc).isoformat(),
                  limits=['No game protocol transaction identity or ACK proof.',
                          'Existing item durations are recorded but not required equal across elapsed time.',
                          'Pet check preserves serial/position/species, not every growth/vitals field.',
                          'Before mode requires original 30 items and 4172224935 GP; after permits exactly one ordinary 806.'])
    try:
        result['offline_before'] = offline_state()
        credentials = load_credentials(args.setup_doc)
        metadata = run_console({**credentials, 'query': schema_query(), 'logout_existing': True})
        require(metadata.get('console_logged_out') is True, 'Console logout not confirmed')
        result['schema_query'] = schema_query()
        result['schema_numeric_rows'] = schema_rows(metadata['npc_columns'])
        result['schema'] = validate_schema(result['schema_numeric_rows'])
        result['schema_sha256'] = hashlib.sha256(json.dumps(result['schema'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        result['console_logged_out'] = True
        if not args.schema_only:
            result['offline_before_assets'] = offline_state()
            saved = run_console({**credentials, 'query': ' '.join(DATA_QUERIES), 'logout_existing': True})
            result['console_logged_out'] = saved.get('console_logged_out') is True
            require(result['console_logged_out'], 'Console logout not confirmed')
            result['queries'] = DATA_QUERIES
            result['assets'] = parse_assets(saved['tabular_rows'])
            result['verification'] = verify_assets(result['assets'], expected, baseline)
        result['offline_after'] = offline_state()
        result['source_sha256_end'] = {str(p): digest(p) for p in sources}
        require(result['source_sha256_end'] == fingerprints, 'Source/report changed during inspection')
        result['status'] = 'passed'
    except Exception as error:
        result.update(status='failed', error=type(error).__name__)
        raise
    finally:
        result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({k: result.get(k) for k in ('status', 'mode', 'read_only', 'console_logged_out')}))


if __name__ == '__main__':
    main()
