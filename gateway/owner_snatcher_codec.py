"""Fixed owner skill5/monster wire primitives; no session or permission."""
import struct

from owner_snatcher_profiles import validated_profile
from skill_cast import skill_alarm


def owner_snatcher_request(monster_id: int) -> bytes:
    """Encode skill5/owner3/monster4 with canonical ignored identity zeros."""
    if type(monster_id) is not int or not 0 <= monster_id <= 1023:
        raise ValueError('Invalid owner-snatcher monster ID')
    return struct.pack('<BBBBH', 0x98, 3, 5, 4, monster_id) + b'\0' * 5


def owner_snatcher_damage_alarm(packet: bytes, current_profile: dict) -> dict:
    """Expose nominal damage only for success99/owner3/monster4/skill5.

    The caller must supply its trusted current skill5 profile: 99 carries no
    level. Validation here proves only candidate shape, not learned/deployed
    permission, pending-operation ownership, RX freshness or world identity.
    Damage is not actual owner healing or guaranteed target HP net change.
    Only authoritative owner HP updates establish healing; this codec mutates
    no world state. All failures and unrelated valid 99 tails remain opaque.
    """
    validated_profile(current_profile)
    parsed = skill_alarm(packet)
    if (parsed['caster_kind'] == 3 and parsed['target_kind'] == 4
            and parsed['skill'] == 5 and parsed['raw_result'] == 1):
        parsed['damage'] = struct.unpack_from('<H', packet, 6)[0]
    return parsed
