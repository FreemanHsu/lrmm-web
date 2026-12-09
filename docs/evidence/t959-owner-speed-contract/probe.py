#!/usr/bin/env python3
"""T959 finite, offline skill28 evidence. No network/SQL/game/config writes.

--sources rebuilds source.json on stdout from pinned originals. Default
verifies archive byte integrity, exact original rows and existing codecs.
This is a research probe, not a sender or production implementation.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import sys
sys.dont_write_bytecode = True
ROOT = Path('/Users/jun/Repos/lrmm-web')
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from research_inventory import CLIENT, CLIENT_ASM, HASHES, virtual_read
from research_skill_basics import static_files
from protocol import crypt, TABLE
from skill_cast import skill_alarm, skill_broadcast
from skill_effects import skill_effects, reset_skill_effect_state, reduce_skill_effects, apply_skill_effect_snapshot

BASELINE = 'b19ba5c3320144fe1df6bf3a73b7d14f85bfd095'
FIELDS = ('skill_index','level','consumedMp','maxTargetDistance','targetRange','requireSP','continuityTime','coolTime')
ROWS = [(28,1,50,8,0,18,240000,15000),(28,2,60,8,0,39,360000,20000),(28,3,70,8,0,63,480000,25000)]
REFS = ('docs/research/t933-owner-poison-contract.md','tests/fixtures/owner_poison_contract.json',
 'docs/evidence/t441-skill-effects.json','docs/evidence/t894-pet-skill-source/probe.py',
 'docs/evidence/t949-owner-bind/source.json','docs/evidence/t928-pet19-actual02/report.json',
 'gateway/skill_family_profiles.py','gateway/self_effect_profiles.py','gateway/self_evasion_intent.py',
 'gateway/self_evasion_session.py','gateway/skill_effect_session.py','gateway/skill_effects.py',
 'gateway/skill_cast.py','gateway/monster_stun_session.py','gateway/monster_skill_observations.py',
 'web/self-evasion-ui.js')
SPECS = (
 ('server','default formula table initialization',0x804d280,0x804d30c),
 ('server','28 success dispatch',0x804d488,0x804d49c),
 ('server','28 effect dispatch',0x804d73a,0x804d74e),
 ('server','28 success base100',0x804dfd0,0x804dfda),
 ('server','28 Booster effect ratio',0x804e320,0x804e33b),
 ('server','Booster float constant',0x8127bbc,0x8127bc0),
 ('server','default immediate damage and positive value',0x804e830,0x804e850),
 ('server','default ratio multiplication and truncation',0x804e380,0x804e3b1),
 ('server','attack speed additive conversion',0x80798f0,0x807994a),
 ('server','effect expiry guard and formula dispatch',0x807ab00,0x807ab67),
 ('server','store expiry and 12/13 opposing effect cancellation',0x807acb0,0x807af99),
 ('server','owner interval base and equipment modifier',0x80b279d,0x80b27e1),
 ('server','28 modifies attack interval',0x80b2b94,0x80b2c19),
 ('server','normal attack consumes computed interval and effect7',0x80aef48,0x80aefc2),
 ('server','movement uses independent speed field and effect14',0x80b27e1,0x80b2870),
 ('server','effect14 adds movement speed separately',0x80b2abf,0x80b2b29),
 ('server','move packet uses movement speed',0x80a2091,0x80a20c4),
 ('server','full stat refresh BC contains movement speed, not attack interval',0x809de00,0x809df04),
 ('server','single target positive2 duration path',0x807ca81,0x807cb0b),
 ('server','28 effect assignment and success refresh bool',0x807cc5b,0x807cde9),
 ('server','owner MP99 broadcast and target45 start',0x807c65e,0x807c8d5),
 ('server','shared owner cooldown and rejected mask',0x807cee7,0x807cf19),
 ('server','owner MP stat11',0x807ca02,0x807ca31),
 ('server','owner learned MP shared CD preconditions',0x80a37a0,0x80a3840),
 ('server','normal target mask',0x807cff5,0x807d01d),
 ('server','PK mask and relation guard',0x807c02d,0x807c17c),
 ('server','relation self own pets monster',0x8079d90,0x8079efb),
 ('server','98 target identity validation',0x80dfee0,0x80e00b5),
 ('server','45 start target own connection',0x8079c40,0x8079d06),
 ('server','45 expiry and refresh',0x80b2ca0,0x80b2e98),
 ('client','normal entity98 target sender',0x41cbc0,0x41cd35),
)

def sha(b): return hashlib.sha256(b).hexdigest()
def load_decoder():
 p=ROOT/'docs/evidence/t894-pet-skill-source/probe.py'
 spec=importlib.util.spec_from_file_location('t959_property',p)
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 return m.property_row
def block(raw,offset): return dict(offset=offset,hex=raw.hex(),sha256=sha(raw))

def queries(rows,prop):
 sql="SELECT COALESCE(d.skill_index,-1),COALESCE(d.level,-1),COALESCE(d.consumedMp,-1),COALESCE(d.maxTargetDistance,-1),COALESCE(d.targetRange,-1),COALESCE(d.requireSP,-1),COALESCE(d.continuityTime,-1),COALESCE(d.coolTime,-1),COALESCE(p.skillIndex,-1),COALESCE(p.targetRangeClass,-1),COALESCE(p.positiveEffect,-1),COALESCE(p.effectIndex,-1),COALESCE(p.effectingStat,-1),COALESCE(p.maxLevel,-1),COALESCE(LENGTH(p.targetClass),-1),COALESCE(CAST(p.targetClass AS BINARY)=CAST('t1111110' AS BINARY),-1),COALESCE(LENGTH(p.pkTargetClass),-1),COALESCE(CAST(p.pkTargetClass AS BINARY)=CAST('t1111110' AS BINARY),-1),(SELECT COUNT(*) FROM S_Data.s_SkillData dc WHERE dc.skill_index=28 AND dc.level=d.level),(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.skillIndex=28),COALESCE(p.rquireUpdateType,-1),COALESCE(p.learningGold,-1),COALESCE(p.learningSP,-1),COALESCE(p.upgradeType,-1),(SELECT COUNT(*) FROM S_Data.s_SkillData dc WHERE dc.skill_index=28) FROM S_Data.s_SkillData d JOIN S_Data.s_SkillProperty p ON p.skillIndex=d.skill_index WHERE d.skill_index=28 ORDER BY d.level LIMIT 4;"
 expected=[list(r)+[28,0,2,13,0,3,8,1,8,1,1,1,0,10000,0,3,3] for r in ROWS]
 return dict(executed=False,owner='root only',sql=sql,expected=expected,
  rejection='Exactly three ordered integer rows, each 25 columns, counts1/1/3; LIMIT4 overflow sentinel. NULL -1, missing/extra/duplicate/drift reject. No account table or credential query.',
  limits='DB configuration is not runtime loaded memory, fresh learned level, cast permission or live proof.')

def build():
 paths=dict(client=CLIENT,client_asm=CLIENT_ASM,server=ROOT/'var/research-sources/ZoneServer',server_asm=ROOT/'var/research-sources/ZoneServer.asm')
 blobs={k:p.read_bytes() for k,p in paths.items()}
 assert {k:sha(v) for k,v in blobs.items()}==HASHES
 tables=static_files(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
 pins=json.loads((ROOT/'docs/evidence/t894-pet-skill-source/source.json').read_bytes())['table_sha256']
 assert {k:sha(v) for k,v in tables.items()}=={k:pins[k] for k in tables}
 parse=load_decoder(); preselection=[]; at=0; raw=tables['s_SkillProperty.MYD']
 while at<len(raw):
  size=4+int.from_bytes(raw[at+1:at+3],'big')+raw[at+3]; b=raw[at:at+size];p=parse(b)
  if p['skillIndex'] in (26,27,28,29): preselection.append(dict(property=p,source=block(b,at)))
  at+=size
 data=[];raw=tables['s_SkillData.MYD']
 for at in range(0,len(raw),16):
  b=raw[at:at+16]; row=struct.unpack('<6BHII',b)
  if row[1]==28:data.append(dict(data=dict(zip(FIELDS,row[1:])),source=block(b,at)))
 # One bounded selection pass on existing pinned disassembly; no new whole-file disassembly.
 asms={}
 for source in ('client','server'):
  asms[source]=[]
  bounds=[(a,b) for s,_,a,b in SPECS if s==source]
  for line in blobs[source+'_asm'].decode().splitlines():
   m=re.match(r'\s*([0-9a-f]{6,8})(?::| )',line)
   if m and any(a<=int(m[1],16)<b for a,b in bounds):asms[source].append((int(m[1],16),line))
 windows=[]
 for s,label,a,b in SPECS:
  raw=virtual_read(blobs[s],a,b-a)
  windows.append(dict(source=s,label=label,va=hex(a),end_exclusive=hex(b),hex=raw.hex(),sha256=sha(raw),disassembly=[line for va,line in asms[s] if a<=va<b]))
 raw=(CLIENT.parent/'data/script/skillinfo.sct').read_bytes()
 script=dict(path=str(CLIENT.parent/'data/script/skillinfo.sct'),sha256=sha(raw),lines=[l for l in crypt(raw,123,TABLE[500]).decode('gb18030').splitlines() if l.split() and l.split()[0]=='28'])
 h=json.loads((ROOT/'docs/evidence/t928-pet19-actual02/report.json').read_bytes())['steps'][11]
 history=dict(reference='docs/evidence/t928-pet19-actual02/report.json',json_path='steps[11].state.world.skills',step=h['step'],epoch=h['state']['epoch'],complete=h['state']['world']['skills_snapshot_complete'],rows=[x for x in h['state']['world']['skills'] if x['skill']==28],current_authorization=False)
 prop=next(p['property'] for p in preselection if p['property']['skillIndex']==28)
 return dict(task='T959',baseline=BASELINE,scope='28 self only; four property rows for selection;23/24 reference T933 only',offline_only=True,current_configuration_verified=False,live_verified=False,source_paths={k:str(v) for k,v in paths.items()},source_sha256=HASHES,table_sha256={k:sha(v) for k,v in tables.items()},references=[dict(path=p,sha256=sha((ROOT/p).read_bytes())) for p in REFS],preselection=preselection,skill28_data=data,windows=windows,script=script,history=history,deployment_query=queries(data,prop))

def check(a):
 assert a['baseline']==BASELINE and a['offline_only'] and not a['live_verified'] and not a['current_configuration_verified']
 assert a['source_sha256']==HASHES
 parse=load_decoder()
 assert [x['property']['skillIndex'] for x in a['preselection']]==[26,27,28,29]
 for x in a['preselection']:
  b=bytes.fromhex(x['source']['hex']);assert sha(b)==x['source']['sha256'] and parse(b)==x['property']
  p=x['property'];skill=p['skillIndex']
  assert (p['targetClass'],p['pkTargetClass'])==(('t0000001','t0001111') if skill<28 else ('t1111110','t1111110'))
  assert (p['effectIndex'],p['positiveEffect'],p['effectingStat'],p['targetRangeClass'],p['maxLevel'])==(skill-15,2,0,0,{26:2,27:3,28:3,29:2}[skill])
  assert x['source']['offset']==1128+44*(skill-26)
 assert [x['data'] for x in a['skill28_data']]==[dict(zip(FIELDS,r)) for r in ROWS]
 for x,r in zip(a['skill28_data'],ROWS):
  b=bytes.fromhex(x['source']['hex']);assert sha(b)==x['source']['sha256'] and struct.unpack('<6BHII',b)==(255,*r)
 assert len(a['windows'])==len(SPECS)
 for w,(s,label,start,end) in zip(a['windows'],SPECS):
  b=bytes.fromhex(w['hex']);assert (w['source'],w['label'],w['va'],w['end_exclusive'])==(s,label,hex(start),hex(end)) and len(b)==end-start and sha(b)==w['sha256']
 assert struct.unpack('<f',bytes.fromhex(next(w for w in a['windows'] if w['label']=='Booster float constant')['hex']))==(0.10000000149011612,)
 for ref in a['references']:assert sha((ROOT/ref['path']).read_bytes())==ref['sha256'],ref['path']
 assert a['deployment_query']==queries(None,None)
 assert a['history']['complete'] and a['history']['rows']==[dict(skill=28,level=3,allocated_sp=63)]
 n=0
 for code in range(256):
  p=skill_alarm(struct.pack('<BHBHH',0x99,3<<13|3<<10|37,code,28,0xbeef))
  assert p==dict(caster_kind=3,target_kind=3,target_id=37,raw_result=code,skill=28);n+=1
 p=skill_broadcast(struct.pack('<BHHBHHB',0x9a,3<<13|37,3<<13|37,1,28,0xbeef,3))
 assert p['skill']==28 and p['level']==3 and 'damage' not in p
 start=skill_effects(bytes.fromhex('4503250000011c0d'));end=skill_effects(bytes.fromhex('4503250001011c0d'))
 state=reset_skill_effect_state(5,37);state=apply_skill_effect_snapshot(state,b'\0',epoch=5,entity=37)
 state=reduce_skill_effects(state,start,epoch=5);assert state.public()['effects']==[dict(skill=28,effect=13)]
 ended=reduce_skill_effects(state,end,epoch=5);assert ended.public()['effects']==[]
 assert reduce_skill_effects(ended,start,epoch=4)==ended
 restored=apply_skill_effect_snapshot(reset_skill_effect_state(6,37),bytes([1,28,13]),epoch=6,entity=37)
 assert restored.complete and restored.public()['effects']==[dict(skill=28,effect=13)]
 return dict(task='T959',verified=True,levels=3,preselection_rows=4,finite_windows=len(SPECS),synthetic99_codes=n,existing45_and66_codec_checked=True,production28_implemented=False,current_configuration_verified=False,live_verified=False)

if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--sources',action='store_true');args=ap.parse_args()
 if args.sources:
  a=build();check(a);print(json.dumps(a,ensure_ascii=False,indent=2))
 else:print(json.dumps(check(json.loads((HERE/'source.json').read_bytes())),ensure_ascii=False,indent=2))
