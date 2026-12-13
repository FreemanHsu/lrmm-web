"""Pinned T1128 badge and T1802 glasses; never caller-supplied permissions.

This proves configuration equality, not a fresh item, actual equip result,
effect or persistence. Keep actual source duration unchanged.
"""

EVIDENCE_SHA256 = 'cb6dc580d33386d5a5705e5a10543180d19fdb525d9c43314c4404972cc4da1f'
PROFILE = 't1128-' + EVIDENCE_SHA256
_CONFIG = {'idx': 3709,
 'price': 0,
 'barter_price': 0,
 'rarity': 0,
 'type': 7,
 'maxCnt': 0,
 'require_level': 0,
 'require_type': 0,
 'require_value': 0,
 'equip_type': 9,
 'equip_part0': 1,
 'equip_part1': 0,
 'equip_part2': 0,
 'block_part0': 0,
 'block_part1': 0,
 'roll_spell_idx': 0,
 'roll_spell_level': 0,
 'ech_type0': 1,
 'ech_type1': 0,
 'ech_type2': 0,
 'ech_type3': 0,
 'ech_type4': 0,
 'ech_type5': 0,
 'ech_type6': 0,
 'ech_typenum0': 0,
 'ech_typenum1': 0,
 'ech_typenum2': 0,
 'ech_typenum3': 0,
 'ech_typenum4': 0,
 'ech_typenum5': 0,
 'ech_typenum6': 0,
 'ech_x0': 0,
 'ech_x1': 0,
 'ech_x2': 0,
 'ech_x3': 0,
 'ech_x4': 0,
 'ech_x5': 0,
 'ech_x6': 0,
 'ech_speed_move': 0,
 'ech_speed_attack': 0,
 'ech_speed_skill': 0,
 'range': 0,
 'duration': 600,
 'kind': 0,
 'rank': 0,
 'duration_type': 1,
 'restrict_type': 262,
 'make_synergy_type': 0,
 'make_synergy_level': 0}


# The original s_item.MYD 3306 row differs in exactly six numeric fields.
# tools/review_pet_glasses.py checks all 49 values against the pinned mirror.
GLASSES_ROW_SHA256 = 'f7e6f5d68461127d2c080924bbf0e4a6429b26937f1c945bf181d28d00c27781'
_GLASSES = dict(_CONFIG, idx=3306, equip_type=6, ech_typenum0=3, ech_x0=7,
                duration=900, restrict_type=2)
SUPPORTED_ITEMS = (3709, 3306)


def profile(item):
    if type(item) is int:
        if item == 3709:
            return dict(_CONFIG, configuration_profile=PROFILE)
        if item == 3306:
            return dict(_GLASSES, configuration_profile='t1802-' + GLASSES_ROW_SHA256)
    return None


def valid_duration(item, duration):
    # Bound only the new ordinary drop. Older 3709 instances keep their full
    # positive u32 range. This is never used to calculate a returned duration.
    return (type(duration) is int and type(item) is int and item in SUPPORTED_ITEMS
            and 0 < duration <= (54000 if item == 3306 else 0xffffffff))


def ordinary_source(row):
    """For a complete, type-checked inventory row, never inferred from 67."""
    return (row['count'] == 1 and valid_duration(row['item'], row['duration'])
            and all(row[k] == 0 for k in ('option', 'option_level', 'synergy', 'synergy_level')))


def compatible_slots(item, items, durations, *, removing=None):
    """No mixing with the new drop, even in an otherwise open three-slot pet."""
    if item == 3306:
        return all(items[i] == durations[i] == 0 for i in range(3) if i != removing)
    return item == 3709 and all(other in (0, 3709) for other in items)
