"""Fixed skill11/lv1 codecs from T773; no transport or entity attribution.

95 source/list identities use 13 bits. The center has a separate kind byte
and full u16 ID. Neither list membership nor result1 proves a new effect slot.
"""
import struct


def area_stun_request(monster_id: int) -> bytes:
    """Fixed character11 -> monster; normalize its ignored identity tail."""
    if type(monster_id) is not int or not 0 <= monster_id <= 1023:
        raise ValueError('Invalid area-stun monster ID')
    return struct.pack('<BBBBH', 0x98, 3, 11, 4, monster_id) + b'\0' * 5


def area_stun_result(body: bytes) -> dict:
    """Decode a complete 12+6*N packet; omit every opaque value field.

    Unknown result codes and duplicate identities remain ordered diagnostic
    records. The intent, not this structural decoder, decides their meaning.
    The repeated result byte must agree; it is not a second result or level.
    """
    if not isinstance(body, (bytes, bytearray)) or len(body) < 12:
        raise ValueError('Invalid area-stun reply type or length')
    packet = bytes(body)
    if packet[0] != 0x95:
        raise ValueError('Invalid area-stun reply opcode')
    source, target_kind, target_id, result, skill, level, count = struct.unpack_from(
        '<HBHBHBH', packet, 1)
    if len(packet) != 12 + 6 * count:
        raise ValueError('Invalid area-stun reply type or length')
    source_kind = source >> 13
    if source_kind > 4 or target_kind > 4:
        raise ValueError('Invalid area-stun reply kind')
    if skill != 11 or level != 1:
        raise ValueError('Invalid area-stun reply skill or level')
    results = []
    for offset in range(12, len(packet), 6):
        raw_result, packed = struct.unpack_from('<BH', packet, offset)
        kind = packed >> 13
        if kind > 4:
            raise ValueError('Invalid area-stun reply kind')
        if raw_result != packet[offset + 5]:
            raise ValueError('Invalid area-stun repeated result')
        results.append({'kind': kind, 'id': packed & 8191, 'raw_result': raw_result})
    return {'source_kind': source_kind, 'source_id': source & 8191,
            'target_kind': target_kind, 'target_id': target_id,
            'raw_result': result, 'skill': skill, 'level': level,
            'results': results}


def area_stun_capture(body):
    """Return the existing capture shape, or None without dumping bad input."""
    try:
        parsed = area_stun_result(body)
    except ValueError:
        return None
    safe = bytearray(body)
    redactions = []
    for index in range(len(parsed['results'])):
        offset = 15 + 6 * index
        safe[offset:offset + 2] = b'\0\0'
        redactions.append({'offset': offset, 'length': 2,
                           'reason': 'value_not_exposed_for_area_stun'})
    return {'data': safe.hex(), 'redactions': redactions}
