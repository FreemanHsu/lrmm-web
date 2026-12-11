from pathlib import Path
import sys,hashlib,json
R=Path.cwd();sys.path.insert(0,str(R/'tools'))
from research_inventory import CLIENT,SERVER,HASHES,virtual_read
windows={'server':(0x0809cfea,'c7442404ba000000c70424c0092508e8d2f70200c744240403000000c70424c0092508e8bef702008b83d0ae01000fb74002c70424c009250889442404e834040300'),'client':(0x00414cb3,'68b05d5300e8e392ffff')}
proof={}
for name,path in (('client',CLIENT),('server',SERVER)):
 b=path.read_bytes();h=hashlib.sha256(b).hexdigest();assert h==HASHES[name]
 address,expected=windows[name];assert virtual_read(b,address,len(bytes.fromhex(expected))).hex()==expected
 proof[name]=dict(sha256=h,address=hex(address),bytes_hex=expected)
out=dict(status='pinned1707_BA03_source_and_dispatch_verified',windows=proof,historical961_BA_body_available=False,new_actual_sample=False,source='docs/tasks/T404-growth-level-notices.md')
(R/'var/t1755/static-alarm.json').write_text(json.dumps(out,indent=2)+'\n');print(out['status'])
