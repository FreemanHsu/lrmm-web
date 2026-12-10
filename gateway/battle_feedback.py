"""Narrow original-1707 combat notifications; no asset or receipt reduction.

Synthetic tests are not missing historical RX payloads. Only return value 1 in
5F selects its corresponding client sound; other u8 values remain uninterpreted.
"""


def decode_battle_feedback(body):
    """Decode exactly RX92/2B or RX5F/3B; reject coercion and unknown shapes."""
    if type(body) not in (bytes, bytearray):
        raise ValueError('Invalid battle feedback body')
    if len(body) == 2 and body[0] == 0x92 and 0 <= body[1] <= 2:
        return {'kind': 'pet_level_limit', 'active_slot': body[1]}
    if len(body) == 3 and body[0] == 0x5f:
        return {'kind': 'drop_sound', 'item_result': body[1],
                'core_result': body[2]}
    raise ValueError('Unsupported or malformed battle feedback')
