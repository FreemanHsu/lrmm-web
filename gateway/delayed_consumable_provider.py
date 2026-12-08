"""T849 trusted56 candidates after exact current full22/effect SELECT.
Runtime merchant availability/prices and item results remain authoritative.
"""
import copy
from delayed_consumable_profiles import delayed_consumable_profile

EVIDENCE='docs/evidence/t849-current-config-01.json'
EVIDENCE_SHA='dacee8afe73d1a5125163ac0bf6838170f77a4cabf4bbcc5226a990f05923902'
_ROWS=(
    (164, 50, 0),
    (165, 350, 0),
    (166, 700, 0),
    (167, 100, 0),
    (168, 350, 0),
    (169, 500, 0),
    (186, 0, 0),
    (187, 0, 0),
    (299, 5, 0),
    (301, 10, 0),
    (302, 30, 0),
    (303, 70, 0),
    (304, 200, 0),
    (305, 600, 0),
    (306, 20, 0),
    (307, 100, 0),
    (308, 300, 0),
    (1191, 0, 0),
    (1192, 0, 0),
    (1196, 0, 0),
    (4272, 0, 11),
    (4273, 0, 11),
    (4336, 2500, 0),
    (4337, 0, 0),
    (4338, 3000, 0),
    (4339, 2000, 0),
    (4366, 15, 0),
    (4367, 30, 0),
    (4368, 70, 0),
    (4370, 600, 0),
    (4372, 1300, 0),
    (4373, 1800, 0),
    (4374, 20, 0),
    (4375, 50, 0),
    (4376, 100, 0),
    (4377, 300, 0),
    (4378, 550, 0),
    (4379, 800, 0),
    (4380, 1000, 0),
    (4381, 1300, 0),
    (5900, 900, 0),
    (5901, 800, 0),
    (5902, 1800, 0),
    (5903, 1300, 0),
    (8227, 0, 15),
    (8228, 0, 15),
    (8254, 100, 0),
    (8255, 100, 0),
    (8585, 200, 0),
    (8617, 600, 0),
    (8618, 900, 0),
    (8619, 1000, 0),
    (8620, 1300, 0),
    (8659, 4000, 14),
    (8660, 5400, 14),
    (8661, 7000, 14),
)
ITEMS=tuple(row[0] for row in _ROWS)
_COMMON={'type':2,'maxCnt':999,'require_level':0,'require_type':0,'require_value':0,
 'equip_type':0,'equip_part0':0,'equip_part1':0,'equip_part2':0,'block_part0':0,'block_part1':0,
 'duration':0,'duration_type':0,'make_synergy_type':0,'make_synergy_level':0,
 'roll_spell_idx':0,'roll_spell_level':0,'rarity':0,'barter_price':0}

def profile(item):
    if type(item) is not int or item not in ITEMS:return None
    p=delayed_consumable_profile(item)
    if p is None:return None
    p['evidence'].update(current_server_row_verified=True,live_use_verified=False,
        current_configuration_evidence=EVIDENCE,current_configuration_sha256=EVIDENCE_SHA)
    return p

def purchase_profiles():
    result={}
    for item,price,flags in _ROWS:
        result[str(item)]={'profile_id':f'ordinary-{item}-v1','item':item,'type':2,
            'raw_max_count':999,'max_count':999,'generation':'ordinary-zero-v1',
            'expected_new_fields':{'option':0,'option_level':0,'duration':0,'synergy':0,'synergy_level':0},
            'duration':0,'duration_type':0,'restrict_type':flags,'make_synergy_type':0,'make_synergy_level':0,
            'configuration':{**_COMMON,'idx':item,'price':price,'restrict_type':flags},
            'source_version':'5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb',
            'evidence_sha':'25de3aeeb281be6736efc7c9989632184c6430ee59730a8082b353876dfa2c79',
            'source_table_sha256':'73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348',
            'evidence':['docs/evidence/t846-delayed-source/delayed-consumables-source.json',EVIDENCE],
            'review_status':'current_configuration_matched','current_server_verified_here':True,
            'current_configuration_evidence':EVIDENCE,'current_configuration_sha256':EVIDENCE_SHA}
    return copy.deepcopy(result)
