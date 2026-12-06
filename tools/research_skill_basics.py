#!/usr/bin/env python3
"""T045 offline skill evidence. No networking, login, SQL, config or writes.

Default checks use only committed evidence. --full-source additionally checks
explicit original PE/ELF/SCT and four static files in a read-only ext snapshot.
Synthetic request bytes are never sent. This is not a gameplay implementation.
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
from research_inventory import virtual_read, HASHES


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def skill_list(body):
    require(len(body) >= 2 and body[0] == 0x4a, 'Invalid skill list header')
    count = body[1]
    require(count <= 32 and len(body) == 2 + 8 * count, 'Invalid skill count/length')
    result = []
    seen = set()
    for at in range(2, len(body), 8):
        index, level, sp = struct.unpack_from('<BBH', body, at)
        require(1 <= index <= 31 and index not in seen, 'Invalid/duplicate skill index')
        require(level <= 9, 'Unsupported skill level')
        seen.add(index)
        result.append({'skill': index, 'level': level, 'allocated_sp': sp,
                       'opaque_tail_hex': body[at + 4:at + 8].hex()})
    return result


def skill_alarm(body):
    require(len(body) == 8 and body[0] == 0x99, 'Invalid skill alarm')
    packed, code, skill, value = struct.unpack_from('<HBHH', body, 1)
    caster, target, entity = packed >> 13, (packed >> 10) & 7, packed & 1023
    require(caster <= 3 and target <= 4 and 1 <= skill <= 31, 'Invalid skill alarm fields')
    return caster, target, entity, code, skill, value


def skill_broadcast(body):
    require(len(body) == 11 and body[0] == 0x9a, 'Invalid skill broadcast')
    source, target, code, skill, value, level = struct.unpack_from('<HHBHHB', body, 1)
    require(source >> 13 <= 4 and target >> 13 <= 4, 'Invalid creature kind')
    require((source & 8191) < 1024 and (target & 8191) < 1024, 'Invalid creature index')
    require(1 <= skill <= 31 and level <= 9, 'Invalid skill broadcast fields')
    return source, target, code, skill, value, level


def self_heal_request(entity, owner, slot):
    # Explicit synthetic-only builder. Production must obtain private identity
    # from the current GameClient session; never accept it from browser input.
    require(type(entity) is int and 0 <= entity < 1024, 'Invalid entity')
    require(type(owner) is int and 0 <= owner <= 0xffffffff, 'Invalid owner')
    require(type(slot) is int and 0 <= slot <= 255, 'Invalid character slot')
    return struct.pack('<BBBBHIB', 0x98, 3, 6, 3, entity, owner, slot)


def static_files(image):
    from research_hp_item import RawExt
    fs = RawExt(image)
    try:
        result = {}
        for name in ('s_SkillData.frm', 's_SkillData.MYD', 's_SkillProperty.frm', 's_SkillProperty.MYD'):
            inode = 2
            for part in ('var', 'lib', 'mysql', 'S_Data', name):
                data, at = fs.content(inode), 0
                while at < len(data):
                    child, size, length, _ = struct.unpack_from('<IHBB', data, at)
                    require(size >= 8 and at + size <= len(data), 'Invalid ext directory')
                    if child and data[at + 8:at + 8 + length] == part.encode():
                        inode = child
                        break
                    at += size
                else:
                    raise ValueError('Missing static path component: ' + part)
            result[name] = fs.content(inode)
        return result
    finally:
        fs.f.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--full-source', action='store_true')
    for name in ('client', 'server', 'script-root', 'root-image'):
        ap.add_argument('--' + name, type=Path)
    args = ap.parse_args()
    supplied = [args.client, args.server, args.script_root, args.root_image]
    require(all(supplied) if args.full_source else not any(supplied),
            'Use --full-source and all four explicit paths, or no source options')
    text = (ROOT / 'docs/research/skill-basics.md').read_text()
    archive = json.loads(text.split('<!-- T045-ARCHIVE -->\n```json\n')[1].split('\n```')[0])
    require(archive['source_sha256'] == {k: HASHES[k] for k in ('client', 'server')}, 'Source pins differ')
    for anchor in archive['anchors']:
        require(digest(bytes.fromhex(anchor['hex'])) == anchor['sha256'], 'Archive anchor corrupt')
    by_label = {a['label']: bytes.fromhex(a['hex']) for a in archive['anchors']}
    for label, target in (('TX 98 dispatch target', 0x8088955),
                          ('TX 48 dispatch target', 0x80886c9),
                          ('RX 4A dispatch target', 0x414867),
                          ('RX 99 dispatch target', 0x414ba0),
                          ('RX 9A dispatch target', 0x414baf)):
        require(struct.unpack('<I', by_label[label])[0] == target, 'Archived dispatch differs')
    require(by_label['hero 98 encoder and identity branches'].startswith(bytes.fromhex('6898000000')),
            'Archived native opcode differs')
    for fixture in archive['fixtures']:
        raw = (ROOT / fixture['path']).read_bytes()
        require(digest(raw) == fixture['sha256'], 'Fixture changed')
        packets = [bytes.fromhex(r['data']) for r in json.loads(raw)]
        require(not any(b[0] in (0x98, 0x99, 0x9a, 0x95) for b in packets), 'Fixture cast evidence changed')
        if fixture['path'].endswith('entry-packets.json'):
            lists = [b for b in packets if b[0] == 0x4a]
            require(len(lists) == 1 and lists[0].hex() == archive['historical_4a'], 'Historical list changed')
            skills = skill_list(lists[0])
            require([(s['skill'], s['level']) for s in skills] == [tuple(v) for v in archive['historical_skills']], 'Historical skill ownership differs')
            require(bytes.fromhex('465a00') in packets, 'Historical skill points differ')
    for row in archive['healing_rows']:
        raw = bytes.fromhex(row['hex'])
        require(digest(raw) == row['sha256'], 'Static row corrupt')
        require(list(struct.unpack('<6BHII', raw)) == row['values'], 'Static row fields differ')
    if args.full_source:
        blobs = {'client': args.client.read_bytes(), 'server': args.server.read_bytes()}
        for name, blob in blobs.items():
            require(digest(blob) == archive['source_sha256'][name], name + ' SHA differs')
        for a in archive['anchors']:
            raw = bytes.fromhex(a['hex'])
            require(virtual_read(blobs[a['source']], int(a['va'], 16), len(raw)) == raw, a['label'] + ' differs')
        for name, sha in archive['sct_sha256'].items():
            require(digest((args.script_root / name).read_bytes()) == sha, name + ' differs')
        tables = static_files(args.root_image)
        for name, sha in archive['table_sha256'].items():
            require(digest(tables[name]) == sha, name + ' differs')
        for r in archive['healing_rows']:
            require(tables['s_SkillData.MYD'][r['offset']:r['offset'] + 16].hex() == r['hex'], 'Static row offset differs')
        print('Full-source PASS: original PE/ELF anchors, SCT hashes and four static table hashes.')
    else:
        print('Archive-only: original PE/ELF/SCT/static tables NOT reauthenticated; no /tmp required.')
    require(skill_list(b'\x4a\0') == [], 'Empty skill list failed')
    request = self_heal_request(22, 0x12345678, 2)
    require(request.hex() == '9803060316007856341202', 'Request vector differs')
    alarm = bytes.fromhex('99166c0106000000')
    broadcast = bytes.fromhex('9a16601660010600000005')
    require(skill_alarm(alarm) == (3, 3, 22, 1, 6, 0), 'Alarm vector differs')
    require(skill_alarm(alarm[:3] + b'\x04' + alarm[4:])[3] == 4, 'Cooldown code lost')
    require(skill_alarm(alarm[:3] + b'\xfe' + alarm[4:])[3] == 254, 'Unknown code must remain raw')
    require(skill_broadcast(broadcast) == (0x6016, 0x6016, 1, 6, 0, 5), 'Broadcast vector differs')
    malformed = 0
    for parse, good in ((skill_list, bytes.fromhex(archive['historical_4a'])), (skill_alarm, alarm), (skill_broadcast, broadcast)):
        for bad in [good[:i] for i in range(len(good))] + [good + b'\0']:
            try:
                parse(bad)
            except ValueError:
                malformed += 1
            else:
                raise ValueError('Accepted malformed packet')
    for bad in (b'\x4a\x21', b'\x4a\x02' + bytes.fromhex('0605460000000000') * 2,
                b'\x4a\x01' + bytes.fromhex('2005460000000000'),
                b'\x4a\x01' + bytes.fromhex('060a460000000000')):
        try:
            skill_list(bad)
        except ValueError:
            malformed += 1
        else:
            raise ValueError('Accepted invalid skill fields')
    print('PASS: historical 18 skills / 90 SP; synthetic 98/99/9A and', malformed, 'malformed vectors.')
    print('NOT SENT: 9803060316007856341202 (fabricated identity). No live cast/rejection/MP/cooldown/reconnect validation.')


if __name__ == '__main__':
    main()
