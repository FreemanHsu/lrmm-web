"""Only the available 512-byte prefix of explicit decrement transform; no loader execution."""
from pathlib import Path
import runpy,hashlib,json
OUT=Path(__file__).resolve().parent
N=runpy.run_path(str(OUT/'decode_prefix.py'))
b=N['result'];base=0x21158014
assert b[0x21159820-base:0x21159831-base]==bytes.fromhex('b9007000008dbd1d180611fe0f474975fa')
start=0x21159831;n=512
raw=bytes(b[start-base:start-base+n]);assert len(raw)==n
plain=bytes((v-1)&255 for v in raw)
assert bytes((v+1)&255 for v in plain)==raw
(OUT/'stage3-prefix-original.bin').write_bytes(raw);(OUT/'stage3-prefix-decoded.bin').write_bytes(plain)
N['N']['pe_window'](plain,start,OUT/'stage3-analysis.pe')
r={'start':hex(start),'full_declared_transform_bytes':0x7000,'decoded_prefix_bytes':n,'formula':'decoded_byte=(encoded_byte-1) mod 256','raw_sha256':hashlib.sha256(raw).hexdigest(),'decoded_sha256':hashlib.sha256(plain).hexdigest(),'inverse_roundtrip':True,'full_transform_not_performed':True}
(OUT/'stage3-prefix.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
