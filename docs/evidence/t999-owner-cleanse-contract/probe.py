#!/usr/bin/env python3
"""T999 finite offline read-only original-source probe. Writes sibling archives only on --build.
Never opens network/SQL/credentials; never runs original binaries or controls processes.
"""
import hashlib,importlib.util,json,re,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');HERE=Path('/private/tmp/t999-exclusive')
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from research_inventory import CLIENT,CLIENT_ASM,HASHES,virtual_read
from research_skill_basics import static_files
from protocol import crypt,TABLE
from skill_cast import skill_alarm
from skill_effects import reset_skill_effect_state,apply_skill_effect_snapshot,reduce_skill_effects,skill_effects
sha=lambda b:hashlib.sha256(b).hexdigest()
FIELDS=('skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime')
ROWS=[(25,1,40,8,0,18,0,3000),(25,2,50,8,0,39,0,4000),(25,3,60,8,0,63,0,5000)]
old=json.loads((ROOT/'docs/evidence/t991-owner-snatcher-contract/source.json').read_bytes())
keep=['owner MP99 broadcast and target45 start','shared owner cooldown and rejected mask','owner MP stat11','owner learned MP shared CD preconditions','normal target mask','PK mask and relation guard','relation self own pets monster','98 target identity validation','normal entity98 target sender','common success random and normalization','blockbreak base100','blockbreak second random','GetRandom scaling','hundred constant','random scale constant','distance and owner cooldown before formula','formula invocation result and single-target selection','single target block and positive target selection','owner absolute HP MP clamp and BD','99 writer','owner outer failure99','99 receiver owner current-level dispatch']
SPECS=[(w['source'],w['label'],int(w['va'],16),int(w['end_exclusive'],16)) for w in old['windows'] if w['label'] in keep]
SPECS += [('server',label,a,b) for label,a,b in [
 ('full finite formula initialization proves25 slots and defaults',0x804d280,0x804d854),
 ('25 success base100',0x804dfa0,0x804dfaa),('25 effect value1',0x804e2d0,0x804e2d7),
 ('default damage and positive negative1',0x804e830,0x804e850),
 ('effect value dispatch by skill',0x804d8e0,0x804d950),
 ('target kind84 field',0x807a460,0x807a496),
 ('target creature preimage and identity',0x807bee5,0x807c02d),
 ('single target effect applies twice',0x807cd02,0x807cdd0),
 ('pet target effect10 expires slots8 and15',0x807cde9,0x807ce58),
 ('positive target kind selects cleanse',0x807cec9,0x807cee7),
 ('owner target effect10 expires slots8 and15',0x807cf19,0x807cf74),
 ('effect storage common and owner dispatch',0x807acb0,0x807ae27),
 ('owner effect10 existing8 expires8 and10 returns0',0x807af5c,0x807af99),
 ('owner effect expiry and45 end writer',0x80b2ca0,0x80b2eb1),
 ('pet effect expiry and45 end writer',0x80932a0,0x80934c9),
 ('45 start writer owner only',0x8079c40,0x8079d06),
 ('owner target precondition',0x809a570,0x809a5b0),
 ('pet target precondition',0x8092040,0x809208e),
 ('owner UseSkill target identity branches',0x80b39a0,0x80b3c69),
 ('property fields loader4to12',0x8083e74,0x8083f7f),('owner expiry before DotEffect',0x80b839e,0x80b83b5),('pet expiry before DotEffect',0x8098e44,0x8098e61),('66 complete owner effect table',0x80b4277,0x80b43dd),('pet baseinfo same owner id and slotkind',0x8091ff0,0x809203f)]]
