"""T324 bounded NPC placement research. No transport, resources or I/O at import.

The synthetic receive adapter models normal kind5 records only, not native memory
allocation failure, corrupt resource tables, every entity kind or a live session.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

FIXTURE = Path(__file__).resolve().parents[1] / 'tests/fixtures/npc-placement-events-1707/evidence.json'
FIXTURE_SHA256 = 'a6531bd540a96185bb76d18529a5a0c0f1a6f6f3a43e4530fbd018d4e7d21c99'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def classify(body):
    """Strict synthetic NPC envelopes, not a full production protocol parser.

    6A/6B consume 14 common bytes and one NPC-specific byte after opcode.
    6C/6E/78 kind5 never look up the NPC container; decoded coordinates are ignored.
    """
    if not isinstance(body, bytes) or len(body) < 3:
        raise ValueError('Expected immutable NPC message bytes')
    op = body[0]
    sizes = {0x6a:16, 0x6b:16, 0x6c:21, 0x78:12, 0x6d:3, 0x6e:11}
    if op not in sizes or len(body) != sizes[op]:
        raise ValueError('Outside bounded synthetic message format')
    identity = int.from_bytes(body[1:3], 'little')
    if identity >> 13 != 5:
        raise ValueError('Only NPC kind5 is modeled')
    key = (identity >> 3) & 1023 if op in (0x6a, 0x6b, 0x6d) else identity & 8191
    if op in (0x6c, 0x6e, 0x78):
        return dict(opcode=op, key=key, action='ignored', placement=None)
    if op == 0x6d:
        return dict(opcode=op, key=key, action='remove', placement=None)
    cell = tuple(body[6:8])
    return dict(opcode=op, key=key, action='replace', cell=cell,
                resource=int.from_bytes(body[3:5], 'little') >> 5,
                placement=cell if op == 0x6a else None)


class SyntheticTrace:
    """Ordered once-per-RX demonstrator; caller explicitly creates each grid.

    Context is an opaque nonempty tuple supplied by the test, not inferred from
    a packet or coordinates. SSE snapshots have no receive/apply API here.
    """
    def __init__(self, context):
        if not isinstance(context, tuple) or not context:
            raise ValueError('Explicit context required')
        self.context = context
        self.last_rx = -1
        self.visible = {}
        self.cells = {}
        self.placements = []

    def receive(self, context, rx, body):
        if type(rx) is not int or rx < 0:
            raise ValueError('Expected nonnegative receive sequence')
        if context != self.context or rx <= self.last_rx:
            return False
        event = classify(body)  # validate before consuming sequence or mutating
        from research_region_collision_reaction import npc_place
        if event['placement'] is not None:
            self.cells = npc_place(self.cells, *event['placement'])
            self.placements.append((rx, event['key'], event['placement']))
        if event['action'] == 'replace':
            # Placement precedes removal/replacement of the old same-key object.
            self.visible[event['key']] = (event['resource'], event['cell'])
        elif event['action'] == 'remove':
            self.visible.pop(event['key'], None)
        self.last_rx = rx
        return True

    def snapshot(self):
        return dict(context=self.context, last_rx=self.last_rx,
                    visible=dict(self.visible), cells=dict(self.cells),
                    placements=tuple(self.placements), history_complete=False)


def evidence(client=None, client_asm=None):
    if (client is None) != (client_asm is None):
        raise ValueError('Supply both original client and assembly or neither')
    raw = FIXTURE.read_bytes()
    if sha(raw) != FIXTURE_SHA256:
        raise ValueError('Unreviewed fixture')
    f = json.loads(raw)
    windows = f['windows'] + f['constants']
    for w in windows:
        data = bytes.fromhex(w['hex'])
        if len(data) != w['end']-w['start'] or sha(data) != w['sha256']:
            raise ValueError('Invalid archived window')
    def read(address, size):
        values = [bytes.fromhex(w['hex'])[address-w['start']:address-w['start']+size]
                  for w in windows if w['start'] <= address and address+size <= w['end']]
        if not values or any(v != values[0] for v in values):
            raise ValueError('Missing or inconsistent evidence')
        return values[0]
    # Resolve every archived direct call/jump and conditional branch from bytes.
    edges = 0
    for w in f['windows']:
        for line in w['disassembly']:
            m = re.fullmatch(r'([0-9a-f]{8}) (call|j[a-z]+) 0x([0-9a-f]+)', line)
            if not m:
                continue
            address, target = int(m[1],16), int(m[3],16)
            first = read(address,1)[0]
            if first in (0xe8,0xe9):
                size, offset = 5, 1
            elif first == 0x0f and 0x80 <= read(address+1,1)[0] <= 0x8f:
                size, offset = 6, 2
            elif first == 0xeb or 0x70 <= first <= 0x7f:
                size, offset = 2, 1
            else:
                raise ValueError('Unsupported direct edge encoding')
            data = read(address,size)
            displacement = int.from_bytes(data[offset:], 'little', signed=True)
            if address+size+displacement != target:
                raise ValueError('Direct branch target differs')
            edges += 1
    slots = {0:0x41ee70, 4:0x450410, 0x20:0x41e4d0, 0x28:0x41ece0, 0x34:0x450510}
    for slot, target in slots.items():
        if struct.unpack('<I', read(0x51bc20+slot,4))[0] != target:
            raise ValueError('NPC virtual edge differs')
    if struct.unpack('<I', read(0x51c5d8,4))[0] != 0x41b140:
        raise ValueError('Base destructor virtual edge differs')
    dispatch = {0x6a:0x4149a2, 0x6b:0x4149b1, 0x6c:0x4149c0,
                0x6d:0x4149cf, 0x6e:0x4149de, 0x78:0x414a47}
    for op, target in dispatch.items():
        index = read(0x41508e+op-0x6a,1)[0]
        if struct.unpack('<I',read(0x414e3c+index*4,4))[0] != target:
            raise ValueError('Dispatch differs')
    references = [l for w in f['windows'] for l in w['disassembly']
                  if re.search(r'\b(?:call|jmp) 0x41e5d0$', l)]
    if references != ['00411de1 call 0x41e5d0'] or references != f['direct_placement_references']:
        raise ValueError('Placement references differ')
    if client is not None:
        from research_inventory import virtual_read
        original = Path(client).read_bytes()
        assembly = Path(client_asm).read_bytes()
        if sha(original) != f['sources']['client']['sha256'] or sha(assembly) != f['sources']['client_asm']['sha256']:
            raise ValueError('Unreviewed original sources')
        indexed = [(int(l[:8],16),l) for l in assembly.decode().splitlines()
                   if re.match(r'^[0-9a-f]{8} ',l)]
        for w in windows:
            if virtual_read(original,w['start'],w['end']-w['start']).hex() != w['hex']:
                raise ValueError('Original bytes differ')
        for w in f['windows']:
            if [l for a,l in indexed if w['start'] <= a < w['end']] != w['disassembly']:
                raise ValueError('Original assembly differs')
        if [l for _,l in indexed if re.search(r'\b(?:call|jmp) 0x41e5d0$',l)] != references:
            raise ValueError('Original direct references differ')
    return dict(scope=f['scope'], fixture_sha256=sha(raw), windows=len(f['windows']),
                window_bytes=sum(w['end']-w['start'] for w in f['windows']),
                constants=len(f['constants']), direct_edges_checked=edges,
                npc_virtual_edges_checked=len(slots), originals_checked=client is not None,
                normal_kind5_placement_calls={'6A':1,'6B':0,'6C':0,'78':0,'6D':0,'6E':0},
                ignored_npc_messages=['6C','6E','78'], same_key_6a_is_new_placement=True,
                native_runtime_executed=False, complete_world_history=False)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--client',type=Path)
    p.add_argument('--client-asm',type=Path)
    args = p.parse_args()
    print(json.dumps(evidence(args.client,args.client_asm),indent=2))
