"""Fixed skill13 codecs; no transport, HP mutation or ownership attribution.

Only total1/monster row1 exposes actual applied damage (not net HP loss).
Monster row14 exposes zero only; unsupported values are absent from public diagnostics.
"""
import struct


def area_damage_request(monster_id: int) -> bytes:
    """Fixed character13 -> monster; normalize its ignored identity tail."""
    if type(monster_id) is not int or not 0 <= monster_id <= 1023:
        raise ValueError('Invalid area-damage monster ID')
    return struct.pack('<BBBBH', 0x98, 3, 13, 4, monster_id) + b'\0' * 5


def area_damage_result(body: bytes) -> dict:
    """Decode exact 12+6*N; retain ordered results with supported values only.

    Unknown results and duplicate identities remain diagnostic rows. They do
    not become successful casts merely because the packet is well formed.
    """
    if not isinstance(body, (bytes, bytearray)) or len(body) < 12:
        raise ValueError('Invalid area-damage reply type or length')
    packet = bytes(body)
    if packet[0] != 0x95:
        raise ValueError('Invalid area-damage reply opcode')
    source, target_kind, target_id, result, skill, level, count = struct.unpack_from(
        '<HBHBHBH', packet, 1)
    if len(packet) != 12 + 6 * count:
        raise ValueError('Invalid area-damage reply type or length')
    source_kind = source >> 13
    if source_kind > 4 or target_kind > 4:
        raise ValueError('Invalid area-damage reply kind')
    if skill != 13 or level not in (1, 2):
        raise ValueError('Invalid area-damage reply skill or level')
    results = []
    for offset in range(12, len(packet), 6):
        raw_result, packed, value = struct.unpack_from('<BHH', packet, offset)
        kind = packed >> 13
        if kind > 4:
            raise ValueError('Invalid area-damage reply kind')
        if raw_result != packet[offset + 5]:
            raise ValueError('Invalid area-damage repeated result')
        supported = result == 1 and ((kind == 4 and raw_result == 1)
                                     or (kind == 4 and raw_result == 14 and value == 0))
        results.append({'kind': kind, 'id': packed & 8191,
                        'raw_result': raw_result, 'value': value if supported else None})
    return {'source_kind': source_kind, 'source_id': source & 8191,
            'target_kind': target_kind, 'target_id': target_id,
            'raw_result': result, 'skill': skill, 'level': level,
            'results': results}


def area_damage_capture(body):
    """Return the existing capture shape, or None without dumping bad input."""
    try:
        parsed = area_damage_result(body)
    except ValueError:
        return None
    safe = bytearray(body)
    redactions = []
    for index, row in enumerate(parsed['results']):
        if row['value'] is not None:
            continue
        offset = 15 + 6 * index
        safe[offset:offset + 2] = b'\0\0'
        redactions.append({'offset': offset, 'length': 2,
                           'reason': 'unsupported_area_damage_value'})
    return {'data': safe.hex(), 'redactions': redactions}
