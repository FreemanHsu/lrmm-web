"""T690 static purchase candidates, activated only by the reviewed live provider.

Only the ten T683 zero-delay HP/MP items were reviewed. Generation compatibility
is not availability, a current-server configuration check, or purchase approval.
The caller must separately review the full current configuration and fresh 9C.
"""
import copy


CONFIGURATION_FIELDS = (
    'idx', 'type', 'price', 'maxCnt', 'require_level', 'require_type',
    'require_value', 'equip_type', 'equip_part0', 'equip_part1', 'equip_part2',
    'block_part0', 'block_part1', 'duration', 'duration_type', 'restrict_type',
    'make_synergy_type', 'make_synergy_level', 'roll_spell_idx',
    'roll_spell_level', 'rarity', 'barter_price',
)

# Every zero below is a reviewed original s_item value, not a missing-field
# default. The research tool and committed row bytes verify all 22 fields.
_COMMON = {
    'type': 2, 'maxCnt': 999, 'require_level': 0, 'require_type': 0,
    'require_value': 0, 'equip_type': 0, 'equip_part0': 0, 'equip_part1': 0,
    'equip_part2': 0, 'block_part0': 0, 'block_part1': 0, 'duration': 0,
    'duration_type': 0, 'make_synergy_type': 0, 'make_synergy_level': 0,
    'roll_spell_idx': 0, 'roll_spell_level': 0, 'rarity': 0, 'barter_price': 0,
}
_ROWS = {
    # item: (original price, restrict_type, original s_item.MYD byte offset)
    3704: (10000, 262, 202643), 3705: (10000, 262, 202779),
    8101: (2000, 262, 418791), 8127: (0, 1, 422170),
    8143: (0, 0, 424115), 8144: (0, 0, 424243),
    8205: (0, 1, 431754), 8344: (200, 14, 450702),
    8345: (2000, 14, 450835), 9391: (20000, 10, 596639),
}
_SOURCE_VERSION = '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
_TABLE_VERSION = '73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348'
_PROFILES = {
    str(item): {
        'profile_id': f'ordinary-{item}-v1', 'item': item, 'type': 2,
        'raw_max_count': 999, 'max_count': 999,
        'generation': 'ordinary-zero-v1',
        'expected_new_fields': {'option': 0, 'option_level': 0, 'duration': 0,
                                'synergy': 0, 'synergy_level': 0},
        'duration': 0, 'duration_type': 0, 'restrict_type': restrict,
        'make_synergy_type': 0, 'make_synergy_level': 0,
        'configuration': {**_COMMON, 'idx': item, 'price': price,
                          'restrict_type': restrict},
        'source_version': _SOURCE_VERSION,
        'evidence_sha': '945df8f92093508e0ea42d0e0136bb47e3f8720b645117b217d329a7df95206b',
        'source_table_sha256': _TABLE_VERSION, 'source_item_offset': offset,
        'evidence': ['docs/evidence/t690-ordinary-purchase-family.json',
                     'docs/research/ordinary-purchase-contract.md',
                     'docs/research/shop66-purchase-candidate.md',
                     'docs/tasks/T683-item-mechanisms.md'],
        'review_status': 'static_candidate_only',
        'current_server_verified_here': False,
    }
    for item, (price, restrict, offset) in _ROWS.items()
}


def profiles():
    """Return independent candidate profiles keyed by canonical item strings.

This pure function alone is not a live eligibility provider. Even 3704 is labelled
unverified *here*; its separate existing production approval remains unchanged.
Original price/restrict values are provenance, never a quote or a blanket ban.
"""
    return copy.deepcopy(_PROFILES)
