#!/usr/bin/env python3
"""T991 bounded offline source probe. No network, SQL, credentials or game execution.
Writes only its sibling source.json on --build. Default rechecks archive and sources.
"""
import hashlib,importlib.util,json,re,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');HERE=Path('/private/tmp/t991-exclusive')
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from research_inventory import CLIENT,CLIENT_ASM,HASHES,virtual_read
from research_skill_basics import static_files
from protocol import crypt,TABLE
from skill_cast import skill_alarm
sha=lambda b:hashlib.sha256(b).hexdigest()
FIELDS=('skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime')
ROWS=[(5,l,10+10*l,8,0,sp,0,cd) for l,sp,cd in [(1,3,5500),(2,8,5500),(3,16,5000),(4,26,5000),(5,39,4500),(6,55,4500),(7,75,4000)]]
old=json.loads((ROOT/'docs/evidence/t976-owner-haste-contract/source.json').read_bytes())
keep=['default formula table initialization','shared owner cooldown and rejected mask','owner MP stat11','owner learned MP shared CD preconditions','normal target mask','PK mask and relation guard','relation self own pets monster','98 target identity validation','normal entity98 target sender','owner MP99 broadcast and target45 start']
SPECS=[(w['source'],w['label'],int(w['va'],16),int(w['end_exclusive'],16)) for w in old['windows'] if w['label'] in keep]
SPECS=[(s,'full formula initialization proves5 default block100',a,0x804d854) if label=='default formula table initialization' else (s,label,a,b) for s,label,a,b in SPECS]
SPECS += [('server',label,a,b) for label,a,b in [
 ('5 success dispatch',0x804d3ec,0x804d3fa),('5 damage dispatch',0x804d582,0x804d596),('5 positive dispatch',0x804d60e,0x804d622),
 ('5 success formula',0x804de70,0x804deb1),('5 damage formula and HP1 boundary',0x804e010,0x804e08b),('5 positive mirrors damage and selects caster',0x804e130,0x804e13f),
 ('common success random and normalization',0x804e650,0x804e819),('blockbreak base100',0x804e3c0,0x804e3ca),('blockbreak second random',0x804e580,0x804e64c),
 ('rand import',0x804cf18,0x804cf1e),('GetRandom scaling',0x807fd00,0x807fd44),('six constant',0x8127b78,0x8127b7c),('half constant',0x8127b84,0x8127b88),('twenty constant',0x8127b94,0x8127b98),('hundred constant',0x8127bc0,0x8127bc4),('random scale constant',0x812bda8,0x812bdac),
 ('owner and monster stats snapshot',0x807a460,0x807a697),('distance and owner cooldown before formula',0x807c27e,0x807c317),('formula invocation result and single-target selection',0x807c317,0x807c41b),
 ('single target block and positive target selection',0x807ca81,0x807cc6f),('monster path selects blockcheck',0x807cec9,0x807cee7),('resisted14 skips HP application',0x807cdd0,0x807cde9),
 ('caster positive add saturates u16',0x807d0db,0x807d133),('caster HP setter',0x807d2c3,0x807d2f3),('ApplyDamage return becomes99 tail',0x807d229,0x807d297),
 ('owner absolute HP MP clamp and BD',0x809c720,0x809c829),('monster target precondition',0x80c10c0,0x80c10f9),('damage monster dispatch',0x807a400,0x807a458),('damage returns nominal input',0x807a371,0x807a380),('monster subtract and death condition',0x80c6c00,0x80c6cb3),
 ('99 writer',0x80ce400,0x80ce48b),('owner outer failure99',0x80b3a78,0x80b3ae8)]]
