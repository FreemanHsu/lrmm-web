"""T383 pure selected-field comparison; historical T370 is never new SQL."""
import copy
import hashlib

import pet_management_save_model as management
import check_shop_sale_live as live

pocket = management.pocket
TABLES, COLUMNS, MARKERS = management.TABLES, management.COLUMNS, management.MARKERS
validate_tables, validate_metadata = management.validate_tables, management.validate_metadata
validate_rows, split_metadata_group = management.validate_rows, management.split_metadata_group
PRIOR_SQL_SHA256 = '945c67633c55c0c2dfed9f8001a8d76904064d981a1a17f73e87e1fa8479508e'


def history(raw, before_public, after_public):
    prior = pocket._report(raw, PRIOR_SQL_SHA256)
    pocket._require(prior['tool'] == 'T370' and prior['inspection_complete'] is True
        and prior['selected_fields_match'] is True and prior['console_logged_out'] is True,
        'Actual pinned T370 selected observation required')
    stored = prior['comparison']['stored']
    # Only revalidate the pinned historical normalization, never dispatch or
    # label these reconstructed rows as a current database observation.
    rows = {t: [[MARKERS[t]] + ([1] if t == 'u_hero' else []) +
        [int(r[c]) for c in COLUMNS[t]] for r in stored[t]] for t in TABLES}
    checked = validate_rows(prior['metadata'], rows, prior['counts_before'], prior['counts_after'])
    pocket._require(pocket._equal(stored, checked)
        and not pocket._mapped(prior['current_public'], checked), 'Historical mapping differs')
    before, after = management.public(before_public), management.public(after_public)
    live.compare_history(prior['current_public'], before)
    live.compare_assets(before, after, submitted=True, confirmed=True)
    expected = copy.deepcopy(checked)
    hero = expected['u_hero'][0]
    target = [r for r in expected['u_item'] if (r['socket_type'], r['socket_num']) == (0, 3)]
    pocket._require(hero['gold'] == 0 and len(expected['u_item']) == 12
        and len(expected['u_hench_1']) == 6 and len(target) == 1
        and target[0]['item_idx'] == 5904 and target[0]['count'] == 1,
        'Fixed historical sale preimage differs')
    hero['gold'] = 275
    expected['u_item'].remove(target[0])
    pocket._require(not pocket._mapped(after, expected), 'Sale postimage mapping differs')
    return after, expected


def compare_sale_save(before_public, after_public, *, prior_sql_report_bytes,
                      table_rows, metadata, rows, counts_before, counts_after):
    current, expected = history(prior_sql_report_bytes, before_public, after_public)
    tables = validate_tables(table_rows)
    stored = validate_rows(metadata, rows, counts_before, counts_after)
    differences = []
    pocket._differences('sql', pocket._indexed(expected), pocket._indexed(stored), differences)
    differences.extend(pocket._mapped(current, stored))
    return dict(state='mismatch' if differences else 'compared_fields_match',
        persistence='partial_field_observation', tables=tables, stored=stored, differences=differences,
        current_public_sha256=hashlib.sha256(pocket._canonical(current).encode('ascii')).hexdigest(),
        historical_sources=dict(prior_sql_sha256=PRIOR_SQL_SHA256, prior_sql_is_new_observation=False),
        browser_reentry_verified=False, permanent_pet_identity_inferred=False,
        unknown=['browser_reentry_after_sale', 'unselected_SQL_fields_including_derived_stats_and_timestamps',
                 'save_queue_atomicity_and_crash_durability', 'permanent_pet_wire_identity',
                 'duration_units_and_elapsed_time'])
