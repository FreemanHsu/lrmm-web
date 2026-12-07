"""Pure ordinary-shop codecs; no transport, price calculation or purchase policy.

T066 (docs/research/basic-shop.md): 9B/9C select the current map NPC's
mode-zero catalog; 9D names its row position, not an item resource ID.
BE is an absolute unsigned balance and carries no transaction identity.
"""
import struct


def _integer(value: int, maximum: int, field: str) -> int:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f'Invalid shop {field}')
    return value


def shop_catalog_request(npc: int) -> bytes:
    """Encode 9B for ordinary buying (mode 0), without granting permission."""
    return bytes((0x9b, _integer(npc, 63, 'NPC index'), 0))


def buy_request(npc: int, tax_ratio: int, catalog_slot: int, quantity: int) -> bytes:
    """Encode one 9D row; the caller validates fresh catalog and purchase policy."""
    npc = _integer(npc, 63, 'NPC index')
    tax_ratio = _integer(tax_ratio, 255, 'tax ratio')
    catalog_slot = _integer(catalog_slot, 99, 'catalog slot')
    quantity = _integer(quantity, 65535, 'quantity')
    if quantity == 0:
        raise ValueError('Invalid shop quantity')
    return struct.pack('<BBBBBH', 0x9d, npc, tax_ratio, 1, catalog_slot, quantity)


def buy_one_request(npc: int, tax_ratio: int, catalog_slot: int) -> bytes:
    """Compatibility wrapper for one row with quantity one; no purchase grant."""
    return buy_request(npc, tax_ratio, catalog_slot, 1)


def shop_catalog(payload: bytes) -> dict:
    """Parse a complete mode-zero 9C; retain raw fields without pricing them.

    Slots are zero-based wire order. Unknown kinds, duplicate resources and
    zero prices remain data for caller policy, not permission or currency.
    """
    if not isinstance(payload, (bytes, bytearray)) or not 5 <= len(payload) <= 905:
        raise ValueError('Invalid shop catalog type or length')
    payload = bytes(payload)
    if payload[0] != 0x9c:
        raise ValueError('Invalid shop catalog opcode')
    npc, mode, tax_ratio, count = payload[1:5]
    _integer(npc, 63, 'NPC index')
    if mode != 0:
        raise ValueError('Invalid shop catalog mode')
    if count > 100 or len(payload) != 5 + 9 * count:
        raise ValueError('Invalid shop catalog count or length')
    items = []
    for slot in range(count):
        kind, resource, base_price = struct.unpack_from('<BII', payload, 5 + 9 * slot)
        items.append({'slot': slot, 'kind': kind, 'resource': resource,
                      'base_price': base_price})
    return {'npc': npc, 'mode': mode, 'tax_ratio': tax_ratio, 'items': items}


def gold_update(payload: bytes) -> int:
    """Parse an exact five-byte BE absolute balance, not a delta or ACK."""
    if not isinstance(payload, (bytes, bytearray)) or len(payload) != 5:
        raise ValueError('Invalid gold update type or length')
    payload = bytes(payload)
    if payload[0] != 0xbe:
        raise ValueError('Invalid gold update opcode')
    return struct.unpack_from('<I', payload, 1)[0]
