"""Read-only original/static and archived packet verification; never live."""
import gzip,hashlib,json,re,sys
from pathlib import Path
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R/'tools'))
from research_inventory import SERVER,SERVER_ASM,virtual_read
sha=lambda b:hashlib.sha256(b).hexdigest()
r=json.loads((Path(__file__).parent/'report.json').read_text());z=SERVER.read_bytes();asm=SERVER_ASM.read_bytes()
assert sha(z)==r['source_sha256']['server'] and sha(asm)==r['source_sha256']['server_asm']
for w in r['windows']:
 start,end=int(w['start'],16),int(w['end'],16);b=virtual_read(z,start,end-start)
 assert b.hex()==w['hex'] and sha(b)==w['sha256']
 lines=[]
 for line in asm.decode().splitlines():
  m=re.match(r'\s*([0-9a-f]+):',line)
  if m and start<=int(m[1],16)<end:lines.append(line)
 assert lines==w['assembly']
base=R/'docs/evidence/t1019-actual02';raw=gzip.decompress((base/'packets.ndjson.gz').read_bytes());report=gzip.decompress((base/'report.json.gz').read_bytes())
assert sha(raw)==r['source_sha256']['actual02_packets'] and sha(report)==r['source_sha256']['actual02_report']
rows=[json.loads(x)for x in raw.splitlines()]
for e in r['events']:
 row=rows[e['line']-1];assert row['epoch']==e['epoch']==669 and row['received_ms']==e['received_ms'] and row['data']==e['hex']
assert r['vitals'][1]['hp_mp_max']==[143,52,143,52] and r['vitals'][2]['hp_mp_max']==[62,15,143,52]
assert 0x214+0x76==0x28a and 0x214+0x78==0x28c and 0x52+12*2==0x6a and 0x52+13*2==0x6c
out=dict(status='passed',source_windows=len(r['windows']),actual_events=len(r['events']),original_sources=True,actual_live_actions=False,runtime_instruction_trace=False,persistence_fixed=False)
print(json.dumps(out))
