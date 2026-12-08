"""Offline preflight and raw proof boundaries; no browser/network imports run."""
import _paths
from copy import deepcopy
from pathlib import Path
import struct,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'browser'))
import test_pet_stat_item_live as driver

class PetItemDriverTests(unittest.TestCase):
    def state(self):
        item=dict(slot=18,item=3704,count=985,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
        pet=dict(storage=0,slot=0,generation=9,resource=1318,variant=0,stats_current=True,hp=100,max_hp=200,stats=[0]*10+[100,20,200,50])
        return dict(epoch=3,ready=True,phase='online',world=dict(pets_snapshot_complete=True,skills_snapshot_complete=True,quests_snapshot_complete=True,pet_consumable_capabilities=dict(profiles=[dict(item=3704,target='own_active_pet',amount=65535,stat_index=10)]),inventory={'pocket':{'18':item}},pets={'0:0':pet}))
    def test_current_injured_own_pet_and_ordinary_source_required(self):
        s=self.state();item,target,pet=driver.choose(s)
        self.assertEqual((item['count'],target['generation'],pet['hp']),(985,9,100))
        item['count']=1;self.assertEqual(s['world']['inventory']['pocket']['18']['count'],985)
        for change in (lambda q:q['world']['pets']['0:0'].update(storage=1),lambda q:q['world']['pets']['0:0'].update(variant=1),lambda q:q['world']['pets']['0:0'].update(hp=200),lambda q:q['world']['inventory']['pocket']['18'].update(duration=1),lambda q:q.update(ready=False)):
            q=deepcopy(s);change(q)
            with self.assertRaises(AssertionError):driver.choose(q)
    def test_only_actual_same_entry_source85_and_target_hpBD(self):
        item,target,pet=driver.choose(self.state())
        source=bytes((0x85,18,1))+struct.pack('<HHBBIBB',3704,984,0,0,0,0,0)
        stat=bytes((0xbd,0,10))+struct.pack('<H',200)
        row=lambda b,epoch=3:dict(epoch=epoch,data=b.hex())
        rows=[row(source,2),row(stat,2),row(bytes((0xbd,1,10))+struct.pack('<H',200)),row(bytes((0xbd,0,11))+struct.pack('<H',200)),row(source),row(stat)]
        result=driver.proofs(rows,3,item,target,pet['max_hp'])
        self.assertEqual(result,dict(source85=[row(source)],pet_hp_BD=[row(stat)]))
        self.assertEqual(driver.proofs(rows,4,item,target,pet['max_hp']),dict(source85=[],pet_hp_BD=[]))

if __name__=='__main__':unittest.main()
