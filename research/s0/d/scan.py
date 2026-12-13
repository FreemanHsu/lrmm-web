"""S0-D read-only static Lua survey. No VM. No writes unless --write."""
import argparse
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
IMG = '/Users/jun/Documents/lrmm/server-test/run/root-read.raw'
DIR = '/root/mm2/server/zs1/script'
DBG = '/opt/homebrew/opt/e2fsprogs/sbin/debugfs'
READER = ROOT / 'tools/research_npc_dialog.py'


def debug(command):
    return subprocess.run([DBG, '-R', command, IMG], capture_output=True, check=True).stdout


def members():
    for line in sorted(debug(f'ls -p {DIR}').decode().splitlines()):
        if not line:
            continue
        _, ino, mode, _, _, name, size, _ = line.split('/')
        if name in ('.', '..'):
            continue
        assert mode.startswith('10') and name.endswith('.lua'), name
        data = debug(f'cat <{int(ino)}>')
        assert len(data) == int(size) > 0
        yield name, data

import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'tools'))
from research_npc_dialog import Lua51Reader, LUA_OPS
sys.path.insert(0, str(HERE.parent / 'c'))
from snapshot import RawExt, IMAGE
from rows import read

CAT = 'docs/original-client/resources/'
NPC = re.compile(r'NPC_QUEST_(\d+)$')
TOKEN = re.compile(r"""--.*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'""")
FUNC = re.compile(r'\bfunction\s+([a-zA-Z_]\w*)\s*\(')
CALL = re.compile(r'\b([A-Za-z_]\w*)\s*\(([^()]*)\)')
REQ = re.compile(r'\b(?:req|reqNumber)\s*==\s*(\d+)')
LOG = ('StartQuest', 'EndQuest')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def literal(v):
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return 'str' if isinstance(v, str) else str(v)


def function(key, name, first, last):
    npc = NPC.fullmatch(name)
    return dict(key=key, name=name, npc=str(int(npc[1])) if npc else '',
                lines=f'{first}-{last}', strings=0, gp=[], returns=0, selectors=[], comments=[],
                calls=[], tests=[], refs=set())


def source(data):
    lines = data.decode('gb18030').splitlines()
    result = []
    for n, line in enumerate(lines, 1):
        assert '[[' not in line
        tokens = TOKEN.findall(line)
        code = TOKEN.sub(lambda m: '' if m[0].startswith('--') else 'str', line)
        assert not re.search(r"""['"]""", code)
        match = FUNC.search(code)
        if match:
            if result:
                result[-1]['lines'] = result[-1]['lines'].split('-')[0] + '-' + str(n-1)
            f = function(str(len(result)+1), match[1], n, len(lines))
            result.append(f)
            code = code[code.index(')', match.end()) + 1:]
        if not result:
            assert not code.strip()
            continue
        for token in tokens:
            if not token.startswith('--'):
                f['gp'] += [f'L{n}={amount}' for amount in re.findall(r'(\d+)\s*GP', token, re.I)]
        f['strings'] += sum(not t.startswith('--') for t in tokens)
        f['returns'] += len(re.findall(r'\breturn\b', code))
        f['selectors'] += [f'{n}={r}' for r in REQ.findall(code)]
        for token in tokens:
            if token.startswith('--'):
                f['comments'] += [f'{n}:{x[1]}' for x in CALL.finditer(token)]
        # Innermost simple calls first. Parentheses used only for grouping also occur.
        while '(' in code:
            inner = re.search(r'([A-Za-z_]\w*)?\s*\(([^()]*)\)', code)
            assert inner, (n, code)
            api, args = inner.groups()
            if api and api not in {'function', 'if', 'then', 'and', 'or', 'elseif', 'while', 'not', 'return'}:
                args = re.sub(r'\s+', '', args)
                assert re.fullmatch(r'[a-zA-Z_0-9,?.+*/\[\]-]*', args), args
                f['calls'].append((n, api, args))
                cmp = re.match(r'\s*([~=<>]=?|==)\s*(-?\d+)', code[inner.end():])
                if cmp:
                    f['tests'].append(f'{n}{cmp[1]}{cmp[2]}')
            code = code[:inner.start()] + '?' + code[inner.end():]
    return result


