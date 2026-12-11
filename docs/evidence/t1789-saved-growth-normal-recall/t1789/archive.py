from pathlib import Path
import json,hashlib,gzip
R=Path.cwd();D=R/'docs/evidence/t1789-saved-growth-normal-recall';D.mkdir(parents=True,exist_ok=True)
items=[('report.json',R/'var/t1789-growth01/report.json'),('packets.ndjson',R/'var/t1789-growth01/packets.ndjson'),('execution-sources.tar.gz',R/'var/t1789-growth01/execution-sources.tar.gz'),('growth-safe-events.json',R/'var/t1789-growth01/growth-safe-events.json'),('lease-released.json',R/'var/t1789-lease01.json')]
items += [(str(p.relative_to(R/'var')),p)for p in sorted((R/'var/t1789').rglob('*'))if p.is_file()and p.name!='archive.log'and p.suffix in ('.py','.json','.log','.ndjson')]
items += [(str(p.relative_to(R/'var')),p)for p in sorted((R/'var/t1788').rglob('*'))if p.is_file()and p.suffix in ('.py','.json','.log')]
mapping={}
for name,p in items:
 data=p.read_bytes();packed=p.suffix in ('.json','.ndjson')and len(data)>100000;name+= '.gz'if packed else''
 dest=D/name;dest.parent.mkdir(parents=True,exist_ok=True);payload=gzip.compress(data,mtime=0)if packed else data
 if dest.exists():assert dest.read_bytes()==payload,'Existing partial archive differs'
 else:dest.write_bytes(payload)
 mapping[name]=dict(source=str(p.relative_to(R)),uncompressed_sha256=hashlib.sha256(data).hexdigest(),gzip=packed)
(D/'SOURCE-MAPPING.json').write_text(json.dumps(mapping,indent=2)+'\n')
(D/'PINS.json').write_text(json.dumps({str(p.relative_to(D)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(D.rglob('*'))if p.is_file()},indent=2)+'\n')
print('Archived',len(items),'original artifacts; no raw replacement')
