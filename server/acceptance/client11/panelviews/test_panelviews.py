import unittest
from .checks import group, sample, issues, coverage, GROUPS, FIELDS


class Checks(unittest.TestCase):
    def test_group(self):
        self.assertEqual(group('panelviews1'),'panelviews1')
        for key in ('panels1','panelviews0','panelviews','../panelviews1'):
            with self.assertRaises(ValueError):
                group(key)

    def test_sample(self):
        rows=[dict(id=i+1,dialog='长'*i,category=list(GROUPS)[i%4],
                   reward='报酬',allowed=False,reason='条件') for i in range(80)]
        rows[10]['id']=401
        chosen=sample(rows)
        self.assertEqual(chosen[-1],80)
        self.assertEqual(len(chosen),len(set(chosen)))
        self.assertIn(401,chosen)
        with self.assertRaises(AssertionError):
            sample(rows[:-1])

    def test_geometry_and_text(self):
        q=dict(id=1,category='main',title='第一项',npc='甲',map='057',cell=[1,2],near=True,
               allowed=True,state=0,repeat=False,dialog='长文',reason='',reward='奖励',objective='目标')
        fields={k:dict(text=q[k],height=10,overflow=False,top=i*12,bottom=i*12+10)
                for i,k in enumerate(FIELDS)}
        fields['npc']['text']='甲 · 057 (1,2)'
        v=dict(data=dict(near='true',allowed='true',state='0',map='057'),title='可接取 · 主线 1 第一项',
               fields=fields,id='1',submit='接取任务',disabled=False)
        self.assertEqual(issues(q,v),[])
        fields['reward'].update(text='错',overflow=True,top=0)
        self.assertEqual(set(issues(q,v)),{'reward-text','reward-clipped','reward-overlap'})

    def test_coverage(self):
        reports=[dict(view=[w,h],epoch=i,categories=list(GROUPS),selected=[401,804],
                      longest=804,screenshot_count=7,issues=[]) for i,(w,h) in
                 enumerate([(1280,720),(1366,768),(1440,900),(1920,1080)])]
        self.assertEqual(coverage(reports),[])
        reports[0]['issues'].append('occluded')
        self.assertEqual(coverage(reports),[(1280,'occluded')])
        reports[1]['epoch']=0
        with self.assertRaises(AssertionError):
            coverage(reports)
