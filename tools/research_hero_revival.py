#!/usr/bin/env python3
"""T761: offline read-only original-source probe; writes only var/t761-revival."""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / 'tools'), str(REPO / 'gateway')]
from research_inventory import virtual_read, HASHES
from protocol import crypt, TABLE

CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
SOURCES = {
    'client': CLIENT / 'MixMaster.exe',
    'client_asm': Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt'),
    'server': REPO / 'var/milestone-archives/t570/ZoneServer',
    'server_asm': REPO / 'var/milestone-archives/t570/ZoneServer.asm',
}
WINDOWS = {
    'client_asm': [(0x40dc00, 0x40df71), (0x41bbb0, 0x41bc08),
                   (0x460a70, 0x460b0a), (0x46bff0, 0x46c03c),
                   (0x46eb6c, 0x46ec3f), (0x48c33c, 0x48c3ac)],
    'server_asm': [(0x809cb10, 0x809cb89), (0x80a0d60, 0x80a0e85),
                   (0x80a3430, 0x80a34f8), (0x80a5610, 0x80a5715),
                   (0x80acca0, 0x80acd32), (0x80aced6, 0x80ad037),
                   (0x80ad110, 0x80ad130), (0x80b4110, 0x80b4192),
                   (0x80b4ad0, 0x80b4b0b), (0x80cda50, 0x80cdaea),
                   (0x80ce2b0, 0x80ce31c), (0x80d3c77, 0x80d3cb9),
                   (0x80d3fad, 0x80d3ff2), (0x80d403e, 0x80d404b),
                   (0x80d4060, 0x80d4290), (0x80df3f0, 0x80df410)],
}


def main():
    out = REPO / 'var/t761-revival'
    data = {k: p.read_bytes() for k, p in SOURCES.items()}
    sha = lambda b: hashlib.sha256(b).hexdigest()
    for key, content in data.items():
        if sha(content) != HASHES[key]:
            raise ValueError(f'Original source mismatch: {key}')
    dispatch = struct.unpack('<I', virtual_read(data['server'],
                            0x812cdd8 + 4 * (0xc0 - 0x3f), 4))[0]
    assert dispatch == 0x8088ac5
    rate_bytes = virtual_read(data['server'], 0x8127bbc, 4)
    assert rate_bytes.hex() == 'cdcccc3d'
    messages_raw = (CLIENT / 'data/script/gamemessage.sct').read_bytes()
    messages = crypt(messages_raw, 123, TABLE[500]).decode('gb18030')
    selected = [line for line in messages.splitlines()
                if line.split('\t')[0] in ['25', '26', '27']]
    assert len(selected) == 3
    report = {'scope': 'offline static sources only; no game/network/SQL/cache operations',
              'sources': {k: {'path': str(SOURCES[k]), 'sha256': sha(v)}
                          for k, v in data.items()},
              'gamemessage_sha256': sha(messages_raw), 'messages': selected,
              'request_hex': 'c0', 'dispatch': hex(dispatch),
              'penalty_float32_hex': rate_bytes.hex(),
              'penalty_float32': struct.unpack('<f', rate_bytes)[0],
              'windows': {k: [[hex(a), hex(b)] for a, b in v]
                          for k, v in WINDOWS.items()}}
    out.mkdir(parents=True, exist_ok=True)
    excerpts = []
    for key, windows in WINDOWS.items():
        lines = data[key].decode().splitlines()
        for start, end in windows:
            excerpts.append(f'\n{key}: {start:#x}..{end:#x}')
            found = []
            for line in lines:
                m = re.match(r'\s*([0-9a-fA-F]{7,8})(?:\s|:)', line)
                if m and start <= int(m[1], 16) < end:
                    found.append(line)
            assert found, (key, start)
            excerpts.extend(found)
    excerpt_bytes = ('\n'.join(excerpts) + '\n').encode()
    (out / 'source-excerpts.txt').write_bytes(excerpt_bytes)
    report['excerpts_sha256'] = sha(excerpt_bytes)
    body = (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode()
    (out / 'report.json').write_bytes(body)
    print(json.dumps({'report_sha256': sha(body), 'excerpts_sha256': sha(excerpt_bytes),
                      'output': str(out)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
