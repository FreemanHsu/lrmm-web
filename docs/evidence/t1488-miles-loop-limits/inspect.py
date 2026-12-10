from pathlib import Path
import sys,struct,json,hashlib,re
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from research_inventory import virtual_read
P=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/mss32.dll')
b=P.read_bytes();sha=hashlib.sha256(b).hexdigest();assert sha=='10d40012051e42e6d67a1319662bff0cb48d42e087675c648baea28135b3ba62'
pe=struct.unpack_from('<I',b,60)[0];opt=pe+24;base=struct.unpack_from('<I',b,opt+28)[0]
def rd(va,n):return virtual_read(b,va,n)
def u32(va):return struct.unpack('<I',rd(va,4))[0]
def string(va):return rd(va,120).split(b'\0')[0].decode('ascii')
rva,size=struct.unpack_from('<II',b,opt+96)
e=struct.unpack('<IIHHIIIIIII',rd(base+rva,40));_,_,_,_,name,ordinal,nf,nn,funcs,names,ords=e
wanted={}
for i in range(nn):
 n=string(base+u32(base+names+i*4))
 if any(x in n for x in ['stream_loop','stream_callback','stream_status','stream_position','close_stream','service_stream','start_stream','pause_stream','open_stream']):
  ix=struct.unpack('<H',rd(base+ords+i*2,2))[0];addr=base+u32(base+funcs+ix*4)
  wanted[n]={'address':hex(addr),'ordinal':ordinal+ix}
# Only visible bounded version/resource strings; do not print arbitrary strings.
versions={}
for key in ['FileVersion','ProductVersion','ProductName','FileDescription','CompanyName']:
 pat=key.encode('utf-16le')+b'\0\0';pos=b.find(pat)
 if pos>=0:
  tail=b[pos+len(pat):pos+len(pat)+150]
  versions[key]=tail.decode('utf-16le',errors='replace').strip('\0').split('\0')[0]
result={'path':str(P),'sha256':sha,'bytes':len(b),'image_base':hex(base),'export_dll_name':string(base+name),'selected_exports':wanted,'visible_version_strings':versions}
(ROOT/'var/t1488/exports.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
# Bounded on-disk windows only. They are not asserted to be unpacked executable functions.
windows={
 'loop_count_exports_on_disk':(0x2110b1f0,0x2110b480),
 'loader_entry_prefix':(0x21337000,0x21337070),
 'close_export_prefix_on_disk':(0x2110ab00,0x2110ab20),
 'service_export_prefix_on_disk':(0x2110abd0,0x2110abf0),
 'callback_export_prefix_on_disk':(0x2110b6b0,0x2110b6d0),
}
out={n:{'start':hex(lo),'end_exclusive':hex(hi),'bytes':hi-lo,'sha256':hashlib.sha256(rd(lo,hi-lo)).hexdigest(),'hex':rd(lo,hi-lo).hex()} for n,(lo,hi) in windows.items()}
(ROOT/'var/t1488/windows.json').write_text(json.dumps(out,indent=2)+'\n')
assert hashlib.sha256(P.read_bytes()).hexdigest()==sha
print('Original DLL unchanged; bounded on-disk windows saved; no DLL execution.')
