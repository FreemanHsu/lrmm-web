"""Offline only. Do not instantiate the installation, database or Chrome."""
import json
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from .main import accounts, check_revivals, verify_requests


class BandsTest(unittest.TestCase):
    def setUp(self):
        self.site=Mock(system_id='123',proof={'package':'sample'})
        self.site.players.side_effect=self.players

    def players(self,group):
        if group=='empty1':
            return {'A':['c11_test','synthetic']}
        first=10*int(group[4:])
        return dict(package='sample',system_id='123',accounts=[
            dict(account=f'high_{i}',password='synthetic',ids=[str(i),str(i+1)])
            for i in range(first,first+6,2)])

    def test_groups(self):
        self.assertEqual(accounts(self.site,'respawn',['empty1']), (self.players('empty1'),[]))
        self.assertEqual(len(accounts(self.site,'high',['high1'])[1]),3)
        c,r=accounts(self.site,'party6',['high1','high2','high3'])
        self.assertEqual(list(c),list('ABCDEF'))
        self.assertEqual([v['ids'][1] for v in r],['11','13','21','23','31','33'])

    def test_reject_cross_installation_and_wrong_group(self):
        self.site.system_id='456'
        for mode,groups in [('high',['high1']),('early',['high1']),('party6',['high1']*3)]:
            with self.assertRaises(AssertionError):
                accounts(self.site,mode,groups)

    def test_reject_reused_unused_slot(self):
        def duplicated(group):
            batch=self.players(group)
            batch['accounts'][2]['ids'][0]='1000'
            return batch
        self.site.players.side_effect=duplicated
        with self.assertRaises(AssertionError):
            accounts(self.site,'party6',['high1','high2','high3'])

    def test_revival_equivalence(self):
        self.site.query.return_value=rows=[
            [2,440,30,410,'revival',-30,440,410],
            [5,9,4,5,'revival',-4,9,5],
            [9,0,0,0,None,None,None,None]]
        report=dict(character='42',revivals=[dict(version=v,wallet=w,fee=f,left=l) for v,w,f,l,*_ in rows])
        check_revivals(self.site,report)
        self.assertEqual(report['revival_ledger'],rows)
        for i,j,val in [(0,1,441),(1,0,2),(2,4,'revival'),(2,5,0)]:
            old=rows[i][j]
            rows[i][j]=val
            with self.assertRaises(AssertionError):
                check_revivals(self.site,report)
            rows[i][j]=old

    def test_failed_transport_or_missing_login(self):
        file=Mock(spec=Path)
        events=[dict(path=k,event='response',status=200) for k in ('login','characters/select','logout')]
        for suffix in ([],[events[0]],[dict(path='game',event='failed')]):
            file.read_text.return_value='\n'.join(map(json.dumps,events+suffix))
            if suffix:
                with self.assertRaises(AssertionError):
                    verify_requests(file,1)
            else:
                verify_requests(file,1)

    def test_story_prerequisites(self):
        with patch.object(Path,'mkdir'):
            from . import chapter as c, extra, review
        from collections import Counter
        assert extra.ui is review.ui
        self.assertEqual([k for k,v in Counter(c.PLAN).items() if v==2],[405,502,506])
        self.assertEqual(c.PLAN[-1],510)
        self.assertEqual(c.TASK[510]['title_reward'],'破夜鸣钟者')
        self.assertEqual(c.route('251','246'),['130','057','246'])
        for n in c.PLAN:
            q=c.TASK[n]
            if q['previous']:
                self.assertLess(c.PLAN.index(q['previous']),c.PLAN.index(n))
            self.assertLessEqual(q['level'],70)
            for kind in [q['kill'],q['boss'],*c.SOURCES.get(n,{}).values()]:
                if kind:
                    self.assertIn((q['map'],kind),c.MOBS)

    def test_read_only_sql_and_matrix(self):
        with patch.object(Path,'mkdir'):
            from . import journeys, team
        self.assertIs(journeys.ui,team.ui)
        self.assertEqual(set(journeys.QUESTS),{403,504,301,604,303,702,706,305,802,804,808,810})
        self.assertEqual(team.PLAN,((1,1),(2,2),(3,3),(6,6),(6,2)))
        self.site.query.return_value=[]
        self.assertEqual(team.deaths(list('123456'),self.site),{})
        sql=self.site.query.call_args.args[0]
        self.assertEqual(sql.count('lrmm_s1_candidate'),2)
        self.assertNotIn('lrmm_s1_e2e',sql)
        self.assertIn(' UNION ALL ',sql)
        with self.assertRaises(AssertionError):
            team.ledger(['12'],self.site)
        self.assertIn('lrmm_s1_candidate',self.site.query.call_args.args[0])


if __name__=='__main__':
    unittest.main()
