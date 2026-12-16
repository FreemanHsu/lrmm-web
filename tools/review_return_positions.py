"""Read-only comparison for active pets across separate entries in the 006 return test."""
from copy import deepcopy
from hashlib import sha256

from review_client_saves import check, persistent


def active_record(pet, slot):
    origin = pet['origin']
    raw = bytes.fromhex(pet['record_hex'])
    check(len(raw) == 120 and raw[:2] == bytes((0,slot)), 'active record address')
    check(origin == dict(storage=0,slot=slot,record_hex=raw.hex(),raw_hash=sha256(raw).hexdigest())
          and pet['raw_hash'] == origin['raw_hash'] and pet['record_hex'] == origin['record_hex']
          and pet['storage'] == 0 and pet['slot'] == slot
          and int.from_bytes(raw[2:4],'little') == pet['resource'], 'active record origin')
    return raw


def difference(before, after, *, returned=False):
    """A detached comparison only. T373 applies to bytes 96..99 across entries."""
    old = deepcopy(persistent(before))
    current = deepcopy(persistent(after))
    changed = {}
    for slot in range(3):
        key = f'0:{slot}'
        if key not in old['pets']:
            continue
        p, q = old['pets'][key], current['pets'][key]
        a, b = active_record(p,slot), active_record(q,slot)
        if a == b:
            continue
        check(after['epoch'] > before['epoch'],
              'same entry record changed')
        changed[slot] = [i for i in range(120) if a[i] != b[i]]
        check(set(changed[slot]) <= {96,97,98,99}, 'active pet outside T373')
        for field in ('origin','raw_hash','record_hex'):
            p.pop(field)
            q.pop(field)
    if returned:
        check(old['map']=='006' and current['map']=='057', 'return maps')
        old['map']='057'
        old['player']['cell']=current['player']['cell']
        old['inventory']['pocket']['1']['count']-=1
    check(old == current, 'unexpected asset differences')
    return changed
