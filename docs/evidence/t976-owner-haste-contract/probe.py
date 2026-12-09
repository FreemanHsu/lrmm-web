#!/usr/bin/env python3
"""T976 finite offline original skill29 contract. No network/SQL/credentials/process access.
--build writes only sibling source.json; default verifies rebuild byte-equivalence.
"""
import hashlib,importlib.util,json,re,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from research_inventory import CLIENT,CLIENT_ASM,SERVER,SERVER_ASM,HASHES,virtual_read
from research_skill_basics import static_files
from protocol import crypt,TABLE
from skill_cast import skill_alarm
from skill_effects import skill_effects,reset_skill_effect_state,apply_skill_effect_snapshot,reduce_skill_effects
sha=lambda b:hashlib.sha256(b).hexdigest()
FIELDS=('skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime')
ROWS=[(29,1,50,8,0,30,360000,15000),(29,2,70,8,0,65,480000,25000)]
# Recheck original common paths, with 29's own dispatch/formula/11-14 branch.
old=json.loads((ROOT/'docs/evidence/t959-owner-speed-contract/source.json').read_bytes())
keep=['default formula table initialization','default immediate damage and positive value','default ratio multiplication and truncation','effect expiry guard and formula dispatch','single target positive2 duration path','28 effect assignment and success refresh bool','owner MP99 broadcast and target45 start','shared owner cooldown and rejected mask','owner MP stat11','owner learned MP shared CD preconditions','normal target mask','PK mask and relation guard','relation self own pets monster','98 target identity validation','45 start target own connection','45 expiry and refresh','normal entity98 target sender']
SPECS=[(w['source'],w['label'].replace('28 effect assignment','common effect assignment'),int(w['va'],16),int(w['end_exclusive'],16)) for w in old['windows'] if w['label'] in keep]
SPECS += [('server','UseSkill caller and target refresh routing',0x80b3a78,0x80b3c69),('server','29 success dispatch',0x804d49c,0x804d4b0),('server','29 success base',0x804dfe0,0x804dfea),('server','29 effect dispatch',0x804d74e,0x804d762),('server','29 Moveup formula',0x804e340,0x804e357),('server','Moveup float constant',0x8127bb4,0x8127bb8),('server','effect store and exact 11-14 mutual cancellation',0x807acb0,0x807aee2),('server','movement base equipment ratio and clamp31',0x80b27e1,0x80b2870),('server','movement zero clamp1',0x80b28bf,0x80b28d6),('server','effect11 subtract then effect14 add movement',0x80b2a55,0x80b2b29),('server','move consumes current movement budget',0x80a2091,0x80a20c4),('server','BC movement field',0x809de00,0x809df04),('server','66 record movement budget offset50',0x80b4192,0x80b419f),('client','BC stats and speed receiver',0x403180,0x4031eb),('client','store budget and runtime setter',0x418670,0x418683),('client','runtime movement budget setter',0x450540,0x45054d),('client','66 record initialization',0x41b7f0,0x41b985)]
effectpins=json.loads((ROOT/'docs/evidence/t441-skill-effects.json').read_bytes())
for w in effectpins['anchors']:
 if w['label'].startswith(('45 fields','66 layout','66 prefix')):SPECS.append((w['source'],w['label'],int(w['va'],16),int(w['va'],16)+len(bytes.fromhex(w['hex']))))
