"""Bounded original world-map resources; no config, network or game execution."""
import ast,hashlib,json,re,struct,sys
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1457'
CLIENT=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
EXE=CLIENT/'MixMaster.exe';ASM=Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
sha=lambda b:hashlib.sha256(b).hexdigest()
b=EXE.read_bytes();asm=ASM.read_bytes();assert sha(b)=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a';assert sha(asm)=='baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
sources={str(EXE):sha(b),str(ASM):sha(asm)}
TABLE=bytes(json.loads((ROOT/'gateway/cipher-table.json').read_text()))
def crypt(v):return bytes(c^TABLE[511-2*(i&255)]^TABLE[247]^TABLE[500] for i,c in enumerate(v))
for name in ('h007','help','map'):
 p=CLIENT/f'data/script/{name}.sct';v=p.read_bytes();sources[str(p)]=sha(v);s=crypt(v).decode('gb18030');(OUT/(name+'.txt')).write_text(s)
pe=struct.unpack_from('<I',b,0x3c)[0];count=struct.unpack_from('<H',b,pe+6)[0];opt=struct.unpack_from('<H',b,pe+20)[0];base=struct.unpack_from('<I',b,pe+52)[0]
def va(offset):
 for i in range(count):
  s=pe+24+opt+40*i;_,rva,n,raw=struct.unpack_from('<4I',b,s+8)
  if raw<=offset<raw+n:return base+rva+offset-raw
 raise ValueError(offset)
strings={}
for term in (b'worldmap',b'worldmapcursor',b'.\\Data\\script\\map.sct'):
 for match in re.finditer(re.escape(term)+rb'[^\0]*',b,re.I):
  a=va(match.start());strings[hex(a)]=match.group().decode('ascii')
(OUT/'string-references.txt').write_text('\n'.join(line for line in asm.decode().splitlines() if any(a[2:] in line for a in strings)))
frames={}
for name in ('worldmap','worldmapcursor'):
 p=CLIENT/f'data/interface/{name}.an';v=p.read_bytes();sources[str(p)]=sha(v);n=struct.unpack_from('<I',v)[0];pos=4;rows=[]
 for i in range(n):
  if v[pos:pos+2]==b'\x30\x75':rows.append(None);pos+=2;continue
  x,y,w,h,size=struct.unpack_from('<hhHHI',v,pos);pos+=12;rows.append(dict(index=i,x=x,y=y,width=w,height=h,size=size,offset=pos));pos+=size
 assert pos==len(v);frames[name]=rows
(OUT/'inventory.json').write_text(json.dumps(dict(strings=strings,frames=frames,source_sha256=sources),ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(strings=strings,frames=frames),indent=2));print((OUT/'h007.txt').read_text());print((OUT/'string-references.txt').read_text())