def instructions(p, key='0', name='chunk'):
    k, code = p['constants'], p['code']
    f = function(key, name, p['first'], p['last'])
    f['strings'] = sum(isinstance(v, str) for v in k)
    for index, v in enumerate(k):
        if isinstance(v, str):
            f['gp'] += [f'K{index}={amount}' for amount in re.findall(r'(\d+)\s*GP', v, re.I)]
    out = [f]
    names = {}
    # Each basic block starts with unknown registers. Do not carry a literal over a join.
    targets = set()
    for pc, w in enumerate(code, 1):
        op = w & 63
        if op in (22, 31, 32):
            dest = pc + 1 + (w >> 14) - 131071
            assert 1 <= dest <= len(code)
            targets.add(dest)
        if op in (23, 24, 25, 26, 27, 33) or op == 2 and (w >> 14) & 511:
            targets.add(pc + 2)
    regs = {}
    skip = 0
    for pc, w in enumerate(code, 1):
        if pc <= skip:
            assert w & 63 in (0, 4)
            continue
        op, a, b, c, bx = w & 63, w >> 6 & 255, w >> 23, w >> 14 & 511, w >> 14
        if pc in targets:
            regs.clear()
        def reg(r):
            return regs.get(r, '?')
        def rk(r):
            return literal(k[r-256]) if r >= 256 else reg(r)
        if op == 0:
            regs[a] = reg(b)
            if regs[a] == '?':
                live = [v for v,start,end in p['locals'] if start <= pc-1 < end]
                if b < len(live):
                    regs[a] = '%' + live[b]
        elif op == 1:
            regs[a] = literal(k[bx])
        elif op == 5:
            regs[a] = '$' + k[bx]
            f['refs'].add(k[bx])
        elif op == 4:
            regs[a] = '@' + (p['upvalues'][b] if b < len(p['upvalues']) else str(b))
        elif op == 6:
            regs[a] = reg(b) + '.' + k[c-256] if c >= 256 and isinstance(k[c-256], str) and re.fullmatch(r'\w+', k[c-256]) else '?'
        elif op == 7:
            if reg(a).startswith('#'):
                names[int(reg(a)[1:])] = k[bx]
        elif op == 36:
            regs[a] = '#' + str(bx)
            skip = pc + p['children'][bx]['attrs'][0]
        elif op in (23, 24, 25):
            left, right = rk(b), rk(c)
            if op == 23 and left.lower() in ('$req','$reqnumber') and right.isdigit():
                f['selectors'].append(f'{pc}={right}')
            if left.startswith('!') and re.fullmatch(r'-?\d+', right):
                f['tests'].append(left[1:] + ['==','<','<='][op-23] + right + f'/{a}')
        elif op in (28, 29):
            api = reg(a).removeprefix('$')
            args = ','.join('?' if reg(r).startswith('!') else reg(r) for r in range(a+1,a+b)) if b else '...'
            f['calls'].append((pc, api, args))
            regs = {r: v for r,v in regs.items() if r < a}
            if c == 2:
                regs[a] = '!' + str(pc)
        elif op == 30:
            f['returns'] += 1
            regs.clear()
        elif op == 18:
            regs[a] = str(-int(reg(b))) if re.fullmatch(r'-?\d+', reg(b)) else '?'
        elif op in (22, 31, 32, 33):
            regs.clear()
        elif op not in (8, 9, 35):
            assert op < len(LUA_OPS) and not (op == 34 and c == 0)
            for r in range(a, b+1 if op==3 else a+2 if op==11 else a+1):
                regs.pop(r, None)
    for i, child in enumerate(p['children']):
        out.extend(instructions(child, key + '.' + str(i+1), names.get(i, 'local')))
    return out


def parse(data):
    if data.startswith(b'\x1b'):
        reader = Lua51Reader(data)
        p = reader.prototype()
        assert reader.pos == len(data)
        return 'lua51', instructions(p)
    return 'source', source(data)


