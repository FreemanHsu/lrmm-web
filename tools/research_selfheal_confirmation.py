#!/usr/bin/env python3
"""T053 research-only archive/confirmation checks; no network, SQL, config or writes.

No 98 builder and no actual identity. Default requires only repository evidence;
--full-source reauthenticates explicit PE/ELF and whitelisted static table files.
"""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from research_inventory import HASHES, virtual_read
from research_skill_basics import skill_alarm, static_files


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def own_stats(body):
    """Only exact own BD/BC layouts; index13=maxMP. No generic entity parser."""
    if body[:2] == b'\xbd\x03':
        require(len(body) == 5 and body[2] < 14, 'Invalid own BD')
        return {body[2]: int.from_bytes(body[3:], 'little')}
    if body[:2] == b'\xbc\x03':
        require(len(body) == 33, 'Invalid own BC')
        return dict(enumerate(struct.unpack_from('<14H', body, 2)))
    raise ValueError('Not supported own stats')


class Observation:
    """Small research predicate, NOT production concurrency or protocol logic."""
    def __init__(self):
        self.epoch, self.client, self.entity, self.barrier = 7, 'synthetic-client', 22, 10
        self.hp = self.mp = self.success = False
        self.state = 'pending'

    def observe(self, body, seq, epoch=7, client='synthetic-client'):
        if self.state != 'pending' or epoch != self.epoch or client != self.client or seq <= self.barrier:
            return self.state
        if body[:2] in (b'\xbd\x03', b'\xbc\x03'):
            values = own_stats(body)
            self.hp |= 10 in values
            self.mp |= 11 in values
        elif body[:1] == b'\x99':
            caster, target, entity, code, skill, _opaque_value = skill_alarm(body)
            if (caster, target, entity, skill) != (3, 3, self.entity, 6):
                return self.state
            if code == 1:
                self.success = True
            elif code in (2, 4, 6):
                self.state = 'conflict' if self.success else 'rejected'
            else:
                self.state = 'unconfirmed'
        # 9A has no confirmation role for own fixed6.
        if self.state == 'pending' and self.success and self.hp and self.mp:
            self.state = 'confirmed'
        return self.state


