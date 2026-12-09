"""T201/T213/T225 configuration derivation, never a grant receipt.

Only the supplied, strictly typed target rows are used. This module neither
loads configuration nor proves that any server loaded it or generated rewards.
"""
import hashlib
import json


_ITEM_IDS = (5904, 5905, 5906, 5907, 5908, 5909, 5910, 8115, 8326, 8423, 8593)
_MONSTER_IDS = (208, 278, 327, 341)
_ITEM_FIELDS = (('idx', 65535), ('type', 255), ('maxCnt', 65535),
                ('duration', 65535), ('duration_type', 255))
_MONSTER_FIELDS = (('type', 65535), ('start_base_level', 65535),
                   ('restrict_type', 255), ('sp', 255), ('sexratio', 255),
                   ('duration', 65535), ('duration_type', 255))
_ITEM_CALLS = ((5, 8326, 1), (6, 8593, 99), (7, 8115, 10),
               (14, 5904, 1), (15, 5905, 1), (16, 5906, 1),
               (17, 5907, 1), (18, 5908, 1), (19, 5908, 1),
               (20, 5909, 1), (21, 5909, 1), (22, 5910, 1))
_PET_CALLS = ((8, 208), (9, 208), (10, 208), (11, 341), (12, 327), (13, 278))


def _rows(rows, identity, ids, fields, label):
    if type(rows) is not list or len(rows) != len(ids):
        raise ValueError(f'{label}: exact target row list required')
    expected_keys = {field for field, _ in fields}
    result = {}
    for row in rows:
        if type(row) is not dict or set(row) != expected_keys:
            raise ValueError(f'{label}: exact row fields required')
        for field, maximum in fields:
            if type(row[field]) is not int or not 0 <= row[field] <= maximum:
                raise ValueError(f'{label}.{field}: unsigned integer out of range')
        resource = row[identity]
        if resource not in ids or resource in result:
            raise ValueError(f'{label}: unknown or duplicate target identity')
        result[resource] = {field: row[field] for field, _ in fields}
    # Equal length, membership and uniqueness imply the complete exact ID set.
    return result


def derive_expected_manifest(item_rows, monster_rows):
    """Return detached JSON data and a SHA256 of its canonical, digestless body.

    Lists must contain exactly the T225 eleven item/four monster rows, in any
    order. All values are exact ints (not bool), with original u8/u16 ranges;
    wrong schema/identity/value raises ValueError without changing inputs.
    Unsupported configurations still return their derivation and explicit
    reasons. ``configuration_status`` is this web profile's policy, not the
    original Lua result, runtime validation, or authorization to send choice2.
    """
    items = _rows(item_rows, 'idx', _ITEM_IDS, _ITEM_FIELDS, 'items')
    monsters = _rows(monster_rows, 'type', _MONSTER_IDS, _MONSTER_FIELDS, 'monsters')
    item_calls, pet_calls, reasons, totals = [], [], [], {}
    for script_call, resource, requested in _ITEM_CALLS:
        config = items[resource].copy()
        capacity = config['maxCnt']
        if capacity == 0:
            quantity, outcome = 1, 'nonstackable_single'
        elif capacity < requested:
            quantity, outcome = 0, 'configuration_reject'
            reasons.append(dict(script_call=script_call, resource=resource,
                                reason='item_call_configuration_reject'))
        else:
            quantity, outcome = requested, 'stack_capacity_sufficient'
        item_calls.append(dict(script_call=script_call, resource=resource,
            requested_quantity=requested, expected_quantity=quantity,
            configuration_outcome=outcome, configuration=config))
        totals[resource] = totals.get(resource, 0) + quantity

    for script_call, resource in _PET_CALLS:
        config = monsters[resource].copy()
        candidates = [candidate for candidate in range(1, 6)
                      if config['sp'] & (1 << candidate)]
        base = config['start_base_level']
        addition = base + 25
        restricted = bool(config['restrict_type'] & 0x10)
        pet_reasons = []
        if not candidates:
            pet_reasons.append('empty_candidate_set')
        if addition > 65535:
            # Preserve exact loader arithmetic, but never use wrapping as proof
            # of a usable profile, even if restrict later overwrites the value.
            pet_reasons.append('web_profile_intermediate_overflow')
        reasons.extend(dict(script_call=script_call, resource=resource, reason=reason)
                       for reason in pet_reasons)
        pet_calls.append(dict(script_call=script_call, resource=resource,
            lua_argument=1, configuration=config, candidate_values=candidates,
            candidate_count=len(candidates), level_parameters=dict(
                current_level_u16=base,
                maximum_level_u16=base if restricted else addition % 65536,
                b_plus_25_untruncated=addition, addition_overflow=addition > 65535,
                restricted_to_base=restricted),
            configuration_status='unsupported' if pet_reasons else 'supported',
            unsupported_reasons=pet_reasons))

    manifest = dict(
        schema='lrmm-starter-configuration-manifest-v1',
        state='configuration_derived',
        configuration_status='unsupported' if reasons else 'supported',
        unsupported_reasons=reasons,
        policy=dict(
            profile='starter383-empty-baseline-configuration-v1',
            baseline='complete_empty_pocket_and_pet_storage',
            item_quantities='conditional_on_valid_loaded_rows_and_normal_calls',
            pet_calls='configuration_parameters_only_not_generated_records',
            item_configuration_reject='unsupported_web_profile_call_quantity_zero',
            intermediate_level_overflow='unsupported_even_if_restrict_overwrites',
            lua_failure='no_whole_script_stop_or_rollback_inferred',
            slot_assignment='not_predicted',
            special_item_type_60='raw_type_preserved_no_nonempty_merge_model'),
        limits=dict(pocket_slots=80, pet_pocket_slots=20,
                    positive_item_calls=12, pet_calls=6,
                    item_u8_fields=['type', 'duration_type'],
                    item_u16_fields=['idx', 'maxCnt', 'duration'],
                    monster_u8_fields=['restrict_type', 'sp', 'sexratio', 'duration_type'],
                    monster_u16_fields=['type', 'start_base_level', 'duration'],
                    candidate_bits=[2, 4, 8, 16, 32], level_increment=25,
                    restrict_level_mask=16),
        evidence_limits=['input_provenance_not_authenticated',
                         'runtime_loaded_configuration_not_observed',
                         'actual_generation_and_random_fields_not_observed',
                         'actual_item_counts_and_timing_not_observed',
                         'full_grant_and_persistence_not_observed'],
        item_calls=item_calls,
        item_totals=[dict(resource=resource, expected_quantity=totals[resource])
                     for resource in sorted(totals)],
        negative_item_call=dict(script_call=4, resource=8423, requested_quantity=-999,
            baseline_quantity=0, expected_quantity=0, configuration_outcome='no_change',
            notification_expectation='no_85_required', configuration=items[8423].copy()),
        pet_calls=pet_calls)
    canonical = json.dumps(manifest, sort_keys=True, separators=(',', ':'),
                           ensure_ascii=True, allow_nan=False).encode('ascii')
    manifest['digest'] = hashlib.sha256(canonical).hexdigest()
    return manifest
