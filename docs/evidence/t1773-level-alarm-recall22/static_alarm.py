from pathlib import Path
import sys,hashlib,json,re
R=Path.cwd();sys.path.insert(0,str(R/'tools'))
from research_inventory import CLIENT,CLIENT_ASM,HASHES,virtual_read
paths=dict(client=CLIENT,client_asm=CLIENT_ASM,server=R/'var/research-sources/ZoneServer',server_asm=R/'var/research-sources/ZoneServer.asm')
data={k:p.read_bytes()for k,p in paths.items()}
assert all(hashlib.sha256(data[k]).hexdigest()==HASHES[k]for k in paths)
server=data['server_asm'].decode();a=server.index('08093100 <');b=server.index('\n080931c0 <',a);excerpt=server[a:b]
for text in ('[esp + 0x4], 0xba','byte ptr [ebx + 0x11]','word ptr [eax + 0x2]','XPACKET::AddByte','XPACKET::AddWord','SendPacketToCompanySubZone'):assert text in excerpt
client='\n'.join(line for line in data['client_asm'].decode().splitlines()if re.match(r'^0040(?:df|e0)',line)and 0x40dfa0<=int(line[:8],16)<=0x40e073)
for text in ('cmp bl, 3','cmp bl, 2','ja 0x40e06d','lea ecx, [esi + 0x19ec79c]'):assert text in client
# Pinned client accepts source3 or source0..2; each uses the u16 owner/actor map key.
assert virtual_read(data['client'],0x40dfb9,3).hex()=='80fb03'
assert virtual_read(data['client'],0x40e014,3).hex()=='80fb02'
result=dict(status='pinned1707_level_alarm_domains0_3_verified',source_sha256={k:HASHES[k]for k in paths},windows={name:dict(address=hex(address),bytes_hex=virtual_read(data[name],address,length).hex())for name,address,length in [('client',0x40dfa0,0xd4),('server',0x8093100,0xbc)]},body_layout='BA source:u8 owner_or_actor:u16, exactly4B; source0..2 pet slot lookup,3 player',asset_semantics=False,actual986_missing_payload_reconstructed=False)
(R/'var/t1773/static-alarm.json').write_text(json.dumps(result,indent=2)+'\n');(R/'var/t1773/static-excerpts.txt').write_text(excerpt+'\n'+client+'\n');print(result['status'])
