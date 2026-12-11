"""Read-only original-packet/current-reducer audit. No client/HTTP/SQL imports.

Run from any directory: python3 -B .../replay.py > .../result.json
All input files are pinned; stdout is the only output of this program.
"""
import ast
import copy
import gzip
import hashlib
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'gateway'))
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows

def read(path):
    p = ROOT / path
    raw = p.read_bytes()
    return gzip.decompress(raw) if p.suffix == '.gz' else raw

def sha(data):
    return hashlib.sha256(data).hexdigest()

pins = json.loads((HERE / 'inputs.json').read_text())
for path, expected in pins.items():
    assert sha((ROOT / path).read_bytes()) == expected, path

CASES = {
    'slot0_907': ('t1593-ordinary-pair-partial', 'var__t1593-pair01__'),
    'slot0_910': ('t1605-first-live-battle-feedback', 'var__t1605-single01__'),
    'slot2_948': ('t1730-map023-pet21-interruption', ''),
    'slot2_950': ('t1736-saved-entry-natural-reply', ''),
    'slot2_952': ('t1740-passive-recovery-normal-recall', ''),
    'slot2_986': ('t1772-pet22-capture-boundary', ''),
    'slot2_999': ('t1789-saved-growth-normal-recall', ''),
    'slot2_1001': ('t1790-unsent-moving-target', ''),
}

def paths(label):
    folder, prefix = CASES[label]
    base = 'docs/evidence/' + folder + '/' + prefix
    return base + 'report.json.gz', base + 'packets.ndjson' + ('.gz' if prefix else '')

def owned(body):
    return (body[0] in (0x67, 0x53, 0x8e, 0x8f, 0x90, 0x91, 0xa4)
            or body[0] in (0xbc, 0xbd, 0xb6, 0xb8) and body[1] < 3)

def independent_stats(body):
    if body[0] == 0x67:
        return list(struct.unpack_from('<14H', body, 63))
    if body[0] == 0xbc:
        return list(struct.unpack_from('<14H', body, 2))
    if body[0] == 0xb8:
        return list(struct.unpack_from('<14H', body, 22))
    return None

def replay_case(label):
    report_path, raw_path = paths(label)
    report = json.loads(read(report_path))
    raw = read(raw_path)
    assert sha(raw) == report['raw_sha256']
    packets = [json.loads(x) for x in raw.splitlines() if x.strip()]
    assert all(a['received_ms'] <= b['received_ms'] for a, b in zip(packets, packets[1:]))
    entries = [(i, r) for i, r in enumerate(packets) if r['data'].startswith('66')]
    assert len(entries) == 1
    entry_index, entry = entries[0]
    epoch = entry['epoch']
    life = PetLifecycle(epoch)
    trace = []
    stages = []
    states = []
    applied = 0
    for i, row in enumerate(packets):
        b = bytes.fromhex(row['data'])
        if i <= entry_index:
            continue
        assert row['epoch'] == epoch
        if owned(b):
            before = life.snapshot()
            applied += 1
            life.apply(b, epoch, applied)
            after = life.snapshot()
            if b[0] in (0xbc, 0xbd, 0xb8):
                key = f'0:{b[1]}'
                q = after['records'].get(key) or after['retired'].get(str(b[1]))
                v = q['projection']['view']
                stats = independent_stats(b)
                if stats is not None:
                    assert v['stats'] == stats
                else:
                    assert v['stats'][b[2]] == int.from_bytes(b[3:5], 'little')
                old = before['records'].get(key) or before['retired'].get(str(b[1]))
                # Exact original67 is evidence, never patched with derived values.
                assert q['projection']['origin'] == old['projection']['origin']
            if b[0] in (0x67, 0xbc, 0xbd, 0xb8, 0x53, 0x8e, 0x8f):
                projected = _rows(after['records'])
                affected = (f'{b[1]}:{b[2]}' if b[0] == 0x67 else
                    f'1:{b[2]}' if b[0] == 0x8e else
                    f'0:{b[2]}' if b[0] == 0x8f else f'0:{b[1]}')
                trace.append(dict(line=i + 1, opcode=hex(b[0]), data=row['data'],
                    received_ms=row['received_ms'],
                    pets={k: dict(resource=v['resource'], level=v['level'],
                        experience=v['experience'], vitals=v['stats'][10:14],
                        provenance=v['provenance']) for k, v in projected.items()
                        if k == affected}))
        states.append((row['received_ms'], copy.deepcopy(life.snapshot())))
    for step in report['steps']:
        s = step.get('state', {})
        if s.get('epoch') != epoch or not s.get('world') or not s['world'].get('pets'):
            continue
        eligible = [snap for t, snap in states if t <= s['bridge_ms']]
        assert eligible, (label, step['step'])
        snap = eligible[-1]
        assert _rows(snap['records']) == s['world']['pets'], (label, step['step'])
        assert snap['revision'] == s['world']['pet_roster_revision']
        stages.append(dict(step=step['step'], bridge_ms=s['bridge_ms'],
            active={k: v['stats'][10:14] for k, v in s['world']['pets'].items() if k.startswith('0:')}))
    first67 = []
    early = []
    for i, row in enumerate(packets):
        b = bytes.fromhex(row['data'])
        if b[0] == 0x67:
            first67.append(dict(line=i + 1, storage=b[1], slot=b[2],
                resource=int.from_bytes(b[3:5], 'little'),
                vitals=independent_stats(b)[10:14], data=row['data']))
        if i < entry_index and b[0] == 0xbc and b[1] < 3:
            early.append(dict(line=i + 1, slot=b[1], stats=independent_stats(b), data=row['data']))
    last = next(s['state'] for s in reversed(report['steps']) if s.get('state', {}).get('world'))
    return dict(report=report_path, raw=raw_path, original_status=report['status'],
        epoch=epoch, raw_rows=len(packets), raw_sha256=sha(raw),
        complete_snapshots_compared=len(stages), lifecycle_packets=applied,
        early_bc=early, packets67=first67, trace=trace, first_last_stages=[stages[0],stages[-1]],
        last_complete=dict(bridge_ms=last['bridge_ms'],
            pets={k:dict(resource=v['resource'], level=v['level'], experience=v['experience'],
                stats=v['stats']) for k,v in last['world']['pets'].items()
                if k.startswith('0:') or v['resource']==208})), report, packets