REFS=['docs/CONTRACTS.md','docs/tasks/T961-owner-speed-integration.md','docs/evidence/t959-owner-speed-contract/source.json','docs/evidence/t441-skill-effects.json','gateway/owner_speed_profiles.py','gateway/self_effect_candidates.py','gateway/self_effect_profiles.py','gateway/self_evasion_intent.py','gateway/self_evasion_session.py','gateway/skill_cast.py','gateway/entry.py','gateway/standalone.py','web/self-evasion-ui.js','web/world-player.js']
def build():
 paths=dict(client=CLIENT,client_asm=CLIENT_ASM,server=SERVER,server_asm=SERVER_ASM)
 blobs={k:p.read_bytes() for k,p in paths.items()}
 assert {k:sha(v) for k,v in blobs.items()}==HASHES
 tables=static_files(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
 assert {k:sha(v) for k,v in tables.items()}==old['table_sha256']
 sp=importlib.util.spec_from_file_location('property_decoder',ROOT/'docs/evidence/t894-pet-skill-source/probe.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
 raw=tables['s_SkillProperty.MYD'];at=0;props=[]
 while at<len(raw):
  size=4+int.from_bytes(raw[at+1:at+3],'big')+raw[at+3];b=raw[at:at+size];p=m.property_row(b)
  if p['skillIndex']==29:props.append(dict(property=p,offset=at,hex=b.hex(),sha256=sha(b)))
  at+=size
 data=[];raw=tables['s_SkillData.MYD']
 for at in range(0,len(raw),16):
  b=raw[at:at+16];r=struct.unpack('<6BHII',b)
  if r[1]==29:data.append(dict(data=dict(zip(FIELDS,r[1:])),offset=at,hex=b.hex(),sha256=sha(b)))
 assert len(props)==1 and [x['data'] for x in data]==[dict(zip(FIELDS,r)) for r in ROWS]
 asms={}
 for src in ['server','client']:
  asms[src]=[]
  bounds=[(a,b) for s,_,a,b in SPECS if s==src]
  for n,line in enumerate(blobs[src+'_asm'].decode().splitlines(),1):
   match=re.match(r'\s*([0-9a-f]{6,8})(?::| )',line)
   if match and any(a<=int(match[1],16)<b for a,b in bounds):asms[src].append((int(match[1],16),n,line))
 windows=[]
 for src,label,a,b in SPECS:
  raw=virtual_read(blobs[src],a,b-a);lines=[dict(line=n,text=l) for va,n,l in asms[src] if a<=va<b]
  windows.append(dict(source=src,label=label,va=hex(a),end_exclusive=hex(b),hex=raw.hex(),sha256=sha(raw),lines=lines))
 script=CLIENT.parent/'data/script/skillinfo.sct';raw=script.read_bytes();rows=[dict(line=n,text=l) for n,l in enumerate(crypt(raw,123,TABLE[500]).decode('gb18030').splitlines(),1) if l.split() and l.split()[0]=='29']
 return dict(task='T976',baseline='1c13a2a6f3e2d80fd59077cba2202d144b79c713',offline_only=True,current_configuration_verified=False,live_verified=False,source_paths={k:str(v) for k,v in paths.items()},source_sha256=HASHES,table_sha256={k:sha(v) for k,v in tables.items()},skill29_property=props[0],skill29_data=data,windows=windows,script=dict(path=str(script),sha256=sha(raw),decoded_lines=rows),references=[dict(path=p,sha256=sha((ROOT/p).read_bytes())) for p in REFS],deployment_query=dict(executed=False,owner='root only',sql=old['deployment_query']['sql'].replace('=28','=29').replace('LIMIT 4','LIMIT 3'),expected=[list(r)+[29,0,2,14,0,2,8,1,8,1,1,1,0,10000,0,3,2] for r in ROWS],rejection='Exactly 2 ordered rows, 25 integer columns; independent counts1/1/2, LIMIT3 sentinel; reject NULL/missing/duplicate/extra/drift.',limits='Original expectations only; current DB/runtime/learned state/live permission not verified.'))
def verify(a):
 assert struct.unpack('<f',bytes.fromhex(next(w['hex'] for w in a['windows'] if w['label']=='Moveup float constant')))==(0.25,)
 for code in range(256):assert skill_alarm(struct.pack('<BHBHH',0x99,3<<13|3<<10|37,code,29,0xbeef))['skill']==29
 s=apply_skill_effect_snapshot(reset_skill_effect_state(1,37),b'\0',epoch=1,entity=37)
 s=reduce_skill_effects(s,skill_effects(bytes.fromhex('4503250000011d0e')),epoch=1);assert s.public()['effects']==[dict(skill=29,effect=14)]
 s=reduce_skill_effects(s,skill_effects(bytes.fromhex('4503250001011d0e')),epoch=1);assert s.public()['effects']==[]
 s=apply_skill_effect_snapshot(reset_skill_effect_state(2,37),bytes([1,29,14]),epoch=2,entity=37);assert s.complete and s.public()['effects']==[dict(skill=29,effect=14)]
 return dict(task='T976',original_levels=2,finite_windows=len(SPECS),synthetic99_codes=256,synthetic45_and66=True,current_configuration_verified=False,live_verified=False)
if __name__=='__main__':
 a=build();b=(json.dumps(a,ensure_ascii=False,indent=2)+'\n').encode();result=verify(a)
 if '--build' in sys.argv:(HERE/'source.json').write_bytes(b)
 else:
  archived=json.loads((HERE/'source.json').read_bytes())
  assert {k:v for k,v in archived.items() if k!='references'}=={k:v for k,v in a.items() if k!='references'}
  result['working_reference_drift']=[r['path'] for r,now in zip(archived['references'],a['references']) if r!=now]
  result['original_sources_match']=True
 print(json.dumps(result,ensure_ascii=False))
