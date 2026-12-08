"""Fixed skill12 codecs; no transport, ownership permission or HP projection.

Never log the request: its last five bytes are private session identity.
Unlike skill11, validated skill12's value is an initialized nominal positive
amount, before saturation/maxHP clipping; it is not actual HP gained.
"""
import struct


def area_heal_request(owner_entity, kind, identity):
    """Current GameClient supplies uid4 + character slot1; center is own0..3."""
    if type(owner_entity) is not int or not 0 <= owner_entity <= 1023:
        raise ValueError('Invalid area-heal owner entity')
    if type(kind) is not int or not 0 <= kind <= 3:
        raise ValueError('Invalid area-heal center kind')
    if type(identity) is not bytes or len(identity) != 5:
        raise ValueError('Invalid area-heal identity type or length')
    return struct.pack('<BBBBH', 0x98, 3, 12, kind, owner_entity) + identity


def area_heal_result(body):
    """Decode exact 12+6*N 95/12/lv1..2; retain ordered diagnostic rows."""
    if not isinstance(body, (bytes, bytearray)) or len(body) < 12:
        raise ValueError('Invalid area-heal reply type or length')
    packet = bytes(body)
    if packet[0] != 0x95:
        raise ValueError('Invalid area-heal reply opcode')
    source, target_kind, target_id, result, skill, level, count = struct.unpack_from(
        '<HBHBHBH', packet, 1)
    if len(packet) != 12 + 6 * count:
        raise ValueError('Invalid area-heal reply type or length')
    source_kind = source >> 13
    if source_kind > 4 or target_kind > 4:
        raise ValueError('Invalid area-heal reply kind')
    if skill != 12 or level not in (1, 2):
        raise ValueError('Invalid area-heal reply skill or level')
    results = []
    for offset in range(12, len(packet), 6):
        raw_result, packed, value, repeated = struct.unpack_from('<BHHB', packet, offset)
        kind = packed >> 13
        if kind > 4:
            raise ValueError('Invalid area-heal reply kind')
        if raw_result != repeated:
            raise ValueError('Invalid area-heal repeated result')
        results.append(dict(kind=kind, id=packed & 8191,
                            raw_result=raw_result, value=value))
    return dict(source_kind=source_kind, source_id=source & 8191,
                target_kind=target_kind, target_id=target_id,
                raw_result=result, skill=skill, level=level, results=results)


def area_heal_capture(body):
    """Existing capture dict shape; only validated12 retains nominal values.

    Unknown skill, request/private identity and malformed data never dump.
    Skill11's separate capture policy remains unchanged.
    """
    try:
        parsed = area_heal_result(body)
    except ValueError:
        return None
    safe = bytearray(body); redactions = []
    for i, row in enumerate(parsed['results']):
        if parsed['raw_result'] != 1 or row['raw_result'] != 1:
            offset = 15 + 6*i
            safe[offset:offset+2] = bytes(2)
            redactions.append(dict(offset=offset, length=2, reason='unverified_area_heal_result_value'))
    return {'data': safe.hex(), 'redactions': redactions}
