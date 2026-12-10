"""Real PetLifecycle/_rows; synthetic conversions, no game actions."""
import hashlib,json,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'gateway')]
from test_pet_equipment_projection import ORIGIN
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
out=[]
for active_origin in (False,True):
 life=PetLifecycle(7)
 record=bytearray(ORIGIN)
 if active_origin:record[:2]=bytes([0,2])
 packets=[b'\x67'+record]
 if not active_origin:packets.append(bytes.fromhex('8f000000000000'))
 slot=2 if active_origin else 0
 packets += [bytes([0x53,slot]),bytes([0x8e,slot,3])+bytes(12),struct.pack('<BB14HB',0xbc,13,0,23,27,30,23,4,4,4,12,11,6,26,116,33,0)]
 for sequence,packet in enumerate(packets,1):life.apply(packet,7,sequence)
 row=_rows(life.snapshot()['records'])['1:3']
 assert 'record_hex' not in row and 'raw_hash' not in row
 out.append({'kind':'synthetic_conversion_on_real_lifecycle','origin_kind':'synthetic_active_address' if active_origin else 'actual785_pocket_origin','packets':[p.hex() for p in packets],'row':row})
print(json.dumps(out,ensure_ascii=False,indent=2))
