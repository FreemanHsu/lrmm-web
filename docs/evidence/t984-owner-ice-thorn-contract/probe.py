#!/usr/bin/env python3
"""T984: bounded offline skill27 contract and explicitly requested skill26 follow-up.
No network, SQL execution, credentials, process inspection, or repository writes.
--build writes only sibling source.json. Default rebuilds and checks original pins.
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
from skill_effects import skill_effects
from entry import entity_motion
sha=lambda b:hashlib.sha256(b).hexdigest()
FIELDS=('skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime')
ROWS={27:[(27,1,50,8,0,18,4000,6000),(27,2,60,8,0,39,5000,7000),(27,3,70,8,0,63,6000,8000)],26:[(26,1,50,8,0,30,4000,6000),(26,2,70,8,0,65,6000,8000)]}
old=json.loads((ROOT/'docs/evidence/t959-owner-speed-contract/source.json').read_bytes())
keep=['default immediate damage and positive value','default ratio multiplication and truncation','effect expiry guard and formula dispatch','store expiry and 12/13 opposing effect cancellation','owner MP99 broadcast and target45 start','owner MP stat11','owner learned MP shared CD preconditions','normal target mask','PK mask and relation guard','relation self own pets monster','98 target identity validation','45 start target own connection','normal entity98 target sender']
SPECS=[(w['source'],w['label'],int(w['va'],16),int(w['end_exclusive'],16)) for w in old['windows'] if w['label'] in keep]
SPECS += [
 ('server','full formula initialization proves exact overrides and defaults',0x804d280,0x804d854),
 ('server','GetRandom bounded source',0x807fd00,0x807fd44),
 ('server','GetRandom float scale',0x812bda8,0x812bdac),
 ('server','26 and27 success base100',0x804dfb0,0x804dfca),
 ('server','26 Thorn and27 Freeze effect ratios',0x804e2e0,0x804e317),
 ('server','Thorn andFreeze constants',0x8127bb4,0x8127bbc),
 ('server','common random and immediate damage clamps',0x804e650,0x804e819),
 ('server','skillblock random and positive2 bypass subtraction',0x804e580,0x804e64c),
 ('server','single target positive2 path and effect assignment',0x807ca81,0x807cde9),
 ('server','positive2 continuation cooldown and monster preconditions',0x807cec9,0x807cfce),
 ('server','owner sharedCD before formula success dispatch',0x807c2c0,0x807c41b),
 ('server','owner targetkind4 and post-success positive2 hero-index refresh',0x80b39a0,0x80b3c69),
 ('server','monster target precondition',0x80c10c0,0x80c10f9),
 ('server','monster full ordinary attack function no effect12 consumption',0x80c3db0,0x80c4730),
 ('server','monster full Com state machine no effect12; effect11 budget and4 stop',0x80c7100,0x80c75ca),
 ('server','monster effect11 time test uses embedded XHENCH_INFO',0x8093fa0,0x8093fcb),
 ('server','monster movement init and stop packet',0x80c2b70,0x80c2da0),
 ('server','monster effect expiry45 no statrefresh',0x80c2da0,0x80c2f67),
 ('server','monster create movement and attack base field mapping',0x80c3050,0x80c30b2),
 ('server','monster path mover full current byte budget arithmetic',0x80c4b60,0x80c4e33),
 ('server','monster78 authoritative packet layout',0x80ce5e0,0x80ce652),
 ('server','hero effect12 attack interval separate from monster',0x80b2b29,0x80b2b94),
]
REFS=['docs/CONTRACTS.md','docs/evidence/t959-owner-speed-contract/source.json','docs/evidence/t976-owner-haste-contract/source.json','docs/evidence/t928-pet19-actual02/report.json','gateway/monster_stun_profiles.py','gateway/monster_stun_session.py','gateway/monster_skill_observations.py','gateway/owner_weaken_intent.py','gateway/owner_bind_intent.py','gateway/skill_cast.py','gateway/entry.py','gateway/standalone.py']
def query(skill):
 n=len(ROWS[skill]);sql=old['deployment_query']['sql'].replace('=28',f'={skill}').replace('LIMIT 4',f'LIMIT {n+1}')
 sql=sql.replace("CAST(p.targetClass AS BINARY)=CAST('t1111110' AS BINARY)","CAST(p.targetClass AS BINARY)=CAST('t0000001' AS BINARY)")
 sql=sql.replace("CAST(p.pkTargetClass AS BINARY)=CAST('t1111110' AS BINARY)","CAST(p.pkTargetClass AS BINARY)=CAST('t0001111' AS BINARY)")
 return dict(executed=False,sql=sql,expected=[list(r)+[skill,0,2,skill-15,0,n,8,1,8,1,1,1,0,15000,0,2 if skill==27 else 3,n] for r in ROWS[skill]],rule=f'Exactly {n} ordered rows,25 integer columns; COUNT1/1/{n}; LIMIT{n+1} overflow sentinel; reject NULL/missing/extra/duplicate/drift. No live/runtime/learned authorization.')
def build():
 paths=dict(client=CLIENT,client_asm=CLIENT_ASM,server=SERVER,server_asm=SERVER_ASM)
 blobs={k:p.read_bytes() for k,p in paths.items()};assert {k:sha(v) for k,v in blobs.items()}==HASHES
 tables=static_files(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'));assert {k:sha(v) for k,v in tables.items()}==old['table_sha256']
 sp=importlib.util.spec_from_file_location('property_decoder',ROOT/'docs/evidence/t894-pet-skill-source/probe.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
 raw=tables['s_SkillProperty.MYD'];at=0;props=[]
 while at<len(raw):
  size=4+int.from_bytes(raw[at+1:at+3],'big')+raw[at+3];b=raw[at:at+size];p=m.property_row(b)
  if p['skillIndex'] in (26,27):props.append(dict(property=p,offset=at,hex=b.hex(),sha256=sha(b)))
  at+=size
 data=[];raw=tables['s_SkillData.MYD']
 for at in range(0,len(raw),16):
  b=raw[at:at+16];r=struct.unpack('<6BHII',b)
  if r[1] in (26,27):data.append(dict(data=dict(zip(FIELDS,r[1:])),offset=at,hex=b.hex(),sha256=sha(b)))
 for sk in (26,27):assert [x['data'] for x in data if x['data']['skill_index']==sk]==[dict(zip(FIELDS,r)) for r in ROWS[sk]]
 asms={}
 for src in ('server','client'):
  asms[src]=[];bounds=[(a,b) for s,_,a,b in SPECS if s==src]
  for n,line in enumerate(blobs[src+'_asm'].decode().splitlines(),1):
   match=re.match(r'\s*([0-9a-f]{6,8})(?::| )',line)
   if match and any(a<=int(match[1],16)<b for a,b in bounds):asms[src].append((int(match[1],16),n,line))
 windows=[]
 for src,label,a,b in SPECS:
  raw=virtual_read(blobs[src],a,b-a);lines=[dict(line=n,text=l) for va,n,l in asms[src] if a<=va<b]
  windows.append(dict(source=src,label=label,va=hex(a),end_exclusive=hex(b),hex=raw.hex(),sha256=sha(raw),lines=lines))
 script=CLIENT.parent/'data/script/skillinfo.sct';raw=script.read_bytes();scripts=[dict(line=n,text=l) for n,l in enumerate(crypt(raw,123,TABLE[500]).decode('gb18030').splitlines(),1) if l.split() and l.split()[0] in ('26','27')]
 h=json.loads((ROOT/'docs/evidence/t928-pet19-actual02/report.json').read_bytes())['steps'][11]
 history=dict(reference=REFS[3],json_path='steps[11].state.world.skills',epoch=h['state']['epoch'],complete=h['state']['world']['skills_snapshot_complete'],rows=[x for x in h['state']['world']['skills'] if x['skill'] in (26,27)],fresh_authorization=False)
 return dict(task='T984',baseline='bad77dfc',scope='27 owner to ordinary current monster; requested bounded26 follow-up only',offline_only=True,current_configuration_verified=False,live_verified=False,source_paths={k:str(v) for k,v in paths.items()},source_sha256=HASHES,table_sha256={k:sha(v) for k,v in tables.items()},properties=props,data=data,windows=windows,script=dict(path=str(script),sha256=sha(raw),decoded_lines=scripts),history=history,references=[dict(path=p,sha256=sha((ROOT/p).read_bytes())) for p in REFS],deployment_queries={str(sk):query(sk) for sk in (27,26)})
def verify(a):
 assert len(a['properties'])==2 and [p['offset'] for p in a['properties']]==[1128,1172]
 for row in a['properties']:
  p=row['property'];sk=p['skillIndex'];assert(p['targetClass'],p['pkTargetClass'],p['positiveEffect'],p['effectIndex'],p['maxLevel'])==('t0000001','t0001111',2,sk-15,len(ROWS[sk]))
 assert a['history']['complete'] and a['history']['rows']==[dict(skill=26,level=2,allocated_sp=65),dict(skill=27,level=3,allocated_sp=63)]
 assert struct.unpack('<ff',bytes.fromhex(next(w['hex'] for w in a['windows'] if w['label']=='Thorn andFreeze constants')))==(0.25,0.20000000298023224)
 for sk in (26,27):
  for code in range(256):
   assert skill_alarm(struct.pack('<BHBHH',0x99,3<<13|4<<10|37,code,sk,0xbeef))==dict(caster_kind=3,target_kind=4,target_id=37,raw_result=code,skill=sk)
  end=skill_effects(bytes([0x45,4,37,0,1,1,sk,sk-15]));assert end['kind']==4 and end['entity']==37 and end['action']==1
  assert all(len(row)==25 for row in a['deployment_queries'][str(sk)]['expected'])
 for budget in (0,1,31,255):assert entity_motion(struct.pack('<BH5BI',0x78,4<<13|37,budget,10,10,10,10,123))['budget']==budget
 return dict(task='T984',original_levels=5,finite_windows=len(SPECS),synthetic99_codes=512,synthetic45_end_and78=True,original_sources_match=True,current_configuration_verified=False,live_verified=False,production_enabled=False)
if __name__=='__main__':
 a=build();result=verify(a)
 if '--build' in sys.argv:(HERE/'source.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n')
 else:
  archive=json.loads((HERE/'source.json').read_bytes());assert {k:v for k,v in archive.items() if k!='references'}=={k:v for k,v in a.items() if k!='references'}
  result['working_reference_drift']=[r['path'] for r,now in zip(archive['references'],a['references']) if r!=now]
 print(json.dumps(result,ensure_ascii=False))
