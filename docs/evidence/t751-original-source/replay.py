"""Bounded T751 offline replay; no network, secrets, SQL, or live writes."""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from research_inventory import CLIENT, SERVER, CLIENT_ASM, SERVER_ASM, HASHES, virtual_read
from entry import pet_entry
from pet_control import parse_pet_control
from pet_view import PetView

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

archive = ROOT / 'docs/evidence/t747-pet-item-actual01'
report_raw = (archive / 'report.json').read_bytes()
report = json.loads(report_raw)
packet_raw = (archive / 'packets.ndjson').read_bytes()
assert sha(packet_raw) == report['raw_sha256'] == 'd8a5a96158f3d1989ffadb3c216c3c3f62e3e2b6ebfa4c7353ecb7e8fd9da5f1'
blobs = {}
for key, path in [('client', CLIENT), ('server', SERVER), ('client_asm', CLIENT_ASM), ('server_asm', SERVER_ASM)]:
    blobs[key] = path.read_bytes()
    assert sha(blobs[key]) == HASHES[key]

source_hashes = {}
for name in ['gateway/entry.py', 'gateway/pet_control.py', 'gateway/pet_view.py',
             'gateway/pet_lifecycle.py', 'gateway/owner_pet_session.py',
             'gateway/standalone.py', 'tests/browser/test_pet_stat_item_live.py']:
    digest = sha((ROOT / name).read_bytes())
    assert digest == report['source_sha256'][name], name
    source_hashes[name] = digest

events, views, independent = [], {}, {}
for line_number, line in enumerate(packet_raw.splitlines(), 1):
    row = json.loads(line)
    b, epoch = bytes.fromhex(row['data']), row['epoch']
    event = dict(line=line_number, epoch=epoch, received_ms=row['received_ms'],
                 hex=b.hex(), sha256=sha(b), opcode=b[0])
    if b[0] == 0x67 and b[1:3] == b'\0\0':
        assert len(b) == 121
        stats = list(struct.unpack_from('<14H', b, 63))
        assert stats == pet_entry(b)['stats']
        assert int.from_bytes(b[3:5], 'little') == 1318
        event.update(stats=stats, resource=1318)
        independent[epoch] = stats
        views[epoch] = PetView.from_packet(b)
    elif b[0] == 0xbc and b[1] == 0:
        assert len(b) == 31
        stats = list(struct.unpack_from('<14H', b, 2))
        parsed = parse_pet_control(b)
        assert stats == list(parsed['stats'])
        event.update(stats=stats, before_67=epoch not in views)
        if epoch in views:
            independent[epoch] = stats
            views[epoch] = views[epoch].updated_stats(stats, b[-1])
    elif b[0] == 0xbd and b[1] == 0:
        assert len(b) == 5
        index, value = b[2], int.from_bytes(b[3:5], 'little')
        parsed = parse_pet_control(b)
        assert (index, value) == (parsed['index'], parsed['value'])
        event.update(index=index, value=value)
        assert epoch in views
        independent[epoch][index] = value
        views[epoch] = views[epoch].updated_stat(index, value)
    elif b[0] == 0x85 and b[1] == 18:
        assert b.hex() == '851201780ed8030000000000000000'
        event.update(item=int.from_bytes(b[3:5], 'little'), count=int.from_bytes(b[5:7], 'little'))
    else:
        continue
    if epoch in views:
        view = views[epoch].public()['view']
        assert view['stats'] == independent[epoch]
        assert view['hp'] == independent[epoch][10]
        event['projected_hp_mp_max'] = independent[epoch][10:14]
    events.append(event)

snapshots = []
for step in report['steps']:
    state = step['state']
    if not state.get('world'):
        continue
    pets = [p for p in state['world']['pets'].values() if p['storage'] == 0 and p['slot'] == 0]
    assert len(pets) == 1
    pet = pets[0]
    assert pet['hp'] == pet['stats'][10]
    snapshots.append(dict(step=step['step'], epoch=state['epoch'], hp_mp_max=pet['stats'][10:14],
                          source_count=state['world']['inventory']['pocket']['18']['count']))

spans = [
    ('item target and setter call', 0x80bd934, 0x80bda3d),
    ('actual setter and BD', 0x80931c0, 0x8093293),
    ('67 current stats source', 0x80952c0, 0x809530a),
    ('67 battle to info adjustment', 0x80957fe, 0x809580d),
    ('save active info pointer', 0x8056cf6, 0x8056d10),
    ('save active info adjustment', 0x8056da9, 0x8056de4),
    ('save active current HP MP', 0x8056ec9, 0x8056ed9),
    ('save common current HP MP', 0x8056908, 0x8056918),
    ('query HP MP arguments', 0x806a5d5, 0x806a5e5),
    ('query format and call', 0x806a656, 0x806a68a),
    ('DB loading HP MP', 0x806251d, 0x8062571),
    ('natural recovery', 0x809361f, 0x8093651),
    ('save snapshot gate', 0x805851e, 0x80585a8),
    ('unregister queues save', 0x80e61f1, 0x80e6205),
    ('queue snapshots synchronously', 0x8087271, 0x808727f),
]
anchors = []
for label, a, z in spans:
    raw = virtual_read(blobs['server'], a, z-a)
    lines = []
    for line in blobs['server_asm'].decode().splitlines():
        m = re.match(r'\s*([0-9a-f]+):', line)
        if m and a <= int(m[1], 16) < z:
            lines.append(line)
    anchors.append(dict(label=label, va=f'{a:08x}', end=f'{z:08x}', hex=raw.hex(), sha256=sha(raw), assembly=lines))
query = virtual_read(blobs['server'], 0x812aa04, 1000).split(b'\0')[0]
print(json.dumps(dict(task='T751', offline_only=True, source_sha256=HASHES,
                     actual01_report_sha256=sha(report_raw), actual01_packets_sha256=sha(packet_raw),
                     checked_current_sources=source_hashes, events=events, snapshots=snapshots,
                     anchors=anchors, query_format=dict(va='0812aa04', text=query.decode(), sha256=sha(query))),
                 ensure_ascii=False, indent=2))
