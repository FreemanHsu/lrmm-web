#!/usr/bin/env python3
"""Verify finite T646 static archive; optional fixed original sources, never network."""
import argparse
import hashlib
import json
from pathlib import Path
from research_inventory import CLIENT, SERVER, CLIENT_ASM, SERVER_ASM, HASHES, virtual_read
ARCHIVE = Path(__file__).resolve().parents[1] / 'docs/evidence/t646-pet-synthesis-contract.json'
ARCHIVE_SHA256 = 'e6d3fd71ca07c82149da083555ec3718433f4c09de8583c69457955d9f525ba7'

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source', action='store_true')
    args = parser.parse_args()
    blob = ARCHIVE.read_bytes()
    assert hashlib.sha256(blob).hexdigest() == ARCHIVE_SHA256, 'Archive differs'
    obj = json.loads(blob)
    assert obj['source_sha256'] == HASHES
    data = {}
    if args.full_source:
        for name, path in dict(client=CLIENT, server=SERVER, client_asm=CLIENT_ASM, server_asm=SERVER_ASM).items():
            data[name] = path.read_bytes()
            assert hashlib.sha256(data[name]).hexdigest() == HASHES[name], name
    size = 0
    for window in obj['windows']:
        raw = bytes.fromhex(window['hex'])
        start, end = int(window['start'], 16), int(window['end'], 16)
        assert len(raw) == end - start
        assert hashlib.sha256(raw).hexdigest() == window['sha256']
        assert window['assembly']
        if args.full_source:
            assert virtual_read(data[window['source']], start, len(raw)) == raw
        size += len(raw)
    for row in obj['dispatch']:
        raw = bytes.fromhex(row['hex'])
        assert int.from_bytes(raw, 'little') == int(row['target'], 16)
        if args.full_source:
            assert virtual_read(data['server'], int(row['address'], 16), 4) == raw
    sex = obj['historical_sex_source']
    historical = ARCHIVE.parents[2] / sex['path']
    assert hashlib.sha256(historical.read_bytes()).hexdigest() == sex['sha256']
    assert json.loads(historical.read_bytes())['comparison']['pets'] == sex['selected_pets']
    print(f"PASS: {len(obj['windows'])} windows, {size} bytes; 2 dispatches; T643 selected pets; full_source={args.full_source}. Static only.")

if __name__ == '__main__':
    main()
