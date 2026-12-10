"""T1352 finite pure in-memory cross-review; no relay/socket/main execution."""
import hashlib,json,struct,sys
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'gateway'))
import native_vitals_observer as module
from native_vitals_observer import NativeVitalsObserver
from protocol import frame

wire=lambda b:frame(b,17,93)
bc=struct.pack('<BB14HB',0xbc,1,*range(14),3)
bd=struct.pack('<BBBH',0xbd,1,11,731)
record=bytearray(120);record[:4]=struct.pack('<BBH',0,1,2035)
record[4:8]=b'Pet\0';record[35:37]=struct.pack('<H',200)
record[62:90]=struct.pack('<14H',*range(14))
pet=b'\x67'+record
secret=b'SYNTHETIC_AUTH_SENTINEL'
def anchored():
 o=NativeVitalsObserver();o.feed('rx',wire(b'\x65'),0);return o
result={}
o=anchored()
events=o.feed('rx',wire(bc)+wire(pet)+wire(bd),1)
assert [e['opcode']for e in events if e['type']=='vitals']==[0xbc,0x67,0xbd]
assert 'resource'not in next(e for e in events if e['type']=='vitals')
assert next(e['sequence']for e in events if e['type']=='identity')==3
fresh=NativeVitalsObserver();rejected=fresh.feed('rx',wire(bc),1)
assert rejected[-1]['reason']=='missing_early_anchor'and fresh.summary()['body_records']==0
result['bc_before67_and_new_instance_isolation']=True
pocket=bytearray(pet);pocket[1]=1;pocket[2]=19
events=[]
for body in (b'\x06'+secret,b'\xb1'+secret,b'\xbc\xff'+secret,b'\xbd\x03'+secret,bytes(pocket)):
 events+=o.feed('rx',wire(body),2)
events+=o.feed('tx',wire(b'\x64'+secret),2)
assert all(e['type']=='frame'for e in events)
o.feed('rx',wire(bc)[:8],3);o.feed('tx',b'\x01\x00',3)
events+=o.finish('tx',4)+o.finish('rx',4)
s=o.summary();assert not s['complete']
assert [s['directions'][d]['residual_bytes']for d in ('rx','tx')]==[8,2]
text=json.dumps([events,s,repr(o)])
assert all(x not in text for x in (secret.decode(),secret.hex(),wire(secret).hex()))
assert all(not p.buffer for p in o._parsers.values())and o._factor is None
result['opaque_auth_actors_pocket_and_residuals']=True
with patch.object(module,'MAX_FRAMES',3):
 o=anchored();events=o.feed('rx',wire(b'\x06')*3,1)
 assert o.summary()['frames']==3 and sum(e['type']=='incomplete'for e in events)==1
 assert o.feed('rx',wire(bc),2)==[] and o._factor is None
result['limit_single_stop']=True
faults=[]
for parsed in ({}, {'active_slot':1,'stats':None,'synergy':0}):
 o=anchored()
 with patch.object(module,'parse_pet_control',return_value=parsed):
  try:
   emitted=o.feed('rx',wire(bc),1)
  except Exception as error:
   faults.append(dict(escaped_type=type(error).__name__,stopped=o.summary()['stopped'],body_records=o.summary()['body_records'],decoder_cleared=o._factor is None))
  else:faults.append(dict(escaped_type=None,events=emitted))
assert [f['escaped_type']for f in faults]==['KeyError','TypeError']
assert all(not f['stopped']and not f['decoder_cleared']and f['body_records']==1 for f in faults)
result['parser_field_fault_reproduction']=faults
result['sources']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in [ROOT/'gateway/native_vitals_observer.py',ROOT/'gateway/native_passive_relay.py',ROOT/'gateway/protocol.py',ROOT/'gateway/entry.py',ROOT/'gateway/pet_control.py']}
print(json.dumps(result,indent=2))
