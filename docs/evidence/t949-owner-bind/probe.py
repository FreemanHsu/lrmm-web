#!/usr/bin/env python3
"""Finite offline T949 source/archive probe; no network, SQL, credentials or game IO."""
import argparse, hashlib, json, re, struct, sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from research_owner_poison import decoder,FIELDS
from research_inventory import HASHES,virtual_read
from research_skill_basics import static_files
from research_npc_dialog import Lua51Reader
from skill_cast import skill_alarm
from skill_effects import skill_effects
HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
PARAMS=((40,5,5500,6000),(50,15,6000,6500),(60,25,6500,7000),(70,40,7000,7500),(80,55,7500,8000))
WINDOWS=(('success dispatch',0x804d4b0,0x804d4be),('immediate dispatch',0x804d5aa,0x804d5be),('effect dispatch',0x804d762,0x804d776),('base success100',0x804df40,0x804df4a),('immediate80level100',0x804e0c0,0x804e0d2),('effect multiplier',0x804e250,0x804e26f),('ratio constants',0x8127b8c,0x8127b9c),('PE dispatch',0x804d880,0x804d8de),('default multiplication truncation',0x804e380,0x804e3b1),('unexpired effect application',0x807ab00,0x807ab67),('monster attack interval effect slots',0x80c420b,0x80c4339),('monster expiry45',0x80c2da0,0x80c2f67),('maxLevel and upgradeType loader',0x8083eed,0x8083f27),('all learned group prerequisite loop',0x80b9368,0x80b93bd))
REFS=('tests/fixtures/owner_poison_contract.json','tests/fixtures/owner_weaken_contract.json','tests/fixtures/advanced_skill_learning_family.json','docs/evidence/t700-skill-learning-family.json','docs/tasks/T734-monster-status-contract.md','docs/evidence/t894-pet-skill-source/probe.py','docs/evidence/t756-learning-source/quest33.luac','docs/evidence/t937-weaken-actual02/report.json','docs/evidence/t937-weaken-actual02/t937-learning-save-01.json')
GROUP_QUERY = "SELECT COALESCE(skillIndex,-1),COALESCE(upgradeType,-1),COALESCE(maxLevel,-1),(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.upgradeType=2) FROM S_Data.s_SkillProperty WHERE upgradeType=2 ORDER BY skillIndex LIMIT 7;"
def property_group(raw):
 """Decode every block of the pinned finite Property table, then select group2."""
 at=0;rows=[];seen=set();parse=decoder();total=0
 while at<len(raw):
  assert len(raw)-at>=4 and raw[at]==3, 'Unexpected Property block'
  size=4+int.from_bytes(raw[at+1:at+3],'big')+raw[at+3]
  assert size>=7 and at+size<=len(raw), 'Property bounds'
  block=raw[at:at+size];row=parse(block);skill=row['skillIndex']
  assert skill not in seen, 'Duplicate Property skill'
  seen.add(skill);total+=1
  if row['upgradeType']==2:
   rows.append(dict(offset=at,length=size,hex=block.hex(),sha256=sha(block),data=row))
  at+=size
 assert at==len(raw), 'Unconsumed Property bytes'
 return dict(table_length=len(raw),table_sha256=sha(raw),table_hex=raw.hex(),decoded_rows=total,group=2,rows=sorted(rows,key=lambda row:row['data']['skillIndex']))
def group_query_expected(group):
 rows=group['rows'];return [[r['data']['skillIndex'],2,r['data']['maxLevel'],len(rows)] for r in rows]
def valid_group_rows(rows,group):
 expected=group_query_expected(group)
 return (type(rows) is list and len(rows)==len(expected)
         and all(type(row) is list and len(row)==4
                 and all(type(value) is int for value in row) for row in rows)
         and rows==expected)
def check_group_query(group):
 spec=json.loads((HERE/'deployment-query.json').read_bytes())
 query=spec['queries'][1]
 assert spec['executed'] is False and query['sql']==GROUP_QUERY
 assert valid_group_rows(query['expected'],group), 'Incomplete group query expectation'
 assert len(group['rows'])<7, 'Query limit must leave an overflow row'

