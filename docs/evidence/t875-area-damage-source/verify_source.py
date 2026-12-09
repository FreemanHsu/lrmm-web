#!/usr/bin/env python3
"""T875 bounded offline source evidence; no network, SQL, credentials or source writes."""
import hashlib,json,re,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
if not (ROOT/'gateway').is_dir(): ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from research_inventory import CLIENT,CLIENT_ASM,HASHES,virtual_read
from research_skill_basics import static_files,skill_list
from protocol import crypt,TABLE
sha=lambda b:hashlib.sha256(b).hexdigest()
paths={'client':CLIENT,'client_asm':CLIENT_ASM,'server':ROOT/'var/research-sources/ZoneServer','server_asm':ROOT/'var/research-sources/ZoneServer.asm'}
blobs={k:p.read_bytes() for k,p in paths.items()}
for k,b in blobs.items():assert sha(b)==HASHES[k],k
refs=[]
for name in ('t773-area-stun-source.json','t859-area-heal-source/source.json'):
 p=ROOT/'docs/evidence'/name;a=json.loads(p.read_bytes())
 for w in a['windows']:
  b=virtual_read(blobs[w['source']],int(w['va'],16),int(w['end_exclusive'],16)-int(w['va'],16))
  assert b.hex()==w['hex'] and sha(b)==w['sha256'],w['label']
 refs.append({'path':str(p.relative_to(ROOT)),'sha256':sha(p.read_bytes()),'verified_windows':len(a['windows'])})
specs=[
 ('server','13 success and damage dispatch',0x804d4cc,0x804d5e6),
 ('server','13 success formula 40 plus ten per level',0x804df50,0x804df60),
 ('server','13 damage formula',0x804e100,0x804e128),
 ('server','common formula random result and u16 output',0x804e650,0x804e819),
 ('server','area damage apply and initialized rows',0x807b350,0x807b6ed),
 ('server','area HP damage call and record result',0x807b945,0x807b99c),
 ('server','kind4 damage return is supplied amount',0x807a2a0,0x807a45a),
 ('server','mob HP subtraction and death before return',0x80c6c00,0x80c6e38),
 ('server','preconditions and distinct invalid-kind zero branches',0x807be10,0x807c340),
 ('server','formula zero skips area apply and MP',0x807c340,0x807c495),
 ('server','hero cooldown precedes formula',0x807cee7,0x807cf0f),
 ('server','driver return with no output value on failure',0x807bca7,0x807bcd5),
 ('server','hero use local output not initialized before call',0x80b39a0,0x80b3ae8),
 ('client','95 reader sends per row value to handler',0x4103c0,0x410609),
 ('client','success row monster HP saturating decrement',0x41aa80,0x41ab55),
 ('client','13 target effect and center232',0x41ae7e,0x41aeaa),
 ('client','skill dispatch tables',0x41affc,0x41b044),
]
lines={k:blobs[k+'_asm'].decode().splitlines() for k in ('client','server')};windows=[]
for kind,label,start,end in specs:
 raw=virtual_read(blobs[kind],start,end-start);selected=[]
 for line in lines[kind]:
  m=re.match(r'\s*([0-9a-f]{6,8})(?::| )',line)
  if m and start<=int(m[1],16)<end:selected.append(line)
 windows.append(dict(source=kind,label=label,va=hex(start),end_exclusive=hex(end),hex=raw.hex(),sha256=sha(raw),disassembly=selected))
tables=static_files(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
expected=json.loads((ROOT/'docs/evidence/t692-skill-family.json').read_bytes())['table_sha256']
for k,b in tables.items():assert sha(b)==expected[k],k
rows=[]
for at,expected in [(960,[255,13,1,70,8,4,15,0,6000]),(976,[255,13,2,100,8,4,45,0,4500])]:
 raw=tables['s_SkillData.MYD'][at:at+16];assert list(struct.unpack('<6BHII',raw))==expected
 rows.append(dict(source='s_SkillData.MYD',offset=at,length=16,hex=raw.hex(),sha256=sha(raw),values=expected))
raw=tables['s_SkillProperty.MYD'][544:592]
assert raw.hex()=='03002b010c020d0ce78886e8a382e781abe784b0087430303030303031087430303030313131010a020308905f010000',raw.hex()
rows.append(dict(source='s_SkillProperty.MYD',offset=544,length=48,hex=raw.hex(),sha256=sha(raw)))
scripts={}
for name in ('skillinfo','spl230','spl231','spl232'):
 p=CLIENT.parent/'data/script'/f'{name}.sct';raw=p.read_bytes();decoded=crypt(raw,123,TABLE[500]).decode('gb18030')
 selected=[l for l in decoded.splitlines() if l.split() and l.split()[0]=='13'] if name=='skillinfo' else decoded.splitlines()
 scripts[name]={'path':str(p),'sha256':sha(raw),'lines':selected}
assert scripts['skillinfo']['lines'][0].split()[1:5]==['爆裂火焰','2','230','231']
assert (0x9ab368-0x9876a8)//0x278==232
idx=virtual_read(blobs['client'],0x41b028+13-2,1)[0];dispatch=struct.unpack('<I',virtual_read(blobs['client'],0x41affc+4*idx,4))[0];assert dispatch==0x41ae7e
p=ROOT/'tests/fixtures/entry-packets.json';packets=json.loads(p.read_bytes());hist=[]
for i,row in enumerate(packets):
 b=bytes.fromhex(row['data'])
 if b[0]==0x4a:
  for s in skill_list(b):
   if s['skill']==13:hist.append({'packet_index':i,'packet_hex':b.hex(),'skill':s['skill'],'level':s['level'],'allocated_sp':s['allocated_sp']})
assert len(hist)==1 and hist[0]['level']==2 and hist[0]['allocated_sp']==45
print(json.dumps(dict(task='T875',offline_only=True,current_db_verified=False,live_verified=False,
 sources={k:{'path':str(paths[k]),'sha256':sha(b)}for k,b in blobs.items()},reused_evidence=refs,
 table_sha256={k:sha(b)for k,b in tables.items()},static_rows=rows,scripts=scripts,
 historical_ownership={'path':str(p.relative_to(ROOT)),'sha256':sha(p.read_bytes()),'records':hist},
 property_candidate={'skillIndex':13,'targetRangeClass':1,'positiveEffect':0,'effectIndex':0,'effectingStat':10,'maxLevel':2,'targetClass':'t0000001','pkTargetClass':'t0000111'},
 client13_dispatch=hex(dispatch),windows=windows),ensure_ascii=False,indent=2))