SPECS += [('client','99 receiver owner current-level dispatch',0x404099,0x4041f8)]
REFS=['docs/CONTRACTS.md','docs/FEATURES.md','docs/tasks/T399-growth-allocation.md','gateway/skill_cast.py','gateway/monster_stun_session.py','gateway/owner_weaken_intent.py','gateway/fireball_session.py','gateway/standalone.py']
def build():
 paths=dict(client=CLIENT,client_asm=CLIENT_ASM,server=ROOT/'var/research-sources/ZoneServer',server_asm=ROOT/'var/research-sources/ZoneServer.asm')
 blobs={k:p.read_bytes() for k,p in paths.items()};assert {k:sha(v) for k,v in blobs.items()}==HASHES
 tables=static_files(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'));assert {k:sha(v) for k,v in tables.items()}==old['table_sha256']
 sp=importlib.util.spec_from_file_location('property_decoder',ROOT/'docs/evidence/t894-pet-skill-source/probe.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
 raw=tables['s_SkillProperty.MYD'];at=0;props=[]
 while at<len(raw):
  size=4+int.from_bytes(raw[at+1:at+3],'big')+raw[at+3];b=raw[at:at+size];p=m.property_row(b)
  if p['skillIndex']==5:props.append(dict(property=p,offset=at,hex=b.hex(),sha256=sha(b)))
  at+=size
 data=[];raw=tables['s_SkillData.MYD']
 for at in range(0,len(raw),16):
  b=raw[at:at+16];r=struct.unpack('<6BHII',b)
  if r[1]==5:data.append(dict(data=dict(zip(FIELDS,r[1:])),offset=at,hex=b.hex(),sha256=sha(b)))
 assert len(props)==1 and [r['data'] for r in data]==[dict(zip(FIELDS,r)) for r in ROWS]
 asms={}
 for src in ['server','client']:
  asms[src]=[];bounds=[(a,b) for s,_,a,b in SPECS if s==src]
  for n,line in enumerate(blobs[src+'_asm'].decode().splitlines(),1):
   mt=re.match(r'\s*([0-9a-f]{6,8})(?::| )',line)
   if mt and any(a<=int(mt[1],16)<b for a,b in bounds):asms[src].append((int(mt[1],16),n,line))
 windows=[]
 for src,label,a,b in SPECS:
  raw=virtual_read(blobs[src],a,b-a);lines=[dict(line=n,text=l) for va,n,l in asms[src] if a<=va<b]
  windows.append(dict(source=src,label=label,va=hex(a),end_exclusive=hex(b),hex=raw.hex(),sha256=sha(raw),lines=lines))
 script=CLIENT.parent/'data/script/skillinfo.sct';raw=script.read_bytes();lines=[dict(line=n,text=l) for n,l in enumerate(crypt(raw,123,TABLE[500]).decode('gb18030').splitlines(),1) if l.split() and l.split()[0]=='5']
 query=old['deployment_query']['sql'].replace('=29','=5').replace('LIMIT 3','LIMIT 8').replace("'t1111110'","'t0000001'",1).replace("'t1111110'","'t0001111'",1)
 return dict(task='T991',baseline='183d7cbaeb90e5e645d87bb8da468dc4a3eb508c',offline_only=True,current_configuration_verified=False,live_verified=False,source_paths={k:str(v) for k,v in paths.items()},source_sha256=HASHES,table_sha256={k:sha(v) for k,v in tables.items()},property=props[0],data=data,windows=windows,script=dict(path=str(script),sha256=sha(raw),decoded_lines=lines),references=[dict(path=p,sha256=sha((ROOT/p).read_bytes())) for p in REFS],deployment_query=dict(executed=False,sql=query,expected=[list(r)+[5,0,0,0,10,7,8,1,8,1,1,1,0,10000,0,2,7] for r in ROWS],check='Exactly7 ordered rows, 25 integers; Data per-level count1, Property count1, Data total7, LIMIT8 overflow sentinel; reject null/duplicate/missing/extra/drift. DB name/runtime/fresh ownership not certified.'))
def base_success(level):return 40+10*int(level*.5+.5)
def formula(level,accuracy,luck,hp):
 # Offline mathematical transcription of the finite original path, not production logic.
 d=max(1,int(((accuracy+.5*luck)/6+20)*level))
 if d>=hp:d=hp-1
 native=d if d>=1 else -1
 damage=max(native,0)
 positive=damage if damage else 1 # CallSkill minimum-zero normalization
 return dict(native_damage=native,damage=damage,nominal_heal=positive)
def verify(a):
 assert [base_success(l) for l in range(1,8)]==[50,50,60,60,70,70,80]
 by={w['label']:w for w in a['windows']}
 assert struct.unpack('<f',bytes.fromhex(by['random scale constant']['hex']))==(2**-31,)
 for code in range(256):
  p=skill_alarm(struct.pack('<BHBHH',0x99,3<<13|4<<10|57,code,5,0xbeef))
  assert p==dict(caster_kind=3,target_kind=4,target_id=57,raw_result=code,skill=5)
 cases=[(1,6,4,100),(7,600,400,5000),(7,600,400,2),(7,600,400,1)]
 values=[dict(input=list(c),output=formula(*c)) for c in cases]
 assert values[-1]['output']==dict(native_damage=-1,damage=0,nominal_heal=1)
 assert values[-2]['output']==dict(native_damage=1,damage=1,nominal_heal=1)
 # Bounds for normal HP>1; same-HP full owner clamp is a real server setter path.
 for level in range(1,8):
  for hp in [2,3,10,100,65535]:
   d=formula(level,65535,65535,hp)['damage'];assert 1<=d<hp
 return dict(task='T991',finite_windows=len(SPECS),original_levels=7,base_success=[base_success(l) for l in range(1,8)],synthetic99_codes=256,formula_examples=values,boundary='HP1 gives damage0 nominalHeal1 statically; not live verified and not by itself a skill-wide blocker',current_configuration_verified=False,live_verified=False)
if __name__=='__main__':
 a=build();r=verify(a)
 if '--build' in sys.argv:(HERE/'source.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n')
 else:
  archived=json.loads((HERE/'source.json').read_bytes())
  assert {k:v for k,v in a.items() if k!='references'}=={k:v for k,v in archived.items() if k!='references'}
  r['working_reference_drift']=[x['path'] for x,y in zip(archived['references'],a['references']) if x!=y]
 r['original_sources_match']=True
 print(json.dumps(r,ensure_ascii=False,indent=2))