def history():
 p=json.loads((ROOT/REFS[-2]).read_bytes());s=p['steps'][9];w=s['state']['world']
 q=json.loads((ROOT/REFS[-1]).read_bytes())
 return dict(path=REFS[-2],json_path='steps[9].state.world.skills',epoch=s['state']['epoch'],complete=w['skills_snapshot_complete'],skills=w['skills'],save_path=REFS[-1],save_complete=q['complete'],saved_skills=[r for r in q['rows'] if r[0]==1])
def lua():
 raw_lua=(ROOT/REFS[6]).read_bytes();r=Lua51Reader(raw_lua);t=r.prototype();f=t['children'][1];assert r.pos==len(raw_lua)
 k=f['constants'];code=f['code']
 def ins(pc):
  w=code[pc-1];return w&63,(w>>6)&255,w>>23,(w>>14)&511
 assert t['constants']==['NPC_QUEST_267','NPC_QUEST_256']
 assert (t['code'][4]&63,t['code'][4]>>14)==(36,1) and (t['code'][6]&63,t['code'][6]>>14)==(7,1)
 for pc,key,value in ((10,'name','束缚术'),(11,'id',10),(12,'price',70000),(13,'need','回避术或者强击术或者抢夺术或者遮蔽术'),(14,'desc','减弱攻击速度的技能')):
  op,a,b,c=ins(pc);assert (op,a)==(9,3) and (k[b-256],k[c-256])==(key,value)
 assert ins(15)==(9,2,267,3) and k[11]==23
 for pc,value in ((60,3),(86,23),(140,202),(142,203)):
  assert ins(pc)[0]==1 and k[code[pc-1]>>14]==value
 assert ins(129)==(8,3,0,0) and ins(151)[0]==5 and k[code[150]>>14]=='LearnSkill'
 assert [ins(pc) for pc in range(152,157)]==[(0,4,0,0),(4,5,0,0),(6,5,2,5),(6,5,5,259),(28,3,3,2)]
 return dict(sha256=sha(raw_lua),child=1,offset=f['offset'],words=len(code),code_sha256=sha(struct.pack('<248I',*code)),path=[1,3,23],confirm=202,cancel=203)
def build(source_dir,image):
 server=(source_dir/'ZoneServer').read_bytes();asm=(source_dir/'ZoneServer.asm').read_bytes()
 assert sha(server)==HASHES['server'] and sha(asm)==HASHES['server_asm']
 tables=static_files(image);prior=json.loads((ROOT/REFS[0]).read_bytes())
 assert {k:sha(v) for k,v in tables.items()}==prior['table_sha256']
 rows=[]
 for i,(mp,sp,dur,cd) in enumerate(PARAMS,1):
  at=832+(i-1)*16;b=tables['s_SkillData.MYD'][at:at+16]
  assert struct.unpack('<6BHII',b)==(255,10,i,mp,8,0,sp,dur,cd)
  rows.append(dict(offset=at,hex=b.hex(),sha256=sha(b),data=dict(zip(FIELDS,struct.unpack('<6BHII',b)[1:]))))
 b=tables['s_SkillProperty.MYD'][396:440];prop=dict(offset=396,hex=b.hex(),sha256=sha(b),data=decoder()(b))
 lines=[]
 for s in asm.decode().splitlines():
  m=re.match(r'\s*([0-9a-f]{6,8})(?::| )',s)
  if m:lines.append((int(m[1],16),s))
 windows=[]
 for label,start,end in WINDOWS:
  b=virtual_read(server,start,end-start)
  windows.append(dict(label=label,va=hex(start),end_exclusive=hex(end),hex=b.hex(),sha256=sha(b),disassembly=[s for va,s in lines if start<=va<end]))
 # Revalidate reused exact shared windows and learning prerequisites against same source.
 for ref,key in ((REFS[0],'windows'),(REFS[1],'windows'),(REFS[3],'code')):
  for w in json.loads((ROOT/ref).read_bytes())[key]:
   if w.get('source','server')=='server':assert virtual_read(server,int(w['va'],16),len(bytes.fromhex(w['hex']))).hex()==w['hex']
 for row in json.loads((ROOT/REFS[2]).read_bytes())['properties']:
  assert tables['s_SkillProperty.MYD'][row['offset']:row['offset']+44].hex()==row['hex']
 return dict(task='T949',baseline='a5ac29937743bba78d827e52774aa1891b524163',offline_only=True,current_configuration_verified=False,live_verified=False,source_sha256={k:HASHES[k] for k in ('server','server_asm')},table_sha256=prior['table_sha256'],rows=rows,property=prop,prerequisite_group=property_group(tables['s_SkillProperty.MYD']),windows=windows,lua=lua(),history=history(),references=[dict(path=p,sha256=sha((ROOT/p).read_bytes())) for p in REFS])
