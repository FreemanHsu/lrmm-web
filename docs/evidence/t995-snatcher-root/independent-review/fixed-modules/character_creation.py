"""Pure read-only 1707 Manager creation response parsers.

T143: HC_Make_Hero_Data@08082c50 emits 03's 13-byte records. Only
the first 11 bytes are assigned; the remaining two must never be exposed
or interpreted as avatar options. A 05 result of zero does not establish
durable database creation. This module has no request encoder or transport.
"""
import struct


def parse_creation_templates(body: bytes) -> list[dict[str, int]]:
    """Parse a complete 03 response, retaining wire order and defined fields."""
    if not isinstance(body, (bytes, bytearray)) or len(body) < 2:
        raise ValueError('Invalid creation templates type or length')
    body = bytes(body)
    if body[0] != 0x03:
        raise ValueError('Invalid creation templates opcode')
    count = body[1]
    if count > 16 or len(body) != 2 + 13 * count:
        raise ValueError('Invalid creation templates count or length')
    records = []
    seen = set()
    for offset in range(2, len(body), 13):
        record = struct.unpack_from('<B5H', body, offset)
        character_type = record[0]
        if character_type > 15 or character_type in seen:
            raise ValueError('Invalid or duplicate creation template type')
        seen.add(character_type)
        records.append(record)
    return [dict(zip(('type', 'str', 'dex', 'aim', 'luck', 'points'), record))
            for record in records]


def parse_creation_result(body: bytes) -> dict[str, int | str]:
    """Parse a known 05 result; zero remains created_unverified, not saved."""
    if not isinstance(body, (bytes, bytearray)) or len(body) != 2:
        raise ValueError('Invalid creation result type or length')
    body = bytes(body)
    if body[0] != 0x05:
        raise ValueError('Invalid creation result opcode')
    result = body[1]
    if result not in (0, 1, 2):
        raise ValueError('Unknown creation result')
    return {'result': result, 'outcome': (
        'created_unverified', 'name_taken', 'slot_occupied')[result]}
