"""Verify new skill proof boundaries without network or account access."""
import _paths
from copy import deepcopy
from pathlib import Path
import struct,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'browser'))
import test_monster_stun_live as d
import test_fireball_live_driver as old
class StunDriverTests(unittest.TestCase):
    def test_fixed_current_selector_does_not_recast_observed_active(self):
        s=old.FireballLiveDriverTests().state();s['monster_stun_capability']=dict(skill=4,level=6,target='monster',mp_cost=90,max_distance=8,cooldown_ms=6500,duration_ms=5500);s['world']['skills']=[dict(skill=4,level=6)]
        self.assertEqual(d.select(s)['key'],'4:23')
        for change in (lambda s:s['world']['entities']['4:23'].update(skill_observations={'active_skills':[4]}),lambda s:s['world']['player']['stats'].__setitem__(11,89),lambda s:s['monster_stun_capability'].update(duration_ms=6500)):
            q=deepcopy(s);change(q)
            with self.assertRaises(AssertionError):d.select(q)
    def test_original_mp_alarm_and_end_are_separate_epoch_target_scoped_evidence(self):
        def row(b,epoch=3):return dict(epoch=epoch,data=b.hex())
        def end(target=23,skill=4,action=1):return struct.pack('<BBHBBBB',0x45,4,target,action,1,skill,4)
        alarm=struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|23,1,4,0xbeef)
        rows=[row(bytes([0xbd,3,11])+struct.pack('<H',v)) for v in (132,42)]+[row(alarm),row(end(24)),row(end(skill=11)),row(end(action=0)),row(end(),4),row(end())]
        result=d.proofs(rows,3,{'key':'4:23'},130)
        self.assertEqual(result['adjacent_mp_debits'],[dict(before=132,after=42,packet='bd030b2a00')]);self.assertEqual(len(result['server_ends']),1)
        self.assertEqual(result['alarms'][0]['raw_result'],1);self.assertNotIn('damage',result['alarms'][0]);self.assertNotIn('value',result['alarms'][0])
        self.assertEqual(d.proofs(rows,5,{'key':'4:23'},130),dict(alarms=[],adjacent_mp_debits=[],server_ends=[]))
if __name__=='__main__':unittest.main()
