import sys,copy,json,hashlib,uuid,contextlib,io,importlib.util,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.dont_write_bytecode=True
sys.path.insert(0,'/Users/jun/Repos/lrmm-web/tests/unit')
spec=importlib.util.spec_from_file_location('q','/private/tmp/t1068-review/preparation_probe_recheck.py');q=importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):spec.loader.exec_module(q)
from test_pet_recall import packet,conversion,final_packet
from pet_lifecycle import PetLifecycle
from pet_recall import PetRecall
from test_tree_handoff_flow import asset_state
from pet_view import PetView
r=q.r
class Recheck(unittest.TestCase):
 def setUp(self):
  self.patches=[]
 def tearDown(self):
  for p in reversed(self.patches):p.stop()
 def patches_start(self,*values):
  for p in values:p.start();self.patches.append(p)
 def confirmed_pair(self):
  o=q.fixture();before=copy.deepcopy(o.current);rid=str(uuid.uuid4())
  body=dict(epoch=5,request_id=rid,active_slot=0,expected_source=copy.deepcopy(before['world']['pets']['0:0']))
  o.report['requests']=[dict(path='/api/pets/recall',body=body)]
  life=PetLifecycle(5);life.apply(packet(),5,1);intent=PetRecall(rid,0,life)
  result=None
  for seq,b in enumerate((b'\x53\0',conversion(),final_packet()),2):
   pre=copy.copy(life);life.apply(b,5,seq);result=intent.observe(b,pre,life,5,seq)
  self.assertEqual(result,'confirmed')
  after=copy.deepcopy(before);after['world']['pet_operation']=dict(intent.public(),status=result)
  source=after['world']['pets'].pop('0:0');source.update(storage=1,slot=0);after['world']['pets']['1:0']=source
  after['latest']=[p for p in after['latest']if p['slot']!=1]
  return o,before,after
 def test_real_reducer_confirmation_allows_next_slot(self):
  o,b,a=self.confirmed_pair();self.assertTrue(o.recall_preparation_boundary('confirmed',b,a))
  body=dict(epoch=5,active_slot=1,expected_source=a['world']['pets']['0:1'])
  self.patches_start(patch.object(r,'sha',return_value='pin'))
  o.prewrite('/api/pets/recall',body,a)
  self.assertEqual(o.confirmed_recalls,[a['world']['pet_operation']['request_id']])
 def test_wrong_callbacks_do_not_release_next_slot(self):
  for key,value in [('request_id','wrong'),('source_generation',9),('active_slot',1),('epoch',4),('kind','pet_summon'),('status','unconfirmed'),('prior_session',True)]:
   with self.subTest(key=key):
    o,b,a=self.confirmed_pair();a['world']['pet_operation'][key]=value
    with self.assertRaises(AssertionError):o.recall_preparation_boundary('confirmed',b,a)
    self.assertEqual(o.confirmed_recalls,[])
 def material(self):
  root=Path('/private/tmp/t1068-review/material-root');folder=root/'var/t1068-preparation-probe';folder.mkdir(parents=True,exist_ok=True)
  prepared=asset_state();prepared['world'].update(map='003');prepared['world']['player'].update(name='arlen1707',level=200)
  seed=bytes.fromhex(next(iter(prepared['world']['pets'].values()))['record_hex']);prepared['world']['pets']={}
  for i in range(8):
   raw=bytearray(seed);raw[1]=i;p=PetView.from_packet(b'\x67'+raw).public()
   prepared['world']['pets'][f'1:{i}']=dict(p['view'],generation=1,origin=p['origin'],projection_revision=p['revision'],provenance=p['provenance'],stats_current=p['stats_current'],record_hex=raw.hex(),raw_hash=hashlib.sha256(raw).hexdigest())
  prepared['epoch']=5
  offline=dict(mode='standalone',phase='offline',epoch=6,retry=0,world=None,pending=None,ready=False,connected=False,transport=dict(last_close=dict(epoch=5,complete=True,roles=['login','manager','zone']),zone_connections=0,handoffs=[]))
  report=dict(status='observed_recall_preparation',phase='preparation',character_profile='slot0-pocket8',normal_close_verified=True,source_hashes_stable=True,errors=[],root_action_required=False,requests=[],raw_sha256='a'*64,terminal_state=offline,steps=[dict(step='preparation_ready_for_close',state=prepared)])
  audit=dict(status='root_preparation_verified',raw_sha256='a'*64,all_recalls_verified=True,unclassified_asset_changes=[],normal_close_verified=True)
  def write():
   (folder/'report.json').write_text(json.dumps(report));h=hashlib.sha256((folder/'report.json').read_bytes()).hexdigest();audit['report_sha256']=h
   (folder/'root-audit.json').write_text(json.dumps(audit));return dict(report_path='var/t1068-preparation-probe/report.json',report_sha256=h,audit_path='var/t1068-preparation-probe/root-audit.json',audit_sha256=hashlib.sha256((folder/'root-audit.json').read_bytes()).hexdigest())
  self.patches_start(patch.object(r,'ROOT',root))
  return prepared,offline,report,audit,write
 def test_reference_sha_status_offline_and_all_pocket_gates(self):
  p,offline,report,audit,write=self.material();ref=write();self.assertEqual(r.preparation_baseline(ref,offline),p)
  for k,v in [('report_path','var/t1068-wrong/report.json'),('report_sha256','0'*64),('audit_sha256','0'*64)]:
   with self.subTest(k=k),self.assertRaises(AssertionError):r.preparation_baseline(dict(ref,**{k:v}),offline)
  report['status']='failed';ref=write()
  with self.assertRaises(AssertionError):r.preparation_baseline(ref,offline)
  report['status']='observed_recall_preparation';ref=write()
  with self.assertRaises(AssertionError):r.preparation_baseline(ref,dict(offline,epoch=7))
  p['world']['pets']['1:0']['storage']=0;ref=write()
  with self.assertRaises(AssertionError):r.preparation_baseline(ref,offline)
 def test_real_tree_mapping_accepts_exact_rejects_asset_change(self):
  p,offline,report,audit,write=self.material();ref=write();a=copy.deepcopy(p)
  a.update(mode='standalone',epoch=7,retry=0,phase='online',connected=True,ready=True,entry_generation=10,bridge_ms=2000,
   transport=dict(zone_connections=1,handoffs=[],zone_port=20167,last_close=offline['transport']['last_close']))
  lease=dict(phase='route',expires_at_utc='2099-01-01T00:00:00+00:00')
  Owned=r.make_session(q.Base,None,None,None,None,{},lease)
  def make():
   o=Owned.__new__(Owned);o.report=dict(requests=[dict(path='/api/characters/select')]);o.preparation=ref;o.root_offline=offline
   o.selections=[dict(context=dict(epoch=7,retry=0,last_close=offline['transport']['last_close']))];o.context=None;return o
  o=make();self.assertTrue(o.npc300_boundary('fresh',None,a));self.assertIn('preparation_entry_mapping',o.report)
  bad=copy.deepcopy(a);bad['world']['player']['gold']+=1
  o=make()
  with self.assertRaisesRegex(AssertionError,'Unclassified'):o.npc300_boundary('fresh',None,bad)
  self.assertNotIn('preparation_entry_mapping',o.report)

if __name__=='__main__':unittest.main(verbosity=2)
