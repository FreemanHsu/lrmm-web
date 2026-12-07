"""T320 offline original collision primitives and 54 reaction evidence.

No game/session/packet transport. Cell layout is three (switch,primary,secondary)
triples. This is a bounded synthetic mechanism model, not entity tracking or a
production flags adapter. In particular it must not authorize sending 54 00.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

FIXTURE = Path(__file__).resolve().parents[1] / 'tests/fixtures/region-collision-1707/evidence.json'
FIXTURE_SHA256 = 'c82a6b53d81e8a8c75cb28573ef26245779007d581f0041f2b28ca42b4856558'
EMPTY = (0,) * 9


def sha(data):
    return hashlib.sha256(data).hexdigest()


def _uint(value, maximum=255):
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError('Expected bounded unsigned integer')
    return value


def _cell(cell):
    if len(cell) != 9:
        raise ValueError('Expected three native channel triples')
    return [_uint(x) for x in cell]


def primary(cell, mask, enable):
    """Shared counters for static flags, NPC placement and EE operation2.

    No per-source ownership: a disable can consume a previous NPC/static count.
    """
    result = _cell(cell)
    _uint(mask)
    if type(enable) is not bool:
        raise ValueError('Expected bool')
    for channel in range(3):
        if mask & (1 << channel):
            i = channel * 3 + 1
            result[i] = (result[i] + 1) & 255 if enable else max(0, result[i] - 1)
    return tuple(result)


def set_collision(cell, channel, value):
    result = _cell(cell)
    result[_uint(channel, 2) * 3] = _uint(value)
    return tuple(result)


def occupancy(cell, channel, entering):
    """44e6f0/44e720: gate by selected switch; uint8 add, saturating subtract."""
    result = _cell(cell)
    i = _uint(channel, 2) * 3
    if type(entering) is not bool:
        raise ValueError('Expected bool')
    if result[i]:
        result[i+2] = ((result[i+2]+1) & 255 if entering else max(0, result[i+2]-1))
    return tuple(result)


def blocked(cell, channel=0):
    result = _cell(cell)
    i = _uint(channel, 2)*3
    return result[i+1] | result[i+2]


def npc_cells(x, y):
    """Original client 41e5d0 clips at 0/255 and uses int loop indices.

    This is its fixed 256 grid, not an invented clip to arbitrary map sizes.
    Server Create's byte-loop hazard at an upper bound of 255 is not emulated.
    """
    _uint(x); _uint(y)
    return tuple((nx, ny) for nx in range(max(0, x-1), min(255, x+1)+1)
                 for ny in range(max(0, y-1), min(255, y+1)+1))


def npc_place(cells, x, y):
    """One invocation, not one unique center. Repeating invokes counters again."""
    result = {tuple(k): tuple(_cell(v)) for k, v in cells.items()}
    for key in result:
        if len(key) != 2:
            raise ValueError('Invalid coordinate')
        _uint(key[0]); _uint(key[1])
    for key in npc_cells(x, y):
        result[key] = primary(result.get(key, EMPTY), 7, True)
    return result


def ee_reaction(mode, owner_cell):
    """After all EE records: local body construction, never a send operation."""
    _uint(mode)
    value = blocked(owner_cell)
    return dict(constructed_body_hex='5400' if mode in (0, 1) and value else None,
                enqueued=False)


def warp_selection(mode, revive_zone, current_zone, owner_guild, hero_guild,
                   participant_side, arrival_layers):
    """Pure 80e1da0 selector with explicit synthetic configuration inputs.

    Not validation for a live request, nor a guarantee MoveClient_ToZone succeeds.
    Layers are a pair of u16; the call site truncates the selected value to u8.
    """
    _uint(mode)
    for value in (revive_zone, current_zone, owner_guild, hero_guild):
        _uint(value, 65535)
    if participant_side is not None:
        _uint(participant_side)
    target = revive_zone if mode == 0 else current_zone if mode == 1 else 0
    if target > 255:
        return dict(result='silent_return', target=target)
    side = 0 if owner_guild == hero_guild else 1 if participant_side is None else participant_side
    layers = arrival_layers.get(target)
    if side > 1 or layers is None:
        return dict(result='disconnect_packet', body_hex='070700', target=target, side=side)
    if len(layers) != 2:
        raise ValueError('Expected two arrival layers')
    for layer in layers:
        _uint(layer, 65535)
    return dict(result='move_zone_call', target=target, side=side, layer=layers[side] & 255,
                explicit_coordinates=False)


def evidence(client=None, server=None, client_asm=None, server_asm=None):
    raw = FIXTURE.read_bytes()
    if sha(raw) != FIXTURE_SHA256:
        raise ValueError('Unreviewed fixture')
    f = json.loads(raw)
    reused = f['reused_npc']
    old_path = FIXTURE.parents[2].parent / reused['path']
    if sha(old_path.read_bytes()) != reused['sha256']:
        raise ValueError('Upstream NPC evidence changed')
    from research_npc_approach import BUNDLE
    windows = list(f['windows']) + list(f['constants'])
    for ref in reused['segments']:
        matches = [w for w in BUNDLE['segments'] if w['source'] == ref['source'] and w['label'] == ref['label']]
        if len(matches) != 1 or matches[0]['sha256'] != ref['sha256'] or matches[0]['address'] != ref['address']:
            raise ValueError('Upstream segment changed')
        w = matches[0]
        windows.append(dict(source=w['source'],start=w['address'],end=w['address']+len(bytes.fromhex(w['hex'])),hex=w['hex'],sha256=w['sha256']))
    for w in windows:
        b = bytes.fromhex(w['hex'])
        if len(b) != w['end']-w['start'] or sha(b) != w['sha256']:
            raise ValueError('Corrupt window')
    for source, path in dict(client=client,server=server).items():
        if path is None:
            continue
        from research_inventory import virtual_read
        b = Path(path).read_bytes()
        if sha(b) != f['sources'][source]['sha256']:
            raise ValueError('Unreviewed binary')
        for w in windows:
            if w['source'] == source and virtual_read(b,w['start'],w['end']-w['start']).hex() != w['hex']:
                raise ValueError('Binary window differs')
    for source, path in dict(client=client_asm,server=server_asm).items():
        if path is None:
            continue
        b = Path(path).read_bytes()
        if sha(b) != f['sources'][source+'_asm']['sha256']:
            raise ValueError('Unreviewed assembly')
        indexed = []
        for line in b.decode().splitlines():
            match = re.match(r'^([0-9a-f]{8}) ',line) if source == 'client' else re.match(r'^ ([0-9a-f]+):',line)
            if match:
                indexed.append((int(match[1],16),line))
        for w in f['windows']:
            if w['source'] == source and [line for a,line in indexed if w['start'] <= a < w['end']] != w['disassembly']:
                raise ValueError('Assembly window differs')
    def read(source, address, size):
        matches=[w for w in windows if w['source']==source and w['start']<=address and address+size<=w['end']]
        if not matches:
            raise ValueError('Missing evidence address')
        result=[bytes.fromhex(w['hex'])[address-w['start']:address-w['start']+size] for w in matches]
        if any(b != result[0] for b in result):
            raise ValueError('Disagreeing overlapping evidence')
        return result[0]
    for source,address,target in [('client',0x405c80,0x451530),('client',0x405c93,0x4515c0),('client',0x405c9e,0x4515c0),('client',0x405caf,0x451910),('client',0x40de6e,0x4141e0),('client',0x41434f,0x414180),('client',0x4141cd,0x451cb0),('server',0x8088732,0x80e1da0),('server',0x80e1f0f,0x80d4060)]:
        b=read(source,address,5)
        if b[0]!=0xe8 or address+5+struct.unpack('<i',b[1:])[0]!=target:
            raise ValueError('Call edge differs')
    if read('client',0x405ca3,17).hex()!='8d4c240cc684240016000000e85cbc0400':
        raise ValueError('EE construction/clear edge changed')
    if struct.unpack('<I',read('server',0x812ce2c,4))[0]!=0x8088725:
        raise ValueError('54 dispatch changed')
    target=f['constants'][2]
    if struct.unpack('<I',bytes.fromhex(target['hex']))[0]!=0x4149de:
        raise ValueError('6E dispatch changed')
    return dict(scope=f['scope'],fixture_sha256=sha(raw),new_windows=len(f['windows']),
                new_window_bytes=sum(w['end']-w['start'] for w in f['windows']),reused_windows=len(reused['segments']),
                ee_constructs_but_does_not_enqueue='5400',actual_6e_send='5401',
                npc_and_region_share_primary=True,
                originals_checked={k:v is not None for k,v in dict(client=client,server=server,client_asm=client_asm,server_asm=server_asm).items()})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('client','server','client-asm','server-asm'):
        parser.add_argument('--'+name,type=Path)
    print(json.dumps(evidence(**vars(parser.parse_args())),ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
