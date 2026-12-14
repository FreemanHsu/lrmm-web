import copy
import unittest

import build


class Campaign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans,cls.atlas=build.inputs()
        cls.seed=build.make(cls.plans)

    def setUp(self):
        self.pack=copy.deepcopy(self.seed)

    def verify(self):
        return build.verify(self.pack,self.plans,self.atlas)

    def test_valid(self):
        report=self.verify()
        self.assertEqual((report['spawns'],report['bosses'],report['recipes']),(168,8,120))
        self.assertEqual(report['quests'],dict(legacy=1,main=28,side=11,bounty=9,challenge=8))

    def test_unregistered_loot(self):
        self.pack['spawns'][1]['drops'][0][0]=999999
        with self.assertRaisesRegex(ValueError,'invalid drop'):
            self.verify()

    def test_station_spawn(self):
        spawn=self.pack['spawns'][1]
        spawn['cell']=self.atlas['zones'][spawn['map']]['stop']['cell']
        with self.assertRaisesRegex(ValueError,'unsafe station'):
            self.verify()

    def test_forged_grade(self):
        self.pack['recipes'][0][3]+=1
        with self.assertRaises(ValueError):
            self.verify()

    def test_foreign_boss(self):
        first,second,*_= [q for q in self.pack['quests'] if q.get('boss')]
        first['boss']=second['boss']
        with self.assertRaisesRegex(ValueError,'wrong target'):
            self.verify()

    def test_self_dependency(self):
        q=self.pack['quests'][1]
        q['previous']=q['id']
        with self.assertRaisesRegex(ValueError,'prerequisite'):
            self.verify()

    def test_farmable_title(self):
        q=next(q for q in self.pack['quests'] if q.get('repeat'))
        q['title_reward']='万家守灯人'
        with self.assertRaises(ValueError):
            self.verify()

    def test_original_quest_preserved(self):
        self.pack['quests'][0]['dialog']=''
        with self.assertRaisesRegex(ValueError,'changed S9-A'):
            self.verify()


if __name__=='__main__':
    unittest.main()
