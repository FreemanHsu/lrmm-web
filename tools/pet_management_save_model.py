"""T370 pure selected-field comparison. No executor or new SQL evidence."""
import copy
import hashlib

import pet_pocket_save_model as pocket
import starter_reward_save_model as save
from pet_view import PetView

TABLES, COLUMNS, MARKERS = save.TABLES, save.COLUMNS, save.MARKERS
validate_tables, validate_metadata = save.validate_tables, save.validate_metadata
validate_rows, split_metadata_group = save.validate_rows, save.split_metadata_group
PRIOR_SQL_SHA256 = '5e02ab1f23900ff0c4c782bb3237f63215f9fb5a41dd9dfdeb0aeadf55e9e991'
MANAGEMENT_SHA256 = '480b5ac73273481e78f6ce45c674a54db407b7d75c751ff3818c2441358bb3a0'
REENTRY_SHA256 = '81cd440e106c0b32a2cc88b42f75f387e7319c5993c69fc6952001d491332e0b'
TARGET_SERIAL = '7716366045677772802'
SLOTS = (0, 2, 3, 4, 5, 19)


def public(value):
    # T299 full packet validator has an intentional variant=1 restriction.
    # Keep its structural contract here, admitting only the observed slot0=0.
    pocket._bounded(value)
    pocket._require(type(value) is dict and set(value) == pocket.PUBLIC_FIELDS,
                    'Exact public fields required')
    pocket._require(pocket._uint(value['epoch'], minimum=1), 'Public epoch required')
    player = value['player']
    pocket._require(type(player) is dict and set(player) == pocket.PLAYER_FIELDS
        and pocket._uint(player['entity_id'], 8191)
        and type(player['cell']) is list and len(player['cell']) == 2
        and all(pocket._uint(v, 255) for v in player['cell']), 'Exact player required')
    pocket._require(all(value[k] is True for k in ('pets_snapshot_complete',
        'skills_snapshot_complete', 'quests_snapshot_complete')), 'Incomplete assets')
    pets = value['pets']
    pocket._require(type(pets) is dict and set(pets) == {f'1:{s}' for s in SLOTS},
                    'Fixed pocket addresses required')
    generations = set()
    for address, row in pets.items():
        pocket._require(type(row) is dict and pocket._uint(row.get('generation'), minimum=1)
            and row['generation'] not in generations, 'Unique pet generation required')
        generations.add(row['generation'])
        raw = row.get('record_hex')
        pocket._require(type(raw) is str and pocket.re.fullmatch('[0-9a-f]{240}', raw),
                        'Complete pet packet required')
        parsed = PetView.from_packet(b'\x67' + bytes.fromhex(raw)).public()
        expected = dict(parsed['view'], generation=row['generation'], origin=parsed['origin'],
            projection_revision=parsed['revision'], provenance=parsed['provenance'],
            stats_current=parsed['stats_current'], record_hex=raw, raw_hash=parsed['origin']['raw_hash'])
        # Pre-T619 archives have all growth bytes but no named u64 fields.
        growth_fields=('experience','base_experience','next_experience')
        if not any(field in row for field in growth_fields):
            for field in growth_fields:expected.pop(field)
        pocket._require(pocket._equal(row, expected) and row['storage'] == 1
            and address == f"1:{row['slot']}" and row['equipment_slots'] == 0
            and row['variant'] == (0 if address == '1:0' else 1), 'Exact observed pet profile required')
    return copy.deepcopy(value)


def history(prior_sql_report_bytes, management_report_bytes):
    prior = pocket._report(prior_sql_report_bytes, PRIOR_SQL_SHA256)
    management = pocket._report(management_report_bytes, MANAGEMENT_SHA256)
    old_public = pocket._public(prior['current_public'], (1, 2, 3, 4, 5, 19))
    after = public(management['after_public'])
    stored = prior['comparison']['stored']
    rows = {t: [[MARKERS[t]] + ([1] if t == 'u_hero' else []) +
        [int(r[c]) if 'serial' in c or c == 'exp' else r[c] for c in COLUMNS[t]]
        for r in stored[t]] for t in TABLES}
    checked = validate_rows(prior['metadata'], rows, prior['counts_before'], prior['counts_after'])
    pocket._require(pocket._equal(stored, checked) and not pocket._mapped(old_public, checked),
                    'Historical SQL mapping differs')
    # Exact pinned historical bridge: only one pet changed, one item consumed.
    old, new = pocket._stable(old_public), pocket._stable(after)
    old_pet, new_pet = old['pets'].pop('1:1'), new['pets'].pop('1:0')
    old_scroll, new_scroll = old['inventory']['pocket']['2'], new['inventory']['pocket']['2']
    pocket._require(old_scroll['item'] == new_scroll['item'] == 8115
        and old_scroll['count'] == 10 and new_scroll['count'] == 9, 'Scroll bridge differs')
    old_scroll['count'] = 9
    pocket._require(pocket._equal(old, new) and old_public['epoch'] < after['epoch'],
                    'Other historical assets changed')
    a, b = bytes.fromhex(old_pet['record_hex']), bytes.fromhex(new_pet['record_hex'])
    pocket._require(all(a[i] == b[i] for i in range(120) if i not in (1, 30, 96, 97, 98, 99))
        and new_pet['resource'] == 208 and new_pet['level'] == 16
        and new_pet['stats'][10:12] == [121, 35], 'Historical target bridge differs')
    expected = copy.deepcopy(checked)
    target = [r for r in expected['u_hench_1'] if r['serial'] == TARGET_SERIAL]
    pocket._require(len(target) == 1 and target[0]['hench_order'] == 1
        and target[0]['state'] == 1 and target[0]['hp'] == 121 and target[0]['mp'] == 35,
        'Historical target SQL differs')
    target[0].update(hench_order=0, state=0)
    scroll = [r for r in expected['u_item'] if (r['socket_type'], r['socket_num']) == (0, 2)]
    pocket._require(len(scroll) == 1 and scroll[0]['item_idx'] == 8115 and scroll[0]['count'] == 10,
                    'Historical scroll SQL differs')
    scroll[0]['count'] = 9
    pocket._require(not pocket._mapped(after, expected), 'Expected selected mapping differs')
    return after, expected


