"""Decode a single private clerk response without storing names or flags."""
import struct


def require(ok):
    if not ok:
        raise ValueError('公会仓库清单不完整。')


def contents(body):
    """Project only guild-visible slots, catalog IDs, base levels and counts."""
    require(type(body) is bytes and body[:3]==b'\xc8\x16\0' and 5<=len(body)<=1024)
    result = dict(pets=[], items=[])
    pets = body[3]
    require(pets<=20)
    cursor = 4
    slots = set()
    for _ in range(pets):
        require(cursor+3<len(body))
        slot, resource = struct.unpack_from('<BH',body,cursor)
        require(slot<20 and slot not in slots and resource)
        slots.add(slot)
        end = body.find(b'\0',cursor+3,cursor+3+13)
        require(end>=0 and end+6<len(body))
        # The manager's fixed name buffer is 13 bytes. Do not export aliases
        # or the three flag bytes following baselevel.
        level, = struct.unpack_from('<H',body,end+1)
        result['pets'].append(dict(slot=slot,resource=resource,level=level))
        cursor = end+6
    require(cursor<len(body))
    items = body[cursor]
    cursor+=1
    require(items<=20 and cursor+5*items==len(body))
    slots.clear()
    for slot,item,count in struct.iter_unpack('<BHH',body[cursor:]):
        require(slot<20 and slot not in slots and item and count)
        slots.add(slot)
        result['items'].append(dict(slot=slot,item=item,count=count))
    return result
