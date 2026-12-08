#!/usr/bin/env python3
"""Verify finite T656 archive and old 44 fixture; no network or original execution."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from research_inventory import CLIENT, SERVER, CLIENT_ASM, SERVER_ASM, HASHES, virtual_read

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'docs/evidence/t656-synthesis-technique.json'
ARCHIVE_SHA256 = '48808b875cd84842bef9a561f47cc0b2b8ca288bb4ff15cafba4c23dbf7bd371'


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source', action='store_true')
    args = parser.parse_args()
    blob = ARCHIVE.read_bytes()
    assert digest(blob) == ARCHIVE_SHA256, 'T656 archive differs'
    obj = json.loads(blob)
    assert obj['source_sha256'] == HASHES
    data = {}
    if args.full_source:
        for name, path in dict(client=CLIENT, server=SERVER, client_asm=CLIENT_ASM,
                               server_asm=SERVER_ASM).items():
            data[name] = path.read_bytes()
            assert digest(data[name]) == HASHES[name], name
    size = 0
    for window in obj['windows']:
        raw = bytes.fromhex(window['hex'])
        start, end = int(window['start'], 16), int(window['end'], 16)
        assert len(raw) == end - start and digest(raw) == window['sha256']
        assert window['assembly']
        if args.full_source:
            assert virtual_read(data[window['source']], start, len(raw)) == raw
            for line in window['assembly'].splitlines():
                assert line in data[window['source'] + '_asm'].decode()
        size += len(raw)
    for row in obj['dispatch']:
        assert int.from_bytes(bytes.fromhex(row['hex']), 'little') == int(row['target'], 16)
        if args.full_source:
            assert virtual_read(data['client'], int(row['index_address'], 16), 1)[0] == row['index']
            assert virtual_read(data['client'], int(row['target_address'], 16), 4).hex() == row['hex']
    reused = obj['reused_t646']
    blob = (ROOT / reused['path']).read_bytes()
    assert digest(blob) == reused['sha256']
    old = json.loads(blob)
    for reference in reused['windows']:
        matches = [w for w in old['windows'] if all(w[k] == v for k, v in reference.items())]
        assert len(matches) == 1 and digest(bytes.fromhex(matches[0]['hex'])) == reference['sha256']
    historical = obj['historical_44']
    blob = (ROOT / historical['path']).read_bytes()
    assert digest(blob) == historical['sha256']
    assert [r['data'] for r in json.loads(blob) if r['op'] == 0x44] == historical['packets']
    sys.path.insert(0, str(ROOT / 'gateway'))
    from pet_synthesis_technique import parse_synthesis_techniques
    assert len(historical['packets']) == 1
    assert parse_synthesis_techniques(bytes.fromhex(historical['packets'][0])) == [0] * 10
    capture = obj['t649_capture']
    blob = (ROOT / capture['path']).read_bytes()
    assert digest(blob) == capture['sha256']
    assert sum(bytes.fromhex(json.loads(line)['data'])[0] == 0x44
               for line in blob.splitlines()) == capture['packet44_count'] == 0
    print(f'PASS: {len(obj["windows"])} windows/{size} bytes, 2 client dispatches; '
          f'old 44 decoded; T649 raw contains no 44; full_source={args.full_source}. Static only.')


if __name__ == '__main__':
    main()
