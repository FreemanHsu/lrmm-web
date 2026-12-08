"""Finite live-driver guard and independent raw-evidence checks; no networking."""
import _paths
import copy
from pathlib import Path
import struct
import sys
import unittest

BROWSER=Path(__file__).resolve().parents[1]/'browser'
sys.path.insert(0,str(BROWSER))
import test_pet_heal_live as driver
sys.path.pop(0)

class PetHealDriverTests(unittest.TestCase):
    def state(self):
        return {'world':{'player':{'stats':[0]*11+[140,100,200]},'skills':[{'skill':6,'level':5}],
            'pets':{'0:0':{'slot':0,'storage':0,'generation':7,'resource':208,'stats_current':True,'hp':120,'max_hp':120,'stats':[0]*10+[120,10,120,30]}},
            'synthesis_techniques_complete':True,'synthesis_techniques':[0,2]+[0]*8,'initial_sections':{'0x44':{'bytes':21,'payload_hex':'test'}}},
            'latest':[{'slot':0,'position_valid':True,'cell':[100,100],'target':[100,100]},
                {'slot':1,'generation':7,'position_valid':True,'cell':[101,100],'target':[101,100]}]}
    def test_only_current_full_hp_in_range_generation(self):
        self.assertEqual(driver.choose(self.state())['slot'],0)
        for edit in (lambda s:s['world']['player']['stats'].__setitem__(11,69),
                     lambda s:s['latest'][1].update(generation=8),
                     lambda s:s['latest'][1].update(cell=[109,100],target=[109,100]),
                     lambda s:s['world']['pets']['0:0'].update(hp=119),
                     lambda s:s['latest'][0].update(target=[101,100])):
            s=self.state();edit(s)
            with self.assertRaises(AssertionError):driver.choose(s)
    def test_both_real_stat_layouts_and_wrong_target_rejected(self):
        alarm=struct.pack('<BH B H H',0x99,(3<<13)|22,1,6,0)
        for owner in (bytes.fromhex('bd030b4600'),b'\xbc\x03'+struct.pack('<14HB',*([0]*11+[70,100,200]),0)):
            rows=[{'epoch':1,'data':p.hex()} for p in (bytes.fromhex('bd000a7800'),owner,alarm)]
            self.assertTrue(driver.actual_proofs(rows,1,0,22,140,120))
            for args in ((2,0,22,140,120),(1,1,22,140,120),(1,0,23,140,120),(1,0,22,141,120),(1,0,22,140,119)):
                with self.assertRaises(AssertionError):driver.actual_proofs(rows,*args)
    def test_full44_and_mp_natural_regeneration_bounds(self):
        before=self.state();after=copy.deepcopy(before);after['world']['player']['stats'][11]=72
        driver.extra_state(before,after,70)
        for edit in (lambda s:s['world']['player']['stats'].__setitem__(11,69),
                     lambda s:s['world']['player']['stats'].__setitem__(11,201),
                     lambda s:s['world']['synthesis_techniques'].__setitem__(1,3),
                     lambda s:s['world']['initial_sections'].update({'0x44':'changed'}),
                     lambda s:s['world'].update(synthesis_techniques_complete=False),
                     lambda s:s['world']['pets']['0:0']['stats'].__setitem__(11,9)):
            s=copy.deepcopy(after);edit(s)
            with self.assertRaises(AssertionError):driver.extra_state(before,s,70)

if __name__=='__main__':unittest.main()
