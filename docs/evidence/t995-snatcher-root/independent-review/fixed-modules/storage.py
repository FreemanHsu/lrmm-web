"""Strict transport-free F7/F8 codecs. See T459–T462; no intent correlation.

Catalog items are summaries; 05/01 and 05/08 carry full item records.
Pet records remain opaque storage bytes, not pocket/active pet entries.
"""
import struct
from entry import Reader
from gameplay import item_record


def _integer(value, maximum, field, minimum=0):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError('Invalid storage ' + field)
    return value


def storage_list_request(npc):
    return bytes((0xf7, _integer(npc, 63, 'NPC index'), 8))


def storage_quote_request(npc):
    return bytes((0xf7, _integer(npc, 63, 'NPC index'), 1, 0))


def storage_purchase_request(npc):
    """Caller owns explicit purchase confirmation and all economic guards."""
    return bytes((0xf7, _integer(npc, 63, 'NPC index'), 1, 1))


def storage_item_request(npc, action, slot, count):
    """1 deposits pocket source; 2 withdraws; 3 reads storage detail.

    Destination is server-selected. Detail also requires nonzero count.
    Bounds do not establish ownership, capacity or permission.
    """
    npc = _integer(npc, 63, 'NPC index')
    action = _integer(action, 3, 'item action', 1)
    slot = _integer(slot, 79 if action == 1 else 59, 'item source slot')
    count = _integer(count, 65535, 'item count', 1)
    return struct.pack('<BBBBBH', 0xf7, npc, 4, action, slot, count)


def storage_pet_request(npc, action, slot):
    """1 deposits a pocket pet; 2 withdraws; 3 reads storage detail.

    Slots are source addresses, independent of purchased capacity. The server
    selects the destination; ownership and eligibility belong to the caller.
    """
    npc = _integer(npc, 63, 'NPC index')
    action = _integer(action, 3, 'pet action', 1)
    slot = _integer(slot, 19 if action == 1 else 59, 'pet source slot')
    return bytes((0xf7, npc, 6, action, slot))


def storage_gold_request(npc, action, amount):
    """1 deposits carried gold; 2 withdraws stored gold (T509).

    Amount validity does not establish source funds or destination capacity.
    Those checks belong to the authoritative server, including its refusals.
    """
    return struct.pack('<BBBBI', 0xf7, _integer(npc, 63, 'NPC index'), 10,
                       _integer(action, 2, 'gold action', 1),
                       _integer(amount, 4200000000, 'gold amount', 1))


def _slot(r):
    return _integer(r.u8(), 59, 'physical slot')


def _capacity(r):
    return _integer(r.u8(), 60, 'capacity')


def _name(r):
    # Store_List sends H+0x10 via AddString; sex starts at H+0x29.
    # Conservative NUL scan: 25 source bytes, including the terminator.
    end = r.data.find(b'\0', r.pos, min(len(r.data), r.pos + 25))
    if end < 0:
        raise ValueError('Unterminated storage pet name')
    raw = r.take(end - r.pos + 1)[:-1]
    try:
        name = raw.decode('gb18030', errors='strict')
    except UnicodeDecodeError:
        return {'name': None, 'name_hex': raw.hex(), 'name_text_valid': False}
    return {'name': name, 'name_hex': raw.hex(), 'name_text_valid': True}


def _nonempty_item(item):
    # Occupied records must not be mistaken for a clear-slot notification.
    _integer(item['item'], 65535, 'item ID', 1)
    _integer(item['count'], 65535, 'item count', 1)
    return item


def _catalog(r):
    unowned = _integer(r.u8(), 1, 'unowned flag')
    pet_capacity, pet_count = _capacity(r), _integer(r.u8(), 60, 'pet count')
    pets = {}
    for _ in range(pet_count):
        slot = _slot(r)
        if str(slot) in pets:
            raise ValueError('Duplicate storage pet slot')
        pets[str(slot)] = {'slot': slot, 'resource': r.u16(), **_name(r),
                           'level': r.u16(), 'sex': r.u8(), 'raw52': r.u8(),
                           'raw53': r.u8(), 'raw54': r.u16(), 'variant': r.u8()}
    item_capacity, item_count = _capacity(r), _integer(r.u8(), 60, 'item count')
    items = {}
    for _ in range(item_count):
        slot = _slot(r)
        if str(slot) in items:
            raise ValueError('Duplicate storage item slot')
        items[str(slot)] = _nonempty_item({'slot': slot, 'item': r.u16(), 'count': r.u16()})
    # Sender scans all physical slots, not just slots below capacity.
    return {'kind': 'list', 'unowned': unowned, 'pet_capacity': pet_capacity,
            'pets': pets, 'item_capacity': item_capacity, 'items': items,
            'stored_gold': r.u32()}


def _record_event(r, action):
    mode = r.u8()
    domain = 'item' if action == 5 else 'pet'
    result = {'mode': mode}
    if mode in (1, 8):
        slot = _slot(r)
        result.update(kind=domain + ('_update' if mode == 1 else '_detail'), slot=slot)
        if action == 5:
            result['item'] = _nonempty_item({'slot': slot, **item_record(r)})
        else:
            result['record_hex'] = r.take(120).hex()
    elif mode == 0 or (action == 5 and mode == 7):
        result.update(kind=domain + '_remove', slot=_slot(r))
    elif mode in ((2, 3, 4, 5, 9, 10, 11) if action == 5 else (2, 3, 4, 5, 6)):
        # Gold also uses 05/2,3,4,9. Only the session can attribute it.
        result.update(kind=domain + '_refusal', raw_result=mode)
    else:
        raise ValueError('Unknown storage record mode')
    return result


def storage_event(body):
    """Parse exactly one F8 body. Unknown shapes raise ValueError.

    Raw result codes do not narrow the cause of refusal. Purchase capacities
    are pre-upgrade values. No NPC/request ID exists; caller owns correlation.
    """
    if not isinstance(body, (bytes, bytearray)):
        raise ValueError('Invalid storage body type')
    r = Reader(bytes(body))
    if r.u8() != 0xf8:
        raise ValueError('Not a storage event')
    action = r.u8()
    if action == 9:
        result = _catalog(r)
    elif action == 2:
        result = {'kind': 'quote', 'current_state': _integer(r.u8(), 5, 'current state'),
                  'price': r.u32()}
    elif action == 3:
        mode = _integer(r.u8(), 3, 'purchase result', 1)
        result = {'kind': 'purchase', 'mode': mode, 'raw_result': mode}
        if mode == 1:
            result.update(pet_capacity=_capacity(r), item_capacity=_capacity(r))
    elif action in (5, 7):
        result = _record_event(r, action)
    elif action == 11:
        result = {'kind': 'gold_update',
                  'mode': _integer(r.u8(), 1, 'gold result', 1),
                  'stored_gold': r.u32()}
    elif action == 12:
        result = {'kind': 'closed'}
    else:
        raise ValueError('Unknown storage action')
    r.finish()
    return {'action': action, **result}
