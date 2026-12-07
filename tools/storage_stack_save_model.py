"""T505 fixed, offline-only selected save model; no transport or T503 evidence.

Input is the complete integer/NULL row mapping for QUERY_PLAN, not a report with
stringified serials. T475 supplies strict schema, identity and field parsers.
T113/T120 and T250 establish that ordinary item serials can be zero/repeated.
T507 retains addresses as keys and serials as observations, not unique identity.
"""
import storage_save_model as prior

NAME, SLOT, TARGET, ACCOUNT, OWNER = prior.NAME, prior.SLOT, prior.TARGET, prior.ACCOUNT, prior.OWNER
validate_tables = prior.validate_tables
validate_metadata = prior.validate_metadata
identity = prior.identity
counts = prior.counts

BAG_FILTER = OWNER + ' AND hero_order=2 AND (item_idx=8115 OR (socket_type=0 AND socket_num=2))'
BAG_QUERY = prior.BAG_QUERY.replace(prior.BAG_FILTER, BAG_FILTER)
COUNT_QUERY = prior.COUNT_QUERY.replace(prior.BAG_FILTER, BAG_FILTER)
QUERY_PLAN = tuple((name, BAG_QUERY if name == 'bag' else COUNT_QUERY
                    if name in ('counts_before', 'counts_after') else sql)
                   for name, sql in prior.QUERY_PLAN)
QUERIES = tuple(sql for _, sql in QUERY_PLAN)


def ordinary(record, *, slot, count, inventory=False):
    """Compare every selected gameplay field, leaving serial/time observational."""
    expected = dict(slot=slot, item=8115, count=count, option=0, option_level=0,
                    duration=0, synergy=0, synergy_level=0)
    if inventory:
        expected['socket_type'] = 0
    observed = {k: v for k, v in record.items() if k not in ('serial', 'last_check_time')}
    return observed == expected


def item(serial, item_idx, slot, count, opt, opt_level, duration, synergy, synergy_level, *, maximum_slot=60):
    """T113/T120 item serial semantics; role/pet identity rules are unchanged."""
    prior.require(prior.uint(serial, 64) and prior.uint(item_idx, 16) and item_idx > 0
                  and prior.uint(slot, 8) and slot < maximum_slot and prior.uint(count, 16) and count > 0
                  and all(prior.uint(n, 8) for n in (opt, opt_level, synergy, synergy_level))
                  and prior.uint(duration), 'Item bounds')
    return dict(serial=str(serial), slot=slot, item=item_idx, count=count,
                option=opt, option_level=opt_level, duration=duration,
                synergy=synergy, synergy_level=synergy_level)


def selected_records(data):
    """Narrow T475 field-parser composition, without its empty-store comparison."""
    serial = identity(data['identity_before'])
    prior.require(serial == identity(data['identity_after']), 'Role identity changed')
    before = counts(data['counts_before'])
    prior.require(before == counts(data['counts_after']), 'Counts changed')
    store = prior.rows(data['store'], 4, 1)
    stored = prior.rows(data['items'], 11, 60)
    bag = prior.rows(data['bag'], 10, 2)
    hero = prior.rows(data['hero'], 4, 1)
    prior.require(len(store) == before['store'] and len(stored) == before['items']
                  and len(bag) == before['bag'] and len(hero) == 1, 'Count/data mismatch')
    gold, state, null, time = store[0]
    prior.require(prior.uint(gold) and prior.uint(state, 8) and state <= 5, 'Store bounds')
    store_record = dict(stored_gold=gold, store_state=state,
                        last_store_time=prior.timestamp(null, time))
    items = []
    for row in stored:
        record = item(*row[:7], *row[9:])
        record['last_check_time'] = prior.timestamp(row[7], row[8])
        items.append(record)
    prior.require(len({r['slot'] for r in items}) == len(items), 'Duplicate storage slot')
    items.sort(key=lambda r: (r['slot'], int(r['serial'])))
    inventory = []
    for row in bag:
        prior.require(row[2] in (0, 2), 'Bag socket type')
        record = item(row[0], row[1], row[3], *row[4:], maximum_slot=80)
        record['socket_type'] = row[2]
        prior.require(row[2] == 0 or row[3] < 15, 'Fixed bag/equipment slot')
        inventory.append(record)
    prior.require(len({(r['socket_type'], r['slot']) for r in inventory}) == len(inventory),
                  'Duplicate selected inventory address')
    inventory.sort(key=lambda r: (r['socket_type'], r['slot'], int(r['serial'])))
    role_serial, slot, kind, role_gold = hero[0]
    prior.require(prior.uint(role_serial, 64) and str(role_serial) == serial and slot == SLOT
                  and kind == 0 and prior.uint(role_gold), 'Role fields')
    return dict(character=dict(name=NAME, slot=SLOT, type=0, serial=serial, gold=role_gold),
                store=store_record, items=items, selected_inventory=inventory, counts=before)


def compare(data):
    """Parse all eleven bounded results and compare a *planned* selected state.

    Malformed/ambiguous input raises ValueError. Valid but unexpected assets are
    returned intact with state=mismatch. Item serial overlap is observational,
    following T113/T120, not a corruption assertion. No result proves execution, normal
    logout, a save barrier, or that T503 has happened; a root-owned driver must
    independently establish those prerequisites before claiming an observation.
    """
    prior.require(type(data) is dict and set(data) == {name for name, _ in QUERY_PLAN},
                  'Exact eleven query results required')
    validate_tables(data['tables'])
    validate_metadata(data['storage_schema'], ('u_store', 'u_store_item'))
    validate_metadata(data['role_schema'], ('u_hero', 'u_item'))
    parsed = selected_records(data)
    items, bag = parsed['items'], parsed['selected_inventory']
    shared_serials = sorted({r['serial'] for r in items} & {r['serial'] for r in bag}, key=int)
    checks = dict(
        selected_store_8115=len(items) == 1 and ordinary(items[0], slot=0, count=2),
        selected_bag_8115=len(bag) == 1 and ordinary(bag[0], slot=2, count=8, inventory=True),
        stored_gold=parsed['store']['stored_gold'] == 4200000000,
        capacity_state=parsed['store']['store_state'] == 5,
        role_gp=parsed['character']['gold'] == 9000,
    )
    state = 'compared_fields_match' if all(checks.values()) else 'mismatch'
    return dict(
        state=state, checks=checks,
        persistence='partial_field_observation', shared_account_warehouse=True,
        character=parsed['character'], store=parsed['store'], items=items,
        selected_inventory=bag, counts=parsed['counts'],
        diagnostics=dict(cross_domain_duplicate_serials=shared_serials,
                         serial_overlap_requires_explanation=False,
                         item_serial_zero_or_repeated_allowed=True),
        limits=dict(
            planned_post_deposit_state=True,
            execution_or_t503_success_verified=False,
            normal_logout_verified=False,
            pet_storage_sql_verified=False,
            other_inventory_sql_verified=False,
            serials_observed_not_pinned=True,
            split_stack_serial_rule_verified=False,
            timestamps_observed_not_compared=True,
            transaction_atomicity_verified=False,
            crash_durability_verified=False,
            save_queue_barrier_verified=False,
        ),
    )
