"""1707 owner-pet B6/B8 only; T619 original server/client evidence.

B8's two bytes after level are an uninitialized server header field, not pet
free points. Preserve them in the notice only. Never infer experience or heal.
"""
import struct


def parse_pet_growth(body):
    if not isinstance(body, (bytes, bytearray)) or len(body) < 2:
        raise ValueError('Invalid pet growth packet')
    opcode, slot = body[:2]
    if slot > 2 or opcode not in (0xb6, 0xb8) or len(body) != (10 if opcode == 0xb6 else 50):
        raise ValueError('Invalid pet growth actor or length')
    event = dict(opcode=opcode, active_slot=slot)
    if opcode == 0xb6:
        event.update(kind='experience', experience=int.from_bytes(body[2:10], 'little'))
    else:
        event.update(kind='level', level=int.from_bytes(body[2:4], 'little'),
                     reserved_hex=bytes(body[4:6]).hex(),
                     base_experience=int.from_bytes(body[6:14], 'little'),
                     next_experience=int.from_bytes(body[14:22], 'little'),
                     stats=struct.unpack_from('<14H', body, 22))
    return event
