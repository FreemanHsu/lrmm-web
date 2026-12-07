"""T309 fixed post-T304 selected-field comparison; pure and executor-free.

Exact T300 SQL/T304 swap report bytes are historical evidence, not a fresh
save observation. The caller supplies current public and independently read
numeric SQL rows, and owns source/owner/close/freshness/trace verification.
No private snapshot, owner or barrier is reconstructed here.
"""
import copy
import hashlib

import pet_pocket_save_model as pocket
import starter_reward_save_model as save

# Same fixed five-table plan and strict validators; no query expansion.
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

PRIOR_SQL_SHA256 = '8bbbd6f625520222f0fabacf47f3e5b631d5015fdb53de569ce02a6ae7562302'
SWAP_SHA256 = '6fdb8336bbe6da8dd87629c325b28dfc5412800f03f6eb80a645517f45fa2cf1'
SOURCE_PET_SERIAL = '7716366045677772801'
POCKET_SLOTS = (1, 2, 3, 4, 5, 19)


def _history(prior_sql_report_bytes, swap_report_bytes):
    prior = pocket._report(prior_sql_report_bytes, PRIOR_SQL_SHA256)
    swap = pocket._report(swap_report_bytes, SWAP_SHA256)
    prior_public = pocket._public(prior['current_public'], POCKET_SLOTS)
    before = pocket._public(swap['before_public'], POCKET_SLOTS)
    after = pocket._public(swap['after_public'], POCKET_SLOTS)
    pocket._require(before['epoch'] == after['epoch'] == 19
                    and prior_public['epoch'] < before['epoch']
                    and pocket._equal(pocket._stable(prior_public), pocket._stable(before))
                    and before['player']['cell'] == [107, 108],
                    'Prior SQL public must match fixed pre-swap public')
    unchanged_before, unchanged_after = copy.deepcopy(before), copy.deepcopy(after)
    source = unchanged_before['pets'].pop('1:19')
    target = unchanged_before['pets'].pop('1:3')
    new_source = unchanged_after['pets'].pop('1:19')
    new_target = unchanged_after['pets'].pop('1:3')
    pocket._require(pocket._equal(unchanged_before, unchanged_after)
                    and source['resource'] == 208 and target['resource'] == 341
                    and bytes.fromhex(source['record_hex'])[2:]
                    == bytes.fromhex(new_target['record_hex'])[2:]
                    and bytes.fromhex(target['record_hex'])[2:]
                    == bytes.fromhex(new_source['record_hex'])[2:]
                    and max(p['generation'] for p in before['pets'].values())
                    < new_source['generation'] < new_target['generation'],
                    'Historical swap must preserve both complete records and all other assets')

    old = prior['comparison']['stored']
    # Reconstitute only already-normalized historical rows to rerun the same
    # schema/type/count checks. Markers/name-match express that archived
    # successful reader's preconditions, NOT recovered raw or new SQL output.
    old_rows = {t: [[MARKERS[t]] + ([1] if t == 'u_hero' else [])
                   + [int(r[c]) if 'serial' in c or c == 'exp' else r[c]
                      for c in COLUMNS[t]] for r in old[t]] for t in TABLES}
    checked = validate_rows(prior['metadata'], old_rows,
                            prior['counts_before'], prior['counts_after'])
    pocket._require(pocket._equal(old, checked) and not pocket._mapped(prior_public, checked),
                    'Prior selected SQL fields do not match their public observation')
    at = {f"{r['position']}:{r['hench_order']}": r for r in checked['u_hench_1']}
    pocket._require(at['1:19']['serial'] == SOURCE_PET_SERIAL
                    and at['1:19']['monster_type'] == 208
                    and at['1:3']['monster_type'] == 341,
                    'Prior SQL does not identify the fixed swap pair')
    # Derive the second internal SQL serial from actual T300, never from wire.
    target_serial = at['1:3']['serial']
    expected = copy.deepcopy(checked)
    for row in expected['u_hench_1']:
        if row['serial'] == SOURCE_PET_SERIAL:
            row['hench_order'] = 3
        elif row['serial'] == target_serial:
            row['hench_order'] = 19
    return after, expected, target_serial


def compare_swap_save(current_public, *, prior_sql_report_bytes, swap_report_bytes,
                      table_rows, metadata, rows, counts_before, counts_after):
    """Compare post-swap passive public and fixed selected SQL values.

    Invalid history, SQL structure or complete-packet evidence raises
    ValueError. Other public/selected-value drift returns mismatch. Only
    epoch/entity_id/pet generation normalize; current epoch must exceed 19.
    No current coordinates or assets are copied into expected SQL values.
    A match is always partial_field_observation, never an atomic save proof.
    """
    after, expected, target_serial = _history(prior_sql_report_bytes, swap_report_bytes)
    current = pocket._public(current_public, POCKET_SLOTS)
    pocket._require(current['epoch'] > after['epoch'],
                    'A later passive public entry is required')
    tables = validate_tables(table_rows)
    stored = validate_rows(metadata, rows, counts_before, counts_after)
    differences = []
    pocket._differences('public', pocket._stable(after), pocket._stable(current), differences)
    pocket._differences('sql', pocket._indexed(expected), pocket._indexed(stored), differences)
    # Do not map an unsupported changed nested public shape. Its differences
    # already prevent success, while all selected SQL rows are still checked.
    if not any(d['path'].startswith('public.') for d in differences):
        differences.extend(pocket._mapped(current, stored))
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
        historical_sources=dict(prior_sql_sha256=PRIOR_SQL_SHA256, swap_sha256=SWAP_SHA256,
                                prior_sql_is_new_observation=False),
        current_public_sha256=hashlib.sha256(pocket._canonical(current).encode('ascii')).hexdigest(),
        normalized_session_fields=list(pocket.SESSION_FIELDS),
        source_sql_serial=SOURCE_PET_SERIAL, target_sql_serial=target_serial,
        permanent_pet_identity_inferred=False,
        unknown=['pet_duration_units_and_elapsed_time_and_wire_mapping',
                 'other_item_duration_units_and_elapsed_time',
                 'pet_name_bytes_and_base_stats_race_max_level_public_mapping',
                 'unselected_SQL_fields_including_derived_stats_and_timestamps',
                 'pet_serial_to_wire_permanent_identity',
                 'save_queue_atomicity_and_crash_durability',
                 'current_owner_freshness_normal_close_and_action_trace_require_external_driver'])
