"""Pure checks. No account access, browser, or installation."""
from copy import deepcopy
import unittest
from .main import INSTALLATIONS, battle, pickup, check_focus


class Evidence(unittest.TestCase):
    def test_installations(self):
        self.assertIn('rc7', INSTALLATIONS)
        self.assertIn('winpc4', INSTALLATIONS)
        self.assertTrue(set(INSTALLATIONS).isdisjoint({'winpc3', 'rc7load', 'rc7perf', 'restore3', 'withdraw3'}))

    def test_fight(self):
        hit = dict(request_id='tick-1',result='琥珀球 -3 宠1 · 琥珀球 -5')
        miss = dict(request_id='tick-2',result='琥珀球闪避')
        self.assertEqual(battle([miss,hit],1),[hit])
        for rows,n in [([miss],1),([hit],2),([hit],0),([dict(hit,request_id='manual')],1),
                       ([dict(hit,result='琥珀球 -3 拾取 物品 ×1')],1)]:
            with self.assertRaises(AssertionError):
                battle(rows,n)

    def test_pickup(self):
        cmd = dict(action='pickup',request_id='manual')
        one = dict(request_id='manual',result='拾取 红药水 ×1',version=7)
        pickup([one],1,cmd,one)
        for rows,n in [([one],0),([one,one],1),([dict(one,version=9)],1),([dict(one,request_id='other')],1)]:
            with self.assertRaises((AssertionError,ValueError)):
                pickup(rows,n,cmd,one)
        for text in ['拾取 红药水 ×0','拾取失败','琥珀球 -2 拾取 红药水 ×1']:
            bad = dict(one,result=text)
            with self.assertRaises(AssertionError):
                pickup([bad],1,cmd,bad)

    def test_real_focus(self):
        ready = dict(version=9,id='hero',entry='2',hidden=False,focused=True,armed=False)
        result = dict(logins=1,closed=True,same_window=True,states=['visible','hidden','visible'],
                      focus=True,blur=True,armed=True,target='mob',tones=2,muted_events=[dict(version=10)],
                      hidden_tones=0,automatic=0,attacks=1,stopped=True,before=dict(ready,armed=True),
                      background=dict(ready,hidden=True,focused=False,target='mob'),after=dict(ready,version=10))
        check_focus(result,'hero')
        for k,v in [('armed',False),('stopped',False),('blur',False),('focus',False),('muted_events',[]),
                    ('hidden_tones',1),('automatic',1),('attacks',2),('states',['visible']),('logins',2),
                    ('background',dict(result['background'],target='')),('after',dict(ready,armed=True)),
                    ('after',dict(ready,id='other')),('after',dict(ready,entry='4'))]:
            with self.subTest(k=k), self.assertRaises(AssertionError):
                check_focus(dict(deepcopy(result),**{k:v}),'hero')
