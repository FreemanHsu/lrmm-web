"""Finite repository evidence extraction and pure learning7 model check; no I/O beyond named files/output."""
import gzip,hashlib,json,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'gateway'))
from skill_learning_profiles import profile,paths,CONFIGURATION_SHA256
from skill_learning import SkillLearningIntent,learned_skill
from npc import npc_request
from return_scroll_profiles import ordinary_return_scroll
source=ROOT/'docs/evidence/t700-skill-learning-family.json';old=json.loads(source.read_text())
original=next(v for v in old['candidates'] if v['skill']==7)
config=ROOT/'docs/evidence/t703-learning-config-01.json';cfg=json.loads(config.read_text())
assert hashlib.sha256(config.read_bytes()).hexdigest()==CONFIGURATION_SHA256
assert cfg['complete'] is True and cfg['console_logged_out'] is True and cfg['rows'].count([7,0,4000,0])==1
assert original['path']==list(paths()[7])==[1,53,72,88,121]
assert profile(7)==dict(skill=7,prerequisite_group=0,learning_gold=4000,learning_sp=0)
report=ROOT/'docs/evidence/t1387-prepared01/report.json.gz';r=json.loads(gzip.decompress(report.read_bytes()))
s=next(v['state']for v in r['steps']if v['step']=='dye807_final');w=s['world'];p=w['player']
assert s['epoch']==856 and w['map']=='111' and not any(v['skill']==7 for v in w['skills'])
expected=dict(gold=p['gold'],skill_points=w['skill_points'],skills=w['skills'])
m=SkillLearningIntent('synthetic7',7,expected,profile(7),sequence=0)
packets=[b'\x46'+struct.pack('<H',w['skill_points']),b'\xbe'+struct.pack('<I',p['gold']-4000),b'\x49\x07\x00\x00\x00'+bytes(4)]
for seq,b in enumerate(packets,1):m.observe(b,sequence=seq)
assert m.public()['status']=='confirmed'
assert learned_skill(packets[-1])==dict(skill=7,level=0,allocated_sp=0)
assert ordinary_return_scroll(w['inventory']['pocket']['1'],1) is not None
out=dict(scope='offline repository evidence and synthetic pure model, no actual learning7',historical_epoch=856,
 historical=dict(map=w['map'],name=p['name'],type=p['type'],level=p['level'],gold=p['gold'],color=p['color'],skill_points=w['skill_points'],skills=w['skills'],return_scroll=w['inventory']['pocket']['1'],pets=len(w['pets'])),
 original=original,profile=profile(7),path=list(paths()[7]),current_configuration_observed_at=cfg['observed_at_utc'],
 synthetic=dict(public=m.public(),packets=[b.hex()for b in packets],example_instance6_choice201=npc_request(6,201).hex()),
 qualification='economic/unlearned prerequisites met in historical856; current map111 lacks NPC267/map057, fresh required; future808 changes are not predicted')
(ROOT/'var/t1403/checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print('PASS: fixed original/config/provider7 and historical856 eligibility; synthetic pure three receipts only, A7/root session not simulated')
