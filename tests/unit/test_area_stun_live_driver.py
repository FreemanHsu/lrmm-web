"""Finite driver guards and evidence checks; no transport or live account."""
import _paths
from copy import deepcopy
from pathlib import Path
import struct
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'browser'))
import test_area_stun_live as driver

class AreaStunDriverTests(unittest.TestCase):
    def state(self):
        return dict(epoch=2,ready=True,phase='online',area_stun_capability=driver.PROFILE.copy(),
            latest=[dict(slot=0,cell=[10,10],target=[10,10],position_valid=True)],
            world=dict(pets_snapshot_complete=True,skills_snapshot_complete=True,quests_snapshot_complete=True,
                player=dict(entity_id=8191,stats=[0]*11+[220]),skills=[dict(skill=11,level=1)],
                entities={'4:27':dict(key='4:27',id=27,kind=4,status=0,hp=100,cell=[14,10])}))

    def test_distance_is_recoverable_but_player_mp_and_old_effect_are_not(self):
        self.assertEqual(driver.select(self.state())['id'],27)
        edits=(lambda s:s['world']['entities']['4:27'].update(cell=[15,10]),
               lambda s:s['world']['entities'].update({'3:7':dict(id=7,kind=3)}),
               lambda s:s['world']['player']['stats'].__setitem__(11,109),
               lambda s:s['world']['entities']['4:27'].update(area_skill_observations={'reported_success':True}))
        for i,edit in enumerate(edits):
            s=self.state();edit(s)
            with self.assertRaises(AssertionError) as error:driver.select(s)
            self.assertEqual(driver.recoverable_selection(error.exception),i==0)

    def test_original_entry_exactly_one98_no_other_command(self):
        a=dict(epoch=2,packet_counts={'zone:send:100':1,'zone:send:105':1})
        b=deepcopy(a);b['packet_counts']['zone:send:152']=1
        driver.check_cast_counts(a,b)
        for edit in (lambda s:s.update(epoch=3),lambda s:s['packet_counts'].update({'zone:send:152':2}),lambda s:s['packet_counts'].update({'zone:send:131':1})):
            s=deepcopy(b);edit(s)
            with self.assertRaises(AssertionError):driver.check_cast_counts(a,s)

    def test_proof_uses_current_source_center_and_adjacent_real_debit(self):
        def area(source=8191,center=27):
            return struct.pack('<BHBHBHBH',0x95,(3<<13)|source,4,center,1,11,1,2)+b''.join(struct.pack('<BHHB',r,(4<<13)|e,0,r) for e,r in [(27,1),(28,14)])
        packets=[area(source=7),area(center=29),bytes([0xbd,3,11])+struct.pack('<H',225),bytes([0xbd,3,11])+struct.pack('<H',115),area()]
        rows=[dict(epoch=2,data=b.hex()) for b in packets]
        result=driver.proofs(rows,2,8191,{'key':'4:27'},220)
        self.assertEqual(len(result['area_results']),1)
        self.assertEqual(result['adjacent_mp_debits'],[dict(index=3,before=225,after=115)])
        self.assertEqual(result['area_results'][0]['parsed']['results'],[dict(kind=4,id=27,raw_result=1),dict(kind=4,id=28,raw_result=14)])
        self.assertFalse(driver.proofs(rows,3,8191,{'key':'4:27'},220)['area_results'])

    def test_assets_include_full44_and_techniques_and_missing_is_not_empty(self):
        w=dict(map='112',inventory={},skills=[],skill_points=0,quests={},player={'stats':[0]*14},pets={},initial_sections={'0x44':{'opaque':[1,2]}},synthesis_techniques=[3])
        a=driver.assets(w);w['initial_sections']['0x44']['opaque'][1]=9
        self.assertEqual(a['initial_44'],{'opaque':[1,2]})
        self.assertEqual(a['synthesis_techniques'],[3])
        self.assertTrue(driver.differences(a,driver.assets(w)))
        del w['initial_sections']
        with self.assertRaises(KeyError):driver.assets(w)

if __name__=='__main__':unittest.main()
