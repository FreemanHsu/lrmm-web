import unittest
from . import checks as c


class TestCastChange(unittest.TestCase):
    def test_ids(self):
        self.assertEqual(c.group_name('castchange2'),'castchange2')
        for bad in ('high11','../castchange','castchange0'):
            self.assertRaises(ValueError,c.group_name,bad)

    def test_second(self):
        row=dict(target='',hp=100,pet={'one':['m',41,1]},mobs={'m':40})
        c.orders(row,row,'one','m',True)
        self.assertRaises(AssertionError,c.orders,row,row,'one','m',False)
        team=dict(row,target='m')
        c.orders(team,team,'one','m',False)
        self.assertRaises(AssertionError,c.orders,team,row,'one','m',False)
        self.assertRaises(AssertionError,c.orders,row,row,'two','m',True)

    def test_recall(self):
        a=dict(v=3,level=1,mp=20,owner=50,place='team')
        b=dict(a,v=6,mp=16,remaining=3,place='pocket',message='施法中断',casting='')
        cmd=dict(action='cast',key='bite',target='x',other='p',request_id='i')
        ack=dict(request_id='i',version=4)
        c.recalled(a,b,cmd,ack,'p','x')
        for diff in (dict(mp=20),dict(owner=46),dict(remaining=0),dict(place='team')):
            self.assertRaises(AssertionError,c.recalled,a,dict(b,**diff),cmd,ack,'p','x')
        self.assertRaises(AssertionError,c.recalled,a,b,dict(cmd,mode='auto'),ack,'p','x')

    def test_successor(self):
        blank=dict(target='',pet={'p':['',20,1]},mobs={})
        rows=[dict(blank,mobs={'x':1}),blank,dict(blank,mobs={'y':54})]
        c.rebirth(rows,'x','y')
        for bad in (rows[::2],rows+[dict(rows[-1],target='y')],rows+[dict(rows[-1],mobs={'y':50})]):
            self.assertRaises(AssertionError,c.rebirth,bad,'x','y')

    def test_attribution(self):
        self.assertEqual(c.attackers(['宠2 · 黑球球 -7 黑球球攻击，宠2受到暴击 -5']),
                         dict(hero=False,pet=True,hurt=True))
        self.assertEqual(c.attackers(['黑球球受到暴击 -8 宠2 · 黑球球闪避']),
                         dict(hero=True,pet=False,hurt=False))
