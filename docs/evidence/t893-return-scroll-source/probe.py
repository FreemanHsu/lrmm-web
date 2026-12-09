#!/usr/bin/env python3
"""T893 only: hash-pinned 8593 rows/bounded machine windows, offline read-only."""
import hashlib,json,re,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools'))
from research_ordinary_consumables import matching_rows,SCT_HASH
from research_hp_item import CLIENT,SERVER,CLIENT_ASM,SERVER_ASM,HASHES,ROOT_IMAGE,RawExt,TABLE_HASHES,SCT,crypt,TABLE,virtual_read
SPANS={'client':[(0x425e16,0x425eb7),(0x483f07,0x4841ab),(0x46ce20,0x46cfcb),(0x476e1c,0x476edb)],'server':[(0x80e0410,0x80e04f0),(0x80bd5d0,0x80bd721),(0x80bd8b6,0x80bd934),(0x80bdfe6,0x80be0cb),(0x80b6eb0,0x80b6edb),(0x80b6fb4,0x80b700c),(0x80b7512,0x80b7568),(0x80d4060,0x80d435e),(0x80be619,0x80be64b),(0x80be8b1,0x80beab2),(0x80bda78,0x80bdbfa),(0x80a7240,0x80a7331),(0x809f940,0x809fa64),(0x80e47c0,0x80e484d)]}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 paths={'client':CLIENT,'server':SERVER,'client_asm':CLIENT_ASM,'server_asm':SERVER_ASM}
 data={k:p.read_bytes() for k,p in paths.items()}
 for k,b in data.items():assert sha(b)==HASHES[k],k
 ext=RawExt(ROOT_IMAGE)
 try:tables={k:ext.static_table(k) for k in TABLE_HASHES}
 finally:ext.f.close()
 for k,b in tables.items():assert sha(b)==TABLE_HASHES[k],k
 raw=SCT.read_bytes();assert sha(raw)==SCT_HASH
 sct=[s.split('\t') for s in crypt(raw,123,TABLE[500]).decode('gb18030').splitlines() if s.startswith('8593\t')]
 assert len(sct)==1 and (sct[0][7],sct[0][8],sct[0][9],sct[0][26])==('999','0','2','0')
 fields=re.findall(rb'[A-Za-z_][A-Za-z_0-9]*',tables['s_item.frm']);i=fields.index(b'idx');fields=[f.decode() for f in fields[i:i+50]]
 item=matching_rows(tables['s_item.MYD'],8593,50);effect=matching_rows(tables['s_ItemEffectiveData.MYD'],8593,6)
 assert len(item)==len(effect)==1 and item[0][0]==484179 and effect[0][0]==219549
 assert effect[0][1][2:5]==['6','12','0']
 config=dict(zip(fields,item[0][1]))
 for k,v in {'type':'2','maxCnt':'999','duration_type':'0','restrict_type':'2','require_level':'0','require_type':'0','require_value':'0','equip_type':'0'}.items():assert config[k]==v,(k,config[k])
 dispatch=virtual_read(data['server'],0x812de88+12*4,4);assert struct.unpack('<I',dispatch)[0]==0x80b6fb4
 assert virtual_read(data['server'],0x80b7559,10).hex()=='e802cb0100b801000000'
 assert virtual_read(data['client'],0x46cf48,5).hex()=='6884000000'
 machine={};assembly={}
 for kind,spans in SPANS.items():
  lines=[]
  for line in data[kind+'_asm'].decode().splitlines():
   m=re.match(r'\s*([0-9a-f]{7,8})[: ]',line)
   if m and any(lo<=int(m[1],16)<hi for lo,hi in spans):lines.append(line)
  assembly[kind]=lines
  for lo,hi in spans:
   b=virtual_read(data[kind],lo,hi-lo);machine[f'{kind}:{lo:08x}-{hi:08x}']={'sha256':sha(b),'hex':b.hex()}
 requests=[bytes([0x84,s,3]).hex() for s in (0,1,79)];assert requests==['840003','840103','844f03']
 print(json.dumps({'scope':'T893 8593 only, static; no current-server or live proof','live_operations':0,'source_paths':{k:str(p) for k,p in paths.items()},'static_image_path':str(ROOT_IMAGE),'sct_path':str(SCT),'sha256':{**HASHES,**TABLE_HASHES,'item.sct':SCT_HASH},'sct_row':sct[0],'s_item':config,'item_excerpt':item[0],'effect_excerpt':effect[0],'subtype12_dispatch_hex':dispatch.hex(),'synthetic_requests_not_sent':requests,'machine':machine,'assembly':assembly},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
