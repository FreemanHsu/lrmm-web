"""Read only pinned original bytes; write bounded excerpts to this /private/tmp folder."""
import hashlib,json,re,struct,sys
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'tools'))
from research_inventory import virtual_read,HASHES
PATHS={'client':'/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe','client_asm':'/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt','server':str(ROOT/'var/research-sources/ZoneServer'),'server_asm':str(ROOT/'var/research-sources/ZoneServer.asm')}
RANGES=[('client',0x48a58e,0x48a5dd,'control-dispatch'),('client',0x4921c3,0x4921cf,'control-index'),('client',0x491dbc,0x491dc8,'control-targets'),('client',0x48c934,0x48ca03,'bulk-submit'),('client',0x4729e6,0x472a91,'bulk-display'),('client',0x481e00,0x481e23,'base-cost'),('client',0x4ab5e0,0x4ab603,'tax-after-sum'),('client',0x4ab550,0x4ab56e,'tax-store'),('client',0x48ca03,0x48ca34,'close'),('client',0x481bd0,0x481bf6,'visibility-helper'),('client',0x4038e0,0x403927,'visibility-field'),('client',0x475b50,0x475bc4,'open-window'),('client',0x48c825,0x48c934,'single-contrast'),('client',0x51d45c,0x51d460,'half-constant'),('server',0x812cdd8+4*(0xc7-0x3f),0x812cdd8+4*(0xc7-0x3f)+4,'opcode-dispatch'),('server',0x8088b1a,0x8088b31,'dispatcher-call'),('server',0x80df8b0,0x80df950,'bulk-handler'),('server',0x80df950,0x80dfab3,'single-tax-contrast'),('server',0x80c95e0,0x80c96d8,'shared-revive-core'),('server',0x80c9210,0x80c93bc,'npc-valid-and-52'),('server',0x809c6b0,0x809c711,'BE-per-pet'),('server',0x809c2c0,0x809c349,'A4-per-pet'),('server',0x80cdb70,0x80cdbc0,'shared-tax')]
data={};pins={}
for key,path in PATHS.items():
 b=Path(path).read_bytes();h=hashlib.sha256(b).hexdigest();assert h==HASHES[key],key
 data[key]=b;pins[key]={'path':path,'size':len(b),'sha256':h}
windows=[]
for key,start,end,label in RANGES:
 b=virtual_read(data[key],start,end-start)
 windows.append(dict(source=key,label=label,start=hex(start),end_exclusive=hex(end),hex=b.hex(),sha256=hashlib.sha256(b).hexdigest()))
for key in ('client','server'):
 lines=[]
 for line in data[key+'_asm'].decode().splitlines():
  match=re.match(r'^\s*([0-9a-f]{7,8})(?: |:)',line)
  if match and any(k==key and lo<=int(match[1],16)<hi for k,lo,hi,_ in RANGES):lines.append(line)
 (OUT/(key+'-excerpts.txt')).write_text('\n'.join(lines)+'\n')
controls=[]
for control in range(0x177,0x183):
 addr=0x492054+control-8;i=virtual_read(data['client'],addr,1)[0]
 target=struct.unpack('<I',virtual_read(data['client'],0x491c74+i*4,4))[0]
 controls.append(dict(control=hex(control),table_address=hex(addr),index=hex(i),target=hex(target)))
assert [x['control'] for x in controls if x['target']=='0x48c934']==['0x179','0x17e']
assert virtual_read(data['server'],0x812cdd8+4*(0xc7-0x3f),4)==struct.pack('<I',0x8088b1a)
# Independent pinned T213 archive windows for the critical handler and client bulk body.
archive=json.loads((ROOT/'tests/fixtures/starter-source-evidence.json').read_text())
assert hashlib.sha256((ROOT/'tests/fixtures/starter-source-evidence.json').read_bytes()).hexdigest()=='df34ed4dd2d18e7d55c7514d1e833b47c075b0936d9c00d8b686f840a130b7db'
for key,start,size,h in [('client',0x48c934,207,'344780a4067ce66a300f1f487df7ccf29df682de507e354a387faf415a73ab42'),('server',0x80df8b0,160,'b86cc0198420c6f6155edaddf4b68ef42036459937e721b8a7936d8366f341cd')]:
 assert hashlib.sha256(virtual_read(data[key],start,size)).hexdigest()==h
calls=[('client',0x48c966,0x481e00),('client',0x48c9c3,0x4515c0),('client',0x48c9d8,0x4515c0),('client',0x48c9ec,0x4515c0),('client',0x48c9f9,0x4141e0),('client',0x472a24,0x4ab5e0),('server',0x8088b27,0x80df8b0),('server',0x80df8c3,0x80cc7f0),('server',0x80df90f,0x80c95e0),('server',0x80c9609,0x80c9310),('server',0x80c96a3,0x809c6b0),('server',0x80c96af,0x809c2c0)]
for key,at,target in calls:
 b=virtual_read(data[key],at,5);assert b[0]==0xe8 and at+5+struct.unpack('<i',b[1:])[0]==target
result=dict(task='T1108',offline_static_only=True,live_or_deployment_verified=False,source_pins=pins,windows=windows,control_dispatch=controls,direct_calls=[dict(source=k,at=hex(a),target=hex(t)) for k,a,t in calls],source_relocation_evidence='docs/evidence/t999-owner-cleanse-contract/source.json',archive_sha256='df34ed4dd2d18e7d55c7514d1e833b47c075b0936d9c00d8b686f840a130b7db')
(OUT/'source-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status='static_source_verified',sources=len(pins),windows=len(windows),bytes=sum((int(w['end_exclusive'],16)-int(w['start'],16)) for w in windows),direct_calls=len(calls),bulk_controls=[x for x in controls if x['target']=='0x48c934']),ensure_ascii=False))
