"""Bounded translation of 0x212690cf..0x21269218 bit/backreference data decoder.
No x86 emulation, API calls, memory mapping or native execution.
Stops after 4096 output bytes, not an assertion of whole-stream completion.
"""
from pathlib import Path
import runpy,hashlib,json,struct
N=runpy.run_path(str(Path(__file__).with_name('decode.py')))
rd=N['virtual_read'];b=N['b'];stage1=N['out'];OUT=N['OUT']
# Entire input bound 8192 B from the known compressed-stream start.
source_start=0x21269222
physical=rd(b,source_start,8192)
data=stage1[0x222:]+physical[4096-0x222:]
assert len(data)==8192
pos=0;dl=0x80;result=bytearray();last_distance=None;bias=2;branches={}
LIMIT=4096
class PrefixDone(Exception):pass
def byte():
 global pos
 assert pos<len(data),'Input bound exhausted'
 v=data[pos];pos+=1;return v
def bit():
 global dl
 carry=dl>>7;dl=(dl<<1)&255
 if dl==0:
  v=byte();carry=v>>7;dl=((v<<1)|1)&255
 return carry
def gamma():
 v=1
 for _ in range(32):
  v=(v<<1)|bit()
  if not bit():return v
 raise ValueError('Gamma bound')
def put(v):
 result.append(v)
 if len(result)==LIMIT:raise PrefixDone()
def copy(distance,length):
 assert type(distance) is int and 0<distance<=len(result),'Backreference bound'
 assert 0<length<=65536,'Length bound'
 for _ in range(length):put(result[-distance])
def count(k):branches[k]=branches.get(k,0)+1
ended=False
try:
 put(byte())
 while True:
  if not bit():
   count('literal');put(byte());bias=2;continue
  if not bit():
   distance=gamma()-bias;bias=1
   if distance==0:
    count('repeat_distance');copy(last_distance,gamma());continue
   assert distance>0
   distance=((distance-1)<<8)|byte();last_distance=distance
   length=gamma()
   if distance>=0x7d00:length+=2
   elif distance>=0x500:length+=1
   elif distance<=0x7f:length+=2
   count('long_match');copy(distance,length);continue
  if bit():
   distance=0
   for _ in range(4):distance=(distance<<1)|bit()
   count('single_byte');put(result[-distance] if distance else 0);bias=2;continue
  v=byte();distance=v>>1
  if not distance:ended=True;break
  length=2+(v&1);last_distance=distance;bias=1
  count('short_match');copy(distance,length)
except PrefixDone:pass
(OUT/'stage2-prefix.bin').write_bytes(result)
N['pe_window'](result,0x21158014,OUT/'stage2-analysis.pe')
r={'source_start':hex(source_start),'target_start':'0x21158014','input_bound':8192,'input_consumed':pos,'output_bound':LIMIT,'output_bytes':len(result),'stream_terminator_observed':ended,'branches':branches,'input_prefix_sha256':hashlib.sha256(data[:pos]).hexdigest(),'output_sha256':hashlib.sha256(result).hexdigest(),'scope':'fixed bounded data-prefix translation; no native execution'}
(OUT/'stage2-prefix.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
