"""Separate nearby 95 broadcasts from owned area receipts before level checks."""
import struct

from gameplay import remote_skill_observation


def remote_area_observation(world, first_seen, body):
    """None keeps owner validation, {} consumes a foreign cast without displaying it.

    The original zone broadcasts even to the caster. Unsupported foreign levels
    must not close a pending local cast. Untrustworthy framing stays on the
    strict owner path. Never export a target list, value or effect observation.
    """
    me = (world or {}).get('player', {}).get('entity_id')
    if (type(me) is not int or not 0 <= me <= 8191 or len(body) < 12 or body[0] != 0x95):
        return None
    source, kind, center, result, skill, level, count = struct.unpack_from('<HBHBHBH', body, 1)
    source_kind, actor = divmod(source, 8192)
    if (source_kind > 4 or kind > 4 or len(body) != 12 + 6 * count
            or (source_kind == 3 and actor == me)):
        return None

    heal = skill == 12
    visible = (source_kind == 3 and result == 1
               and ((heal and level in (1, 2) and kind < 4 and center == actor)
                    or (kind == 4 and ((skill == 11 and level == 1)
                                       or (skill == 13 and level in (1, 2))))))
    seen = set()
    for offset in range(12, len(body), 6):
        code, identity, value, repeated = struct.unpack_from('<BHHB', body, offset)
        row_kind = identity >> 13
        if row_kind > 4 or code != repeated:
            return None
        if not visible:
            continue
        if heal:
            supported = row_kind < 4 and code == 1
        else:
            supported = row_kind == 4 and (code == 1 or (code == 14 and (skill == 11 or value == 0)))
        visible = supported and identity not in seen
        seen.add(identity)
    if not visible:
        return {}
    event = dict(source_kind=source_kind, source_id=actor, target_kind=kind, target_id=center,
                 raw_result=result, skill=skill, level=level)
    binding = remote_skill_observation(world, first_seen, event)
    if not binding:
        return {}
    for role in ('source', 'target'):
        entity = world['entities'][binding[role]]
        if entity.get('key') != binding[role] or entity.get('id') != event[role + '_id']:
            return {}
    return event | binding
