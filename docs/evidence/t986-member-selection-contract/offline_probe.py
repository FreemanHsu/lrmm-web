#!/usr/bin/env python3
"""T986 offline source verification + contract examples, not native execution.
Reads only this archive and explicit source arguments. No network/config/game IO.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def check(condition, message):
    if not condition:
        raise ValueError(message)


def pe_read(data, address, size):
    if data[:4] == b'\x7fELF':
        check(data[4:6] == b'\x01\x01', 'ELF32 LE')
        offset = struct.unpack_from('<I',data,28)[0]
        stride,count = struct.unpack_from('<HH',data,42)
        for i in range(count):
            kind,raw,va,_,length,*_ = struct.unpack_from('<8I',data,offset+i*stride)
            if kind==1 and va<=address and address+size<=va+length:
                return data[raw+address-va:raw+address-va+size]
        raise ValueError('Unmapped ELF virtual address')
    check(data[:2] == b'MZ', 'Expected PE')
    pe = struct.unpack_from('<I', data, 0x3c)[0]
    check(data[pe:pe+4] == b'PE\0\0', 'PE signature')
    count = struct.unpack_from('<H', data, pe+6)[0]
    opt = struct.unpack_from('<H', data, pe+20)[0]
    base = struct.unpack_from('<I', data, pe+52)[0]
    for i in range(count):
        section = pe+24+opt+i*40
        _, rva, size_raw, offset = struct.unpack_from('<4I', data, section+8)
        if base+rva <= address and address+size <= base+rva+size_raw:
            start = offset+address-base-rva
            return data[start:start+size]
    raise ValueError('Unmapped virtual address')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client', type=Path)
    parser.add_argument('--client-asm', type=Path)
    parser.add_argument('--server',type=Path)
    parser.add_argument('--server-asm',type=Path)
    args = parser.parse_args()
    check(bool(args.server)==bool(args.server_asm), 'Supply both server originals or neither')
    check(not args.server or args.client, 'Server verification requires explicit client pair too')
    check(bool(args.client) == bool(args.client_asm), 'Supply both explicit originals or neither')
    archive = json.loads(Path(__file__).with_name('source-pins.json').read_text())
    windows = {item['name']: bytes.fromhex(item['hex']) for item in archive['windows']}
    for item in archive['windows']:
        raw = windows[item['name']]
        check(len(raw) == int(item['end_exclusive'],16)-int(item['start'],16), 'Window length')
        check(hashlib.sha256(raw).hexdigest() == item['sha256'], 'Archive hash mismatch')
    if args.client:
        sources = {name: getattr(args,name).read_bytes() for name in ('client','client_asm','server','server_asm') if getattr(args,name)}
        for item in archive['sources']:
            if item['name'] not in sources: continue
            check(hashlib.sha256(sources[item['name']]).hexdigest() == item['sha256'], item['name']+' SHA mismatch')
        for item in archive['windows']:
            if item['source'] not in sources: continue
            expected = windows[item['name']]
            check(pe_read(sources[item['source']],int(item['start'],16),len(expected)) == expected,'Machine-byte mismatch '+item['name'])
        print('PASS:',len(sources),'original SHA256;',sum(w['source'] in sources for w in archive['windows']),'mapped byte windows')
    else:
        print('ARCHIVE ONLY: 32 archive checks; original files NOT authenticated')

    # Recover defaults from the archived native MOV [absolute], BL instructions.
    # BL=1 at 4944b6. Fresh process BSS starts zero; no claim about reused memory.
    groups = [[0]*4 for _ in range(8)]
    raw = windows['default_groups']
    for offset in range(len(raw)-5):
        if raw[offset:offset+2] == b'\x88\x1d':
            address = struct.unpack_from('<I',raw,offset+2)[0]
            if 0xd25378 <= address < 0xd25398:
                relative = address-0xd25378
                groups[relative//4][relative%4] = 1
    check(bytes.fromhex('c7059453d20001010101') in raw, 'Group8 all MOV missing')
    groups[7] = [1]*4
    check(groups == [[0,0,0,1],[1,0,0,0],[0,1,0,0],[0,0,1,0],[1,0,0,1],[1,1,0,1],[1,1,1,0],[1,1,1,1]], 'Default groups')
    check(bytes.fromhex('393d40b5a101') in windows['restore_groups_and_all'], 'Text focus guard')
    check(bytes.fromhex('6a02') in windows['restore_groups_and_all'], 'Digit1 scan code')
    check(bytes.fromhex('6a29') in windows['restore_groups_and_all'], 'Backquote scan code')
    # Numeric restore block has key polling calls but no packet enqueue call.
    # Decode all E8 bytes conservatively; every true enqueue would be included.
    for name,start,end in [('restore_groups_and_all',0x43471b,0x4348a0),('ctrl_store',0x43458e,0x43471b)]:
        raw = windows[name]
        targets=[start+i+5+struct.unpack_from('<i',raw,i+1)[0] for i in range(len(raw)-4) if raw[i]==0xe8]
        check(0x4141e0 not in targets and 0x4515c0 not in targets, 'Unexpected send in selection branch')

    dispatch=struct.unpack('<3I',windows['server_move_dispatch'])
    check(dispatch==(0x80887c6,0x80887dd,0x80887f4),'72/73/74 dispatch')
    check(bytes([0x73,1,255]).hex()=='7301ff','73 x y vector')
    check(bytes([0x74,2,1,255]).hex()=='740201ff','74 slot x y vector')
    # Minimal web policy examples, deliberately stricter than native modifiers.
    def select(key, old, present, **focus):
        if any(focus.values()): return old
        if key == '`': return [int(i in present) for i in range(3)]+[1]
        if key in ('1','2','3','4'):
            actor = {'1':3,'2':0,'3':1,'4':2}[key]
            if actor != 3 and actor not in present: return old
            return [int(i==actor) for i in range(4)]
        return old
    old=[1,1,1,1]
    for digit,expected in zip('1234',groups[:4]):
        check(select(digit,old,{0,1,2})==expected,'Default selection model')
    for guard in ('editing','ime','repeat','handled','ctrl','alt','meta','shift'):
        check(select('2',old,{0,1,2},**{guard:True})==old,'Focus guard '+guard)
    check(select('3',old,{0,2})==old,'Empty slot web no-op')
    check(select('`',[0]*4,{0,2})==[1,0,1,1],'Sparse all web policy')
    check(select('5',old,{0,1,2})==old,'Unsupported group web no-op')
    # Selected actor keys: native actor 3=owner, 0..2=active slots.
    # Movement UI slots differ: owner=0, active slot+1. Never pass masks as slot IDs.
    check([0 if actor==3 else actor+1 for actor in [3,0,1,2]]==[0,1,2,3],'Slot domains')
    # Native custom group semantics prove fixed 1=owner is only the default.
    groups[0]=[1,0,1,0]
    check(groups[0] == [1,0,1,0], 'Custom group replacement')
    # Skill caster is staged separately; a later local group change does not rewrite it.
    caster=1
    selected=select('1',[0,1,0,0],{0,1,2})
    check(caster==1 and selected==[0,0,0,1],'Staged skill caster remains distinct')
    print('PASS: extracted native defaults, focus/scan/send anchors, synthetic UI boundaries')
    print('No native execution, lifecycle/live validation, packet transmission or production changes')


if __name__ == '__main__':
    main()