def verify_predicate():
    hp = bytes.fromhex('bd030ae803')  # fullHP remains1000
    mp = bytes.fromhex('bd030b8200')  # synthetic130
    alarm = bytes.fromhex('99166c0106000000')
    broadcast = bytes.fromhex('9a16601660010600000005')
    cases = 0
    for order in itertools.permutations((hp, mp, alarm)):
        o = Observation()
        for n, body in enumerate(order, 11):
            o.observe(body, n)
        require(o.state == 'confirmed', 'Order-independent observation failed')
        cases += 1
    for subset in ((alarm,), (hp, mp), (hp, alarm), (mp, alarm), (broadcast, hp, mp)):
        o = Observation()
        for n, body in enumerate(subset, 11):
            o.observe(body, n)
        require(o.state == 'pending', 'Partial evidence confirmed')
        cases += 1
    for code in (2, 4, 6):
        for opaque in (0, 1, 65535):
            o = Observation()
            # Natural vitals need not conflict with a true precondition rejection.
            o.observe(hp, 11)
            o.observe(mp, 12)
            b = alarm[:3] + bytes([code]) + alarm[4:6] + struct.pack('<H', opaque)
            require(o.observe(b, 13) == 'rejected', 'Rejected value affected outcome')
            cases += 1
    for code in (0, 3, 5, 9, 14, 255):
        o = Observation()
        require(o.observe(alarm[:3] + bytes([code]) + alarm[4:], 11) == 'unconfirmed', 'Unknown failure presumed harmless')
        cases += 1
    for kwargs in ({'epoch': 6}, {'client': 'old-client'}, {'seq': 10}):
        o = Observation()
        o.observe(hp, 11)
        o.observe(mp, 12)
        args = {'seq': 13, **kwargs}
        require(o.observe(alarm, **args) == 'pending', 'Stale event confirmed')
        cases += 1
    for packed, skill in ((0x6c17, 6), (0x6816, 6), (0x4c16, 6), (0x6c16, 7)):
        o = Observation()
        o.observe(hp, 11)
        o.observe(mp, 12)
        require(o.observe(struct.pack('<BHBHH', 0x99, packed, 1, skill, 0), 13) == 'pending', 'Foreign alarm confirmed')
        cases += 1
    values = [0] * 14
    values[10:14] = [1000, 130, 1000, 500]
    bc = b'\xbc\x03' + struct.pack('<14H', *values) + b'\0\0\0'
    o = Observation()
    o.observe(alarm, 11)
    require(o.observe(bc, 12) == 'confirmed', 'Full stats not observed')
    require(own_stats(bc)[13] == 500 and own_stats(mp)[11] == 130, 'Stat mapping failed')
    cases += 1
    o = Observation()
    o.observe(alarm, 11)
    require(o.observe(alarm[:3] + b'\x04' + alarm[4:], 12) == 'conflict', 'Contradictory alarm lost')
    cases += 1
    bad_count = 0
    for good in (hp, mp, bc):
        for bad in [good[:i] for i in range(len(good))] + [good + b'\0', good + b'\0\0']:
            try:
                own_stats(bad)
            except ValueError:
                bad_count += 1
            else:
                raise ValueError('Malformed own stats accepted')
    # Formula0 -> wrapper1 -> saturating addition -> SetAsyncSTS cap.
    # This arithmetic demonstrates the code path, not measured runtime HP.
    for max_hp in (1, 1000, 65535):
        raw_positive = 0
        wrapped_positive = max(1, raw_positive)
        hp_after = min(max_hp, min(65535, max_hp + wrapped_positive))
        require(hp_after == max_hp and wrapped_positive != 0, 'FullHP path differs')
        cases += 1
    print(f'PASS: {cases} synthetic predicate/arithmetic cases; {bad_count} malformed stats rejected; no 98 created/sent.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--full-source', action='store_true')
    for key in ('client', 'server', 'root-image'):
        ap.add_argument('--' + key, type=Path)
    args = ap.parse_args()
    supplied = (args.client, args.server, args.root_image)
    require(all(supplied) if args.full_source else not any(supplied), 'Provide --full-source with all paths, or none')
    report = (ROOT / 'docs/research/selfheal-confirmation.md').read_text()
    archive = json.loads(report.split('<!-- T053-ARCHIVE -->\n```json\n')[1].split('\n```')[0])
    require(archive['source_sha256'] == {k: HASHES[k] for k in ('client', 'server')}, 'Source pins differ')
    for a in archive['anchors']:
        require(digest(bytes.fromhex(a['hex'])) == a['sha256'], 'Corrupt anchor: ' + a['label'])
    for row in archive['static_rows']:
        require(digest(bytes.fromhex(row['hex'])) == row['sha256'], 'Corrupt static row')
    by_label = {a['label']: bytes.fromhex(a['hex']) for a in archive['anchors']}
    require(by_label['positive zero becomes one'].startswith(bytes.fromhex('8b451cb201668910')), 'Zero wrapper differs')
    require(by_label['broadcast excludes source'].startswith(bytes.fromhex('0fb7431039f8740f')), 'Broadcast exclusion differs')
    require(by_label['healing callback'].startswith(bytes.fromhex('c7813002000040e10408')), 'Healing callback differs')
    row = bytes.fromhex(archive['static_rows'][0]['hex'])
    require(row[:4] == bytes.fromhex('03002701') and row[4:7] == bytes.fromhex('8a0206'), 'Pinned property block differs')
    require(row[-9:] == bytes.fromhex('010a05067017000000'), 'Pinned property suffix differs')
    if args.full_source:
        blobs = {'client': args.client.read_bytes(), 'server': args.server.read_bytes()}
        for key, blob in blobs.items():
            require(digest(blob) == archive['source_sha256'][key], key + ' SHA differs')
        for a in archive['anchors']:
            raw = bytes.fromhex(a['hex'])
            require(virtual_read(blobs[a['source']], int(a['va'], 16), len(raw)) == raw, 'Source window differs: ' + a['label'])
        tables = static_files(args.root_image)
        for name, sha in archive['table_sha256'].items():
            require(digest(tables[name]) == sha, 'Static table differs: ' + name)
        for row in archive['static_rows']:
            raw = bytes.fromhex(row['hex'])
            require(tables[row['table']][row['offset']:row['offset'] + len(raw)] == raw, 'Static row offset differs')
        print('Full-source PASS: original PE/ELF SHA and all windows; four static tables and scoped rows.')
    else:
        print('Archive-only: source PE/ELF and static tables NOT reauthenticated; no /tmp dependency.')
    print(f"PASS: {len(archive['anchors'])} archived code windows and {len(archive['static_rows'])} static rows.")
    verify_predicate()
    print('No live cast/rejection/order validation. Static MP70/CD4000 is not runtime configuration.')


if __name__ == '__main__':
    main()
