"""1707 framing and movement codec, recovered from the local original EXE.
Never persists authentication envelopes. Used only by the private test bridge.
"""
import json,struct
from pathlib import Path
TABLE=bytes(json.loads((Path(__file__).parent/'cipher-table.json').read_text()))
MAX_FRAME=0x15de
class Framer:
 def __init__(self):self.buffer=bytearray()
 def feed(self,data):
  self.buffer.extend(data);frames=[]
  while len(self.buffer)>=3:
   n=int.from_bytes(self.buffer[:2],'little')
   if n>MAX_FRAME:raise ValueError('Invalid native frame length')
   if len(self.buffer)<n+3:break
   frames.append(bytes(self.buffer[:n+3]));del self.buffer[:n+3]
  return frames

def crypt(body,nonce,mix):
 return bytes(v^TABLE[511-2*(i&255)]^TABLE[2*nonce+1]^mix for i,v in enumerate(body))
def frame(body,nonce,mix):return struct.pack('<HB',len(body),nonce)+crypt(body,nonce,mix)
def infer_movement(raw,expected):
 n,nonce=struct.unpack('<HB',raw[:3])
 if n!=9+len(expected):return None
 mix=raw[12]^TABLE[511-18]^TABLE[2*nonce+1]^0x72
 body=crypt(raw[3:],nonce,mix)
 return (mix,body) if body[9:]==expected else None

def movement(targets):
 if not 1<=len(targets)<=4:raise ValueError('One player and at most three pets')
 flat=[v for p in targets for v in p]
 if any(type(v)is not int or not 0<=v<=255 for v in flat):raise ValueError('Invalid grid cell')
 return bytes([0x72,*flat])
def decode_update(body):
 if len(body)==9 and body[0]==0x75:
  return {'slot':0,'cell':list(body[1:3]),'target':list(body[3:5]),'deadline':int.from_bytes(body[5:9],'little'),'budget':None}
 if len(body)==10 and body[0]==0x76:
  slot=body[1]>>5
  if slot>2:return None
  return {'slot':slot+1,'cell':list(body[2:4]),'target':list(body[4:6]),'deadline':int.from_bytes(body[6:10],'little'),'budget':body[1]&31}
 return None
