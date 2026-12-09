#!/usr/bin/env python3
"""T936 finite original skill9 rows and additional windows; offline only."""
import argparse
import json
from pathlib import Path
import re
import struct
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from research_owner_poison import decoder, sha, require, FIELDS
from research_inventory import HASHES, virtual_read
from research_skill_basics import static_files
from owner_weaken_profiles import profile

ARCHIVE = ROOT / 'tests/fixtures/owner_weaken_contract.json'
REFERENCES = ('tests/fixtures/owner_poison_contract.json',
              'docs/tasks/T734-monster-status-contract.md',
              'docs/evidence/t894-pet-skill-source/probe.py')
# Actual five rows, not a progression inferred from lv3.
ROWS = ((9,1,40,8,0,5,5500,6000), (9,2,50,8,0,15,6000,6500),
        (9,3,60,8,0,25,6500,7000), (9,4,70,8,0,40,7000,7500),
        (9,5,80,8,0,55,7500,8000))
WINDOWS = (
    ('skill9 success dispatch', 0x804d4be, 0x804d4cc),
    ('skill9 immediate dispatch', 0x804d5be, 0x804d5d2),
    ('skill9 effect dispatch', 0x804d776, 0x804d78a),
    ('skill9 base success', 0x804df30, 0x804df3a),
    ('skill9 immediate function', 0x804e0e0, 0x804e0f2),
    ('skill9 effect function', 0x804e270, 0x804e28f),
    ('stat10 immediate branch', 0x807cbfd, 0x807cc13),
    ('stat10 ApplyDamage', 0x807d229, 0x807d297),
)


def build(source_dir, root_image):
    server = (source_dir / 'ZoneServer').read_bytes()
    asm = (source_dir / 'ZoneServer.asm').read_bytes()
    require(sha(server) == HASHES['server'] and sha(asm) == HASHES['server_asm'], 'Original server pins')
    tables = static_files(root_image)
    prior = json.loads((ROOT / REFERENCES[0]).read_bytes())
    require({k: sha(v) for k, v in tables.items()} == prior['table_sha256'], 'Original table pins')
    rows = []
    for index, values in enumerate(ROWS):
        offset = 752 + 16 * index
        raw = tables['s_SkillData.MYD'][offset:offset + 16]
        require(struct.unpack('<6BHII', raw) == (255, *values), 'Original skill9 row')
        rows.append(dict(offset=offset, hex=raw.hex(), sha256=sha(raw), data=dict(zip(FIELDS, values))))
    raw = tables['s_SkillProperty.MYD'][352:396]
    prop = dict(offset=352, hex=raw.hex(), sha256=sha(raw), data=decoder()(raw))
    lines = []
    for line in asm.decode().splitlines():
        match = re.match(r'\s*([0-9a-f]{6,8})(?::| )', line)
        if match: lines.append((int(match[1], 16), line))
    windows = []
    for label, start, end in WINDOWS:
        raw = virtual_read(server, start, end - start)
        windows.append(dict(label=label, va=hex(start), end_exclusive=hex(end),
            hex=raw.hex(), sha256=sha(raw), disassembly=[s for va, s in lines if start <= va < end]))
    return dict(task='T936', baseline='b9e66831', offline_only=True,
        current_configuration_verified=False, live_verified=False,
        source_sha256={k: HASHES[k] for k in ('server', 'server_asm')},
        table_sha256=prior['table_sha256'], rows=rows, property=prop, windows=windows,
        references=[dict(path=p, sha256=sha((ROOT / p).read_bytes())) for p in REFERENCES])


def check(a):
    require(a['offline_only'] is True and a['current_configuration_verified'] is False
            and a['live_verified'] is False, 'Evidence scope')
    require(a['source_sha256'] == {k: HASHES[k] for k in ('server', 'server_asm')}, 'Server pins')
    prior = json.loads((ROOT / REFERENCES[0]).read_bytes())
    require(a['table_sha256'] == prior['table_sha256'], 'Table pins')
    require(a['references'] == [dict(path=p, sha256=sha((ROOT / p).read_bytes()))
                              for p in REFERENCES], 'Prior evidence drift')
    require(len(a['rows']) == 5, 'Five explicit original rows')
    for index, (row, values) in enumerate(zip(a['rows'], ROWS)):
        raw = bytes.fromhex(row['hex'])
        require(row['offset'] == 752 + 16 * index and sha(raw) == row['sha256'], 'Row integrity')
        require(struct.unpack('<6BHII', raw) == (255, *values)
                and row['data'] == dict(zip(FIELDS, values)), 'Exact data projection')
        p = profile(index + 1)
        require((p['mp_cost'], p['max_distance'], p['duration_ms'], p['cooldown_ms'])
                == (values[2], values[3], values[6], values[7]), 'Candidate profile drift')
    prop = a['property']; raw = bytes.fromhex(prop['hex'])
    expected = prior['rows'][0]['property']
    require(prop['offset'] == 352 and sha(raw) == prop['sha256']
            and prop['data'] == decoder()(raw) == expected, 'Original skill9 property')
    require(len(a['windows']) == len(WINDOWS), 'Finite new windows')
    for w, (label, start, end) in zip(a['windows'], WINDOWS):
        raw = bytes.fromhex(w['hex'])
        require((w['label'], w['va'], w['end_exclusive']) == (label, hex(start), hex(end))
                and len(raw) == end - start and sha(raw) == w['sha256'], 'Window integrity')
    return dict(task='T936', original_rows=5, additional_windows=len(WINDOWS),
        original_sources_verified=False, current_configuration_verified=False, live_verified=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', action='store_true')
    parser.add_argument('--source-dir', type=Path, default=ROOT / 'var/research-sources')
    parser.add_argument('--root-image', type=Path,
        default=Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
    args = parser.parse_args()
    if args.sources:
        result = build(args.source_dir, args.root_image)
        check(result)
    else:
        result = check(json.loads(ARCHIVE.read_bytes()))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