def check(a):
 assert a['offline_only'] and not a['current_configuration_verified'] and not a['live_verified']
 assert a['source_sha256']=={k:HASHES[k] for k in ('server','server_asm')}
 assert a['references']==[dict(path=p,sha256=sha((ROOT/p).read_bytes())) for p in REFS]
 assert len(a['rows'])==5
 for i,(row,(mp,sp,dur,cd)) in enumerate(zip(a['rows'],PARAMS),1):
  b=bytes.fromhex(row['hex']);v=(10,i,mp,8,0,sp,dur,cd)
  assert row['offset']==832+(i-1)*16 and sha(b)==row['sha256'] and struct.unpack('<6BHII',b)==(255,*v) and row['data']==dict(zip(FIELDS,v))
 p=a['property'];b=bytes.fromhex(p['hex']);assert p['offset']==396 and sha(b)==p['sha256'] and decoder()(b)==p['data']
 old=json.loads((ROOT/REFS[0]).read_bytes());assert p['data']==old['rows'][1]['property'] and a['table_sha256']==old['table_sha256']
 group=a['prerequisite_group'];raw=bytes.fromhex(group['table_hex'])
 assert sha(raw)==a['table_sha256']['s_SkillProperty.MYD'] and group==property_group(raw)
 check_group_query(group)
 expected=group_query_expected(group)
 assert valid_group_rows(expected,group)
 # Reject truncation, wrong COUNT, duplicates, overflow and bool/int coercion.
 wrong_count=[row[:3]+[5] for row in expected]
 duplicate=[row[:] for row in expected];duplicate[-1]=duplicate[0][:]
 wrong_type=[row[:] for row in expected];wrong_type[0][0]=True
 assert not any(valid_group_rows(rows,group) for rows in
                (expected[:-1],wrong_count,duplicate,expected+[expected[0]],wrong_type))
 assert a['lua']==lua() and a['history']==history()
 h=a['history'];assert h['complete'] and h['save_complete'] and len(h['skills'])==len(h['saved_skills'])==19 and all(r['skill']!=10 for r in h['skills']) and all(r[1]!=10 for r in h['saved_skills'])
 assert len(a['windows'])==len(WINDOWS)
 for w,(label,start,end) in zip(a['windows'],WINDOWS):
  b=bytes.fromhex(w['hex']);assert (w['label'],w['va'],w['end_exclusive'])==(label,hex(start),hex(end)) and len(b)==end-start and sha(b)==w['sha256']
 assert struct.unpack('<4f',bytes.fromhex(a['windows'][6]['hex']))==(1.,0.4000000059604645,20.,-20.)
 # Synthetic codec vectors only: no bytes sent and no product skill10 support claim.
 for result in range(256):
  b=struct.pack('<BH B H H',0x99,(3<<13)|(4<<10)|57,result,10,65535)
  assert skill_alarm(b)==dict(caster_kind=3,target_kind=4,target_id=57,raw_result=result,skill=10)
 assert skill_effects(bytes.fromhex('4504390001010a07'))==dict(kind=4,entity=57,action=1,effects=[dict(skill=10,effect=7)])
 return dict(task='T949',rows=5,windows=len(WINDOWS),prerequisite_group=group_query_expected(group),property_blocks=group['decoded_rows'],group_query_negative_cases=5,lua_path=[1,3,23],history_skill10_present=False,synthetic_alarm_codes=256,current_configuration_verified=False,live_verified=False)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sources',action='store_true');p.add_argument('--source-dir',type=Path,default=Path('/Users/jun/Repos/lrmm-web/var/research-sources'));p.add_argument('--root-image',type=Path,default=Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'));args=p.parse_args()
 a=build(args.source_dir,args.root_image) if args.sources else json.loads((HERE/'source.json').read_bytes());r=check(a)
 print(json.dumps(a if args.sources else r,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
