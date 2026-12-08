"""T749 bounded offline evidence. Reads fixed original sources; prints JSON only."""
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from research_inventory import CLIENT, SERVER, CLIENT_ASM, SERVER_ASM, HASHES, virtual_read
from research_skill_basics import static_files
from protocol import crypt, TABLE

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

archives = {}
for name in ('722-fireball-contract', '734-monster-status-contract'):
    path = ROOT/f'docs/tasks/T{name}.md'
    archives[name] = json.loads(path.read_text().split('```json\n')[-1].split('\n```')[0])
blobs = {}
sources = {}
for key,path in dict(client=CLIENT,server=SERVER,client_asm=CLIENT_ASM,server_asm=SERVER_ASM).items():
    raw = path.read_bytes()
    assert sha(raw) == HASHES[key]
    blobs[key] = raw
    sources[key] = dict(path=str(path),sha256=sha(raw))
tables = static_files(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
assert {k:sha(v) for k,v in tables.items()} == archives['722-fireball-contract']['table_sha256']
rows = []
for skill,first,count in ((4,304,6),(8,672,5)):
    for level in range(1,count+1):
        offset = first + 16*(level-1)
        raw = tables['s_SkillData.MYD'][offset:offset+16]
        values = struct.unpack('<6BHII', raw)
        assert values[:3] == (255,skill,level) and values[4:6] == (8,0)
        rows.append(dict(skill=skill,level=level,offset=offset,values=list(values),hex=raw.hex(),sha256=sha(raw)))
properties = []
for name,skill,offset in (('722-fireball-contract',8,308),('734-monster-status-contract',4,132)):
    row = next(r for r in archives[name]['static_rows'] if r['source']=='s_SkillProperty.MYD' and r['offset']==offset)
    raw = bytes.fromhex(row['hex'])
    assert sha(raw)==row['sha256'] and tables[row['source']][offset:offset+len(raw)]==raw
    properties.append(dict(skill=skill,**row))
script_root = CLIENT.parent/'data/script'
scripts = []
for number in [None,*range(130,136),*range(170,176)]:
    path = script_root/('skillinfo.sct' if number is None else f'spl{number}.sct')
    raw=path.read_bytes();lines=crypt(raw,123,TABLE[500]).decode('gb18030').splitlines()
    if number is None:
        assert sha(raw)=='ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899'
        lines=[s for s in lines if s.split() and s.split()[0] in ('4','8')]
    scripts.append(dict(path=str(path),sha256=sha(raw),lines=lines))
windows=[]
for source,label,start,end in (
    ('server','stun success function',0x804de60,0x804de6a),
    ('server','fireball level-dependent success function',0x804dee0,0x804df21),
    ('server','fireball level-dependent damage function',0x804e090,0x804e0b3),
    ('client','skill-level script selection',0x41aab7,0x41aafa),
    ('client','fireball only lv5 adds spl175',0x41acc2,0x41ace7),
    ('client','stun result mode and shared creation',0x41aeaa,0x41af1a),
):
    raw=virtual_read(blobs[source],start,end-start)
    lines=[]
    for line in blobs[source+'_asm'].decode().splitlines():
        m=re.match(r'\s*([0-9a-f]{6,8})(?::| )',line)
        if m and start<=int(m.group(1),16)<end:lines.append(line)
    windows.append(dict(source=source,label=label,va=hex(start),end_exclusive=hex(end),hex=raw.hex(),sha256=sha(raw),disassembly=lines))
result=dict(baseline='d5d7310',offline_only=True,live_verified=False,sources=sources,
    static_source='/Users/jun/Documents/lrmm/server-test/run/root-read.raw',
    table_sha256={k:sha(v) for k,v in tables.items()},rows=rows,properties=properties,scripts=scripts,windows=windows)
print(json.dumps(result,ensure_ascii=False,indent=2))
