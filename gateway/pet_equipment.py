"""Pure 1707 pet equipment codecs; no transport, permission or projection.

T1120 archive: client 00481672 sends 4F; server 080dc3a0/080a73d0
consumes pocket/equipment/bag and emits 4E. Client 00402b80/00402c40/
00402d40 receives 4E/4C/4B. Server 08093d10 emits 3D; 08092c90 emits
pocket BC actor=10+slot, fourteen u16 stats and u8 synergy.

Wire parsing does not establish identity, ordering, empty-slot eligibility,
item requirements or success. No transport, state mutation or 67 rewriting.
"""
import struct


def _slot(value, maximum, name):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f'Invalid pet equipment {name}')


def _body(body, lengths):
    if not isinstance(body, (bytes, bytearray)) or not body:
        raise ValueError('Invalid pet equipment body type or length')
    body = bytes(body)  # No returned value retains a mutable input buffer.
    if len(body) != lengths.get(body[0]):
        raise ValueError('Invalid pet equipment opcode or length')
    return body


def equip_request(pocket_slot, equipment_slot, bag_slot):
    """Encode 4F and three u8 slots, without authorizing a business action."""
    _slot(pocket_slot, 19, 'pocket slot')
    _slot(equipment_slot, 2, 'equipment slot')
    _slot(bag_slot, 79, 'bag slot')
    return bytes((0x4f, pocket_slot, equipment_slot, bag_slot))


def unequip_request(pocket_slot, equipment_slot):
    """Encode only 4D and two u8 slots; the server chooses the first free bag."""
    _slot(pocket_slot, 19, 'pocket slot')
    _slot(equipment_slot, 2, 'equipment slot')
    return bytes((0x4d, pocket_slot, equipment_slot))


def parse_pet_equipment(body):
    """Parse exact 4E/4B/4C/3D bodies into independent numeric wire facts.

    Preserve every kind/code/reason and item, including unknown/zero values.
    These do not classify success. 4E always addresses a pocket; 4C/3D
    explicitly carry storage 0 (active) or 1 (pocket).
    """
    body = _body(body, {0x4e: 9, 0x4b: 3, 0x4c: 5, 0x3d: 8})
    opcode = body[0]
    if opcode == 0x4b:
        return {'opcode': opcode, 'kind': body[1], 'code': body[2]}
    if opcode == 0x4e:
        pocket, equipment = body[1:3]
        _slot(pocket, 19, 'pocket slot')
        _slot(equipment, 2, 'equipment slot')
        item, duration = struct.unpack_from('<HI', body, 3)
        return {'opcode': opcode, 'pocket_slot': pocket,
                'equipment_slot': equipment, 'item': item, 'duration': duration}
    storage, slot, equipment = body[1:4]
    _slot(storage, 1, 'storage')
    _slot(slot, 2 if storage == 0 else 19, 'slot')
    _slot(equipment, 2, 'equipment slot')
    result = {'opcode': opcode, 'storage': storage, 'slot': slot,
              'equipment_slot': equipment}
    if opcode == 0x4c:
        result['reason'] = body[4]
    else:
        result['duration'] = struct.unpack_from('<I', body, 4)[0]
    return result


def parse_pocket_pet_stats(body):
    """Parse only 31-byte BC actors 10..29; reject hero/active layouts."""
    body = _body(body, {0xbc: 31})
    actor = body[1]
    if not 10 <= actor <= 29:
        raise ValueError('Invalid pocket pet stats actor')
    return {'opcode': 0xbc, 'pocket_slot': actor - 10,
            'stats': list(struct.unpack_from('<14H', body, 2)),
            'synergy': body[30]}
