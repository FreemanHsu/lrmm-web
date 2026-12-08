#!/usr/bin/env python3
"""T682 narrow read-only protocol verification; no config, network or SQL."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from research_inventory import CLIENT, SERVER, HASHES, virtual_read


def require(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source', action='store_true')
    args = parser.parse_args()
    archive = json.loads((ROOT / 'docs/evidence/t682-chat-protocol.json').read_text())
    require(archive['source_sha256'] == {k: HASHES[k] for k in ('client', 'server')},
            'Binary fingerprints changed')
    blobs = {}
    if args.full_source:
        blobs = {'client': CLIENT.read_bytes(), 'server': SERVER.read_bytes()}
        for key, raw in blobs.items():
            require(hashlib.sha256(raw).hexdigest() == HASHES[key], 'Original binary differs')
    for row in archive['windows']:
        raw = bytes.fromhex(row['hex'])
        require(len(raw) == row['length'] and hashlib.sha256(raw).hexdigest() == row['sha256'],
                'Archive window corrupted')
        if blobs:
            require(virtual_read(blobs[row['source']], int(row['va'], 16), len(raw)) == raw,
                    'Original code window differs: ' + row['label'])
    for row in archive['dispatch']:
        raw = bytes.fromhex(row['hex'])
        require(struct.unpack('<I', raw)[0] == int(row['target'], 16), 'Dispatch target')
        if blobs:
            source = blobs[row['source']]
            require(virtual_read(source, int(row['va'], 16), 4) == raw, 'Original dispatch')
            if 'index' in row:
                require(virtual_read(source, int(row['index_va'], 16), 1)[0] == row['index'],
                        'Original client opcode index')
    sys.path.insert(0, str(ROOT / 'gateway'))
    from chat import whisper_request, parse_whisper, parse_whisper_failure
    require(whisper_request('Player2', 'hello') == b'\x7ePlayer2\0hello\0', 'Synthetic TX')
    require(parse_whisper(b'\x7ePlayer1\0hello\0')['sender'] == 'Player1', 'Synthetic RX')
    require(parse_whisper_failure(b'\x7fPlayer2\0')['recipient'] == 'Player2', 'Synthetic failure')
    print(f"PASS: {len(archive['windows'])} pinned code windows, 3 dispatches, 3 synthetic vectors; full_source={args.full_source}.")
    print('Static only. No message sent; no real delivery, refusal, multiplayer or recovery claim.')


if __name__ == '__main__':
    main()
