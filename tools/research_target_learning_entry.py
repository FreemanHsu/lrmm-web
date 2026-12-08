"""Replay the bounded T756 original menu evidence; no network or writes."""
import hashlib, json, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, 'tools')
from research_npc_dialog import Lua51Reader
from research_skill_basics import static_files
sha = lambda b: hashlib.sha256(b).hexdigest()
a = json.loads(Path('docs/evidence/t700-skill-learning-family.json').read_text())
b = json.loads(Path('docs/evidence/t749-original-source/source.json').read_text())
raw = Path('docs/evidence/t756-learning-source/quest33.luac').read_bytes()
assert sha(raw) == a['script']['sha256']
r = Lua51Reader(raw); top = r.prototype(); f = top['children'][0]
assert r.pos == len(raw) and top['constants'] == a['script']['top_constants']
assert top['code'] == a['script']['top_code'] and f['offset'] == 182
assert sha(struct.pack('<375I', *f['code'])) == a['script']['code_sha256']
k = f['constants']
def ins(pc):
    w = f['code'][pc-1]
    return w & 63, (w >> 6) & 255, w >> 23, (w >> 14) & 511
def setk(pc, key, value):
    op, reg, x, y = ins(pc)
    assert (op, reg) == (9, 3) and k[x-256] == key and k[y-256] == value
for start, skill, name, gold, choice in ((20,4,'昏迷术',30000,85),(44,8,'火球术',6000,89)):
    setk(start+1, 'name', name); setk(start+2, 'id', skill); setk(start+3, 'price', gold)
    op, reg, x, y = ins(start+5)
    assert (op, reg, y) == (9, 2, 3) and k[x-256] == choice
for pc, value in ((189,89),(207,85),(264,121),(301,201)):
    assert ins(pc)[0] == 1 and k[f['code'][pc-1] >> 14] == value
assert ins(184)[0] == 23 and k[ins(184)[3]-256] == 73
assert ins(202)[0] == 23 and k[ins(202)[3]-256] == 74
tables = static_files(Path(b['static_source']))
assert {n:sha(v) for n,v in tables.items()} == b['table_sha256']
for p in b['properties']:
    q = bytes.fromhex(p['hex'])
    assert tables[p['source']][p['offset']:p['offset']+len(q)] == q
    assert sha(q) == p['sha256']
    assert int.from_bytes(q[38:42], 'little') == {4:30000,8:6000}[p['skill']]
windows = []
for first,last in ((20,25),(44,49),(183,210)):
    q = struct.pack('<'+'I'*(last-first+1), *f['code'][first-1:last])
    windows.append(dict(first=first,last=last,hex=q.hex(),sha256=sha(q)))
print(json.dumps(dict(paths={'4':[1,53,74,85,121],'8':[1,53,73,89,121]},
    lua_gold={'4':30000,'8':6000}, original_group_sp_verified=False,
    current_configuration_verified=False, windows=windows), ensure_ascii=False))