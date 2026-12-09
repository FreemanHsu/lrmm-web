#!/usr/bin/env python3
"""Read-only T1027 exact-source and mapped-window verification. No execution/network."""
from pathlib import Path
import hashlib,json,struct
ROOT=Path(__file__).resolve().parent
p=json.loads((ROOT/'source-pins.json').read_text())
def pe_read(data, va, n):
 pe=struct.unpack_from('<I',data,0x3c)[0]
 assert data[:2]==b'MZ' and data[pe:pe+4]==b'PE\0\0'
 count=struct.unpack_from('<H',data,pe+6)[0]; opt=struct.unpack_from('<H',data,pe+20)[0]; base=struct.unpack_from('<I',data,pe+52)[0]
 for i in range(count):
  _,rva,size,offset=struct.unpack_from('<4I',data,pe+24+opt+i*40+8)
  if base+rva<=va and va+n<=base+rva+size:return data[offset+va-base-rva:offset+va-base-rva+n]
 raise ValueError('unmapped PE window')
sources={}
for s in p['sources']:
 data=Path(s['path']).read_bytes(); assert hashlib.sha256(data).hexdigest()==s['sha256'],s['name']; sources[s['name']]=data
for w in p['windows']:
 data=pe_read(sources[w['source']],int(w['start'],16),int(w['end_exclusive'],16)-int(w['start'],16))
 assert data.hex()==w['hex'] and hashlib.sha256(data).hexdigest()==w['sha256'],w['name']
for op,d in p['dispatch'].items():
 i=pe_read(sources['client'],0x415024+int(op,16),1)[0]
 b=struct.unpack('<I',pe_read(sources['client'],0x414e3c+4*i,4))[0]
 assert i==d['index'] and hex(b)==d['branch']
 raw=pe_read(sources['client'],b,15)
 assert raw[0]==0x68 and raw[5]==0xe8
 assert hex(b+10+struct.unpack_from('<i',raw,6)[0])==d['handler']
print('PASS: 2 exact original SHA256,',len(p['windows']),'PE windows, 5 dispatcher branches/callees; no original execution.')
