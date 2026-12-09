"""T683 zero-delay and T849 verified delayed, single HP/MP character consumables.

Static inputs prove the mechanism, not current database contents or live use.
Original ten profiles retain their evidence; new56 use the T849 trusted provider.
No names/type-2 guesses, custom effects, pet targets or timed items are admitted.
"""
import copy

PROFILE_ID = 'ordinary-character-stat-zero-delay-v1'
# item: (stat index, unsigned addend, original restrict flags, client label)
_ROWS = {
    3704: (10, 65535, 262, 'HP补充药水'),
    3705: (11, 65535, 262, 'MP补充药水'),
    8101: (10, 350, 262, '保养品箱子'),
    8127: (10, 600, 1, '棒棒糖'),
    8143: (10, 1000, 0, '生命一般药水'),
    8144: (11, 1000, 0, '精神魔法药水'),
    8205: (10, 600, 1, '巧克力'),
    8344: (10, 50000, 14, 'HP补充药水'),
    8345: (11, 50000, 14, 'MP补充药水'),
    9391: (10, 5000, 10, '猎人mm高级药水'),
}
_FIELDS = {'slot', 'item', 'count', 'option', 'option_level', 'duration',
           'synergy', 'synergy_level'}
_ZERO = ('option', 'option_level', 'duration', 'synergy', 'synergy_level')


def consumable_profile(item):
    """Return an isolated static profile, or None; never coerce an item ID."""
    if type(item) is not int:
        return None
    if item not in _ROWS:
        from delayed_consumable_provider import profile
        return profile(item)
    index, amount, flags, name = _ROWS[item]
    return copy.deepcopy({
        'profile_id': PROFILE_ID, 'item': item, 'name': name,
        'target': 3, 'quantity': 1, 'stat_index': index,
        'stat': 'hp' if index == 10 else 'mp',
        'maximum_stat': 'max_hp' if index == 10 else 'max_mp',
        'amount': amount, 'client_delay_ms': 0,
        'configuration': {'idx': item, 'type': 2, 'maxCnt': 999,
                          'require_level': 0, 'require_type': 0, 'require_value': 0,
                          'equip_type': 0, 'duration_type': 0, 'restrict_type': flags},
        'effect': {'effective_type': 1, 'effective_sub_type': index,
                   'effective_value': amount},
        'evidence': {'source': 'T683 pinned original tables and server binary',
                     'current_server_row_verified': item == 3704,
                     'live_use_verified': item == 3704},
    })


def consumable_profiles():
    """Complete supported subset in item-ID order, not a live availability list."""
    from delayed_consumable_provider import ITEMS
    return [consumable_profile(item) for item in sorted((*_ROWS,*ITEMS))]


def ordinary_consumable(record, slot):
    if (type(slot) is not int or not 0 <= slot < 80 or not isinstance(record, dict)
            or set(record) != _FIELDS or any(type(v) is not int for v in record.values())
            or record['slot'] != slot or not 1 <= record['count'] <= 999
            or any(record[field] != 0 for field in _ZERO)):
        return None
    return consumable_profile(record['item'])


def consumption_state(profile, player):
    """Validate known live character state; prediction never changes that state.

    MP=0 is valid. Full HP/MP still consumes one on the original server.
    Hidden server preconditions can silently reject; timeout is not rejection.
    """
    if not isinstance(profile, dict) or profile != consumable_profile(profile.get('item')):
        raise ValueError('Unknown ordinary consumable profile')
    if not isinstance(player, dict):
        raise ValueError('Character state is unavailable')
    hp, max_hp = player.get('hp'), player.get('max_hp')
    if type(hp) is not int or type(max_hp) is not int or not 0 < hp <= max_hp <= 65535:
        raise ValueError('Character is dead or HP state is incomplete')
    value, maximum = player.get(profile['stat']), player.get(profile['maximum_stat'])
    if type(value) is not int or type(maximum) is not int or not 0 <= value <= maximum <= 65535:
        raise ValueError('Character consumable stat is incomplete')
    return {'before': value, 'maximum': maximum,
            'expected_after': min(maximum, 65535, value + profile['amount'])}
