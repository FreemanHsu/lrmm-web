"""In-memory observations only. No private files, browser, service or clock writes."""
from datetime import datetime
from unittest import TestCase
from unittest.mock import Mock
from . import observe as o
from .capture import MaterialCapture
from .rules import source_book

CUT = datetime(2026,12,18,tzinfo=o.ZONE).timestamp()


def sample(i):
    return dict(doc='one',loss=0,at=i*1000,t=i,wall=CUT+i-.5,phase='quest',windows={'quest':1},
                sample=['1',0,0,0,0,0,i,0,0,0,0,None],credit=1)


class CalendarTests(TestCase):
    def test_shanghai(self):
        self.assertEqual(o.local(CUT-1).hour,23)
        self.assertEqual(datetime.fromtimestamp(CUT,o.ZONE).utcoffset().total_seconds(),28800)
        self.assertEqual(o.boundaries(CUT,CUT+60,[],[],'1'),[])
        gap, = o.boundaries(CUT-5,CUT+5,[],[],'1')
        self.assertFalse(gap['observed'])

    def test_activity_on_both_sides(self):
        rows = [sample(i) for i in range(-1,3)]
        network = [dict(path='game',event='response',status=200,player='primary',wall=CUT+i) for i in (-7,14)]
        def ok():
            event,=o.boundaries(CUT-12,CUT+20,rows,network,'1')
            return event['observed']
        self.assertTrue(ok())
        for attr,value in [('doc','other'),('loss',1),('at',3000),('sample',None),('credit',0)]:
            i=3 if attr=='credit' else 2
            rows[i][attr]=value
            self.assertFalse(ok())
            rows[i]=sample(i-1)
        network[0]['player']='guest'
        self.assertFalse(ok())

    def test_materials(self):
        q=source_book()
        pearls=[[k,2,2] for k in (354,355,356)]
        spent=[[k,2,1] for k in (354,355,356)]
        self.assertEqual(o.costs(q[1],2,pearls),pearls)
        self.assertEqual(o.costs(q[2],1,spent),spent)
        self.assertEqual(o.costs(q[138],2,[[4417,0,1]]),[[4417,0,1]])
        for n,phase,rows in [(1,2,spent),(2,1,pearls),(1,2,pearls[:-1]),(139,2,[[4418,9,0]]),
                             (201,2,[[8624,5,0]]),(202,2,[[8624,5,2]])]:
            with self.assertRaises(AssertionError):
                o.costs(q[n],phase,rows)

    def test_wire_and_span(self):
        calls=[]
        for i,(action,t) in enumerate([('quest_start',CUT-60),('quest_finish',CUT+1)]):
            req=dict(player='primary',path='game',event='request',action=action,wall=t,epoch=1,
                     request_id='r'+str(i),asset_version=i)
            calls.extend([req,dict(req,event='response',status=200,wall=t+0.5)])
        events=[dict(event='quest',quest=1,state=n,reward=0) for n in (1,2)]
        def check():
            return o.missions(events,calls,'primary',source_book())[1]
        self.assertTrue(check()['held_across_date'])
        self.assertIn('missing_counts',check())
        record=dict(event='material',quest=1,state=2,version=2,costs=[[k,1,1] for k in (354,355,356)],
                    request_sha256=o.sha256(b'r1').hexdigest())
        events.append(record)
        self.assertNotIn('missing_counts',check())
        record['request_sha256']='a'*64
        with self.assertRaises(AssertionError):
            check()
        events.pop()
        calls[-1]['status']=409
        with self.assertRaises(AssertionError):
            check()

    def test_capture(self):
        class Base:
            def cmd(self,control,p,status):
                self.calls+=1
                return dict(request_id='r',version=5)
        class Journey(MaterialCapture,Base):
            calls=0
            a=Mock()
            mark=Mock()
        run=Journey()
        run.a.evaluate.side_effect=[dict(quest=401,version=4,state=1,counts={'376':2}),
                                    dict(quest=401,version=5,state=2,counts={'376':1})]
        run.cmd('move')
        run.a.evaluate.assert_not_called()
        run.cmd('quest-submit')
        self.assertEqual(run.calls,2)
        self.assertEqual(run.a.evaluate.call_count,2)
        run.mark.assert_called_once_with('material',quest=401,state=2,version=5,costs=[[376,2,1]],
                                         request_sha256=o.sha256(b'r').hexdigest())

    def test_chapter_sessions(self):
        def visit(epoch):
            return [dict(path=path,event=event,status=status if event=='response' else None,
                         epoch=epoch,request_id=path+str(epoch))
                    for path,status in [('login',200),('characters/select',202),('logout',200)]
                    for event in ['request','response']]
        first,second = visit(3),visit(4)
        game = [dict(path='game',epoch=3)]
        o.chapter_sessions(first[:4]+game+first[4:]+second)
        for bad in (game+first+second,first+second+game,first[:4]+game+first[4:]+visit(3)):
            with self.assertRaises(AssertionError):
                o.chapter_sessions(bad)
