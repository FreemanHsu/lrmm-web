"""Offline mode/control checks; synthetic UI/session is not full asset evidence."""
import _paths
from pathlib import Path
from copy import deepcopy
from contextlib import redirect_stdout,redirect_stderr
from unittest.mock import Mock,patch
import io,json,sys,unittest
sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_map113_live as d
import test_map014_live_mode as fixtures

class Map023TransferTests(unittest.TestCase):
 def state(self,map_id='003'):return fixtures.Map014LiveModeTests().state(map_id)
 def proof(self,s):return dict(epoch=s['epoch'],full_assets_verified=True,synthetic_control_only=True)
 def test_original_two_gate_edges_and_terminal_no_onward(self):
  self.assertEqual(d.GATES023,{'003':d.GATES014['003'],'006':d.GATES014['006'],'023':None})
  original=json.loads((_paths.ROOT/'docs/evidence/t924-map-frontier/source.json').read_text())
  rows=json.loads((_paths.ROOT/'docs/evidence/t942-root/t942-map014-configuration-01.json').read_text())['gates']['rows']
  rows+=json.loads((_paths.ROOT/'docs/evidence/t924-map006-config/root-review.json').read_text())['selected_gates']
  for source in ('003','006'):
   attr,bounds,dest,arrival=d.GATES023[source]
   self.assertEqual(list(bounds),original['maps'][source]['attributes'][str(attr)]['bbox'])
   gate=next(r for r in rows if r[:2]==[int(source),attr])
   self.assertEqual(gate[2],int(dest))
   layer=[r['id_xmin_xmax_ymin_ymax'][1:]for r in original['maps'][dest]['arrival_layers']if r['id_xmin_xmax_ymin_ymax'][0]==gate[3]]
   self.assertEqual(layer,[list(arrival)])
 def test_mode_scope_limits_and_only_three_map_assets(self):
  m=d.MODES['023'];self.assertEqual(m['character'],(2,'1707120702'))
  self.assertEqual(m['starts'],('003','006','023'));self.assertTrue(m['one_way'])
  self.assertEqual((m['max_moves'],m['max_seconds']),(140,1800))
  self.assertEqual(m['approach'],(('003',48),('006',40)))
  self.assertEqual({p.split('/')[2]for p in m['extra']if p.startswith('web/maps/')},{'003','006','023'})
 def test_each_allowed_start_stops_at023_and_closes_without_experiments(self):
  for start,expected in (('003',['003','006']),('006',['006']),('023',[])):
   with self.subTest(start=start):
    s=self.state(start);session=Mock();session.report=dict(requests=[],steps=[],errors=[])
    session.extra_sources=();session.source={};session.wait.return_value=s;session.state.side_effect=lambda:deepcopy(s)
    def select(slot,name):
     self.assertEqual((slot,name),(2,'1707120702'))
     session.report['requests'] += [dict(path='/api/login'),dict(path='/api/characters/select')]
    session.select_owned_character.side_effect=select
    def snapshot(label,state=None):
     value=deepcopy(s if state is None else state);session.report['steps'].append(dict(step=label,state=value));return value
    session.snapshot.side_effect=snapshot
    session.close.side_effect=lambda:session.report['requests'].append(dict(path='/api/logout'))
    callback=Mock(side_effect=self.proof);flow=d.Flow(session,Path('unused'),'023',asset_check=callback);walked=[]
    def walk(*,gate,limit):
     self.assertTrue(gate);here=s['world']['map'];walked.append(here)
     self.assertEqual(limit,dict(flow.mode['approach'])[here]);flow.moves+=1
     session.report['requests'].append(dict(path='/api/move'))
     s['world']['map']=s['world']['map_collision']['map']=d.GATES023[here][2]
     return flow.check(s)
    flow.walk=walk
    with patch.object(d,'source_hashes',return_value={}):final=flow.run()
    self.assertEqual(walked,expected);self.assertEqual(final['world']['map'],'023')
    session.close.assert_called_once();session.page.reload.assert_not_called();session.write.assert_not_called()
    self.assertGreaterEqual(callback.call_count,2)
    self.assertEqual(session.report['status'],'observed_map023_one_way_requires_root_review')
    self.assertEqual([q['step']for q in session.report['steps']],['fresh_assets','final_assets'])
 def test_missing_callback_or_cli_execute_cannot_authenticate(self):
  session=Mock();flow=d.Flow(session,Path('unused'),'023')
  with self.assertRaisesRegex(AssertionError,'before authentication'):flow.run()
  session.page.goto.assert_not_called();session.select_owned_character.assert_not_called()
  with patch.object(sys,'argv',['driver','--map023','--execute']),patch.object(d,'source_hashes',return_value={}),patch.object(d,'OwnedSession')as owned:
   with self.assertRaisesRegex(AssertionError,'standalone CLI cannot authenticate'):d.main()
   owned.assert_not_called()
 def test_callback_failure_and_incomplete_layout_are_not_bypassed(self):
  s=self.state()
  for proof in (True,None,{'epoch':s['epoch']+1,'full_assets_verified':True},{'epoch':s['epoch'],'full_assets_verified':False}):
   with self.subTest(proof=proof),self.assertRaises(AssertionError):
    d.Flow(Mock(),Path('unused'),'023',asset_check=lambda state:proof).check(s)
  bad=deepcopy(s);bad['world']['pets'].pop('1:5')
  with self.assertRaisesRegex(AssertionError,'six pocket'):d.Flow(Mock(),Path('unused'),'023',asset_check=self.proof).check(bad)
  bad=deepcopy(s);bad['world']['pets']['1:1']['slot']=9
  with self.assertRaisesRegex(AssertionError,'six pocket'):d.Flow(Mock(),Path('unused'),'023',asset_check=self.proof).check(bad)
 def test_unknown_start_or_terminal_walk_and_resync_budget_reject(self):
  x=Mock();x.wait.return_value=self.state('057');f=d.Flow(x,Path('unused'),'023',asset_check=self.proof)
  with self.assertRaisesRegex(AssertionError,'Unknown starting map'):f.run()
  x.snapshot.assert_not_called()
  f.idle=Mock(return_value=self.state('023'))
  with self.assertRaisesRegex(AssertionError,'Terminal map'):f.walk(gate=True)
  x=Mock();s=self.state('023');x.snapshot.return_value=s;x.report={'errors':[],'requests':[{'path':p}for p in ['/api/login','/api/characters/select','/api/resync','/api/logout']]};x.extra_sources=();x.source={}
  f=d.Flow(x,Path('unused'),'023',asset_check=self.proof);f.reference=d.assets(s['world'])
  with patch.object(d,'source_hashes',return_value={}),self.assertRaisesRegex(AssertionError,'request budget'):f.finish_one_way()
 def test_digest_is_offline_and_modes_exclusive(self):
  with patch.object(sys,'argv',['driver','--map023','--digest']),patch.object(d,'source_hashes',return_value={'offline':'test'})as sha,redirect_stdout(io.StringIO())as output:
   self.assertEqual(d.main(),0)
  sha.assert_called_once_with(d.MODES['023']['extra']);self.assertEqual(output.getvalue().strip(),d.digest({'offline':'test'}))
  with patch.object(sys,'argv',['driver','--map023','--map014','--digest']),redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):d.main()

if __name__=='__main__':unittest.main(verbosity=2)
