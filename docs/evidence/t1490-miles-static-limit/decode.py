"""Pure data-only fixed startup transform; never loads or executes the DLL."""
from pathlib import Path
import hashlib,json,struct,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from research_inventory import virtual_read
SOURCE=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/mss32.dll')
b=SOURCE.read_bytes();pin='10d40012051e42e6d67a1319662bff0cb48d42e087675c648baea28135b3ba62';assert hashlib.sha256(b).hexdigest()==pin
entry=virtual_read(b,0x21337000,0x70)
assert entry[5:10]==bytes.fromhex('e801000000') and entry[10]==0xcc
assert entry[0xf:0x1e]==bytes.fromhex('2d00e00c002d6ba409100560a40910')
assert entry[0x26:0x35]==bytes.fromhex('bb00100000681532055968400eb868')
assert entry[0x60:0x6a]==bytes.fromhex('3106011e83c60449ebf2')
# call pushes address of original 0xcc, not the call destination.
return_address=0x2133700a
start=(return_address+1-0xce000-0x1009a46b+0x1009a460)&0xffffffff
assert start==0x21269000
raw=virtual_read(b,start,0x1000)
xor_key,add_key=0x68b80e40,0x59053215
out=b''.join(struct.pack('<I',((v^xor_key)+add_key)&0xffffffff) for (v,) in struct.iter_unpack('<I',raw))
assert b''.join(struct.pack('<I',((v-add_key)&0xffffffff)^xor_key) for (v,) in struct.iter_unpack('<I',out))==raw
(OUT/'stage1-original.bin').write_bytes(raw);(OUT/'stage1-decoded.bin').write_bytes(out)
def pe_window(data,va,path):
 # Minimal inert analysis container only; entry point zero, no imports/relocs.
 h=bytearray(0x200);h[:2]=b'MZ';struct.pack_into('<I',h,0x3c,0x80);h[0x80:0x84]=b'PE\0\0'
 struct.pack_into('<HHIIIHH',h,0x84,0x14c,1,0,0,0,224,0x2102)
 o=0x98;struct.pack_into('<H',h,o,0x10b);struct.pack_into('<I',h,o+28,va-0x1000);struct.pack_into('<II',h,o+32,0x1000,0x200);struct.pack_into('<II',h,o+56,0x3000,0x200);struct.pack_into('<I',h,o+92,16)
 s=o+224;h[s:s+8]=b'.window\0';struct.pack_into('<4I',h,s+8,len(data),0x1000,(len(data)+511)//512*512,0x200);struct.pack_into('<I',h,s+36,0x40000040)
 path.write_bytes(h+data+b'\0'*((-len(data))%512))
pe_window(out,start,OUT/'stage1-analysis.pe')
report={'source_sha256':pin,'start':hex(start),'length':len(raw),'formula':'decoded_u32=((encoded_u32 XOR 0x68b80e40)+0x59053215) mod 2^32','raw_sha256':hashlib.sha256(raw).hexdigest(),'decoded_sha256':hashlib.sha256(out).hexdigest(),'inverse_roundtrip':True,'native_execution':False}
(OUT/'stage1.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
