"""Opt-in RX evidence, with uninitialized server bytes explicitly redacted.

Never accepts requests (notably private identity in 98). Malformed packets
are left to the normal protocol diagnostics, never copied into evidence.
"""
from area_skill import area_stun_capture
from area_heal_codec import area_heal_capture
from area_damage_codec import area_damage_capture
from skills import skill_list, skill_points
from skill_allocation import allocation_result
from skill_cast import skill_alarm, skill_broadcast
from skill_effects import skill_effects
from skill_learning import learned_skill


def skill_capture(body, *, fireball_level=None, snatcher_level=None):
    """fireball_level is a trusted current pending-context hint, never HTTP.

    Only verified8/lv1..5 character-to-monster success has a proven damage tail.
    Explicit current snatcher_level similarly admits only owner5/monster success
    nominal damage. Default, rejection/unknown paths retain redaction.
    """
    if not isinstance(body, (bytes, bytearray)) or not body:
        return None
    op = body[0]
    if op == 0x95:
        return area_stun_capture(body) or area_heal_capture(body) or area_damage_capture(body)
    ranges = []
    try:
        if op == 0x45:
            skill_effects(body)
        elif op == 0x46:
            skill_points(body)
        elif op == 0x47:
            allocation_result(body)
            if body[1] == 0:
                ranges = [(7 + 8 * i, 4) for i in range(body[2])]
        elif op == 0x49:
            learned_skill(body)
            ranges = [(5, 4)]
        elif op == 0x4a:
            skill_list(body)
            ranges = [(6 + 8 * i, 4) for i in range(body[1])]
        elif op == 0x9a:
            skill_broadcast(body)
            ranges = [(8, 2)]
        elif op == 0x99:
            alarm = skill_alarm(body)
            known_damage = (type(fireball_level) is int and 1 <= fireball_level <= 5
                and alarm['caster_kind'] == 3 and alarm['target_kind'] == 4
                and alarm['skill'] == 8 and alarm['raw_result'] == 1)
            known_snatcher = (type(snatcher_level) is int and 1 <= snatcher_level <= 7
                and alarm['caster_kind'] == 3 and alarm['target_kind'] == 4
                and alarm['skill'] == 5 and alarm['raw_result'] == 1)
            ranges = [] if known_damage or known_snatcher else [(6, 2)]
        else:
            return None
    except ValueError:
        return None
    safe = bytearray(body)
    for start, count in ranges:
        safe[start:start + count] = bytes(count)
    return dict(data=safe.hex(), redactions=[dict(offset=start, length=count,
                reason='server_bytes_without_initialization_guarantee')
                for start, count in ranges])