results = {}
originals = {}
for label in CASES:
    results[label], report, packets = replay_case(label)
    originals[label] = (report, packets)

# Exact causal samples, not merely final-value matching.
for label, b8_line, bc_line, healed, lowered in [
    ('slot2_948', 129, 131, [196,60,196,60], [73,15,196,60]),
    ('slot2_986', 85, 87, [211,62,211,62], [76,15,211,62]),
]:
    t = {r['line']: r for r in results[label]['trace']}
    assert t[b8_line]['pets']['0:0']['vitals'] == healed
    assert t[bc_line]['pets']['0:0']['vitals'] == lowered
    owner = next(s['state']['world']['player'] for s in originals[label][0]['steps']
        if s.get('state', {}).get('world'))
    assert lowered[:2] == owner['stats'][12:14]

for slot in (1,2):
    assert results['slot0_907']['last_complete']['pets'][f'0:{slot}']['stats'][11] == 916
    early = [r for r in results['slot0_910']['early_bc'] if r['slot'] == slot]
    assert len(early) == 12
    assert all(r['stats'][11:14:2] == [712,712] for r in early[:11])
    assert early[-1]['stats'][11:14:2] == [712,992]
    initial = next(r for r in results['slot0_910']['packets67'] if r['storage']==0 and r['slot']==slot)
    assert initial['vitals'] == [65535,712,65535,992]
    assert results['slot0_910']['last_complete']['pets'][f'0:{slot}']['stats'][11] == 780

# Saving is checked against the new67 itself, before subsequent BD.
save_pairs = [('slot2_948','slot2_950','0:0',0,0),
              ('slot2_950','slot2_952','0:0',0,0),
              ('slot2_999','slot2_1001','1:1',1,1)]
save_checks=[]
for old,new,key,storage,slot in save_pairs:
    v=results[old]['last_complete']['pets'][key]
    wire=next(r for r in results[new]['packets67'] if (r['storage'],r['slot'])==(storage,slot))
    assert wire['resource']==v['resource'] and independent_stats(bytes.fromhex(wire['data']))==v['stats']
    save_checks.append(dict(previous=old,current=new,key=key,line=wire['line'],
                            exact_14_stats=v['stats'],limited_claim='selected new67 stats only'))

# Revalidate bounded previously published original ELF windows, not live execution.
source = json.loads(read('docs/evidence/t1730-map023-pet21-interruption/t1733-evidence.json'))
elf = (ROOT/'var/research-sources/ZoneServer').read_bytes()
assert sha(elf)=='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
tree=ast.parse((ROOT/'tools/research_inventory.py').read_text())
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='virtual_read')
ns={'struct':struct}
exec(compile(ast.Module(body=[node],type_ignores=[]),'pure_virtual_read','exec'),ns)
windows=[]
for w in source['source_windows']:
    if w['label'] not in ('HenchLevelUp_owner_max_copy_pet_current','SendRefreshSTS_clamp_and_direct_BC',
            'AddExp_level_refresh_full_vitals_B8','HenchLevelUp_same_synergy_join'):
        continue
    a,z=int(w['start'],16),int(w['end_exclusive'],16)
    b=ns['virtual_read'](elf,a,z-a)
    assert b.hex()==w['hex'] and sha(b)==w['sha256']
    windows.append(w)

load_source=json.loads(read('docs/evidence/t874-pet-load-cap/replay.json'))
load_windows=[]
for w in load_source['anchors']:
    if w['label'] not in ('loaded HP MP assignment','end load before init packets',
            'equipment loop before pet membership and final refresh',
            'BC clamps current HP MP and sends','67 copies same stats'):
        continue
    a,z=int(w['va'],16),int(w['end'],16)
    b=ns['virtual_read'](elf,a,z-a)
    assert b.hex()==w['hex'] and sha(b)==w['sha256']
    load_windows.append(dict(label=w['label'],start=hex(a),end_exclusive=hex(z),
        sha256=sha(b),source='docs/evidence/t874-pet-load-cap/replay.json'))
assert len(load_windows)==5 and len(windows)==4

print(json.dumps(dict(scope='offline pinned raw replay; not a new live or persistence acceptance',
    cases=results, selected_new67_stats_checks=save_checks, original_static_windows=windows,
    revalidated_loading_windows=load_windows,
    inputs_checked=len(pins), global_vital_rollback_resolved=False),ensure_ascii=False,indent=2))
