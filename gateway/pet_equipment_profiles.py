"""T1128 current static3709 profile; never a caller-supplied permission.

This proves configuration equality, not a fresh item, actual equip result,
experience benefit or persistence. Keep actual source duration unchanged.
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


def profile(item):
    if type(item) is not int or item != 3709:
        return None
    return dict(_CONFIG, configuration_profile=PROFILE)
