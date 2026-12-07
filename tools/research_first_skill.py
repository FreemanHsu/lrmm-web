#!/usr/bin/env python3
"""T418 narrow offline checks. No transport, SQL, Lua execution or writes."""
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


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def learned(body):
    """Synthetic research parser; opaque tail deliberately discarded."""
    require(type(body) is bytes and len(body) == 9 and body[0] == 0x49,
            'Invalid49 type/opcode/length')
    skill, level, sp = struct.unpack_from('<BBH', body, 1)
    require(1 <= skill <= 31 and 0 <= level <= 9, 'Invalid49 fields')
    return dict(skill=skill, level=level, allocated_sp=sp)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full-source', action='store_true')
    args = parser.parse_args()
    text = (ROOT / 'docs/tasks/T418-first-skill.md').read_text()
    a = json.loads(text.split('<!-- T418-ARCHIVE -->\n```json\n')[1].split('\n```')[0])
    require(a['source_sha256'] == {k: HASHES[k] for k in ('client', 'server')}, 'Source pins')
    for window in [*a['anchors'], *a['script']['windows']]:
        require(sha(bytes.fromhex(window['hex'])) == window['sha256'], 'Window integrity')
    from research_basic_shop import lp_fields
    npc = lp_fields(bytes.fromhex(a['npc']['hex']), 10)
    require(npc[0] == '267' and npc[2:] == ['51', '57', '89', '118', '0', '0', '0', '0'], 'NPC candidate')
    if args.full_source:
        from research_npc_dialog import Lua51Reader
        from research_skill_basics import static_files
        from research_hp_item import RawExt, crypt, TABLE
        from research_basic_shop import static_member
        blobs = {'client': CLIENT.read_bytes(), 'server': SERVER.read_bytes()}
        for key, value in blobs.items():
            require(sha(value) == a['source_sha256'][key], 'Original binary SHA')
        for row in a['anchors']:
            raw = bytes.fromhex(row['hex'])
            require(virtual_read(blobs[row['source']], int(row['va'], 16), len(raw)) == raw, 'Original window')
        for row in a['functions']:
            require(sha(virtual_read(blobs[row['source']], int(row['va'], 16), row['length'])) == row['sha256'], 'Function SHA')
        raw = Path(a['script']['path']).read_bytes()
        require(sha(raw) == a['script']['sha256'], 'Lua SHA')
        reader = Lua51Reader(raw)
        top = reader.prototype()
        require(reader.pos == len(raw) and top['code'] == a['script']['top_code']
                and top['constants'] == a['script']['top_constants'], 'Lua binding')
        fun = top['children'][0]
        require(fun['offset'] == 182 and len(fun['code']) == 375
                and sha(struct.pack('<375I', *fun['code'])) == a['script']['code_sha256'], '267 prototype')
        for row in a['script']['windows']:
            code = fun['code'][row['first_pc'] - 1:row['last_pc']]
            require(struct.pack('<' + 'I' * len(code), *code).hex() == row['hex'], 'Lua instruction window')
            require(all(fun['constants'][int(k)] == v for k, v in row['constants'].items()), 'Lua constants')
        image = Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw')
        fs = RawExt(image)
        try:
            npc_raw = static_member(fs, 's_npc.MYD')
            require(sha(npc_raw) == a['npc']['table_sha256'], 'NPC table SHA')
            require(sha(static_member(fs, 's_npc.frm')) == a['npc']['frm_sha256'], 'NPC FRM SHA')
            at = a['npc']['offset']
            require(npc_raw[at:at + len(bytes.fromhex(a['npc']['hex']))].hex() == a['npc']['hex'], 'NPC row')
        finally:
            fs.f.close()
        sct = (CLIENT.parent / 'data/script/N0267.sct').read_bytes()
        require(sha(sct) == a['npc']['sct_sha256'], 'NPC SCT SHA')
        require(crypt(sct, 123, TABLE[500]).decode('gb18030') == '267\t光荣石碑\t56\t5\t0\t51\t0\r\n', 'NPC resource')
        tables = static_files(image)
        require(sha(tables['s_SkillProperty.frm']) == a['property']['frm_sha256'], 'Property FRM SHA')
        require(sha(tables['s_SkillProperty.MYD']) == a['property']['table_sha256'], 'Property MYD SHA')
        require(tables['s_SkillProperty.MYD'][:44].hex() == a['property']['first_block_hex'], 'Property raw block')
        print('PASS: PE/ELF, 4 functions/8 anchors, 267 Lua binding/7 windows, NPC row/SCT and raw property block.')
    else:
        print('Archive-only: original/current runtime configuration NOT checked.')
    good = bytes.fromhex('4901000000deadbeef')
    require(learned(good) == dict(skill=1, level=0, allocated_sp=0), '49 level0')
    require(learned(good[:5] + b'\0' * 4) == learned(good), 'Opaque tail leaked')
    require(learned(bytes.fromhex('491f09ffff00000000'))['allocated_sp'] == 65535, '49 u16')
    bad = [good[:i] for i in range(len(good))] + [good + b'\0', bytearray(good), bytes.fromhex('490000000000000000'), bytes.fromhex('492000000000000000'), bytes.fromhex('49010a000000000000'), b'\x48' + good[1:]]
    for body in bad:
        try:
            learned(body)
        except ValueError:
            continue
        raise ValueError('Invalid49 accepted')
    print(f'PASS: archive integrity,49 synthetic level0/u16/opaque discard,{len(bad)} invalid vectors. NOT SENT; no live learning or persistence claim.')


if __name__ == '__main__':
    main()
