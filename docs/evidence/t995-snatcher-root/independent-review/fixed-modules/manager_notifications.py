"""Bounded Manager notifications identified in the project1707 binary.

09 is the guild-mark list queued after the character list, not a creation
response. Keep a public summary while waiting for 03; no raw payload escapes.
The first field is MyInfo+1, loaded from GMS_NUM; it is a server number.
"""
import struct


def guild_mark_notice(body):
    if not isinstance(body, (bytes, bytearray)) or len(body) < 5 or body[0] != 9:
        raise ValueError('Invalid Manager guild-mark notification')
    gms_num, more, count = struct.unpack_from('<BBH', body, 1)
    if more not in (0, 1) or count > 600 or len(body) != 5 + 3 * count:
        raise ValueError('Invalid Manager guild-mark notification shape')
    return {'kind': 'guild_mark_list', 'gms_num': gms_num,
            'more': bool(more), 'entry_count': count}
