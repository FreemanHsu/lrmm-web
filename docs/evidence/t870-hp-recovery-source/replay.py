"""T870 bounded offline evidence replay. No game imports, network, SQL or secrets.

Run from this checkout: python3 -B var/t870/replay.py > var/t870/replay.json
Current gateway source hashes must still match T867; do not silently relax pins.
"""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
from research_inventory import SERVER, SERVER_ASM, HASHES, virtual_read

sha = lambda b: hashlib.sha256(b).hexdigest()
archive = ROOT / 'docs/evidence/t867-area-heal-actual01'
report_bytes = (archive / 'report.json').read_bytes()
packet_bytes = (archive / 'packets.ndjson').read_bytes()
assert sha(report_bytes) == '56406f7dba84094464d3e967cdf29aff2b2bd3c12e78ef500c4fc908fa818545'
assert sha(packet_bytes) == 'c540f4cdcb6486705d5e81dcf831dfabe971ad5e2690b27ca64ca7bcd0591391'
report = json.loads(report_bytes)
assert report['raw_sha256'] == sha(packet_bytes)
t751_bytes = (ROOT / 'docs/evidence/t751-original-source/replay.json').read_bytes()
assert sha(t751_bytes) == '5e94285ef60c1a5701b07254c470fd211ffc947c590735204596722ef8b7119b'
t751 = json.loads(t751_bytes)
sources = {}
for name, lo, hi in [('gateway/standalone.py', 345, 412),
                     ('gateway/client.py', 451, 474),
                     ('tests/browser/live_owned_session.py', 235, 245)]:
    data = (ROOT / name).read_bytes()
    assert sha(data) == report['source_sha256'][name], name
    lines = data.decode().splitlines()
    spans = [(lo, hi)] + ([(1196, 1204)] if name.endswith('standalone.py') else [])
    sources[name] = dict(sha256=sha(data), excerpts=[
        dict(start=a, end=z, lines=lines[a-1:z-1]) for a,z in spans])

rows = [json.loads(line) for line in packet_bytes.splitlines()]
events = []
for number, row in enumerate(rows, 1):
    b = bytes.fromhex(row['data'])
    e = dict(line=number, epoch=row['epoch'], received_ms=row['received_ms'], hex=b.hex())
    if b[0] == 0x67 and b[1] == 0 and b[2] < 3:
        assert len(b) == 121
        e.update(kind='67', slot=b[2], resource=int.from_bytes(b[3:5], 'little'),
                 stats=list(struct.unpack_from('<14H', b, 63)))
    elif b[0] == 0xbc and b[1] < 3:
        assert len(b) == 31
        e.update(kind='BC', slot=b[1], stats=list(struct.unpack_from('<14H', b, 2)))
    elif b[0] == 0xbd:
        assert len(b) == 5
        e.update(kind='BD', slot=b[1], index=b[2], value=int.from_bytes(b[3:5], 'little'))
    elif b[0] == 0x95:
        e.update(kind='95')
    else:
        continue
    events.append(e)

snapshots = []
for step in report['steps']:
    state = step['state']; world = state.get('world')
    if not world:
        continue
    stats = {}
    for e in events:
        if e['epoch'] != state['epoch'] or e['received_ms'] > state['bridge_ms']:
            continue
        if e['kind'] in ('67', 'BC'):
            stats[e['slot']] = list(e['stats'])
        elif e['kind'] == 'BD' and e['slot'] in stats:
            stats[e['slot']][e['index']] = e['value']
    pets = []
    for p in world['pets'].values():
        if p['storage'] == 0:
            assert p['stats'] == stats[p['slot']], (step['step'], p['slot'])
            pets.append(dict(slot=p['slot'], resource=p['resource'], hp_mp_max=p['stats'][10:14]))
    snapshots.append(dict(step=step['step'], epoch=state['epoch'], bridge_ms=state['bridge_ms'],
                          pets=pets, owner_hp_mp_max=world['player']['stats'][10:14],
                          last_close=state['transport']['last_close']))
assert [r['path'] for r in report['requests']] == [
    '/api/login', '/api/characters/select', '/api/skill/area-heal', '/api/resync', '/api/logout']
assert report['terminal_state']['epoch'] == 470
assert report['terminal_state']['transport']['last_close']['epoch'] == 469
assert report['terminal_state']['transport']['last_close']['complete']

binary, asm = SERVER.read_bytes(), SERVER_ASM.read_bytes()
assert sha(binary) == HASHES['server']
assert sha(asm) == HASHES['server_asm']
spans = [
    ('state 1 calls unregister before snapshot', 0x80e6453, 0x80e6476),
    ('unregister client sets state 2', 0x80d3d6f, 0x80d3d9c),
    ('snapshot enqueue and later state change', 0x80e61d5, 0x80e623a),
    ('snapshot state 1 or 2 gate', 0x8058503, 0x8058535),
    ('snapshot allocation and copy', 0x805858c, 0x80585a9),
    ('active pet existence check', 0x8056d10, 0x8056d29),
    ('active pet HP MP copy', 0x8056ec9, 0x8056ed9),
    ('queue snapshots then enqueues', 0x8087271, 0x80872fd),
    ('save consumer gate and result', 0x8086f0c, 0x8086fb0),
    ('separate hero and hench SQL calls', 0x8082dd9, 0x8082efe),
]
anchors = []
for label, a, z in spans:
    raw = virtual_read(binary, a, z-a)
    lines = []
    for line in asm.decode().splitlines():
        match = re.match(r'\s*([0-9a-f]+):', line)
        if match and a <= int(match[1], 16) < z:
            lines.append(line)
    anchors.append(dict(label=label, va=f'{a:08x}', end=f'{z:08x}', hex=raw.hex(),
                        sha256=sha(raw), assembly=lines))
strings = []
for address in (0x812c0aa, 0x812c0be, 0x812c288):
    raw = virtual_read(binary, address, 200).split(b'\0')[0]
    strings.append(dict(va=f'{address:08x}', text=raw.decode(), sha256=sha(raw)))
result = dict(task='T870', offline_only=True, report_sha256=sha(report_bytes),
              packets_sha256=sha(packet_bytes), sources=sources,
              reused_t751_sha256=sha(t751_bytes), reused_t751_anchors=t751['anchors'],
              original_sha256={'server':sha(binary), 'server_asm':sha(asm)},
              events=events, snapshots=snapshots, request_paths=[r['path'] for r in report['requests']],
              terminal_close=report['terminal_state']['transport']['last_close'],
              anchors=anchors, strings=strings)
print(json.dumps(result, ensure_ascii=False, indent=2))
