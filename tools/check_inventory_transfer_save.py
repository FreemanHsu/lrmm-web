"""T120 bounded read-only transfer persistence check; root-only opt-in execution.

Import and pure validators do no IO. Main needs a real passed/offline report,
fixed T113 baseline and current offline gateway. It never sends a game command.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from check_shop_purchase_save import (
    DATA_QUERIES, HERO_COLUMNS, ITEM_COLUMNS, PET_COLUMNS, STATIC_SCHEMA,
    digest, require, schema_query, schema_rows, validate_schema,
)

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / 'docs/evidence/t113-inventory-transfer-save.json'
BASELINE_SHA256 = '0157b313ed2ad7b5e72c22be75479cc3bb3c5c7976d54c6d373c1fc5deb9b34d'
BASELINE_CANONICAL_SHA256 = '00d55cca0680bfe537fedf16852feba100570ebafea0beca1f7d5993c6f282d1'
GOLD = 4172224835
LIVE_FIELDS = ('slot', 'item', 'count', 'option', 'option_level', 'duration', 'synergy', 'synergy_level')
SQL_FIELDS = ('socket_num', 'item_idx', 'count', 'opt', 'opt_level', 'duration', 'synergy', 'synergy_level')
STABLE_FIELDS = tuple(k for k in ITEM_COLUMNS if k != 'duration')
LIMITS = [
    'Only fixed ordinary 3704: split 18x985 + 79x1 (32 rows), or merged 18x986 / 79 absent (31 rows).',
    'SQL proves observed persistence only; no transaction identity or ACK proof, and no upgrade of an unknown/unconfirmed operation.',
    'Other original item durations may change naturally; selected 3704 and protected 806 duration must remain zero.',
    'Pet SQL preserves eight serials, positions, orders and species, not all growth/vitals fields.',
    'Offline samples do not replace root exclusive operation ownership.',
]


def canonical_sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def uint(value, bits=32):
    return type(value) is int and 0 <= value < 2 ** bits


def require_offline(state):
    require(isinstance(state, dict) and state.get('phase') == 'offline'
            and state.get('connected') is False and state.get('ready') is False
            and uint(state.get('epoch')), 'Expected strict current offline state')
    return {k: state[k] for k in ('phase', 'connected', 'ready', 'epoch')}


def parse_assets(rows, state):
    require(state in ('split', 'merged'), 'Unknown transfer state')
    require(isinstance(rows, list), 'Expected numeric SQL rows')
    items, pets, heroes = [], [], []
    for row in rows:
        require(isinstance(row, list) and row and all(uint(v, 64) for v in row), 'Expected exact nonnegative integer SQL row')
        marker, values = row[0], row[1:]
        columns = {601: ITEM_COLUMNS, 602: PET_COLUMNS, 603: HERO_COLUMNS}.get(marker)
        require(columns is not None and len(values) == len(columns), 'Unexpected SQL row shape')
        record = dict(zip(columns, values))
        require(record['id_idx'] == 1 and record['hero_order'] == 0, 'Unexpected SQL owner')
        require(all(uint(v) for k, v in record.items() if k != 'serial'), 'Numeric field exceeds uint32')
        if marker in (601, 602):
            record['serial'] = str(record['serial'])  # Preserve all 64 bits through JSON/JS.
        (items if marker == 601 else pets if marker == 602 else heroes).append(record)
    require(len(items) == (32 if state == 'split' else 31) and len(pets) == 8 and len(heroes) == 1,
            'Unexpected exact asset counts for requested state')
    require(len({(r['socket_type'], r['socket_num']) for r in items}) == len(items), 'Duplicate item slot')
    require(all(r['socket_type'] in (0, 2) and r['socket_num'] < (80 if r['socket_type'] == 0 else 15)
                and 0 < r['count'] <= 65535 and 0 < r['item_idx'] <= 65535
                and all(uint(r[k], 8) for k in ('opt', 'opt_level', 'synergy', 'synergy_level')) for r in items),
            'Invalid item location or field')
    require(len({r['serial'] for r in pets}) == 8 and all(int(r['serial']) > 0 for r in pets)
            and len({(r['position'], r['hench_order']) for r in pets}) == 8, 'Invalid pet identity/location')
    return dict(items=sorted(items, key=lambda r: (r['socket_type'], r['socket_num'])),
                pets=sorted(pets, key=lambda r: (r['position'], r['hench_order'])), gold=heroes[0]['gold'])


def numeric_rows(assets):
    """Validated persisted JSON records back to numeric rows (serial stays exact)."""
    rows = []
    require(isinstance(assets, dict) and set(assets) == {'items', 'pets', 'gold'}, 'Invalid assets object')
    for marker, name, columns in ((601, 'items', ITEM_COLUMNS), (602, 'pets', PET_COLUMNS)):
        require(isinstance(assets[name], list), 'Invalid assets list')
        for record in assets[name]:
            require(isinstance(record, dict) and set(record) == set(columns), 'Invalid persisted record fields')
            serial = record['serial']
            require(type(serial) is str and serial.isascii() and serial.isdecimal()
                    and str(int(serial)) == serial and uint(int(serial), 64), 'Serial must be canonical uint64 string')
            rows.append([marker] + [int(serial) if k == 'serial' else record[k] for k in columns])
    rows.append([603, 1, 0, assets['gold']])
    return rows


def validate_baseline(baseline):
    require(isinstance(baseline, dict) and canonical_sha(baseline) == BASELINE_CANONICAL_SHA256,
            'Baseline must be the fixed passed T113 SQL document')
    require(baseline.get('status') == 'passed' and baseline.get('read_only') is True
            and baseline.get('console_logged_out') is True, 'Invalid T113 baseline flags')
    for key in ('offline_before', 'offline_before_assets', 'offline_after'):
        require_offline(baseline[key])
    require(baseline['queries'] == DATA_QUERIES and baseline['schema_query'] == schema_query(), 'Baseline queries differ')
    schema = validate_schema(baseline['schema_numeric_rows'])
    require(schema == baseline['schema'] and canonical_sha(schema) == baseline['schema_sha256'], 'Baseline schema differs')
    before = parse_assets(numeric_rows(baseline['assets']), 'merged')
    slots = {(r['socket_type'], r['socket_num']): r for r in before['items']}
    require(before['gold'] == GOLD and slots[(0, 18)]['item_idx'] == 3704
            and slots[(0, 18)]['count'] == 986 and (0, 79) not in slots
            and slots[(0, 17)]['item_idx'] == 806 and slots[(0, 17)]['count'] == 1, 'Invalid fixed baseline assets')
    return before


def live_assets(report):
    require(isinstance(report, dict) and report.get('status') == 'passed'
            and report.get('actual_game_server') is True and report.get('synthetic_events') is False
            and report.get('ended_offline') is True, 'Expected passed real report ending offline')
    steps = report.get('steps')
    require(isinstance(steps, list) and steps and all(isinstance(s, dict) for s in steps), 'Expected report steps')
    require_offline(steps[-1])
    # Do not silently fall back to an earlier good checkpoint if the last is malformed.
    indexes = [i for i, s in enumerate(steps) if s.get('assets_available') is True
               or s.get('assets') is not None or s.get('inventory') is not None or s.get('gold') is not None]
    require(bool(indexes), 'Missing final complete asset checkpoint')
    index = indexes[-1]
    step = steps[index]
    require(step.get('phase') == 'online' and step.get('connected') is True and step.get('ready') is True
            and step.get('assets_available') is True and uint(step.get('epoch')), 'Expected real online asset checkpoint')
    require(index < len(steps) - 1, 'Missing offline step after asset checkpoint')
    for later in steps[index + 1:]:
        require_offline(later)
    inv, assets = step.get('inventory'), step.get('assets')
    require(isinstance(inv, dict) and set(inv) == {'pocket', 'equipment'}, 'Expected full inventory checkpoint')
    require(isinstance(assets, dict) and set(assets) == {'items', 'pets'}, 'Expected full asset projections')
    require(uint(step.get('gold')), 'Invalid live gold')
    projected, inventory = [], {}
    for name, kind in (('pocket', 0), ('equipment', 2)):
        require(isinstance(inv[name], dict), 'Invalid inventory section')
        for slot, record in inv[name].items():
            require(type(slot) is str and slot.isascii() and slot.isdecimal() and str(int(slot)) == slot,
                    'Invalid inventory slot key')
            require(isinstance(record, dict) and set(record) == set(LIVE_FIELDS)
                    and all(uint(v) for v in record.values()), 'Invalid complete live item fields')
            require(record['slot'] == int(slot) and int(slot) < (80 if kind == 0 else 15), 'Live slot mismatch')
            inventory[(kind, int(slot))] = dict(zip(SQL_FIELDS, (record[k] for k in LIVE_FIELDS)))
            projected.append([record['item'], kind, int(slot), record['count']])
    for key, size in (('items', 4), ('pets', 3)):
        require(isinstance(assets[key], list) and all(isinstance(r, list) and len(r) == size
                and all(uint(v) for v in r) for r in assets[key]), 'Invalid live numeric asset tuples')
    require(sorted(projected) == sorted(assets['items']), 'Live inventory/projection disagree')
    require(len(assets['pets']) == 8 and len({tuple(r[:2]) for r in assets['pets']}) == 8, 'Invalid live pet locations')
    return dict(items=sorted(assets['items']), pets=sorted(assets['pets']), gold=step['gold'],
                inventory=inventory, checkpoint_index=index)


def verify_assets(current, expected, baseline, state):
    before = validate_baseline(baseline)
    # Revalidate supplied dictionaries, including bool/string/precision constraints.
    current = parse_assets(numeric_rows(current), state)
    old = {(r['socket_type'], r['socket_num']): r for r in before['items']}
    new = {(r['socket_type'], r['socket_num']): r for r in current['items']}
    wanted = {k: dict(v) for k, v in old.items()}
    if state == 'split':
        wanted[(0, 18)]['count'] = 985
        wanted[(0, 79)] = dict(old[(0, 18)], socket_num=79, count=1)
    require(set(new) == set(wanted), 'Persisted slot identities differ')
    for key in wanted:
        require(all(new[key][field] == wanted[key][field] for field in STABLE_FIELDS), 'Persisted stable item fields differ')
        if key in ((0, 17), (0, 18), (0, 79)):
            require(new[key]['duration'] == 0, 'Selected 3704/protected 806 duration changed')
    require(current['pets'] == before['pets'] and current['gold'] == before['gold'], 'Protected pets/gold changed')
    projection = sorted([r[k] for k in ('item_idx', 'socket_type', 'socket_num', 'count')] for r in current['items'])
    pets = sorted([r[k] for k in ('position', 'hench_order', 'monster_type')] for r in current['pets'])
    require(projection == expected['items'] and pets == expected['pets'] and current['gold'] == expected['gold'],
            'SQL assets/gold disagree with final live checkpoint')
    require(set(new) == set(expected['inventory']), 'SQL/live inventory slots differ')
    for key, record in new.items():
        for field in SQL_FIELDS:
            if field == 'duration' and key not in ((0, 17), (0, 18), (0, 79)):
                continue
            require(record[field] == expected['inventory'][key][field], 'SQL/full live item fields differ')
    return dict(state=state, item_records=len(new), protected_item_serials=31, protected_pet_serials=8,
                gold=GOLD, split_serial_copied=state == 'split', old_duration_excluded_from_equality=True,
                live_checkpoint_index=expected['checkpoint_index'], transaction_ack_proven=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--setup-doc', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--state', choices=('split', 'merged'), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    require(output.is_relative_to((ROOT / 'var').resolve()) and output.suffix == '.json' and not output.exists(),
            'Output must be a new JSON under repository var/')
    require(digest(args.baseline) == BASELINE_SHA256, 'Expected unchanged fixed T113 baseline file')
    baseline = json.loads(args.baseline.read_text())
    validate_baseline(baseline)
    expected = live_assets(json.loads(args.report.read_text()))
    # Reject an inconsistent report before any HTTP, credentials or console access.
    proposed = validate_baseline(baseline)
    if args.state == 'split':
        source = next(r for r in proposed['items'] if (r['socket_type'], r['socket_num']) == (0, 18))
        proposed['items'].append(dict(source, socket_num=79, count=1))
        source['count'] = 985
    verify_assets(proposed, expected, baseline, args.state)
    sources = [Path(__file__), ROOT / 'tools/check_shop_purchase_save.py', ROOT / 'tools/check_inventory_save.py']
    fingerprints = {str(p): digest(p) for p in sources}
    inputs = {str(p.resolve()): digest(p) for p in (args.report, args.baseline)}
    result = dict(status='running', tool='T120', state=args.state, read_only=True, static_schema=STATIC_SCHEMA,
                  source_sha256_start=fingerprints, input_sha256_start=inputs, limits=LIMITS,
                  observed_start_utc=datetime.now(timezone.utc).isoformat(), console_logged_out=False,
                  queries=DATA_QUERIES, schema_query=schema_query())
    # Private credentials and network-capable helpers are used only after preparation.
    from check_inventory_save import load_credentials, run_console
    from check_shop_purchase_save import offline_state
    try:
        result['offline_before'] = require_offline(offline_state())
        credentials = load_credentials(args.setup_doc)
        metadata = run_console({**credentials, 'query': schema_query(), 'logout_existing': True})
        result['console_logged_out'] = metadata.get('console_logged_out') is True
        require(result['console_logged_out'], 'Metadata console logout not confirmed')
        rows = schema_rows(metadata['npc_columns'])
        require(all(isinstance(r, list) and all(uint(v) for v in r) for r in rows), 'Invalid schema numeric rows')
        result['schema_numeric_rows'] = rows
        result['schema'] = validate_schema(rows)
        require(result['schema'] == baseline['schema'], 'Current schema differs from reviewed T113 schema')
        result['schema_sha256'] = canonical_sha(result['schema'])
        result['offline_before_assets'] = require_offline(offline_state())
        require(result['offline_before_assets'] == result['offline_before'], 'Offline epoch changed before SQL')
        result['console_logged_out'] = False
        saved = run_console({**credentials, 'query': ' '.join(DATA_QUERIES), 'logout_existing': True})
        result['console_logged_out'] = saved.get('console_logged_out') is True
        require(result['console_logged_out'], 'Asset console logout not confirmed')
        result['offline_after'] = require_offline(offline_state())
        require(result['offline_after'] == result['offline_before'], 'Offline epoch changed during SQL')
        result['assets'] = parse_assets(saved['tabular_rows'], args.state)
        # Safe rows retain all selected values; serials are strings in this output.
        result['verification'] = verify_assets(result['assets'], expected, baseline, args.state)
        result['source_sha256_end'] = {str(p): digest(p) for p in sources}
        result['input_sha256_end'] = {str(p.resolve()): digest(p) for p in (args.report, args.baseline)}
        require(result['source_sha256_end'] == fingerprints and result['input_sha256_end'] == inputs,
                'Source or input changed during inspection')
        result['status'] = 'passed'
    except Exception as error:
        result.update(status='failed', error=type(error).__name__)
        # Never propagate a raw console/credential-bearing exception message.
    finally:
        result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps({k: result.get(k) for k in ('status', 'state', 'read_only', 'console_logged_out')}))
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
