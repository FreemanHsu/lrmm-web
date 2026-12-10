"""T1466 bounded offline archive/protocol checks; no transport/source extraction."""
import hashlib,json,re,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'gateway'))
from skill_cast import skill_alarm,skill_broadcast
from skill_family_profiles import original_profile
from self_evasion_intent import SelfEffect
OUT=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
paths=['docs/tasks/T709-target-skill-contract.md','docs/tasks/T692-skill-family.md','docs/tasks/T1087-pet18-other-contract.md','docs/tasks/T1085-next-other-pet-review.md','docs/evidence/t692-skill-family.json','docs/evidence/t894-pet-skill-source/source.json','docs/evidence/t908-pet-mechanism/source.json','docs/evidence/t697-current-config-02.json','gateway/self_effect_profiles.py','gateway/self_evasion_intent.py','gateway/self_evasion_session.py','gateway/pet_positive_skill.py','gateway/pet_positive_session.py','gateway/pet_heal_intent.py','gateway/pet_heal_session.py','gateway/skill_cast.py','gateway/skill_family_profiles.py','gateway/pet_control.py','gateway/pet_view.py','gateway/pet_lifecycle.py','gateway/entry.py']
# Resolve only the named T1085 task when its descriptive suffix differs.
paths=[str(next((ROOT/'docs/tasks').glob('T1085-*.md')).relative_to(ROOT)) if p.startswith('docs/tasks/T1085-') else p for p in paths]
pins={p:sha((ROOT/p).read_bytes()) for p in paths}
a=json.loads((ROOT/paths[4]).read_text()); a894=json.loads((ROOT/paths[5]).read_text());a908=json.loads((ROOT/paths[6]).read_text())
t709=(ROOT/paths[0]).read_text().split('<!-- T709-ARCHIVE -->',1)[1]
t709=json.loads(re.search(r'```json\s*(.*?)\s*```',t709,re.S).group(1))
windows=[]
for p, rows, labels in [(paths[4],a['code'],None),(paths[5],a894['windows'],{'effect storage including expiry at current tick','single success99 and9A','98 dispatch including target identity','single target zero duration still writes effect6','pet shared cooldown before formula','pet MP decrement and async stat11'}),(paths[6],a908['windows'],{'relation self owner sibling pet monster','PK mask relation and target guards','normal mask selected outside PK','only hero target gets start45','positive and negative block gate','positive branch also joins skill block','start45 exact fields'}),(paths[0],t709['anchors'],None)]:
 for w in rows:
  if labels is not None and w['label'] not in labels:continue
  raw=bytes.fromhex(w['hex']);assert sha(raw)==w['sha256']
  end=w.get('end_exclusive',w.get('end')); assert int(end,16)-int(w['va'],16)==len(raw)
  windows.append(dict(archive=p,**w))
p=original_profile(2,7);assert p.session_parameters()==dict(skill=2,level=7,target='self',mp_cost=60,effect=2,cooldown_ms=4500,duration_ms=4500)
r=next(r for r in a['skill_data'] if bytes.fromhex(r['hex'])[1:3]==bytes([2,7]));assert r['offset']==208
assert struct.unpack('<6BHII',bytes.fromhex(r['hex']))==(255,2,7,60,8,0,60,4500,4500)
prop=next(r for r in a['skill_property'] if r['skill']==2);b=bytes.fromhex(prop['hex']);assert prop['offset']==44 and b[18:26]==b[27:35]==b't1110000' and b[20]==ord('1') # relationship2 is third digit, index21 below
assert b[18:26][1+2]==ord('1') and b[35:39]==bytes([1,2,7,2])
config=json.loads((ROOT/paths[7]).read_text());row=[r for r in config['rows'] if r[:2]==[2,7]];assert len(row)==1
assert row[0]==[2,7,60,8,0,60,4500,4500,2,0,1,2,0,8,*b't1110000',8,*b't1110000',1,1]
assert pins[paths[7]]=='802a92c73ea13eda63fe54f83ef273e8c39d05dd66b53b7b4e3bd440d968c9bb'
vectors=[]
for slot in range(3):
 for result in (1,14):
  raw=struct.pack('<BHBHH',0x99,(3<<13)|(slot<<10)|22,result,2,0xbeef)
  expected=dict(caster_kind=3,target_kind=slot,target_id=22,raw_result=result,skill=2)
  assert skill_alarm(raw)==expected
  vectors.append(dict(raw99=raw.hex(),parsed=expected,synthetic=True,tail_not_exposed=True))
 # Existing self model intentionally cannot confirm the new target.
 m=SelfEffect('synthetic',22,0,mp=100,cost=60,effect=2,max_mp=100,skill=2,level=7)
 m.observe_stats({11:40},1);m.observe_alarm(dict(caster_kind=3,target_kind=slot,target_id=22,raw_result=1,skill=2),2)
 assert m.status=='pending' and not m.success_observed and not m.effect_observed
storage=next(w for w in windows if w['va']=='0x807acb0')
asm='\n'.join(storage['disassembly']);assert '0x807ad90' in asm and 'cmp\tdword ptr [esi + 0x4], eax' in asm
assert 'SetAsyncSTS' not in asm and 'Send' not in asm and '0x804d8e0' in asm
(OUT/'source-evidence.json').write_text(json.dumps(dict(scope='archived original windows rehashed; no original executable/table reread; no live operation',original_sha256=t709['source_sha256'],skill2_property=prop,skill2_level7=r,current_provider_historical_row=row[0],windows=windows),ensure_ascii=False,indent=2)+'\n')
(OUT/'source-pins.json').write_text(json.dumps(pins,indent=2)+'\n')
(OUT/'checks.json').write_text(json.dumps(dict(status='passed',window_hashes=len(windows),checks=['exact original 2lv7 data row','exact skill2 property/masks and relation2','historical T697 provider row and SHA','six synthetic99 parse vectors without private identity','three actual SelfEffect target isolation checks','pet internal effect path has no stat/send call'],vectors=vectors,live_verified=False,original_sources_reread=False),indent=2)+'\n')
print('PASS: bounded archived windows, fixed2lv7, six synthetic99, three self isolation checks; no live claims')
