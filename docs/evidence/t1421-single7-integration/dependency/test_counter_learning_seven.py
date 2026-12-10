"""Single7 synthetic model checks with actual849 skill3/4/8 background; never live."""
from pathlib import Path
from copy import deepcopy
import gzip,hashlib,json,struct,sys,unittest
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


def learned(before,rows,*,skill=7):
 a.learned_skill(skill);s=deepcopy(before);rows=deepcopy(rows)
 body={k:deepcopy(v)for k,v in before['skill_learning']['candidate'].items()if k!='cost'};body['request_id']='synthetic-single-'+str(skill)
 model=f.SkillLearningIntent(body['request_id'],skill,body['expected'],a.profile(skill),sequence=0)
 packets=[b'\x46'+struct.pack('<H',s['world']['skill_points']),b'\xbe'+struct.pack('<I',s['world']['player']['gold']-4000),bytes([0x49,skill,0,0,0])+bytes(4),b'\xa7\x02\x00\x01\x00\x00learned\x00']
 for seq,b in enumerate(packets,1):append(s,rows,b);model.observe(b,sequence=seq)
 s['world']['player']['gold']-=4000;s['world']['skills'].append(a.learned_skill(skill))
 s['skill_learning']=dict(candidate=None,operation=dict(model.public(),epoch=s['epoch'],npc_key=body['npc_key'],revision=body['revision']))
 s['npc_session']['dialog']=dict(a.npc_dialog(packets[-1]),resource=267,revision=6,request_id=body['request_id'])
 s['packet_counts']['zone:send:166']=s['packet_counts'].get('zone:send:166',0)+1
 return s,body,rows

class SevenTests(unittest.TestCase):
 def test_single7_full_model_reload_recovery_input_unchanged(self):
  before,rows=prepare();self.assertTrue({3,4,8}<={v['skill']for v in before['world']['skills']});saved=deepcopy((before,rows));guard=a.CounterLearningAssets(before,rows,skill=7)
  after,body,raw=learned(before,rows);guard.receipt=a.learning_proof(before,after,body,raw,skill=7)
  guard.observe(after,raw);guard.observe(deepcopy(after),raw);new,full=recovered(after,raw);guard.observe(new,full)
  self.assertEqual(saved,(before,rows));self.assertEqual(new['world']['skills'][-1],dict(skill=7,level=0,allocated_sp=0));self.assertEqual(new['world']['skill_points'],before['world']['skill_points'])
 def test_explicit_closed_skill_arguments_every_entry(self):
  s,rows=prepare();after,body,raw=learned(s,rows)
  for skill in (True,False,7.0,0,1,2,4,8,'7',(3,7),[7],None):
   with self.subTest(skill=skill):
    for call in (lambda:a.CounterLearningAssets(s,rows,skill=skill),lambda:a.entry(s,rows,skill=skill),lambda:a.learning_proof(s,after,body,raw,skill=skill)):
     with self.assertRaises(AssertionError):call()
  with self.assertRaises(AssertionError):a.learning_proof(s,after,body,raw)
 def test7_fee_existing_or_wrong_result_and_partial(self):
  s,rows=prepare();after,body,raw=learned(s,rows)
  for op in (0x46,0xbe,0x49,0xa7):
   bad=[r for r in raw if not(r['received_ms']>s['bridge_ms'] and int(r['data'][:2],16)==op)]
   with self.assertRaises(AssertionError):a.learning_proof(s,after,body,bad,skill=7)
  for code in ('490300000000000000','490701000000000000','490700010000000000'):
   bad=deepcopy(raw);next(r for r in bad if r['data'].startswith('49'))['data']=code
   with self.assertRaises(AssertionError):a.learning_proof(s,after,body,bad,skill=7)
  for mutate in (lambda x:x['skill_learning']['candidate']['cost'].update(gold=3999),lambda x:x['skill_learning']['candidate']['cost'].update(skill_points=1)):
   bad=deepcopy(s);mutate(bad)
   with self.assertRaises(AssertionError):a.learning_proof(bad,after,body,raw,skill=7)
  bad=deepcopy(s);bad['world']['skills'].append(a.learned_skill(7))
  with self.assertRaises(AssertionError):a.CounterLearningAssets(bad,rows,skill=7)
 def test7_map_return85_and_complete_assets_remain_strict(self):
  s,rows=prepare();after,body,raw=learned(s,rows)
  for mutate in (lambda x:x['world'].update(map='111'),lambda x:x['world']['inventory']['pocket']['0'].update(duration=10799),lambda x:x['world']['player'].update(budget=5),lambda x:x['world']['pets']['1:0']['stats'].__setitem__(10,1),lambda x:x['world']['synthesis_techniques'].clear(),lambda x:x['world']['player'].update(gold=x['world']['player']['gold']+1)):
   bad=deepcopy(after);mutate(bad);g=a.CounterLearningAssets(s,rows,skill=7);g.receipt=a.learning_proof(s,after,body,raw,skill=7)
   with self.assertRaises(AssertionError):g.observe(bad,raw)
  bad=deepcopy(after);r=deepcopy(raw);append(bad,r,bytes.fromhex('850101912101000000000000000000'))
  g=a.CounterLearningAssets(s,rows,skill=7);g.receipt=a.learning_proof(s,after,body,raw,skill=7)
  with self.assertRaises(AssertionError):g.observe(bad,r)
 def test_real_archived848_849_default3_complete(self):
  d=ROOT/'docs/evidence/t1360-learning01';report=json.loads(gzip.decompress((d/'report.json.gz').read_bytes()));raw=(d/'packets.ndjson').read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),report['raw_sha256']);rows=[json.loads(x)for x in raw.splitlines()]
  one=lambda n:next(x['state']for x in report['steps']if x['step']==n)
  fresh,before,after=map(one,('fresh_entry','before_learning_3','learning_result_3'));body=next(q['body']for q in report['requests']if q['path']=='/api/skills/learn')
  g=a.CounterLearningAssets(fresh,rows);g.observe(before,rows);g.receipt=a.learning_proof(before,after,body,rows)
  self.assertEqual(g.receipt,report['counter_learning_receipt'])
  for label in ('learning_result_3','counter_learning_reloaded','before_recovery','recovered'):g.observe(one(label),rows)

if __name__=='__main__':unittest.main(verbosity=2)
