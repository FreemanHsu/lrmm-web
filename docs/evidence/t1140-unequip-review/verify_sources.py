"""Read existing native windows and add only direct 4D inventory dependencies."""
import hashlib,json,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1140-unequip-review')
sys.path.insert(0,str(ROOT/'tools'))
from research_inventory import virtual_read,HASHES,CLIENT,CLIENT_ASM
paths={'client':CLIENT,'client_asm':CLIENT_ASM,'server':ROOT/'var/research-sources/ZoneServer','server_asm':ROOT/'var/research-sources/ZoneServer.asm'}
blobs={k:p.read_bytes() for k,p in paths.items()};h=lambda b:hashlib.sha256(b).hexdigest()
assert all(h(blobs[k])==v for k,v in HASHES.items())
priorpath=ROOT/'docs/evidence/t1120-pocket-equipment-source/source-evidence.json';prior=json.loads(priorpath.read_text())
reused=[]
for i in (1,2,3,4,8,9,10,11):
 w=prior['windows'][i];raw=virtual_read(blobs[w['source']],int(w['start'],16),int(w['end_exclusive'],16)-int(w['start'],16))
 assert raw.hex()==w['bytes_hex'] and h(raw)==w['sha256']
 reused.append(dict(index=i,source=w['source'],start=w['start'],end_exclusive=w['end_exclusive'],sha256=h(raw)))
new=[]
for source,lo,hi,label in [('client',0x41bf30,0x41bf5a,'pocket lookup called by existing4D UI'),('server',0x80a3ff0,0x80a41e6,'ordinary inventory first free destination and add85'),('server',0x809f940,0x809fa7a,'inventory85 full record serializer'),('server',0x809f6a0,0x809f799,'returned twelve-byte item fields and duration list lookup'),('server',0x8064fd0,0x806508b,'copied item fields preserve stored duration')]:
 raw=virtual_read(blobs[source],lo,hi-lo)
 lines=[x for x in blobs[source+'_asm'].decode().splitlines() if (m:=re.match(r'^\s*([0-9a-fA-F]{7,8})(?::| )',x)) and lo<=int(m[1],16)<hi]
 assert lines
 new.append(dict(label=label,source=source,start=hex(lo),end_exclusive=hex(hi),sha256=h(raw),bytes_hex=raw.hex(),assembly=lines))
expiry_path=ROOT/'docs/evidence/t1127-projection-review/source-windows02.json'
x=json.loads(expiry_path.read_text());print('expiry keys',x.keys())
result=dict(classification='static_native_read_only_no_execution',sources={str(paths[k]):h(v) for k,v in blobs.items()},prior_source=str(priorpath),prior_source_sha256=h(priorpath.read_bytes()),reused_t1120_windows_verified=reused,direct_added_windows=new,expiry_evidence=str(expiry_path),expiry_evidence_sha256=h(expiry_path.read_bytes()))
(OUT/'source-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status='pass',reused_windows=len(reused),additional_direct_windows=len(new),native_sources_sha_verified=True),ensure_ascii=False))
