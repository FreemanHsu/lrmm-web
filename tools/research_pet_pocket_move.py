#!/usr/bin/env python3
"""T287 offline machine evidence; optional fixed original-source verification.

No socket, credentials, config, binary execution, application import or writes.
Default archive integrity is not independent original-source authentication.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from research_inventory import (CLIENT, SERVER, CLIENT_ASM, SERVER_ASM,
                                HASHES, virtual_read)

ARCHIVE = Path(__file__).resolve().parents[1] / 'tests/fixtures/t287-pet-pocket-move/machine-evidence.json'


def validate(archive, originals=None):
    if archive['source_sha256'] != HASHES or len(archive['windows']) != 14:
        raise ValueError('Unexpected T287 evidence manifest')
    if originals is not None:
        for name, digest in HASHES.items():
            if hashlib.sha256(originals[name]).hexdigest() != digest:
                raise ValueError(f'{name} SHA mismatch')
    for window in archive['windows']:
        raw = bytes.fromhex(window['hex'])
        start, end = int(window['start'], 16), int(window['end'], 16)
        if len(raw) != end - start or hashlib.sha256(raw).hexdigest() != window['sha256']:
            raise ValueError('T287 archived machine window mismatch')
        if originals is not None and virtual_read(originals[window['source']], start, len(raw)) != raw:
            raise ValueError('T287 original machine window mismatch')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-sources', action='store_true',
                        help='Read the four fixed T103 source paths, verify SHA and windows')
    args = parser.parse_args()
    originals = None
    if args.verify_sources:
        paths = dict(client=CLIENT, server=SERVER, client_asm=CLIENT_ASM, server_asm=SERVER_ASM)
        originals = {name: path.read_bytes() for name, path in paths.items()}
    validate(json.loads(ARCHIVE.read_text()), originals)
    print('PASS: 14 machine windows; ' + ('four original SHAs verified' if originals is not None
                                        else 'archive integrity only; originals NOT verified'))
    print('No request sent or live/save behavior verified')


if __name__ == '__main__':
    main()
