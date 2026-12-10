"""Finite archive/known-profile/reply checks; no live permissions or source mutation."""
from pathlib import Path
import gzip,hashlib,json,re,struct,sys
sys.dont_write_bytecode=True
R=Path.cwd();B=R/'var/t1498';sys.path.insert(0,str(R/'gateway'))
from skill_family_profiles import original_profile
from self_effect_profiles import profile,CONFIGURATION_SHA256
from skill_cast import skill_alarm
sha=lambda b:hashlib.sha256(b).hexdigest()
archive='docs/evidence/t1466-owner-pet-positive-source/source-evidence.json.gz'
a=json.loads(gzip.decompress((R/archive).read_bytes()))
s=json.loads((R/'docs/evidence/t692-skill-family.json').read_text())
d=next(x for x in s['skill_data'] if bytes.fromhex(x['hex'])[1:3]==bytes([7,5]))
assert d['offset']==656 and struct.unpack('<6BHII',bytes.fromhex(d['hex']))==(255,7,5,50,8,0,50,6500,7000)
p=next(x for x in s['skill_property'] if x['skill']==7);raw=bytes.fromhex(p['hex'])
assert p['offset']==264 and len(raw)==44 and raw[18:26]==raw[27:35]==b't1111110'
assert raw[35:39]==bytes([1,5,5,2])
cfg='docs/evidence/t697-current-config-02.json';assert sha((R/cfg).read_bytes())==CONFIGURATION_SHA256
row=[7,5,50,8,0,50,6500,7000,7,0,1,5,0,8,*b't1111110',8,*b't1111110',1,1]
assert len(row)==33 and [r for r in json.loads((R/cfg).read_text())['rows'] if r[:2]==[7,5]]==[row]
pr=original_profile(7,5);assert pr.target_class[3]==pr.pk_target_class[3]=='1'
assert profile(7,5)==dict(skill=7,level=5,target='self',mp_cost=50,effect=5,cooldown_ms=7000,duration_ms=6500)
indices=[0,2,3,4,6,8,9,10,11,16,18,19,20,21,22,23,27,29,31,32]
windows=[]
for i in indices:
 w=a['windows'][i];data=bytes.fromhex(w['hex']);assert sha(data)==w['sha256'];assert len(data)==int(w.get('end_exclusive',w.get('end')),16)-int(w['va'],16)
 windows.append(w)
asmfile=R/'var/research-sources/ZoneServer.asm';assert sha(asmfile.read_bytes())==a['original_sha256']['server_asm']
# Attach only already-reviewed ranges from the pinned existing textual disassembly.
for w in windows:
 if 'disassembly' not in w:w['disassembly']=[]
for line in asmfile.open():
 match=re.match(r'^\s*([0-9a-f]{7,8}):',line)
 if not match:continue
 addr=int(match[1],16)
 for w in windows:
  if 'disassembly' not in a['windows'][indices[windows.index(w)]]:raise AssertionError('unexpected shared structure')
  # Original archived ones already have lines; only append to windows identified by no source disassembly in compressed archive.
  if w['va'] in {'0x804d280','0x804ded0','0x804e650','0x804e830','0x807bc02','0x807c765','0x807ca02','0x807cd02'} and int(w['va'],16)<=addr<int(w.get('end_exclusive',w.get('end')),16):w['disassembly'].append(line.rstrip())
apply=next(w for w in windows if w['va']=='0x807acb0');text='\n'.join(apply['disassembly'])
assert 'shl\teax, 0x4' in text and 'cmp\tdword ptr [esi + 0x4], eax' in text
assert 'Send' not in text and 'SetAsyncSTS' not in text
only45=next(w for w in windows if w['va']=='0x807c88a');assert any('0x116d], 0x3' in x for x in only45['disassembly'])
rpath='var/t1489-completed01/report.json';r=json.loads((R/rpath).read_text())
states=[v for v in r['steps'] if v['state']['epoch']==885 and v['state'].get('world')]
assert [v['step'] for v in states]==['recovered_candidate_unvalidated','recovered','completed_before_close']
for v in states:
 w=v['state']['world'];assert w['skills_snapshot_complete'] is True
 assert [x for x in w['skills'] if x['skill']==7]==[dict(skill=7,level=5,allocated_sp=50)]
 assert (w['pets']['0:0']['resource'],w['pets']['0:0']['level'])==(543,200)
assert states[0]['state']['world']['skills']==states[-1]['state']['world']['skills']
vectors=[]
for slot in range(3):
 for result in (1,14):
  raw=struct.pack('<BHBHH',0x99,(3<<13)|(slot<<10)|22,result,7,0)
  parsed=skill_alarm(raw);assert parsed==dict(caster_kind=3,target_kind=slot,target_id=22,raw_result=result,skill=7)
  vectors.append(dict(synthetic=True,raw99=raw.hex(),parsed=parsed))
files=[archive,'docs/evidence/t692-skill-family.json',cfg,'var/t1496/evidence.json','docs/tasks/T1468-owner-pet-positive-contract.md','gateway/owner_pet_positive_intent.py','gateway/owner_pet_positive_session.py','gateway/skill_family_profiles.py','gateway/self_effect_profiles.py','gateway/client.py','gateway/standalone.py',rpath]
pins={f:sha((R/f).read_bytes()) for f in files};pins['var/research-sources/ZoneServer.asm']=a['original_sha256']['server_asm']
result=dict(status='bounded_original_chain_verified_not_live',skill_data=d,skill_property=p,original_table_sha256=s['table_sha256'],current_trusted_row=row,original_binary_sha256=a['original_sha256'],windows=windows,source_sha256=pins,historical885=dict(report=rpath,steps=[v['step'] for v in states],learned=dict(skill=7,level=5,allocated_sp=50),all20_skill_rows_preserved=True,target=dict(kind=0,resource=543,level=200),not_send_preimage=True),synthetic99=vectors)
(B/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
(B/'checks.json').write_text(json.dumps(dict(status='passed',archived_windows=len(windows),exact_skill_data=True,exact_property=True,exact33columns=True,same_apply_path=True,history885_three_complete_skills=True,synthetic99_vectors=len(vectors),new_product_implementation=False,live_verified=False),indent=2)+'\n')
print('PASS: 20 pinned original windows; 7lv5 row/property/33columns; 3 historical885 complete skill snapshots; 6 synthetic99 vectors; no live claim')
