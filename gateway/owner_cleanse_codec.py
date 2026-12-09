"""Pure fixed25 owner -> self/owned active pet codecs, without transport.

No request, effect, or 99 result establishes current permission or confirms an
operation here. In particular 99's tail is never a cleanse count or HP value.
"""
import struct

from skill_cast import skill_alarm


def owner_cleanse_request(target_kind: int, owner_entity: int, owner_uid: int,
                          character_slot: int) -> bytes:
    """Encode 11B, fixed owner3/skill25, with private authenticated identity.

    kind3 is the owner; kinds0..2 are its active pet slots. The entity is the
    same owner entity in every case. uid and character_slot must come only
    from the current authenticated GameClient, never HTTP or caller claims.
    The private five-byte tail has the self/pet-heal wire layout; it must not
    be logged. Pure encoding cannot prove ownership, life, learned level,
    generation, range, or freshness. No default identity or kind4 fallback.
    """
    for value, maximum, label in ((target_kind, 3, 'target kind'),
                                  (owner_entity, 1023, 'owner entity'),
                                  (owner_uid, 0xffffffff, 'private owner UID'),
                                  (character_slot, 2, 'private character slot')):
        if type(value) is not int or not 0 <= value <= maximum:
            raise ValueError('Invalid owner-cleanse ' + label)
    return struct.pack('<BBBBHIB', 0x98, 3, 25, target_kind, owner_entity,
                       owner_uid, character_slot)


def owner_cleanse_alarm(packet: bytes) -> dict[str, int]:
    """Parse only owner3/skill25/self-or-pet 99, leaving every tail opaque.

    Preserve all raw result codes, including 0/14/unknown. This is not a cast
    confirmation or a promise of no effect for non-1 results. Matching owner
    MP and target-bound 45 endings belong to separate higher-level evidence;
    45 start is not required for owner poison8 or any pet target.
    """
    parsed = skill_alarm(packet)
    if (parsed['caster_kind'] != 3 or parsed['target_kind'] not in (0, 1, 2, 3)
            or parsed['skill'] != 25):
        raise ValueError('Invalid owner-cleanse alarm family')
    return parsed
