"""Read-only local consistency checks of bounded static decoding artifacts."""
from pathlib import Path
import hashlib,json,struct
P=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
checks=[]
def ok(name,value):
 assert value,name
 checks.append(name)
source=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/mss32.dll')
ok('exact original DLL unchanged',sha(source.read_bytes())=='10d40012051e42e6d67a1319662bff0cb48d42e087675c648baea28135b3ba62')
a=(P/'stage1-original.bin').read_bytes();b=(P/'stage1-decoded.bin').read_bytes()
ok('first stage exact4096 bound',len(a)==len(b)==4096)
ok('first stage inverse exact',b''.join(struct.pack('<I',((v-0x59053215)&0xffffffff)^0x68b80e40) for (v,) in struct.iter_unpack('<I',b))==a)
c=(P/'stage2-prefix.bin').read_bytes();s=json.loads((P/'stage2-prefix.json').read_text())
ok('second stage bounded not completed',len(c)==8192 and s['input_consumed']==2022 and not s['stream_terminator_observed'])
ok('second stage original4096 probe preserved',sha(c[:4096])=='1700fd25cf51c7f2e3c8f1db681b927d96d0d36462103cd28dfc9d23f5c1d926')
ok('second stage recovered nextentry branch',c[:5]==bytes.fromhex('e938160000') and c[0x163d:0x1647]==bytes.fromhex('89e889e260e800000000'))
d=(P/'stage3-prefix-original.bin').read_bytes();e=(P/'stage3-prefix-decoded.bin').read_bytes()
ok('third stage prefix only and inverse',len(d)==len(e)==512 and bytes((v+1)&255 for v in e)==d)
ok('third stage FS exception chain exact',e[0x17:0x25]==bytes.fromhex('64ff350000000064892500000000'))
ok('actual loop setter not recovered',not any(lo<=0x2110b340<lo+n for lo,n in [(0x21269000,4096),(0x21158014,8192),(0x21159831,512)]))
r={'status':'bounded_static_decode_consistency_passed','checks':checks,'count':len(checks),'loop_semantics_verified':False,'native_execution':False}
(P/'checks.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
