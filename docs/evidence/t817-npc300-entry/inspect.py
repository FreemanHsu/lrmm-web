"""Pinned bounded T817 static inspection. No Lua execution, network or DB queries."""
import hashlib,json,re,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from research_npc_dialog import Lua51Reader,LUA_OPS
from research_return_shop_route import RawExt,static_member,GATE_SHA,map_info
from research_inventory import SERVER,SERVER_ASM,HASHES
OUT=ROOT/'var/t817-review'
def sha(d):return hashlib.sha256(d).hexdigest()
p=Path('/private/tmp/lrmm-pets.a88Xku/script/quest54.lua');d=p.read_bytes()
assert sha(d)=='7fed2cb0489a892a40750abb753dbc08caec9cab853f7c8520cb470b70bb5da7'
r=Lua51Reader(d);top=r.prototype();assert r.pos==len(d)
f=top['children'][0];assert (f['offset'],f['first'],f['last'])==(0xa3,1,54)
assert top['constants']==['NPC_QUEST_300','NPC_QUEST_271']
out={'file':str(p),'sha256':sha(d),'functions':[]}
for f in [top,f,f['children'][0]]:
 rows=[]
 for pc,w in enumerate(f['code'],1):
  op=w&63;a=(w>>6)&255;b=w>>23;c=(w>>14)&511
  row={'pc':pc,'line':f['lines'][pc-1],'op':LUA_OPS[op],'a':a,'b':b,'c':c}
  if op in (1,5,7):row['constant']=f['constants'][w>>14]
  if op in (22,31,32):row['target']=pc+1+(w>>14)-131071
  if op in (23,24,25):row['lhs_rhs']=[f['constants'][n-256] if n>=256 else 'R'+str(n) for n in (b,c)]
  rows.append(row)
 out['functions'].append({'offset':hex(f['offset']),'lines':[f['first'],f['last']],'locals':f['locals'],'upvalues':f['upvalues'],'constants':f['constants'],'code':rows})
(OUT/'quest54.lua').write_bytes(d)
(OUT/'quest54.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
assert sha(SERVER.read_bytes())==HASHES['server']
asm=SERVER_ASM.read_bytes();assert sha(asm)==HASHES['server_asm']
selected={'08075510','080755d0','08078360','080a5790','0809c9e0','0809ca20','08072ba0','08072c70','08072020','0809d110'}
parts=re.split(r'(?=^[0-9a-f]{8} <)',asm.decode(),flags=re.M)
excerpts=[part for part in parts if part[:8] in selected]
assert len(excerpts)==len(selected)
(OUT/'native-excerpts.txt').write_text('\n'.join(excerpts))
fs=RawExt(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
try:members={name:static_member(fs,name) for name in GATE_SHA}
finally:fs.f.close()
data=members['s_gate.MYD'];assert len(data)==1260
rows=[[i,*struct.unpack_from('<4H',data,i+1)] for i in range(0,len(data),9)]
seen={116};front=[116]
while front:
 cur=front.pop()
 for _,a,b,c,e in rows:
  if a==cur and c not in seen:seen.add(c);front.append(c)
assert seen=={116,117,181,182}
map116=map_info(Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/map/116.xmp'))
assert map116['sha256']=='41199b1a837834e2ccf2e966f880782b016fea8936a485cf4ad75572244d5a1e'
route={'gate_member_sha256':GATE_SHA,'all_116_outgoing':[r for r in rows if r[1]==116],'reachable':sorted(seen),'component_edges':[r for r in rows if r[1] in seen],'map116':map116}
(OUT/'routes.json').write_text(json.dumps(route,ensure_ascii=False,indent=2)+'\n')
refs=['tools/research_npc_dialog.py','tools/research_return_shop_route.py','tools/research_inventory.py','gateway/npc.py','gateway/npc_policy.py','gateway/dialogs.py','gateway/quest_state.py','gateway/quest_action.py','gateway/quest_action_session.py','gateway/quest_action_profile.py','docs/research/npc-dialog.md','docs/research/return-to-ordinary-shop.md','docs/tasks/T816-next-map.md']
manifest={'scope':'offline static only; no deployment/current server assertion','original_sources':{str(p):sha(d),str(SERVER):HASHES['server'],str(SERVER_ASM):HASHES['server_asm']},'references':{n:sha((ROOT/n).read_bytes()) for n in refs},'outputs':{str(f.relative_to(ROOT)):sha(f.read_bytes()) for f in OUT.iterdir() if f.is_file() and f.name!='archive-manifest.json'}}
report=ROOT/'docs/tasks/T817-npc300-entry.md'
if report.exists():manifest['outputs'][str(report.relative_to(ROOT))]=sha(report.read_bytes())
(OUT/'archive-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'npc300_prototype':'0xa3','helper':'0x41d','reachable_116':sorted(seen),'source_pins_verified':True,'outputs':len(manifest['outputs'])}))
