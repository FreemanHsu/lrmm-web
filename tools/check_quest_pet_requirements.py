"""Recheck the pinned 1707 offline snapshot. No server access or Lua execution."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys

from research_npc_dialog import LUA_OPS, Lua51Reader

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from research.s0.b.schema import read


def checked(name, digest):
    data = read('cat /root/mm2/server/zs1/' + name)
    if sha256(data).hexdigest() != digest:
        raise ValueError('Snapshot mismatch: ' + name)
    return data


def script(name, digest):
    raw = checked('script/' + name + '.lua', digest)
    program = Lua51Reader(raw).prototype()['children'][0]
    result = {}
    for pc, word in enumerate(program['code'], 1):
        op = LUA_OPS[word & 63]
        bx = word >> 14
        c = (word >> 14) & 511
        if op in ('GETGLOBAL', 'LOADK'):
            value = program['constants'][bx]
        elif op in ('EQ', 'LT') and c >= 256:
            value = program['constants'][c - 256]
        elif op == 'LT' and word >> 23 >= 256:
            value = (word >> 6 & 255, program['constants'][(word >> 23) - 256], c)
        elif op == 'RETURN':
            value = (word >> 6 & 255, word >> 23)
        elif op == 'JMP':
            value = pc + bx - 131070
        elif op == 'CALL':
            value = (word >> 23, c)
        else:
            value = None
        result[pc] = op, value
    return result


def check_scripts():
    d = script('quest23_迪特专用任务', 'c03e7c9a955e48fd7699b48b472b7703e1de5c7372e5f6c0804b8431baf7704d')
    g = script('quest28_合成工会任务', '6d88c9d9f9ec7571f76e439a34aa42d138a51292370ca19d984710faa6110d80')
    assert (d[2], d[3], d[4]) == (('GETGLOBAL', 'req'), ('EQ', 1), ('JMP', 253))
    initial = [d[i] for i in range(5, 253)]
    assert {v for op, v in initial if op == 'GETGLOBAL'} == {
        'GetHeroType', 'GetSwitchCount', 'GetHeroLv', 'GetHench'}
    assert all(5 <= v <= 252 or v == 575 for op, v in initial if op == 'JMP')
    assert d[575][0] == 'RETURN'
    assert d[67] == ('LT', 30) and d[75] == ('LT', 1) and d[76] == ('JMP', 82)
    assert '1级红蝙蝠龙' in d[79][1] and d[85] == ('LOADK', 12)
    assert d[303] == ('GETGLOBAL', 'AddSwitchCount') and d[305] == ('LOADK', 281)
    # The two read-only menus depend on switch 281. A missing pet alone
    # does not identify the second menu or prove that a reward was granted.
    assert d[58] == ('GETGLOBAL', 'GetSwitchCount') and d[60] == ('LOADK', 281)
    assert d[62] == ('LT', 1) and d[63] == ('JMP', 89)
    assert d[86] == ('LOADK', '给你1级红蝙蝠龙') and d[92] == ('LOADK', 22)
    assert d[93] == ('LOADK', '好的')
    for pc, digest in ((84, 'df997ccee75efff1'), (91, '293670a05a26b68b')):
        assert d[pc][0] == 'LOADK' and sha256(d[pc][1].encode()).hexdigest()[:16] == digest
    assert d[301] == ('EQ', 12) and d[302] == ('JMP', 316)
    assert d[306] == ('LOADK', 1) and d[307] == ('CALL', (4, 1))
    assert d[313] == ('LOADK', 0) and d[314] == ('RETURN', (2, 2))
    assert d[317] == ('EQ', 22) and d[318] == ('JMP', 355)
    # Lua 5.1 LT A=0, B=K(19), C=R2. Only <=19 occupied enters the grant.
    assert d[319] == ('GETGLOBAL', 'GetOccupiedHenchPocket') and d[321] == ('LOADK', 1)
    assert d[322] == ('CALL', (3, 2)) and d[323] == ('LT', (0, 19, 2))
    assert d[324] == ('JMP', 330) and d[327] == ('LOADK', '宠物背包空间不够')
    assert d[328] == ('RETURN', (2, 4))
    assert d[330] == ('GETGLOBAL', 'EndQuest') and d[332] == ('LOADK', 115)
    assert d[334] == ('GETGLOBAL', 'StartQuest') and d[336] == ('LOADK', 116)
    assert d[338] == ('GETGLOBAL', 'AddSwitchCount') and d[340] == ('LOADK', 282)
    assert d[341] == ('LOADK', 1) and d[343] == ('GETGLOBAL', 'AddHeroExp')
    assert d[345] == ('LOADK', 20000) and d[347] == ('GETGLOBAL', 'AddHench')
    assert d[349] == ('LOADK', 489) and d[350] == ('LOADK', 1)
    assert [d[i] for i in (333,337,342,346,351)] == [
        ('CALL', (n, 1)) for n in (3,3,4,3,4)]
    assert d[352] == ('LOADK', 0) and d[353] == ('RETURN', (2, 2))
    for code, get, remove, species, level in ((d, 69, 308, 488, 26), (g, 122, 135, 61, 1)):
        assert code[get] == ('GETGLOBAL', 'GetHench')
        assert [code[get+i] for i in (2, 3, 4)] == [('LOADK', v) for v in (1, species, level)]
        assert code[get+5] == ('CALL', (5, 2))
        assert code[remove] == ('GETGLOBAL', 'AddHench')
        assert [code[remove+i] for i in (2, 3, 4)] == [('LOADK', species), ('LOADK', -1), ('CALL', (4, 1))]


def check_pocket():
    data = checked('ZoneServer', '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb')
    asm = subprocess.check_output(['/usr/bin/objdump', '-d', '-C', '--no-show-raw-insn', '-'],
                                  input=data).decode('ascii', 'replace')
    # Anchor the interpretation to this exact build and the local LLVM AT&T printer.
    anchors = {
        '8077221': 'XHERO::GetHench(', '809a787': 'je 0x809a7ce',
        '809a7d4': 'addl $0x4ac', '809a7da': 'cmpl $0x5d70',
        '809a7e2': 'cmpb $0x0, 0x1214', '809a7ec': 'cmpw %bx, 0x1222',
        '809a7f6': 'cmpw %si, 0x1242', '809a7fe': 'sbbb $-0x1, %al',
        '809528b': 'movzwl 0x2e(%esi), %eax', '809529b': 'movw %ax, 0x23(%ebx)',
        '80770d6': 'XHERO::Q_AddPocketHench(', '80b7745': 'jle 0x80b7988',
        '80b79a2': 'cmpb $0x0, 0x1214', '80b79ab': 'cmpw %di, 0x1222',
        '80b7a75': 'XHERO::RemoveMyPocketHench(', '809e19a': 'movb $0x0, 0x1214',
        '80b7a7a': 'cmpl $0x14, %esi', '80b7a7d': 'jne 0x80b79a2'}
    instructions = {pc: ' '.join(line.split()) for pc, line in
                    re.findall(r'^ +([0-9a-f]+):(.+)$', asm, re.MULTILINE) if pc in anchors}
    for pc, part in anchors.items():
        if part not in instructions.get(pc, ''):
            raise ValueError('Unverified instruction at ' + pc)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    check_scripts()
    check_pocket()
    print('D008/D013 and pocket loop anchors verified. Static evidence only.')
