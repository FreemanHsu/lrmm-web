"""T1802 static type-2 shops. See docs/evidence/t1802-world/towns.md.

The NPC-specific subsets constrain which generations can be recognized. They
do not establish stock, price, wearability or any current entity identity.
"""
from types import MappingProxyType

from shop_purchase_profile import ordinary_purchase_profile

# map, original menu title, static s_npc.MYD payload offset, reviewed items.
TOWNS = MappingProxyType({
    59: ('060', '杂货商人', 2769, (806, 807, 808, 4366, 4367, 4368, 4370, 4374, 4375, 4376, 4377, 4378)),
    61: ('067', '杂货商人', 2869, (806, 807, 808, 4368, 4370, 4372, 4376, 4377, 4378, 4379, 4380)),
    12: ('060', '武器商人', 533, (196, 197, 198, 206, 207, 208, 216, 217, 218, 226,
                              227, 228, 6042, 6043, 6044, 6045, 6185, 6186, 6187, 6188)),
    14: ('067', '武器商人', 633, (6042, 6043, 6044, 6045, 6053, 6054, 6055, 6056, 6185, 6186,
                              6187, 6188)),
    30: ('060', '防具商人', 1382, (236, 237, 238, 246, 247, 248, 256, 257, 258, 266,
                              267, 268, 6035, 6036, 6037, 6038, 6178, 6179, 6180, 6181)),
    34: ('067', '防具商人', 1585, (6035, 6036, 6037, 6038, 6046, 6047, 6048, 6049, 6178, 6179,
                              6180, 6181)),
    53: ('060', '饰品商人', 2469, (276, 277, 278, 286, 287, 288, 296, 297, 298, 6039,
                              6040, 6041, 6182, 6183, 6184)),
    55: ('067', '饰品商人', 2569, (6039, 6040, 6041, 6050, 6051, 6052, 6182, 6183, 6184)),
})
SELLERS = frozenset(TOWNS) | {90}

# Reviewed T798 ordinary BuyItem path, type1, maxCnt0, no timed,
# synergy or rare items. Price is provenance only, never a quote.
_GEAR = MappingProxyType({
    # item: (offset, price, level, equip_type, primary, secondary)
    196: (25634, 800000, 62, 1, 1, 0),
    197: (25759, 1200000, 70, 1, 1, 0),
    198: (25887, 1800000, 82, 1, 1, 0),
    206: (26899, 800000, 62, 4, 1, 0),
    207: (27027, 1200000, 72, 4, 1, 0),
    208: (27155, 1800000, 82, 4, 1, 0),
    216: (28146, 800000, 62, 3, 1, 0),
    217: (28271, 1200000, 72, 3, 1, 0),
    218: (28403, 1800000, 82, 3, 1, 0),
    226: (29390, 800000, 62, 2, 1, 0),
    227: (29515, 1200000, 70, 2, 1, 0),
    228: (29643, 1800000, 82, 2, 1, 0),
    236: (30659, 400000, 60, 14, 2, 0),
    237: (30791, 600000, 70, 14, 2, 0),
    238: (30923, 900000, 80, 14, 2, 0),
    246: (31943, 400000, 60, 21, 5, 0),
    247: (32075, 600000, 70, 21, 5, 0),
    248: (32207, 900000, 80, 21, 5, 0),
    256: (33227, 400000, 60, 20, 4, 0),
    257: (33355, 600000, 70, 20, 4, 0),
    258: (33482, 900000, 80, 20, 4, 0),
    266: (34491, 400000, 60, 15, 3, 0),
    267: (34623, 600000, 70, 15, 3, 0),
    268: (34754, 900000, 80, 15, 3, 0),
    276: (35799, 600000, 61, 25, 9, 10),
    277: (35931, 900000, 71, 25, 9, 10),
    278: (36063, 1350000, 81, 25, 9, 10),
    286: (37094, 600000, 61, 23, 6, 0),
    287: (37222, 900000, 71, 23, 6, 0),
    288: (37351, 1350000, 81, 23, 6, 0),
    296: (38383, 600000, 61, 24, 7, 8),
    297: (38515, 900000, 71, 24, 7, 8),
    298: (38647, 1350000, 81, 24, 7, 8),
    6035: (352250, 1200000, 90, 14, 2, 0),
    6036: (352378, 1200000, 90, 15, 3, 0),
    6037: (352506, 1200000, 90, 21, 5, 0),
    6038: (352634, 1200000, 90, 20, 4, 0),
    6039: (352762, 1800000, 91, 24, 7, 8),
    6040: (352891, 1800000, 91, 25, 9, 10),
    6041: (353022, 1800000, 91, 23, 6, 0),
    6042: (353151, 2000000, 92, 1, 1, 0),
    6043: (353279, 2000000, 92, 4, 1, 0),
    6044: (353407, 2160000, 92, 2, 1, 0),
    6045: (353535, 2000000, 92, 3, 1, 0),
    6046: (353663, 1900000, 110, 14, 2, 0),
    6047: (353795, 1900000, 110, 15, 3, 0),
    6048: (353927, 1900000, 110, 21, 5, 0),
    6049: (354059, 1900000, 110, 20, 4, 0),
    6050: (354191, 2850000, 111, 24, 7, 8),
    6051: (354323, 2850000, 111, 25, 9, 10),
    6052: (354455, 2850000, 111, 23, 6, 0),
    6053: (354587, 3420000, 112, 1, 1, 0),
    6054: (354714, 3420000, 112, 4, 1, 0),
    6055: (354843, 3420000, 112, 2, 1, 0),
    6056: (354971, 3420000, 112, 3, 1, 0),
    6178: (370703, 1600000, 100, 14, 2, 0),
    6179: (370839, 1600000, 100, 15, 3, 0),
    6180: (370975, 1600000, 100, 21, 5, 0),
    6181: (371111, 1600000, 100, 20, 4, 0),
    6182: (371247, 2400000, 101, 24, 7, 8),
    6183: (371383, 2400000, 101, 25, 9, 10),
    6184: (371519, 2400000, 101, 23, 6, 0),
    6185: (371655, 2880000, 102, 1, 1, 0),
    6186: (371786, 2880000, 102, 4, 1, 0),
    6187: (371919, 2880000, 102, 2, 1, 0),
    6188: (372051, 2880000, 102, 3, 1, 0),
})


def town_purchase_profile(resource, item):
    if type(resource) is not int or type(item) is not int:
        return None
    if resource not in TOWNS or item not in TOWNS[resource][3]:
        return None
    if item not in _GEAR:
        return ordinary_purchase_profile(item)
    offset, price, level, kind, first, second = _GEAR[item]
    configuration = dict(idx=item, type=1, price=price, maxCnt=0, require_level=level,
        require_type=0, require_value=0, equip_type=kind, equip_part0=first, equip_part1=second,
        equip_part2=0, block_part0=first, block_part1=second, duration=0, duration_type=0,
        restrict_type=0, make_synergy_type=0, make_synergy_level=0, roll_spell_idx=0,
        roll_spell_level=0, rarity=0, barter_price=0)
    return dict(profile_id=f'ordinary-{item}-v1', item=item, type=1, raw_max_count=0, max_count=1,
        generation='ordinary-zero-v1', duration=0, duration_type=0, restrict_type=0,
        make_synergy_type=0, make_synergy_level=0, configuration=configuration,
        expected_new_fields=dict(option=0, option_level=0, duration=0, synergy=0, synergy_level=0),
        source_item_offset=offset, current_server_verified_here=False,
        source_table_sha256='73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348')
