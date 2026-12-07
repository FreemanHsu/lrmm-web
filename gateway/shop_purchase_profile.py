"""Reviewed ordinary purchase generation profiles, independent of sale eligibility.

Only 806 is enabled from existing T091/T092/T099 evidence. Current 9C owns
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


def ordinary_purchase_profile(item):
    """Return an isolated trusted profile or None; do not coerce item identity."""
    if type(item) is not int:
        return None
    return copy.deepcopy(_PROFILES.get(item))


def ordinary_purchase_profiles():
    """Return all approved profiles keyed by canonical item strings, in isolation."""
    return {str(item): copy.deepcopy(value) for item, value in _PROFILES.items()}
