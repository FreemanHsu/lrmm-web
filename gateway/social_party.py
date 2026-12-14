"""Original 1707 party wire messages. Private keys never belong in public views."""
import struct


PARTY_CAPACITY = 4


def _identity(data):
    if type(data) is not bytes or len(data) != 5:
        raise ValueError('Missing actor identity')
    uid, slot = struct.unpack('<IB', data)
    if not uid or slot > 2:
        raise ValueError('Invalid actor identity')
    return uid, slot


def owner_identity(zone):
    return _identity(getattr(zone, 'envelope', None))


def private_actor(body, entity):
    """Only for an already parsed 6A/B/C remote hero, after generation assignment."""
    if (type(body) is not bytes or len(body) < 15 or body[0] not in (0x6a, 0x6b, 0x6c)
            or type(entity) is not dict or entity.get('kind') != 3
            or type(entity.get('entry_generation')) is not int or entity['entry_generation'] < 1):
        raise ValueError('Missing remote hero')
    packed = int.from_bytes(body[1:3], 'little')
    moving = body[0] == 0x6c
    actor = (packed & 8191) if moving else ((packed >> 3) & 1023)
    offset = 16 if moving else 10
    if (packed >> 13 != 3 or entity.get('id') != actor or entity.get('key') != f'3:{actor}'
            or body[offset+5:].split(b'\0', 1)[0].decode('gb18030') != entity.get('name')):
        raise ValueError('Stale remote hero')
    return _identity(body[offset:offset+5])


def _name(raw):
    before, end, _ = raw.partition(b'\0')
    if not end or not 1 <= len(before) <= 12:
        raise ValueError('Invalid party name')
    name = before.decode('gb18030')
    if not name.isprintable() or name.encode('gb18030') != before:
        raise ValueError('Invalid party name')
    return name


def _member(row):
    # ZoneServer 80de4ca and 80de6be. Never decode padding or forward row bytes.
    index, role, entity, zone, uid, slot, level, x, y = struct.unpack_from('<BBH2xHIBxHBB', row)
    if index >= PARTY_CAPACITY or role not in (1, 2) or not uid or slot > 2:
        raise ValueError('Invalid party member')
    maximum, hp = struct.unpack_from('<H2xH', row, 32)
    return dict(index=index, leader=role == 2, entity_id=entity, map=f'{zone:03d}',
                identity=(uid, slot), level=level, cell=[x, y], name=_name(row[18:31]),
                max_hp=maximum, hp=hp)


def party_event(body):
    """Private decoder. C9/0A goes to ChatSession instead; never publish this result."""
    if type(body) is not bytes or len(body) < 2 or body[0] != 0xc9:
        raise ValueError('Invalid party packet')
    op, data = body[1], body[2:]
    if op == 1 and 8 <= len(data) <= 19 and data[-1] == 0 and b'\0' not in data[6:-1]:
        entity, uid = struct.unpack_from('<HI', data)
        return dict(op=op, entity_id=entity, uid=uid, name=_name(data[6:]))
    if op in (2, 3) and not data:
        return dict(op=op)
    if op == 9 and len(data) >= 4:
        _, number, count = struct.unpack_from('<BHB', data)
        if 2 <= count <= PARTY_CAPACITY and len(data) == 4 + count * 40:
            rows = [_member(data[i:i+40]) for i in range(4, len(data), 40)]
            return dict(op=op, number=number, count=count, rows=rows)
    if op == 4 and len(data) == 44:
        number, count, index = struct.unpack_from('<HBB', data)
        row = _member(data[4:])
        if row['index'] == index and not row['leader']:
            return dict(op=op, number=number, count=count, row=row)
    if op == 5 and len(data) == 6:
        count, index, uid = struct.unpack('<BBI', data)
        return dict(op=op, count=count, index=index, uid=uid)
    if op == 6 and len(data) == 5:
        index, uid = struct.unpack('<BI', data)
        return dict(op=op, index=index, uid=uid)
    if op == 7 and len(data) == 5:
        index, maximum, hp = struct.unpack('<BHH', data)
        return dict(op=op, index=index, update=dict(max_hp=maximum, hp=hp))
    if op == 8 and len(data) == 5:
        index, zone, x, y = struct.unpack('<BHBB', data)
        return dict(op=op, index=index, update=dict(map=f'{zone:03d}', cell=[x, y]))
    if op in (14, 17) and len(data) == 3:
        index, value = struct.unpack('<BH', data)
        update = dict(map=f'{value:03d}', cell=None) if op == 14 else dict(level=value)
        return dict(op=op, index=index, update=update)
    if op == 11 and len(data) == 1:
        return dict(op=op, code=data[0])
    raise ValueError('Unsupported or malformed party packet')


def party_request(action, uid, number=None, entity=None, other=None, index=None):
    """Private encoder for the five supported intents only."""
    def check(n, low, high):
        if type(n) is not int or not low <= n <= high:
            raise ValueError('Invalid party field')
    check(uid, 1, 0xffffffff)
    if action != 'leave':
        check(entity, 0, 0xffff)
        check(other, 1, 0xffffffff)
        if other == uid:
            raise ValueError('Invalid party peer')
    if action in ('accept', 'decline'):
        return struct.pack('<BBIBHI', 0xc9, 1, uid, int(action == 'accept'), entity, other)
    if action == 'invite' and number is None:
        # Original client clears its party number to 0. ZoneServer checks the
        # current group when already grouped and accepts solo invitations.
        number = 0
    check(number, 0, 1499)
    if action == 'invite':
        return struct.pack('<BBIHHI', 0xc9, 4, uid, number, entity, other)
    if action == 'leave':
        return struct.pack('<BBIH', 0xc9, 2, uid, number)
    if action == 'transfer':
        check(index, 0, PARTY_CAPACITY - 1)
        return struct.pack('<BBIHHIB', 0xc9, 6, uid, number, entity, other, index)
    raise ValueError('Unsupported party action')
