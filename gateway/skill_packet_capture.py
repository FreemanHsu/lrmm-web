"""Opt-in RX evidence, with uninitialized server bytes explicitly redacted.

Never accepts requests (notably private identity in 98). Malformed packets
are left to the normal protocol diagnostics, never copied into evidence.
"""
from skills import skill_list, skill_points
from skill_allocation import allocation_result
from skill_cast import skill_alarm
from skill_effects import skill_effects
from skill_learning import learned_skill


def skill_capture(body):
    if not isinstance(body, (bytes, bytearray)) or not body:
        return None
    op = body[0]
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
        elif op == 0x99:
            skill_alarm(body)
            ranges = [(6, 2)]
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
