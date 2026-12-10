"""Bounded static RX92/RX5F evidence only. No executable/network execution."""
import ast,hashlib,json,struct
from pathlib import Path
R=Path(__file__).resolve().parents[2]; O=Path(__file__).resolve().parent
paths={'client':Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe'),'client_asm':Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt'),'server':R/'var/research-sources/ZoneServer','server_asm':R/'var/research-sources/ZoneServer.asm'}
sha=lambda b:hashlib.sha256(b).hexdigest()
# Reuse only the existing pure address reader, not its main.
tree=ast.parse((R/'tools/research_inventory.py').read_text());node=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='virtual_read');ns={'struct':struct};exec(compile(ast.Module(body=[node],type_ignores=[]),'virtual_read','exec'),ns);read=ns['virtual_read']
b={k:p.read_bytes()for k,p in paths.items()};expected={'client':'666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a','client_asm':'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e','server':'5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb','server_asm':'dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea'}
assert {k:sha(v)for k,v in b.items()}==expected
ranges=[('client','dispatch92',0x414b64,0x414b73),('client','dispatch5f',0x414948,0x414957),('client','receive92',0x403cb0,0x403d3f),('client','receive5f',0x405d70,0x405dbc),('client','extract_u8',0x4516c0,0x4516d9),('client','sound_gate',0x4218e0,0x421901),('server','AddExp_nonzero_and_cap',0x8099a80,0x8099ace),('server','AddExp_92',0x8099ca0,0x8099cf0),('server','DivideExp_pet0',0x80b4bd2,0x80b4c27),('server','death_flag_init',0x80c69c7,0x80c69e9),('server','death_reward_order_5f',0x80c6a74,0x80c6b4e),('server','death_item_returns',0x80c6baf,0x80c6bf6),('server','death_recipient_selector',0x80c6870,0x80c688c)]
w=[]
for kind,label,start,end in ranges:
 raw=read(b[kind],start,end-start);lines=[]
 for l in b[kind+'_asm'].decode().splitlines():
  try:a=int(l.split(':',1)[0].strip(),16) if kind=='server' else int(l[:8],16)
  except ValueError:continue
  if start<=a<end:lines.append(l)
 w.append(dict(source=kind,label=label,start=hex(start),end_exclusive=hex(end),hex=raw.hex(),sha256=sha(raw),assembly=lines))
selectors=[]
for op,ptr in [(0x92,0x414b64),(0x5f,0x414948)]:
 idx=read(b['client'],0x415024+op,1)[0];target=struct.unpack('<I',read(b['client'],0x414e3c+idx*4,4))[0];assert target==ptr
 selectors.append(dict(opcode=op,index=idx,selector_hex=read(b['client'],0x415024+op,1).hex(),jump_hex=read(b['client'],0x414e3c+idx*4,4).hex(),target=hex(target)))
pins={str(p):sha(b[k])for k,p in paths.items()}
for p in ['tools/research_inventory.py','gateway/standalone.py','gateway/skill_packet_capture.py','docs/research/pet-conversion-fields.md','var/t1593-pair01/report.json','var/t1593-pair01/packets.ndjson','var/t1593-pair01/root-evidence-limits.json']:
 pins[p]=sha((R/p).read_bytes())
rows=[json.loads(l)for l in (R/'var/t1593-pair01/packets.ndjson').read_text().splitlines() if l.strip()];counts={str(op):sum(bytes.fromhex(r['data'])[0]==op for r in rows)for op in (0x92,0x5f)};assert counts=={'146':0,'95':0}
(O/'evidence.json').write_text(json.dumps(dict(source_sha256=pins,dispatch=selectors,windows=w,actual_captured_counts=counts,actual_raw_rows=len(rows),actual_payloads_reconstructed=False),indent=2)+'\n')
print('PASS four original source SHA pins, two client dispatches, bounded byte windows; actual RX92/5F payloads absent; no live action')
