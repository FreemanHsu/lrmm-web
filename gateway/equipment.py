"""Pure 1707 equipment codecs; no transport, permission or state mutation.

See docs/research/equipment-basic.md (T035). Client 004819bd / 0048b8a9
and server 080e0380 / 080e0310 establish requests 88 / 89. Client
0040e470 / 0040e820 and server 080bcd72 / 080b313f establish 8A / 8B.

The wire accepts slots 0..14. Slot 0 has no evidenced usable meaning;
ordinary candidates are 1..10, while 11..14 have special paths. Encoding
any of these slots is not authorization to use it or a check of item rules.
Business refusals can be silent: there is no inferred failure ACK here.
"""
from entry import Reader
from gameplay import item_record


def _equipment_slot(slot: int) -> None:
    if type(slot) is not int or not 0 <= slot < 15:
        raise ValueError('Invalid equipment slot')


def equip_request(pocket_slot: int, equipment_slot: int) -> bytes:
    """Encode 88 + pocket u8 + equipment u8, without coercing input."""
    if type(pocket_slot) is not int or not 0 <= pocket_slot < 80:
        raise ValueError('Invalid inventory slot')
    _equipment_slot(equipment_slot)
    return bytes((0x88, pocket_slot, equipment_slot))


def unequip_request(equipment_slot: int) -> bytes:
    """Encode 89 + equipment u8; the server chooses the pocket destination."""
    _equipment_slot(equipment_slot)
    return bytes((0x89, equipment_slot))


def equipment_event(body: bytes) -> dict:
    """Parse an authoritative 8A replacement or 8B removal, not an ACK.

    actor is a bare u16, never packed kind/id. The caller must compare it
    with its own player identity before changing its inventory. item uses
    the same fields (including slot) as gameplay.inventory_entry; None
    means remove that equipment slot. appearance is an opaque u16.

    reason is None for 8A. For 8B preserve the entire u8: 0 occurs on
    ordinary removal; 2 can remove expired equipment without returning it
    to the pocket. Other values are unknown, not inferred refusals. Neither
    event alone confirms a requested operation or grants permission.
    """
    if not isinstance(body, (bytes, bytearray)) or not body:
        raise ValueError('Invalid equipment event type or length')
    opcode = body[0]
    expected_length = {0x8a: 18, 0x8b: 7}.get(opcode)
    if expected_length is None or len(body) != expected_length:
        raise ValueError('Invalid equipment event opcode or length')
    r = Reader(body)
    r.u8()
    actor = r.u16()
    if opcode == 0x8a:
        slot = r.u8()
        _equipment_slot(slot)
        item = {'slot': slot, **item_record(r)}
        appearance, reason = r.u16(), None
    else:
        appearance, slot = r.u16(), r.u8()
        _equipment_slot(slot)
        item, reason = None, r.u8()
    r.finish()
    return {'opcode': opcode, 'actor': actor, 'slot': slot, 'item': item,
            'appearance': appearance, 'reason': reason}
