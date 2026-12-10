from pathlib import Path
import difflib
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1420'
s=(OUT/'test_counter_learning_seven.py').read_text()
a=s.index('import gzip,');b=s.index('\ndef learned(',a)
s=s[:a]+'''import gzip,hashlib,json,struct,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import counter_learning_assets as a
import test_counter_learning_assets as f
recovered=f.recovered
append=f.append

def prepare(*,skill=7):
 """Archived actual849 already knows3/4/8; only NPC candidate is synthetic."""
 a.learned_skill(skill)
 d=ROOT/'docs/evidence/t1360-learning01'
 report=json.loads(gzip.decompress((d/'report.json.gz').read_bytes()))
 s=deepcopy(next(x['state']for x in report['steps']if x['step']=='recovered'))
 raw=(d/'packets.ndjson').read_bytes()
 assert hashlib.sha256(raw).hexdigest()==report['raw_sha256']
 rows=a.prefix(s,[json.loads(x)for x in raw.splitlines()])
 assert {3,4,8}<={v['skill']for v in s['world']['skills']} and not any(v['skill']==7 for v in s['world']['skills'])
 s['bridge_ms']+=100
 c=dict(epoch=s['epoch'],npc_key='5:2',expected_resource=267,revision=5,skill=skill,
        expected=dict(gold=s['world']['player']['gold'],skill_points=s['world']['skill_points'],skills=deepcopy(s['world']['skills'])),cost=dict(gold=4000,skill_points=0))
 s['skill_learning']=dict(candidate=c,operation=None)
 s['npc_session']=dict(dialog=dict(npc=2,resource=267,revision=5,request_id='synthetic-menu-5',options=[dict(id=201)]),pending=None,uncertain=False)
 return s,rows

''' + s[b:]
s=s.replace('T1420 local candidate, real production intent and archived entry; never live.', 'Single7 synthetic model checks with actual849 skill3/4/8 background; never live.')
s=s.replace('before,rows=prepare();saved=deepcopy((before,rows));guard=', "before,rows=prepare();self.assertTrue({3,4,8}<={v['skill']for v in before['world']['skills']});saved=deepcopy((before,rows));guard=")
(OUT/'test_counter_learning_seven_unit.py').write_text(s)
(OUT/'test_counter_learning_seven.patch').write_text(''.join(difflib.unified_diff([],s.splitlines(True),fromfile='/dev/null',tofile='b/tests/unit/test_counter_learning_seven.py')))
