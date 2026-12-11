"""Own-role B6/B8 projection from T404; u64 counters stay exact JSON strings."""
import struct


def level_alarm(body):
    """1707 BA presentation: pet slot0..2 or player3, with owner/actor ID.

    This identifies a neighborhood animation, never a growth/asset ACK.
    Pet slots use the owner's ID as their lookup key, not a pet resource ID.
    """
    if (type(body) not in (bytes, bytearray) or len(body) != 4
            or body[0] != 0xba or body[1] > 3):
        raise ValueError('Unsupported or malformed level alarm')
    return {'actor_kind': body[1], 'entity_id': int.from_bytes(body[2:4], 'little')}


def player_level_alarm(body):
    """Keep the original T404 player-only API strict."""
    result = level_alarm(body)
    if result['actor_kind'] != 3:
        raise ValueError('Unsupported player level alarm actor')
    return result


def player_growth_notice(body):
    if not isinstance(body, (bytes, bytearray)) or len(body) < 2 or body[0] not in (0xb6, 0xb8):
        raise ValueError('Invalid player growth notification')
    if body[1] > 3:
        raise ValueError('Invalid growth actor')
    if body[1] < 3:
        return None  # Pet growth has a separate record/owner lifecycle.
    if len(body) != (10 if body[0] == 0xb6 else 50):
        raise ValueError('Invalid player growth length')
    if body[0] == 0xb6:
        return {'experience': str(int.from_bytes(body[2:10], 'little'))}
    level, points, base, next_level = struct.unpack_from('<HHQQ', body, 2)
    stats = list(struct.unpack_from('<14H', body, 22))
    return dict(level=level, free_points=points, base_experience=str(base),
                next_experience=str(next_level), stats=stats, hp=stats[10], max_hp=stats[12])