def failure_bridge_public(after, current, report_bytes):
    """Only the exact archived failed T369 can explain its exact four bytes.

    Both complete public records remain untouched and independently parsed.
    This validates a comparison, never manufactures a corrected wire record.
    """
    report = pocket._report(report_bytes, REENTRY_SHA256)
    before, actual = public(after), public(current)
    pocket._require(pocket._equal(report['prior_after_public'],before)
        and pocket._equal(report['last_public'],actual)
        and actual['epoch'] == 43 and before['epoch'] == 41,
        'Only fixed actual failed-entry public supported')
    left, right = pocket._stable(before), pocket._stable(actual)
    a, b = left['pets'].pop('1:0'), right['pets'].pop('1:0')
    pocket._require(pocket._equal(left,right), 'Other public assets differ')
    old, new = bytes.fromhex(a['record_hex']), bytes.fromhex(b['record_hex'])
    pocket._require(old[96:100].hex() == '20912e00' and new[96:100].hex() == '00000000'
        and old[:96] == new[:96] and old[100:] == new[100:], 'Fixed four-byte bridge differs')
    # All parsed fields and all origin metadata except the already checked raw
    # bytes/hash remain exact. No general duration/variant/HP/MP exclusion.
    for row in (a,b):
        del row['record_hex'],row['raw_hash']
        del row['origin']['record_hex'],row['origin']['raw_hash']
    pocket._require(pocket._equal(a,b), 'Parsed target fields differ')
    return dict(server_reentry_observation=True,browser_reentry_completion=False,
        original_status='failed',raw4B_explained_by_T373=True,
        reentry_sha256=REENTRY_SHA256,target='1:0',offset=96,before_hex='20912e00',
        after_hex='00000000',other_record_bytes_equal=716,full_720_bytes_equal=False,
        database_last_check_time_inferred=False)


def compare_management_save(current_public, *, prior_sql_report_bytes, management_report_bytes,
                            table_rows, metadata, rows, counts_before, counts_after, reentry_report_bytes=None):
    after, expected = history(prior_sql_report_bytes, management_report_bytes)
    current = public(current_public)
    pocket._require(current['epoch'] > after['epoch'], 'Later passive entry required')
    tables = validate_tables(table_rows)
    stored = validate_rows(metadata, rows, counts_before, counts_after)
    differences = []
    bridge = None
    if reentry_report_bytes is not None:
        bridge = failure_bridge_public(after,current,reentry_report_bytes)
    else:
        pocket._differences('public', pocket._stable(after), pocket._stable(current), differences)
    pocket._differences('sql', pocket._indexed(expected), pocket._indexed(stored), differences)
    if not any(d['path'].startswith('public.') for d in differences):
        differences.extend(pocket._mapped(current, stored))
    return dict(state='mismatch' if differences else 'compared_fields_match',
        persistence='partial_field_observation', tables=tables, stored=stored, differences=differences,
        reentry_bridge=bridge,
        current_public_sha256=hashlib.sha256(pocket._canonical(current).encode('ascii')).hexdigest(),
        normalized_session_fields=list(pocket.SESSION_FIELDS), target_sql_serial=TARGET_SERIAL,
        historical_sources=dict(prior_sql_sha256=PRIOR_SQL_SHA256, management_sha256=MANAGEMENT_SHA256,
                                prior_sql_is_new_observation=False),
        permanent_pet_identity_inferred=False,
        unknown=['pet_duration_units_and_elapsed_time_and_wire_mapping',
                 'other_item_duration_units_and_elapsed_time',
                 'pet_name_bytes_and_base_stats_race_max_level_public_mapping',
                 'unselected_SQL_fields_including_derived_stats_and_timestamps',
                 'pet_serial_to_wire_permanent_identity', 'save_queue_atomicity_and_crash_durability',
                 'current_owner_freshness_normal_close_and_action_trace_require_external_driver'])
