import unittest
from .checks import detail, group, service, transition


class Checks(unittest.TestCase):
    def test_group(self):
        self.assertEqual(group('panels2'),'panels2')
        for key in ('panels0','panels','../panels1','panels1x'):
            with self.assertRaises(ValueError):
                group(key)

    def test_detail(self):
        row = dict(cell=[91,110], npc='甲', map='057', dialog='中文<>', reason='',
                   objective='目标', reward='奖励', state=0, near=True, repeat=False)
        view = dict(row, npc='甲 · 057 (91,110)', submit='接取任务', disabled=False,
                    layout=[dict(top=1,bottom=10,height=9,overflow=False)])
        detail(row, view)
        for change in (dict(dialog=''),dict(disabled=True),dict(layout=view['layout']*2)):
            with self.assertRaises(AssertionError):
                detail(row,dict(view,**change))

    def test_transition(self):
        a,b = dict(time=1,level=1,xp=9),dict(time=2,level=2,xp=19)
        self.assertEqual(transition([a,b]),[a,b])
        for bad in (dict(b,xp=9),dict(b,level=1),dict(b,time=0)):
            with self.assertRaises(AssertionError):
                transition([a,bad])

    def test_distance(self):
        row = dict(visible=['shop'],pressed=['shop'],approach_disabled=False,
                   blocked=[True,True],quote='请靠近')
        service('shop',row,False)
        with self.assertRaises(AssertionError):
            service('shop',dict(row,blocked=[True,False]),False)
        with self.assertRaises(AssertionError):
            service('storage',row,False)

    def test_diagnostics(self):
        from .checks import category
        self.assertEqual(category(ValueError('secret Cannot read properties of undefined')), 'missing-object')
        self.assertEqual(category(RuntimeError('private content')), 'other')
        self.assertEqual(category(AssertionError('private content')), 'assertion')
