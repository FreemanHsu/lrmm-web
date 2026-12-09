"""T874 bounded offline replay. Run from checkout; stdout JSON, no writes.

python3 -B var/t874/replay.py > var/t874/replay.json
Only immutable evidence, original ELF/ASM, and a pinned read-only helper are read.
No game imports, network, SQL, process inspection, configuration or credentials.
"""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'tools/research_inventory.py').is_file())
sha = lambda b: hashlib.sha256(b).hexdigest()
pins = {
    'tools/research_inventory.py': '36a659f67d1213a41e609cb90b7e1a769326058ae33af028aa20d9fa68d065e8',
    'docs/evidence/t747-pet-item-actual02/report.json': '6869f15e64d8ac394b5b04a2a04199586e8d68269159dde37ba3d593f5633c5e',
    'docs/evidence/t747-pet-item-actual02/packets.ndjson': '97ce17876be26d071310ba12a94362670bb89bb116e7199b876daf83adafd3e7',
    'docs/evidence/t747-root-verification-02.json': '9125c2aad863d036f6640c12ea603bdf7d59fea7f2267ac2b7c20b12bf5bf8cb',
    'docs/evidence/t747-selected-save-01.json': '8498fbd7d984b77d775a48443c48b7ed766a8169e9672fc3f239c7e80ff70aad',
    'docs/evidence/t870-hp-recovery-source/replay.json': 'fd9413e7344228fdcdc7c53d43846b75265be5b1d92b04ddbe7288dfc3f46f1e',
}
data = {}
for name, digest in pins.items():
    data[name] = (ROOT / name).read_bytes()
    assert sha(data[name]) == digest, name
sys.path.insert(0, str(ROOT / 'tools'))
from research_inventory import SERVER, SERVER_ASM, HASHES, virtual_read

report = json.loads(data['docs/evidence/t747-pet-item-actual02/report.json'])
raw = data['docs/evidence/t747-pet-item-actual02/packets.ndjson']
review = json.loads(data['docs/evidence/t747-root-verification-02.json'])
selected = json.loads(data['docs/evidence/t747-selected-save-01.json'])
t870 = json.loads(data['docs/evidence/t870-hp-recovery-source/replay.json'])
assert report['raw_sha256'] == sha(raw)
assert report['normal_logout_first'] and report['cancel_zero_POST']
assert report['ended_offline'] and report['normal_close_verified']
assert [r['path'] for r in report['requests']] == [
    '/api/login', '/api/characters/select', '/api/inventory/use-pet-stat',
    '/api/logout', '/api/login', '/api/characters/select', '/api/logout']
assert review['normal_close_epochs'] == [375, 377]
assert selected['selected'] == {'pet_hp': 41301, 'pet_mp': 346, 'ordinary3704_count': 983}
events = []
for number, line in enumerate(raw.splitlines(), 1):
    row = json.loads(line)
    b = bytes.fromhex(row['data'])
    e = dict(line=number, epoch=row['epoch'], received_ms=row['received_ms'], hex=b.hex())
    if b[0] == 0xbc and b[1] < 3:
        assert len(b) == 31
        e.update(kind='BC', slot=b[1], stats=list(struct.unpack_from('<14H', b, 2)))
    elif b[0] == 0x67 and b[1] == 0 and b[2] < 3:
        assert len(b) == 121
        e.update(kind='67', slot=b[2], resource=int.from_bytes(b[3:5], 'little'),
                 stats=list(struct.unpack_from('<14H', b, 63)))
    elif b[0] == 0xbd:
        assert len(b) == 5
        e.update(kind='BD', slot=b[1], index=b[2], value=int.from_bytes(b[3:5], 'little'))
    elif b[0] == 0x85:
        e.update(kind='85')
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
            if p['slot'] == 0:
                assert p['resource'] == 1318 and p['equipment_items'] == [0, 0, 0]
            pets.append(dict(slot=p['slot'], resource=p['resource'], hp_mp_max=p['stats'][10:14]))
    snapshots.append(dict(step=step['step'], epoch=state['epoch'], pets=pets,
                          equipment_slots=list(world['inventory']['equipment'])))
