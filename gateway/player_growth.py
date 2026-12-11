"""Own-role B6/B8 projection from T404; u64 counters stay exact JSON strings."""
import struct


def player_level_alarm(body):
    """T404 BA/03 neighborhood presentation only; never a growth/asset ACK."""
    if (type(body) not in (bytes, bytearray) or len(body) != 4
            or body[0] != 0xba or body[1] != 3):
        raise ValueError('Unsupported or malformed player level alarm')
    return {'actor_kind': 3, 'entity_id': int.from_bytes(body[2:4], 'little')}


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
