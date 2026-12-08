#!/usr/bin/env python3
"""T859 bounded offline provenance; stdout only, no network/credentials/mutations."""
import hashlib,json,re,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from research_inventory import CLIENT,CLIENT_ASM,HASHES,virtual_read
from research_skill_basics import static_files,skill_list
from protocol import crypt,TABLE
sha=lambda b:hashlib.sha256(b).hexdigest()
paths={'client':CLIENT,'client_asm':CLIENT_ASM,'server':ROOT/'var/research-sources/ZoneServer','server_asm':ROOT/'var/research-sources/ZoneServer.asm'}
blobs={k:p.read_bytes() for k,p in paths.items()}
for k,b in blobs.items():assert sha(b)==HASHES[k],k
ref=ROOT/'docs/evidence/t773-area-stun-source.json'
a=json.loads(ref.read_bytes())
for w in a['windows']:
 b=virtual_read(blobs[w['source']],int(w['va'],16),int(w['end_exclusive'],16)-int(w['va'],16))
 assert sha(b)==w['sha256'] and b.hex()==w['hex'],w['label']
refs=[{'path':str(ref.relative_to(ROOT)),'sha256':sha(ref.read_bytes()),'verified_original_windows':len(a['windows'])}]
windows=[]
specs=[
 ('server','same owner and party relation',0x8079d90,0x8079f00),
 ('server','party membership wrapper',0x80a2ac0,0x80a2ae2),
 ('server','skill12 base success',0x804df70,0x804df7a),
 ('server','skill12 positive formula',0x804e1b0,0x804e1de),
 ('server','default break formula',0x804e3c0,0x804e3ca),
 ('server','break dispatch and positive bypass',0x804e580,0x804e64c),
 ('server','area positive signed path and record value',0x807b6ed,0x807b765),
 ('server','area positive pet and hero setters',0x807ba59,0x807babd),
 ('server','pet stat setter and cap',0x80931c0,0x8093296),
 ('server','hero stat setter and cap',0x809c720,0x809c829),
 ('server','pet and hero half-open bounds',0x80d0a60,0x80d0e90),
 ('server','property loader numbered columns',0x8083e74,0x8083f8e),
 ('client','skill dispatch tables including12',0x41affc,0x41b044),
]
for kind,label,start,end in specs:
 raw=virtual_read(blobs[kind],start,end-start)
 lines=[]
 for line in blobs[kind+'_asm'].decode().splitlines():
  m=re.match(r'\s*([0-9a-f]{6,8})(?::| )',line)
  if m and start<=int(m[1],16)<end:lines.append(line)
 windows.append(dict(source=kind,label=label,va=hex(start),end_exclusive=hex(end),hex=raw.hex(),sha256=sha(raw),disassembly=lines))
tables=static_files(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
expected_tables=json.loads((ROOT/'docs/evidence/t692-skill-family.json').read_bytes())['table_sha256']
for k,b in tables.items():assert sha(b)==expected_tables[k],k
rows=[]
for at,expected in [(928,[255,12,1,70,8,4,15,0,6000]),(944,[255,12,2,100,8,4,45,0,5000])]:
 raw=tables['s_SkillData.MYD'][at:at+16]
 assert list(struct.unpack('<6BHII',raw))==expected
 rows.append(dict(source='s_SkillData.MYD',offset=at,length=16,hex=raw.hex(),sha256=sha(raw),values=expected))
raw=tables['s_SkillProperty.MYD'][492:544]
assert raw.hex()=='03002f0108020c0fe7bea4e4bd93e6b2bbe79697e69caf08743131313130303008743131313130313001010a020306905f010000',raw.hex()
rows.append(dict(source='s_SkillProperty.MYD',offset=492,length=len(raw),hex=raw.hex(),sha256=sha(raw)))
sct=CLIENT.parent/'data/script/skillinfo.sct';raw=sct.read_bytes()
assert sha(raw)=='ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899'
lines=[l for l in crypt(raw,123,TABLE[500]).decode('gb18030').splitlines() if l.split() and l.split()[0]=='12']
assert len(lines)==1 and lines[0].split()[1]=='群体治疗术'
fixture=ROOT/'tests/fixtures/entry-packets.json'
packets=[bytes.fromhex(r['data']) for r in json.loads(fixture.read_bytes())]
skills=[skill_list(b) for b in packets if b[0]==0x4a]
assert len(skills)==1
owned=[r for r in skills[0] if r['skill']==12]
assert len(owned)==1 and owned[0]['level']==2 and owned[0]['allocated_sp']==45
idx=virtual_read(blobs['client'],0x41b028+12-2,1)[0]
dispatch=struct.unpack('<I',virtual_read(blobs['client'],0x41affc+idx*4,4))[0]
print(json.dumps(dict(task='T859',offline_only=True,live_verified=False,current_db_verified=False,
 sources={k:{'path':str(paths[k]),'sha256':sha(b)} for k,b in blobs.items()},reused_evidence=refs,
 table_sha256={k:sha(b) for k,b in tables.items()},static_rows=rows,
 skillinfo={'sha256':sha(raw),'lines':lines},historical_ownership={'path':str(fixture.relative_to(ROOT)),'sha256':sha(fixture.read_bytes()),'skill':12,'level':2,'allocated_sp':45},
 property_candidate={'skillIndex':12,'targetRangeClass':1,'positiveEffect':1,'effectIndex':0,'effectingStat':10,'maxLevel':2,'targetClass':'t1111000','pkTargetClass':'t1111010'},client12_dispatch=hex(dispatch),windows=windows),ensure_ascii=False,indent=2))
