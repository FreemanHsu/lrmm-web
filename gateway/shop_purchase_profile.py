"""Reviewed ordinary purchase generation profiles, independent of sale eligibility.

806 uses T091/T092/T099; 3704 uses T066/T548 and actual T550 catalog.
807 uses T783/T1366/T1372; 808 independently uses T783/T1392/T1394.
Current 9C owns
availability and price; this static provider cannot assert live configuration.
Unknown items stay unsupported until separately reviewed evidence is added.
"""
import copy


_PROFILES = {
    806: {
        'profile_id': 'ordinary-806-v1', 'item': 806, 'type': 2,
        'raw_max_count': 0, 'max_count': 1,
        'generation': 'ordinary-zero-v1',
        'expected_new_fields': {'option': 0, 'option_level': 0, 'duration': 0,
                                'synergy': 0, 'synergy_level': 0},
        'duration': 0, 'duration_type': 0, 'restrict_type': 0,
        'make_synergy_type': 0, 'make_synergy_level': 0,
        'source_version': '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb',
        'evidence_sha': '0537dac45e40b823fc9eb8dbf0f44a53b41c52dc0d236168dc68a035c27a8bdb',
        'evidence': ['docs/evidence/t092-shop806-context.json',
                     'docs/research/shop66-purchase-candidate.md',
                     'docs/tasks/T099-shop-purchase-live.md'],
        # Static T091 supplements the 18 current fields in T092. The price is
        # provenance only, never a replacement for the fresh 9C row price.
        'configuration': {'idx': 806, 'type': 2, 'price': 200, 'maxCnt': 0,
                          'require_level': 0, 'require_type': 0, 'require_value': 0,
                          'equip_type': 0, 'equip_part0': 0, 'equip_part1': 0,
                          'equip_part2': 0, 'block_part0': 0, 'block_part1': 0,
                          'duration': 0, 'duration_type': 0, 'restrict_type': 0,
                          'make_synergy_type': 0, 'make_synergy_level': 0,
                          'roll_spell_idx': 0, 'roll_spell_level': 0,
                          'rarity': 0, 'barter_price': 0},
    },
}

# T548's full22 numeric fields match the ordinary zero-generation branch;
# T550 observed3704 in merchant90's actual directory. Neither fixes future quotes.
_PROFILES[3704] = {
    **copy.deepcopy(_PROFILES[806]),
    'profile_id': 'ordinary-3704-v1', 'item': 3704,
    'raw_max_count': 999, 'max_count': 999, 'restrict_type': 262,
    'evidence_sha': 'aec65c1611411509079070ff0f7685ce3be9c041295d60635da92d74139da863',
    'evidence': ['docs/evidence/t548-ordinary-purchase-configuration-01.json',
                 'docs/research/basic-shop.md',
                 'docs/evidence/t550-root-verification.json'],
    'configuration': {**_PROFILES[806]['configuration'], 'idx': 3704,
                      'price': 10000, 'maxCnt': 999, 'restrict_type': 262},
}


# T690: all ten full22 current database rows matched the original family.
# Runtime 9C still owns actual availability/price; zero-price quotes stay gated.
# Existing806/3704 profiles and their accepted evidence remain byte-for-byte.
from ordinary_purchase_family import profiles as _family_candidates
for _key, _candidate in _family_candidates().items():
    _item = int(_key)
    if _item in _PROFILES:
        continue
    _candidate.update(review_status='current_configuration_matched',
                      current_server_verified_here=True,
                      current_configuration_evidence='docs/evidence/t690-current-config-01.json',
                      current_configuration_sha256='53130f6ed48f76dbe5c9c1325d96966c59489f1125c8772558c6c70481e64328')
    _PROFILES[_item] = _candidate
del _key, _candidate, _item


# T792/T798: two reviewed zero-generation items; never imply a current quote.
from enchant_purchase_profiles import profiles as _enchant_purchases
_PROFILES.update({int(key): value for key, value in _enchant_purchases().items()})

# T849 all56 current full22 rows/effect sets matched; fresh9C still owns quotes.
from delayed_consumable_provider import purchase_profiles as _delayed_purchases
_PROFILES.update({int(key):value for key,value in _delayed_purchases().items()})


# T1374: independent807 full22/unique effect verified by T1372. This grants
# ordinary generation only; current9C, existing NPC policy and tax gates remain.
_PROFILES[807] = {
    'profile_id': 'ordinary-807-v1', 'item': 807, 'type': 2,
    'raw_max_count': 0, 'max_count': 1,
    'generation': 'ordinary-zero-v1',
    'expected_new_fields': {'option': 0, 'option_level': 0, 'duration': 0,
                            'synergy': 0, 'synergy_level': 0},
    'duration': 0, 'duration_type': 0, 'restrict_type': 0,
    'make_synergy_type': 0, 'make_synergy_level': 0,
    'configuration': {'idx': 807, 'type': 2, 'price': 200, 'maxCnt': 0,
                      'require_level': 0, 'require_type': 0, 'require_value': 0,
                      'equip_type': 0, 'equip_part0': 0, 'equip_part1': 0,
                      'equip_part2': 0, 'block_part0': 0, 'block_part1': 0,
                      'duration': 0, 'duration_type': 0, 'restrict_type': 0,
                      'make_synergy_type': 0, 'make_synergy_level': 0,
                      'roll_spell_idx': 0, 'roll_spell_level': 0,
                      'rarity': 0, 'barter_price': 0},
    'source_version': '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb',
    'source_table_sha256': '73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348',
    'source_item_offset': 102690,
    'evidence_sha': 'faa5d90089f45a99129cb8bed4be536a0fa5c43c8773781692c3330bd167cc90',
    'evidence': ['docs/evidence/t783-dye-item-source.json',
                 'docs/evidence/t1366-review/evidence.json',
                 'docs/tasks/T1371-dye807-shared-contract.md'],
    'review_status': 'current_configuration_matched',
    'current_server_verified_here': True,
    'current_configuration_evidence': 'docs/evidence/t1372-current-configuration01/t1372-current-configuration01.json.gz',
    'current_configuration_sha256': '109596e2da3596d0ee00492947d777cbef9fc2c2bf85244396ac40480f70fb77',
    'current_configuration_uncompressed_sha256': 'ad32a59315a4d5cead59908c4e3533bd34b0fc03560627277ec12732b0aa1c2f',
}


