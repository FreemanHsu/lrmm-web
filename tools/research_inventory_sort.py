#!/usr/bin/env python3
"""T771 bounded local evidence inventory; stdout only, no game/config/cache I/O."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
from research_inventory import CLIENT, CLIENT_ASM, SERVER, SERVER_ASM, HASHES, virtual_read

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from protocol import crypt, TABLE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server-dir', type=Path,
                        help='Directory containing same-SHA ZoneServer and ZoneServer.asm')
    args = parser.parse_args()
    persistent = ROOT / 'var/research-sources'
    if args.server_dir is not None:
        server_dir = args.server_dir
    elif all((persistent / name).is_file() for name in ('ZoneServer', 'ZoneServer.asm')):
        server_dir = persistent
    else:
        server_dir = SERVER.parent
    sources = {}
    data = {}
    for name, path in [('client', CLIENT), ('client_asm', CLIENT_ASM),
                       ('server', server_dir / SERVER.name),
                       ('server_asm', server_dir / SERVER_ASM.name)]:
        data[name] = path.read_bytes()
        digest = hashlib.sha256(data[name]).hexdigest()
        if digest != HASHES[name]:
            raise ValueError(f'{name}: source differs')
        sources[name] = {'path': str(path), 'sha256': digest}
    lines = data['client_asm'].decode().splitlines()
    sites = []
    expected = [0x403bde, 0x409509, 0x470e01, 0x47127f, 0x4881c6,
                0x48b5b4, 0x48ba94, 0x48baed, 0x48bb9b, 0x48defd]
    for index, line in enumerate(lines):
        if line.endswith('push 0x83'):
            address = int(line[:8], 16)
            if virtual_read(data['client'], address, 5) != bytes.fromhex('6883000000'):
                raise ValueError('push anchor differs')
            sites.append({'address': hex(address), 'context': lines[index:index + 16]})
    if [int(s['address'], 16) for s in sites] != expected:
        raise ValueError('literal push83 census differs')
    scripts = []
    terms = ('整理', '排序', '排列', 'Sort', 'sort', 'Arrange')
    matches = []
    help_text = None
    for path in sorted((CLIENT.parent / 'data/script').glob('*.sct')):
        raw = path.read_bytes()
        entry = {'name': path.name, 'sha256': hashlib.sha256(raw).hexdigest()}
        try:
            decoded = crypt(raw, 123, TABLE[500]).decode('gb18030')
            entry['decoded'] = True
        except UnicodeError:
            entry['decoded'] = False
            scripts.append(entry)
            continue
        scripts.append(entry)
        if path.name == 'h002.sct':
            help_text = decoded
        matches.extend({'file': path.name, 'line': n, 'text': text}
                       for n, text in enumerate(decoded.splitlines(), 1)
                       if any(term in text for term in terms))
    path = CLIENT.parent / 'data/interface/game.ace'
    ace = path.read_bytes()
    digest = hashlib.sha256(ace).hexdigest()
    if digest != '1c3a62ac22b85b35f9669b2d2fbc056fae26e48a881c4e872d217b417642b7ca':
        raise ValueError('game.ace differs')
    ids = list(re.finditer(rb'ID_[A-Za-z0-9_]+', ace))
    inventory = [{'offset': m.start(), 'name': m.group().decode()}
                 for m in ids if b'INVENTORYINFO' in m.group()]
    resource_owners = []
    for name in (b'item_Clear', b'QSortComplete', b'QSortProgress', b'QSortAll'):
        offset = ace.index(name)
        owner = next(m for m in reversed(ids) if m.start() < offset)
        resource_owners.append({'resource': name.decode(), 'offset': offset,
                                'preceding_id': owner.group().decode(),
                                'id_offset': owner.start()})
    symbol_hits = [line for line in data['server_asm'].decode().splitlines()
                   if re.match(r'^[0-9a-f]+ <', line)
                   and re.search(r'(sort|arrange|tidy|align|order).*(item|pocket)|(item|pocket).*(sort|arrange|tidy|align|order)', line, re.I)]
    print(json.dumps({'task': 'T771', 'kind': 'static evidence only',
                      'sources': sources, 'literal_push83_sites': sites,
                      'script_scan': {'terms': terms, 'files': scripts, 'matches': matches},
                      'inventory_help': help_text,
                      'game_ace': {'path': str(path), 'sha256': digest,
                                   'inventory_ids': inventory, 'resource_name_owners': resource_owners},
                      'server_symbol_candidates': symbol_hits,
                      'limit': 'No absence proof: dynamic opcodes, unnamed controls, hotkeys and Windows runtime not exhaustively traced. No request sent.'},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