groups = []
for epoch in (374, 376):
    bc = [e for e in events if e['epoch'] == epoch and e['kind'] == 'BC' and e['slot'] == 0]
    full = [e for e in events if e['epoch'] == epoch and e['kind'] == '67' and e['slot'] == 0]
    assert len(bc) == 12 and len(full) == 1 and full[0]['resource'] == 1318
    assert all(e['stats'][10:14] == [41289, 334, 41289, 334] for e in bc[:11])
    assert bc[-1]['stats'][10:14] == full[0]['stats'][10:14] == [41289, 334, 60724, 705]
    groups.append(dict(epoch=epoch, base_bc_lines=[e['line'] for e in bc[:11]],
                       final_bc_line=bc[-1]['line'], first_67_line=full[0]['line']))
assert all(len(x['equipment_slots']) == 11 for x in snapshots)
assert next(x for x in snapshots if x['step'] == 'pre_logout')['pets'][0]['hp_mp_max'][0] == 60724

binary, asm = SERVER.read_bytes(), SERVER_ASM.read_bytes()
assert sha(binary) == HASHES['server'] and sha(asm) == HASHES['server_asm']
assert virtual_read(binary, 0x8092b9b, 28).hex() == '0fb7467a663946767604668946760fb7467c66394678760466894678'
spans = [
    ('active pet row selects H', 0x806222d, 0x80622e1),
    ('loaded HP MP assignment', 0x806251d, 0x8062571),
    ('active load calls base Refresh', 0x80627ad, 0x80627cc),
    ('active load Refresh false false', 0x8062a70, 0x8062a8d),
    ('base refresh initializes max and copies base stats', 0x8098eae, 0x8098f2e),
    ('base refresh selects HP formula and sets MP max', 0x8099584, 0x809966c),
    ('base refresh false branch', 0x80996a8, 0x8099767),
    ('slot0 loaded H copied to client H', 0x80b5492, 0x80b54d1),
    ('end load before init packets', 0x80b6c31, 0x80b6c4a),
    ('equipment loop before pet membership and final refresh', 0x80acb20, 0x80acc94),
    ('active RefreshHenchData gate and base Refresh', 0x80ac5fb, 0x80ac708),
    ('synergy path then per-slot BC sends', 0x80ac8aa, 0x80ac9b8),
    ('battle Refresh delegates base false false', 0x8099870, 0x80998a9),
    ('synergy resets maxima and adds stats', 0x80959b0, 0x8095b2f),
    ('synergy computes maxima', 0x8095ccc, 0x8095d8b),
    ('BC clamps current HP MP and sends', 0x8092b90, 0x8092c81),
    ('slot0 init 67 call', 0x80b469e, 0x80b46cd),
    ('67 wrapper', 0x80957e0, 0x8095890),
    ('67 copies same stats', 0x80952c0, 0x809530a),
]
lines = []
for line in asm.decode().splitlines():
    m = re.match(r'\s*([0-9a-f]+):', line)
    if m:
        lines.append((int(m[1], 16), line))
anchors = []
for label, a, z in spans:
    window = virtual_read(binary, a, z-a)
    anchors.append(dict(label=label, va=f'{a:08x}', end=f'{z:08x}',
                        hex=window.hex(), sha256=sha(window),
                        assembly=[l for v,l in lines if a <= v < z]))
# A conditional demonstration of the clamp only; not an emulator or runtime proof.
examples = []
for hp, mp in [(60724,346), (43269,346), (41301,346), (41289,334), (40000,300)]:
    examples.append(dict(input=[hp,mp], early_max=[41289,334],
                         after_bc_clamp=[min(hp,41289),min(mp,334)],
                         later_max=[60724,705]))
print(json.dumps(dict(task='T874', offline_only=True, evidence_sha256=pins,
    original_sha256={'server':sha(binary),'server_asm':sha(asm)},
    request_paths=[r['path'] for r in report['requests']],
    normal_close_epochs=review['normal_close_epochs'],
    selected_save_after_epoch=377, selected_save=selected['selected'],
    actual02_events=events, actual02_snapshots=snapshots, actual02_bc_groups=groups,
    reused_t870_anchors=[{'label':a['label'],'va':a['va'],'sha256':a['sha256']} for a in t870['anchors']],
    anchors=anchors, conditional_clamp_examples=examples,
    runtime_limit='No pre-first-relogin saved/load-input HP, loaded runtime image, or clamp execution trace.'
), ensure_ascii=False, indent=2))
