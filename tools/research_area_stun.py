#!/usr/bin/env python3
"""T773 bounded offline source archive; stdout JSON, no network or source writes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from research_inventory import CLIENT, CLIENT_ASM, HASHES, virtual_read
from research_skill_basics import static_files
from protocol import crypt, TABLE


def sha(data):
    return hashlib.sha256(data).hexdigest()


WINDOWS = [
    ('server', 'formula initializer, no skill11 immediate damage/recovery override', 0x804d280, 0x804d854),
    ('server', 'skill11 base success100', 0x804df60, 0x804df6a),
    ('server', 'common random and immediate values', 0x804e650, 0x804e820),
    ('server', 'default immediate formulas return minus one', 0x804e830, 0x804e850),
    ('server', 'monster shared effect slot and stored skill', 0x807acb0, 0x807ae68),
    ('server', 'center target collection and masks', 0x807afa0, 0x807b316),
    ('server', 'per-target block, result and initialized value', 0x807b350, 0x807b6ed),
    ('server', 'per-target duration branch', 0x807b7b3, 0x807b81f),
    ('server', 'range and target-class fields', 0x807bc14, 0x807bc45),
    ('server', 'center relation preconditions', 0x807c02d, 0x807c17c),
    ('server', 'center distance formula area routing', 0x807c21b, 0x807c5bc),
    ('server', 'MP, no own99 on area, 95 delivery', 0x807c65e, 0x807ca6d),
    ('server', 'hero shared cooldown write', 0x807cee7, 0x807cf0f),
    ('server', 'hero skill preconditions', 0x80a37a0, 0x80a3832),
    ('server', 'hero use dispatch and failure-only99', 0x80b39a0, 0x80b3c69),
    ('server', 'monster effect expiry45', 0x80c2da0, 0x80c2f40),
    ('server', '95 complete writer', 0x80cfe80, 0x80cffa9),
    ('server', 'broadcast exclusion argument', 0x80d0330, 0x80d0478),
    ('server', 'area half-open bounds and monster filtering', 0x80d0a60, 0x80d0e90),
    ('server', '98 complete dispatch', 0x80dfee0, 0x80e00b5),
    ('client', '95 dispatch', 0x414b82, 0x414b91),
    ('client', '95 complete reader', 0x4103c0, 0x410609),
    ('client', 'normal entity-target98 sender', 0x41cbc0, 0x41cd35),
    ('client', 'skill11 presentation dispatch and target bit', 0x41aa80, 0x41afa4),
    ('client', '45 monster clears by skill', 0x40d4f3, 0x40d54c),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source-dir', type=Path, default=ROOT / 'var/research-sources')
    ap.add_argument('--server', type=Path)
    ap.add_argument('--server-asm', type=Path)
    ap.add_argument('--client', type=Path, default=CLIENT)
    ap.add_argument('--client-asm', type=Path, default=CLIENT_ASM)
    ap.add_argument('--root-image', type=Path,
                    default=Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
    args = ap.parse_args()
    paths = dict(client=args.client, client_asm=args.client_asm,
                 server=args.server or args.source_dir / 'ZoneServer',
                 server_asm=args.server_asm or args.source_dir / 'ZoneServer.asm')
    blobs = {key: path.read_bytes() for key, path in paths.items()}
    for key, raw in blobs.items():
        if sha(raw) != HASHES[key]:
            raise ValueError(f'{key} differs from original source pin')
    lines = {}
    for kind in ('server', 'client'):
        lines[kind] = []
        for line in blobs[kind + '_asm'].decode().splitlines():
            match = re.match(r'\s*([0-9a-f]{6,8})(?::| )', line)
            if match:
                lines[kind].append((int(match[1], 16), line))
    windows = []
    for kind, label, start, end in WINDOWS:
        raw = virtual_read(blobs[kind], start, end - start)
        windows.append(dict(source=kind, label=label, va=hex(start),
                            end_exclusive=hex(end), hex=raw.hex(), sha256=sha(raw),
                            disassembly=[line for address, line in lines[kind]
                                         if start <= address < end]))
    archive = json.loads((ROOT / 'docs/tasks/T734-monster-status-contract.md')
                         .read_text().split('```json\n')[-1].split('\n```')[0])
    tables = static_files(args.root_image)
    rows = []
    for name, offset in [('s_SkillData.MYD', 912), ('s_SkillProperty.MYD', 440)]:
        row = next(row for row in archive['static_rows']
                   if row['source'] == name and row['offset'] == offset)
        raw = tables[name][offset:offset + row['length']]
        if sha(raw) != row['sha256'] or raw.hex() != row['hex']:
            raise ValueError('Static skill11 row differs from T734')
        rows.append(row)
    data_values = list(struct.unpack('<6BHII', bytes.fromhex(rows[0]['hex'])))
    if data_values != [255, 11, 1, 110, 4, 4, 20, 4500, 6000]:
        raise ValueError('Skill11 static data differs')
    sct = args.client.parent / 'data/script/skillinfo.sct'
    raw = sct.read_bytes()
    if sha(raw) != 'ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899':
        raise ValueError('Skill catalog differs')
    text = crypt(raw, 123, TABLE[500]).decode('gb18030')
    skill11 = [line for line in text.splitlines() if line.split() and line.split()[0] == '11']
    print(json.dumps(dict(task='T773', offline_only=True, live_verified=False,
        sources={key: dict(path=str(paths[key]), sha256=sha(raw)) for key, raw in blobs.items()},
        static_source=str(args.root_image), static_rows=rows, data_values=data_values,
        table_sha256={key: sha(raw) for key, raw in tables.items()},
        skillinfo=dict(path=str(sct), sha256=sha(raw), lines=skill11), windows=windows),
        ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
