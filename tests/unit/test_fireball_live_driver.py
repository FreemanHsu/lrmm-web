"""Pure selection/proof audit of the opt-in driver; no browser or server."""
import _paths
from copy import deepcopy
import importlib.util
from pathlib import Path
import struct
import sys
import unittest
BROWSER=Path(__file__).resolve().parents[1]/'browser'
sys.path.insert(0,str(BROWSER))
import test_fireball_live as driver

class FireballLiveDriverTests(unittest.TestCase):
    def state(self):
        return {'fireball_capability':dict(skill=8,level=5,target='monster',mp_cost=65,max_distance=8,cooldown_ms=3500),'latest':[dict(slot=0,cell=[10,10],target=[10,10],position_valid=True)],'world':{'player':{'stats':[0]*11+[130]},'skills':[dict(skill=8,level=5)],'entities':{'4:23':dict(key='4:23',kind=4,id=23,resource=1,entry_generation=7,status=0,hp=100,cell=[11,10])}}}
    def test_selects_only_current_stationary_in_range_monster(self):
        s=self.state();self.assertEqual(driver.choose(s)['key'],'4:23')
        for edit in (lambda s:s['world']['entities']['4:23'].update(deadline=1),lambda s:s['world']['entities']['4:23'].update(target=[12,10]),lambda s:s['latest'][0].update(position_requires_resync=True),lambda s:s['world']['player']['stats'].__setitem__(11,64),lambda s:s['world']['entities']['4:23'].update(status=1),lambda s:s['world']['entities']['4:23'].update(cell=[20,20])):
            q=deepcopy(s);edit(q)
            with self.assertRaises(AssertionError):driver.choose(q)
    def test_success_damage_and_adjacent_regeneration_are_actual_raw_only(self):
        packet=lambda result,damage:struct.pack('<BHBHH',0x99,(3<<13)|(4<<10)|23,result,8,damage)
        rows=[dict(epoch=2,data=bytes([0xbd,3,11])+struct.pack('<H',v)) for v in (132,67)]
        for row in rows:row['data']=row['data'].hex()
        rows +=[dict(epoch=2,data=packet(1,123).hex(),redactions=[])]
        result=driver.proofs(rows,2,{'key':'4:23'},130)
        self.assertEqual(result['alarms'][0]['damage'],123);self.assertEqual(result['adjacent_mp_debits'][0]['before'],132)
        rows[-1]['redactions']=[dict(offset=6,length=2)]
        with self.assertRaises(AssertionError):driver.proofs(rows,2,{'key':'4:23'},130)
        rows[-1]['data']=packet(14,0xbeef).hex();result=driver.proofs(rows,2,{'key':'4:23'},130)
        self.assertNotIn('damage',result['alarms'][0]);self.assertEqual(result['alarms'][0]['raw_result'],14)
        self.assertEqual(driver.proofs(rows,3,{'key':'4:23'},130)['alarms'],[])
    def test_asset_diff_never_discards_duration_or_unknown_changes(self):
        a={'inventory':{'pocket':{'1':{'item':9001,'duration':50,'count':1}}},'stats':[1,2]}
        b=deepcopy(a);b['inventory']['pocket']['1']['duration']=49;b['inventory']['pocket']['1']['count']=2;b['stats'][1]=3
        result=driver.differences(a,b)
        self.assertEqual([x['path'] for x in result],['/inventory/pocket/1/count','/inventory/pocket/1/duration','/stats'])
        self.assertEqual(a['inventory']['pocket']['1']['duration'],50)
if __name__=='__main__':unittest.main()
