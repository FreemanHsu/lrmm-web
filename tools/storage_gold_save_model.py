"""T518 pure selected-save comparison for a planned T517 withdraw100 state.

No I/O, credentials, transport, report decoding or evidence of live execution.
Input is the same eleven complete integer row groups as T505/T507. Their fixed
SQL resolves account ownership internally without selecting the account ID.
"""
import storage_stack_save_model as prior
from storage_save_model import require

NAME, SLOT, TARGET, ACCOUNT, OWNER = prior.NAME, prior.SLOT, prior.TARGET, prior.ACCOUNT, prior.OWNER
QUERY_PLAN, QUERIES = prior.QUERY_PLAN, prior.QUERIES
validate_tables, validate_metadata = prior.validate_tables, prior.validate_metadata
identity, counts, selected_records = prior.identity, prior.counts, prior.selected_records


def compare(data):
    """Reject malformed input; retain valid unexpected assets as a mismatch.

    A match means only that supplied rows equal the explicitly planned selected
    fields. A separate root-owned executor must establish actual query frames,
    provenance, recovery and normal logout before claiming a saved observation.
    Serial values and timestamps are retained, never pinned to prior readings.
    """
    require(type(data) is dict and set(data) == {name for name, _ in QUERY_PLAN},
            'Exact eleven query results required')
    validate_tables(data['tables'])
    validate_metadata(data['storage_schema'], ('u_store', 'u_store_item'))
    validate_metadata(data['role_schema'], ('u_hero', 'u_item'))
    parsed = selected_records(data)
    items, bag = parsed['items'], parsed['selected_inventory']
    total = parsed['character']['gold'] + parsed['store']['stored_gold']
    checks = dict(
        empty_item_warehouse=not items,
        selected_bag_8115=len(bag) == 1 and prior.ordinary(bag[0], slot=2, count=10, inventory=True),
        stored_gold=parsed['store']['stored_gold'] == 4199999900,
        capacity_state=parsed['store']['store_state'] == 5,
        role_gp=parsed['character']['gold'] == 9100,
        total_gold=total == 4200009000,
    )
    return dict(
        state='compared_fields_match' if all(checks.values()) else 'mismatch', checks=checks,
        persistence='partial_field_observation', shared_account_warehouse=True,
        **parsed, total_gold=total,
        diagnostics=dict(
            cross_domain_duplicate_serials=sorted(
                {r['serial'] for r in items} & {r['serial'] for r in bag}, key=int),
            serial_overlap_requires_explanation=False,
            item_serial_zero_or_repeated_allowed=True),
        limits=dict(
            planned_post_withdraw_state=True,
            execution_or_t517_success_verified=False,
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
