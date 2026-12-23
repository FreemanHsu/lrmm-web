import unittest
from . import checks as c


class TestVisibility(unittest.TestCase):
    def test_group(self):
        self.assertEqual(c.group_name('visibility2'),'visibility2')
        for name in ('high9','visibility0','visibility/2'):
            self.assertRaises(ValueError,c.group_name,name)

    def test_range(self):
        def mob(x):
            return dict(id=str(x),cell=[x,0],state='idle',hp=100)
        self.assertEqual(c.pair([0,0],list(map(mob,[2,4,6]))),('4','2'))
        self.assertIsNone(c.pair([0,0],[mob(1),mob(2)]))

    def test_real_visibility(self):
        rows=[['hidden',True,False,100],['visible',True,False,800]]
        c.transition(rows)
        for row in (['hidden',False,False,100],['hidden',True,True,100],['hidden',True,False,400]):
            self.assertRaises(AssertionError,c.transition,[row,rows[1]])

    def test_target(self):
        row=dict(target='y',pet={'p':'y'},cell=[27,182],hp=75,mobs={'x':[8,'attack',[]],'y':[9,'alert',[]]})
        c.check_pair(row,row,'p','y','xy')
        for wrong in (dict(target='x'),dict(pet={'p':'x'}),dict(hp=74),dict(mobs={})):
            self.assertRaises(AssertionError,c.check_pair,row,dict(row,**wrong),'p','y','xy')
        self.assertRaises(AssertionError,c.frame,dict(world=dict(map='003',player=dict(id='B'),
            entities={'A':dict(gold=0)})),'A','xy')

    def test_no_replay(self):
        rows=[dict(action='attack',target=k,request_id=k) for k in 'xy']+[dict(action='stop',request_id='s')]
        c.commands(rows,'xy')
        self.assertRaises(AssertionError,c.commands,rows+rows[:1],'xy')
        seen=[dict(target=k,pet={'p':k}) for k in ('x','y','')]
        c.stopped(seen,'y')
        self.assertRaises(AssertionError,c.stopped,seen+seen,'y')

    def test_manual(self):
        old=dict(v=8,mp=44,cap=50,pets=[dict(mp=12)],stock={'a':10})
        new=dict(old,v=9,mp=50,stock={'a':9})
        cmd=dict(action='use',target='a',asset_version=8,request_id='r')
        result=dict(version=9,result='恢复 6 MP',request_id='r')
        c.potion(old,new,cmd,result,'a')
        for wrong in (dict(mode='auto'),dict(other='pet'),dict(target='b')):
            self.assertRaises(AssertionError,c.potion,old,new,dict(cmd,**wrong),result,'a')
        for wrong in (dict(pets=[]),dict(mp=49),dict(stock={'a':8})):
            self.assertRaises(AssertionError,c.potion,old,dict(new,**wrong),cmd,result,'a')
