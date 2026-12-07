#!/usr/bin/env python3
"""T409 offline evidence check. No transport, login, SQL, config or writes.

Default uses committed archive only. --full-source reads pinned original
PE/ELF and four static tables in the existing read-only root image.
Research parsers/vectors are not production codecs and are never sent.
"""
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
from research_skill_basics import static_files


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(value).hexdigest()


def single_request(skill, points):
    require(type(skill) is int and 1 <= skill <= 31, 'Invalid skill')
    require(type(points) is int and 1 <= points <= 65535, 'Invalid SP')
    return struct.pack('<BBBBH', 0x48, 1, 0, skill, points)


def result(packet):
    require(isinstance(packet, bytes) and len(packet) >= 2 and packet[0] == 0x47, 'Invalid result')
    if packet[1] == 1:
        require(len(packet) == 2, 'Invalid global rejection length')
        return {'status': 1, 'success': [], 'failure': []}
    require(packet[1] == 0 and len(packet) >= 4, 'Unknown result layout')
    count = packet[2]
    require(count <= 32 and len(packet) >= 4 + 8 * count, 'Invalid success count')
    at = 3
    success, failure, seen = [], [], set()
    for _ in range(count):
        skill, level, sp = struct.unpack_from('<BBH', packet, at)
        require(1 <= skill <= 31 and level <= 9 and skill not in seen, 'Invalid success skill')
        seen.add(skill)
        success.append({'skill': skill, 'level': level, 'allocated_sp': sp})
        at += 8  # Deliberately discard the four undefined bytes.
    count = packet[at]
    at += 1
    require(count <= 32 and len(packet) == at + 2 * count, 'Invalid failure count')
    for _ in range(count):
        skill, reason = packet[at:at + 2]
        require(1 <= skill <= 31 and skill not in seen, 'Invalid failure skill')
        seen.add(skill)
        failure.append({'skill': skill, 'reason': reason})
        at += 2
    return {'status': 0, 'success': success, 'failure': failure}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--full-source', action='store_true')
    args = ap.parse_args()
    report = (ROOT / 'docs/tasks/T409-skill-allocation-rules.md').read_text()
    archive = json.loads(report.split('<!-- T409-ARCHIVE -->\n```json\n')[1].split('\n```')[0])
    require(archive['source_sha256'] == {k: HASHES[k] for k in ('client', 'server')}, 'Wrong source pins')
    for item in archive['anchors']:
        require(digest(bytes.fromhex(item['hex'])) == item['sha256'], 'Corrupt machine-code archive')
    for path, sha in archive['evidence_sha256'].items():
        require(digest((ROOT / path).read_bytes()) == sha, 'Historical report changed')
    for row in archive['threshold_rows']:
        require(list(struct.unpack('<6BHII', bytes.fromhex(row['hex']))) == row['values'], 'Bad threshold row')
    if args.full_source:
        blobs = {'client': CLIENT.read_bytes(), 'server': SERVER.read_bytes()}
        for key, blob in blobs.items():
            require(digest(blob) == archive['source_sha256'][key], 'Original source changed')
        for item in archive['anchors']:
            raw = bytes.fromhex(item['hex'])
            require(virtual_read(blobs[item['source']], int(item['va'], 16), len(raw)) == raw, 'Original window changed')
        for item in archive['functions']:
            require(digest(virtual_read(blobs[item['source']], int(item['va'], 16), item['length'])) == item['sha256'], 'Original function changed')
        require(digest((CLIENT.parent / 'data/script/gamemessage.sct').read_bytes()) == archive['gamemessage_sha256'], 'Confirmation resource changed')
        tables = static_files(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
        for key, sha in archive['table_sha256'].items():
            require(digest(tables[key]) == sha, 'Static configuration changed')
        for row in archive['threshold_rows']:
            require(tables['s_SkillData.MYD'][row['offset']:row['offset'] + 16].hex() == row['hex'], 'Threshold offset changed')
        print('PASS: original PE/ELF, 19 windows, 3 whole functions, confirmation SCT, four static tables.')
    else:
        print('Archive-only: source originals and current runtime configuration NOT checked.')
    require(single_request(1, 1).hex() == '480100010100', 'Bad request vector')
    require(result(bytes.fromhex('4701'))['status'] == 1, 'Bad global rejection')
    success = bytes.fromhex('47000101070400deadbeef00')
    require(result(success)['success'] == [{'skill': 1, 'level': 7, 'allocated_sp': 4}], 'Bad success layout')
    require(result(bytes.fromhex('470000010102'))['failure'] == [{'skill': 1, 'reason': 2}], 'Bad max-level rejection')
    require(result(bytes.fromhex('4700000101fe'))['failure'][0]['reason'] == 254, 'Unknown reason lost')
    invalid = [success[:i] for i in range(len(success))] + [success + b'\0', bytes.fromhex('470100'), bytes.fromhex('4702'), bytes.fromhex('47000101070400deadbeef010102')]
    for packet in invalid:
        try:
            result(packet)
        except ValueError:
            continue
        raise ValueError('Malformed result accepted')
    print('PASS: archived evidence, synthetic single48 and47 success/rejection/unknown reason; malformed vectors rejected.')
    print('NOT SENT. No current character has been declared eligible; no live upgrade or recovery was performed.')


if __name__ == '__main__':
    main()