SPECS += [('client','45 decoder owner effect slot versus pet skill flag',0x40d4c0,0x40d69f)]
REFS=['tools/research_inventory.py','tools/research_skill_basics.py','tools/research_hp_item.py','docs/evidence/t894-pet-skill-source/probe.py','docs/evidence/t991-owner-snatcher-contract/source.json','gateway/protocol.py','gateway/skill_cast.py','docs/CONTRACTS.md','docs/FEATURES.md','docs/tasks/T441-skill-effects.md','docs/research/t933-owner-poison-contract.md','docs/research/t923-positive-pet-contract.md','gateway/skill_effects.py','gateway/skill_effect_session.py','gateway/self_effect_candidates.py','gateway/pet_heal_intent.py','gateway/pet_heal_session.py','gateway/pet_target_session.py','gateway/client.py','gateway/standalone.py']
def build():
 paths=dict(client=CLIENT,client_asm=CLIENT_ASM,server=ROOT/'var/research-sources/ZoneServer',server_asm=ROOT/'var/research-sources/ZoneServer.asm')
 blobs={k:p.read_bytes() for k,p in paths.items()};assert {k:sha(v) for k,v in blobs.items()}==HASHES
 tables=static_files(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'));assert {k:sha(v) for k,v in tables.items()}==old['table_sha256']
 sp=importlib.util.spec_from_file_location('property_decoder',ROOT/'docs/evidence/t894-pet-skill-source/probe.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
 raw=tables['s_SkillProperty.MYD'];at=0;props=[];mapping=[]
 while at<len(raw):
  size=4+int.from_bytes(raw[at+1:at+3],'big')+raw[at+3];b=raw[at:at+size];p=m.property_row(b)
  if p['skillIndex']==25:props.append(dict(property=p,offset=at,hex=b.hex(),sha256=sha(b)))
  # Minimal disambiguation/mapping only, no other-skill implementation contract.
  if p['skillIndex'] in (17,23,24,31):mapping.append(dict(skill=p['skillIndex'],name=p['name'],effect=p['effectIndex'],maxLevel=p['maxLevel'],offset=at,hex=b.hex(),sha256=sha(b)))
  at+=size
 data=[];raw=tables['s_SkillData.MYD']
 for at in range(0,len(raw),16):
  b=raw[at:at+16];r=struct.unpack('<6BHII',b)
  if r[1]==25:data.append(dict(data=dict(zip(FIELDS,r[1:])),offset=at,hex=b.hex(),sha256=sha(b)))
 assert len(props)==1 and [r['data'] for r in data]==[dict(zip(FIELDS,r)) for r in ROWS]
 assert props[0]['property']==dict(skillIndex=25,name='解毒术',targetClass='t1111110',pkTargetClass='t1111110',targetRangeClass=0,positiveEffect=1,effectIndex=10,effectingStat=0,maxLevel=3,upgradeType=10,rquireUpdateType=0,learningGold=10000,learningSP=0)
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
 script=CLIENT.parent/'data/script/skillinfo.sct';raw=script.read_bytes();lines=[dict(line=n,text=l) for n,l in enumerate(crypt(raw,123,TABLE[500]).decode('gb18030').splitlines(),1) if l.split() and l.split()[0] in ('17','25')]
 query=old['deployment_query']['sql'].replace('=5','=25').replace('LIMIT 8','LIMIT 4').replace('t0000001','t1111110').replace('t0001111','t1111110')
 query2="SELECT COALESCE(skillIndex,-1),HEX(name),HEX(targetClass),HEX(pkTargetClass),(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.skillIndex=25) FROM S_Data.s_SkillProperty WHERE skillIndex=25 LIMIT 2;"
 return dict(task='T999',baseline='9757246f0999f7c25f3e0d81194b265de868ff8a',correction='主人解毒术是十进制25/0x19；17是宠治愈术；历史0x19已学不授fresh权限',offline_only=True,current_configuration_verified=False,live_verified=False,source_paths={k:str(v) for k,v in paths.items()},source_sha256=HASHES,static_image='/Users/jun/Documents/lrmm/server-test/run/root-read.raw',table_sha256={k:sha(v) for k,v in tables.items()},property=props[0],data=data,disambiguation_and_effect_mapping=mapping,windows=windows,script=dict(path=str(script),sha256=sha(raw),decoded_lines=lines),references=[dict(path=p,sha256=sha((ROOT/p).read_bytes())) for p in REFS],deployment_query=dict(executed=False,sql=query,expected=[list(r)+[25,0,1,10,0,3,8,1,8,1,1,1,0,10000,0,10,3] for r in ROWS],name_sql=query2,name_expected=[[25,'解毒术'.encode().hex().upper(),'t1111110'.encode().hex().upper(),'t1111110'.encode().hex().upper(),1]],check='Exactly3 ordered rows x25 integers; per-level COUNT1, Property COUNT1, total3, LIMIT4 sentinel. Name query exactly1 row, LIMIT2 sentinel. Null/duplicate/missing/extra/drift reject; current DB/runtime/fresh ownership uncertified.'))
def model(kind,active):
 # Finite transcription, not native execution. current tick fixed100, ordinary prior expiries200.
 slots={e:dict(skill=s,expiry=200,active=True) for e,s in active.items()};starts=[]
 for e in (8,15):
  if e in slots:slots[e]['expiry']=100
 for _ in range(2):
  if kind==3 and slots.get(8,{}).get('active'):
   slots[8]['expiry']=100
   if 10 in slots:slots[10]['expiry']=100
   applied=False
  elif slots.get(10,{}).get('expiry',0)>100:applied=False
  else:slots[10]=dict(skill=25,expiry=100,active=True);applied=True
 if applied and kind==3:starts=[(25,10)]
 ends=[(s['skill'],e) for e,s in sorted(slots.items()) if s['active'] and s['expiry']<=100]
 remains={e:s['skill'] for e,s in slots.items() if s['expiry']>100}
 return dict(start=starts,end=ends,remaining=remains)
def verify(a):
 by={w['label']:w for w in a['windows']}
 assert all(len(r)==25 for r in a['deployment_query']['expected'])
 assert by['25 success base100']['hex']=='55b86400000089e55dc3'
 assert by['25 effect value1']['hex']=='5589e55dd9e8c3'
 assert (0x18a48-0x189c8)//16==8 and (0x18ab8-0x189c8)//16==15
 assert (0x534-0x4b4)//16==8 and (0x5a4-0x4b4)//16==15
 assert (0x18a6c-4-0x189c8)//16==10
 identity=bytes.fromhex('7856341202');vectors=[]
 for kind in (3,0,1,2):
  request=struct.pack('<BBBBH',0x98,3,25,kind,22)+identity
  assert len(request)==11
  for result in range(256):
   parsed=skill_alarm(struct.pack('<BHBHH',0x99,(3<<13)|(kind<<10)|22,result,25,0xbeef))
   assert parsed==dict(caster_kind=3,target_kind=kind,target_id=22,raw_result=result,skill=25)
  vectors.append(dict(label='SYNTHETIC NEVER SENT',target_kind=kind,request_hex=request.hex()))
 state=apply_skill_effect_snapshot(reset_skill_effect_state(1,22),bytes([4,23,8,24,9,31,15,2,2]),epoch=1,entity=22)
 one=reduce_skill_effects(state,skill_effects(bytes.fromhex('4503160001011708')),epoch=1)
 assert dict(one.active)=={2:2,9:24,15:31} and one.complete
 unknown=reduce_skill_effects(reset_skill_effect_state(1,22),skill_effects(bytes.fromhex('4503160001011708')),epoch=1)
 assert not unknown.complete and unknown.known_absent==(8,)
 # Normal native poison8, poison15, fire9 and empty combinations in both target families.
 cases=[]
 for kind in (3,0,1,2):
  for active in ({},{8:23},{15:31},{8:23,15:31},{9:24},{8:23,9:24,15:31,2:2}):
   out=model(kind,active);assert 8 not in out['remaining'] and 15 not in out['remaining']
   if 9 in active:assert out['remaining'][9]==24
   if 2 in active:assert out['remaining'][2]==2
   cases.append(dict(kind=kind,before=active,model=out))
 return dict(task='T999',original_sources_match=True,finite_windows=len(SPECS),original_levels=3,synthetic99_codes=1024,synthetic_requests=vectors,finite_model_cases=cases,effect45_single_delta_preserves_other_slots=True,current_configuration_verified=False,live_verified=False,native_executed=False)
if __name__=='__main__':
 a=build();r=verify(a)
 if '--build' in sys.argv:
  (HERE/'source.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n')
  (HERE/'deployment-query.json').write_text(json.dumps(a['deployment_query'],ensure_ascii=False,indent=2)+'\n')
 else:
  archived=json.loads((HERE/'source.json').read_bytes())
  assert {k:v for k,v in a.items() if k!='references'}=={k:v for k,v in archived.items() if k!='references'}
  r['working_reference_drift']=[x['path'] for x,y in zip(archived['references'],a['references']) if x!=y]
 print(json.dumps(r,ensure_ascii=False,indent=2))
