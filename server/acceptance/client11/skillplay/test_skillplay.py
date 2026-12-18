import unittest
from .model import ULTIMATE, ASSIGN, catalog, validate_menu, classify, debit, references


class TestSkillplay(unittest.TestCase):
    def setUp(self):
        self.skills=catalog()

    def test_template_report(self):
        from .main import uncovered
        observed=dict.fromkeys(ASSIGN[0][4].split(),'reported')
        self.assertEqual(len(uncovered(self.skills,observed)),22)
        self.assertEqual(uncovered(self.skills,self.skills),[])
        with self.assertRaises(AssertionError):
            uncovered(self.skills,{'unknown':'reported'})

    def test_four_templates(self):
        total=0
        for i,(_,_,level,_,group) in enumerate(ASSIGN):
            rows=[]
            for k,r in self.skills.items():
                if r['template'] not in (-1,i):
                    continue
                rows.append(dict(r,level=0,max_level=3,cost=r['fees'][0],required_level=r['levels'][0]))
            self.assertEqual(len(validate_menu(rows,i,self.skills)),21)
            for k in group.split():
                total+=sum(lv<=level for lv in self.skills[k]['levels'])
            self.assertEqual(self.skills[ULTIMATE[i]]['levels'],[155,175,195])
            with self.assertRaises(AssertionError):
                validate_menu(rows[:-1],i,self.skills)
            rows[0]['mp']=-1
            with self.assertRaises(AssertionError):
                validate_menu(rows,i,self.skills)
        self.assertEqual(total,87)

    def test_no_legacy_equivalence(self):
        refs=references()
        self.assertEqual(len(refs),53)
        self.assertTrue(refs['B62']['publication'].startswith('skill:pet_mend '))
        for row in refs.values():
            if row['publication'].startswith('skill:'):
                self.assertIn(row['publication'].split()[0][6:],self.skills)

    def test_charge(self):
        amounts=dict(hero=198,a=84,b=80)
        debit(amounts,dict(hero=198,a=80,b=80),'a',4)
        with self.assertRaises(AssertionError):
            debit(amounts,dict(hero=194,a=84,b=80),'a',4)

    def test_resolutions(self):
        samples=[
            ('fireball','正在施放火球术，消耗 15 MP','unresolved'),
            ('fireball','目标抵挡了火球术','resisted'),
            ('fireball','火球术落空，目标闪避','miss'),
            ('weaken','目标陷入虚弱 8 秒','reported'),
            ('heal','治疗术 · 自身 +0 HP','zero-heal'),
            ('heal','治疗术 · 自身 +30 HP','reported'),
            ('heal','停止攻击 · 施法中断，消耗与冷却保留','interrupted'),
        ]
        for key,text,expected in samples:
            self.assertEqual(classify(self.skills[key],text),expected)