def table(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def catalog(name, key):
    rows = list(csv.DictReader((ROOT / CAT / name).read_text().splitlines(), delimiter='\t'))
    result = {row[key]: row for row in rows}
    assert len(result) == len(rows)
    return result


def api_group(api):
    if api.startswith(('@','%','?','#')) or api == 'checkruinpass':
        return 'helper_or_indirect'
    if api in LOG:
        return 'quest_log'
    if api.startswith('Get') or api in ('CheckItemPocket','ItemOrderMatch'):
        return 'query'
    if api.startswith('math.') or api == 'SetRandom':
        return 'calculation'
    if 'Switch' in api:
        return 'switch_candidate'
    if api in ('MoveZone','SetReviveZone','SetReturnTimer','AddMonster'):
        return 'world'
    return 'character_or_asset_candidate'


def generate():
    npcs = catalog('world-npcs.tsv','file')
    quests = catalog('world-quests.tsv','id')
    files, funcs, calls, logs, api_rows = [], [], [], [], []
    byquest = collections.defaultdict(lambda: collections.defaultdict(list))
    bynpc = collections.defaultdict(list)
    usage = collections.defaultdict(collections.Counter)
    dynamic = 0
    for i, (name,data) in enumerate(sorted(members()), 1):
        fid = f'D{i:03}'
        fmt, fs = parse(data)
        files.append(dict(id=fid,source=f'SNAP:{DIR}/{name}',status='verified',sha256=digest(data),
                          bytes=len(data),format=fmt,functions=len(fs),calls=sum(len(f['calls']) for f in fs)))
        for f in fs:
            key = fid + '.' + f['key']
            groups = collections.defaultdict(list)
            for pc, api, args in f['calls']:
                groups[api,args].append(str(pc))
                usage[api][fmt] += 1
                if api in LOG:
                    qid = args.split(',')[-1]
                    if qid.isdigit():
                        byquest[qid][api].append(f'{key}@{pc}')
                    else:
                        dynamic += 1
            for (api,args), places in groups.items():
                calls.append(dict(function=key,api=api,args=args,positions=','.join(places)))
            npc = f['npc']
            if npc:
                bynpc[npc].append(key)
            funcs.append(dict(id=key,entry=f['name'],npc=npc,lines=f['lines'],strings=f['strings'],
                              gp_text=','.join(f['gp']),returns=f['returns'],calls=len(f['calls']),req=','.join(f['selectors']),
                              tests=','.join(f['tests']),comment_only=','.join(f['comments']),
                              read_no_named_call=','.join(sorted(f['refs'] - {api for _,api,_ in f['calls']}))))
    ext = RawExt(IMAGE)
    try:
        births, meta = read(ext,'s_npc')
    finally:
        ext.f.close()
    db = {r['idx']:r for r in births}
    assert len(db) == len(births)
    npc_rows = []
    for n, links in sorted(bynpc.items(), key=lambda pair: int(pair[0])):
        file = f'N{int(n):04}'
        found = npcs.get(file,{})
        row = db.get(n,{})
        npc_rows.append(dict(id=n,offset=row.get('offset',''),type=row.get('type',''),
                             zone=row.get('birth_zone_idx',''),x=row.get('birth_zone_x',''),y=row.get('birth_zone_y',''),
                             functions=','.join(links),sct=file if found else '',
                             header=found.get('header_id',''),name=found.get('name','').strip(),
                             status='verified' if row and len(links)==1 and found.get('header_id')==n else 'partial'))
    for q in sorted(quests.keys() | byquest.keys(),key=int):
        refs = byquest[q]
        found = quests.get(q,{})
        logs.append(dict(id=q,title=found.get('title',''),line=found.get('line',''),
                         start=','.join(refs['StartQuest']),end=','.join(refs['EndQuest']),
                         status='verified' if found and all(refs[x] for x in LOG) else
                         'partial' if any(refs.values()) else 'unknown'))
    for api, freq in sorted(usage.items()):
        api_rows.append(dict(api=api,category=api_group(api),source_calls=freq['source'],lua51_calls=freq['lua51']))
    tables = dict(scripts=files,functions=funcs,calls=calls,quests=logs,npcs=npc_rows,interfaces=api_rows)
    for name, rows in tables.items():
        if 'id' in rows[0]:
            assert len(set(row['id'] for row in rows)) == len(rows)
    def counts(rows,field):
        return dict(collections.Counter(r[field] for r in rows))
    report = dict(npc_table=meta,npc_no_birth=sum(n not in db for n in bynpc),
                  npc_no_entry=sum(n not in bynpc for n in db),files=counts(files,'format'),unique_sha256=len(set(r['sha256'] for r in files)),
                  entries=sum(map(len,bynpc.values())),npc_link=counts(npc_rows,'status'),
                  duplicate_npcs=sum(len(v)>1 for v in bynpc.values()),npc_no_file=sum(not n['sct'] for n in npc_rows),
                  quest_link=counts(logs,'status'),catalog=len(quests),outside_catalog=len(logs)-len(quests),
                  dynamic_log_calls=dynamic,call_sites=sum(r['calls'] for r in files),
                  source_calls=sum(r['source_calls'] for r in api_rows),lua51_calls=sum(r['lua51_calls'] for r in api_rows),
                  rows={key:len(value) for key,value in tables.items()})
    assert report['files'] == {'source':19,'lua51':106}
    assert report['call_sites'] == sum(len(r['positions'].split(',')) for r in calls)
    assert report['call_sites'] == report['source_calls'] + report['lua51_calls']
    result = {name+'.tsv':table(rows) for name,rows in tables.items()}
    result['coverage.json'] = json.dumps(report,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args = parser.parse_args()
    outputs = generate()
    for filename, content in outputs.items():
        if args.write:
            (HERE / filename).write_text(content)
        assert (HERE / filename).read_text() == content, filename
    print(outputs['coverage.json'])