# T1397: independent808 full22/unique effect verified by T1394. This grants
# ordinary generation only; current9C, existing NPC policy and tax gates remain.
_PROFILES[808] = {
    'profile_id': 'ordinary-808-v1', 'item': 808, 'type': 2,
    'raw_max_count': 0, 'max_count': 1,
    'generation': 'ordinary-zero-v1',
    'expected_new_fields': {'option': 0, 'option_level': 0, 'duration': 0,
                            'synergy': 0, 'synergy_level': 0},
    'duration': 0, 'duration_type': 0, 'restrict_type': 0,
    'make_synergy_type': 0, 'make_synergy_level': 0,
    'configuration': {'idx': 808, 'type': 2, 'price': 200, 'maxCnt': 0,
                      'require_level': 0, 'require_type': 0, 'require_value': 0,
                      'equip_type': 0, 'equip_part0': 0, 'equip_part1': 0,
                      'equip_part2': 0, 'block_part0': 0, 'block_part1': 0,
                      'duration': 0, 'duration_type': 0, 'restrict_type': 0,
                      'make_synergy_type': 0, 'make_synergy_level': 0,
                      'roll_spell_idx': 0, 'roll_spell_level': 0,
                      'rarity': 0, 'barter_price': 0},
    'source_version': '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb',
    'source_table_sha256': '73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348',
    'source_item_offset': 102823,
    'evidence_sha': 'faa5d90089f45a99129cb8bed4be536a0fa5c43c8773781692c3330bd167cc90',
    'evidence': ['docs/evidence/t783-dye-item-source.json',
                 'docs/evidence/t1392-preparation/checks.json',
                 'docs/tasks/T1396-dye808-shared-contract.md'],
    'review_status': 'current_configuration_matched',
    'current_server_verified_here': True,
    'current_configuration_evidence': 'docs/evidence/t1394-current-configuration01/t1394-current-configuration01.json.gz',
    'current_configuration_sha256': '9f9b1c238b286096aeccea20cebe08233d3210aa32c0144dcde4adf9e80d6fc9',
    'current_configuration_uncompressed_sha256': '9d8c249cc8fc4d09ff2a85654d7313b800ecfc836eb1ff3c8c87c0a6adae6ef9',
}


def travel_ring_profile(merchant):
    """Only resource 90 on 057, never the shared ordinary purchase family."""
    if type(merchant) is not int or merchant != 90:
        return None
    # research/s0/c/item.csv block 22352, full T1797 payload at 22363.
    # Sale row 13680 proves only the static offer, not a live slot or price.
    return dict(profile_id='ordinary-170-v1', item=170, type=0, raw_max_count=0, max_count=1,
        generation='ordinary-zero-v1', duration=0, duration_type=0, restrict_type=0,
        make_synergy_type=0, make_synergy_level=0,
        expected_new_fields=dict(option=0, option_level=0, duration=0, synergy=0, synergy_level=0),
        configuration=dict(idx=170, type=0, price=0, maxCnt=0, require_level=0,
            require_type=0, require_value=0, equip_type=25, equip_part0=11, equip_part1=12,
            equip_part2=0, block_part0=11, block_part1=12, duration=0, duration_type=0,
            restrict_type=0, make_synergy_type=0, make_synergy_level=0, roll_spell_idx=0,
            roll_spell_level=0, rarity=0, barter_price=0),
        source_item_offset=22363, current_server_verified_here=False,
        source_table_sha256='73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348',
        evidence=['docs/evidence/t1797-entry-monster153/audit.json'],
        evidence_sha='d01caf77dc0a95dcadb07557f36ba9c710e0615b456bdd12aefeccade8c2051b')


def potion_profile(merchant):
    """Kelly's quest only. Static S_Data s_item@408568 and s_npc_sale@7800."""
    if type(merchant) is not int or merchant != 57:
        return None
    return dict(profile_id='ordinary-8019-v1', item=8019, type=0, raw_max_count=0, max_count=1,
        generation='ordinary-zero-v1', duration=0, duration_type=0, restrict_type=14,
        make_synergy_type=0, make_synergy_level=0,
        expected_new_fields=dict(option=0, option_level=0, duration=0, synergy=0, synergy_level=0),
        source_table_sha256='73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348')


def potion_needed(w):
    q = w.get('quests')
    return (w.get('map')=='057' and w.get('quests_snapshot_complete') is True
            and type(q) is dict and type(q.get('169')) is int and q['169']==1 and '170' not in q
            and all(row['item']!=8019 for row in w['inventory']['pocket'].values()))


def ordinary_purchase_profile(item):
    """Return an isolated trusted profile or None; do not coerce item identity."""
    if type(item) is not int:
        return None
    return copy.deepcopy(_PROFILES.get(item))


def ordinary_purchase_profiles():
    """Return all approved profiles keyed by canonical item strings, in isolation."""
    return {str(item): copy.deepcopy(value) for item, value in _PROFILES.items()}
