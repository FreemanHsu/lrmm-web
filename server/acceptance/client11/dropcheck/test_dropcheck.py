"""Synthetic checks only. No accounts, Chrome, HTTP or database."""
import unittest
from types import SimpleNamespace

from .main import check_response, classify, verify_claim, waypoints, winner

DROP = dict(id='a'*32,kind=376,qty=1,cell=[40,187],mine=True,protected=15100,
            expires=120100,name='普通物',locked=False)
IDS = dict(A='21',B='22')
ACK = dict(request_id='one',version=7,result='拾取 普通物 ×1')
ROW = dict(id=DROP['id'],kind=376,qty=1,cid='22',kill='k',removed=True,
           at=15100,request='one',version=7,result=ACK['result'])
CASE = dict(mode='race',winner='B',drop=DROP,kill='k',ack=ACK)


class TestDrop(unittest.TestCase):
    def test_projection(self):
        self.assertEqual(classify(DROP),'ordinary')
        self.assertEqual(classify(dict(DROP,kind=354,protected=120100)),'personal')
        self.assertEqual(classify(dict(DROP,kind=100005,protected=120100)),'core')
        for change in [dict(owner='21'),dict(kind=100005),dict(expires=120099)]:
            with self.assertRaises(AssertionError):
                classify(dict(DROP,**change))

    def test_distance(self):
        for cell in ([40,187],[41,187],[40,188]):
            points = waypoints(cell)
            self.assertEqual(set(points),{6,16,17})
            for radius,point in points.items():
                self.assertEqual(max(abs(a-b) for a,b in zip(cell,point)),radius)

    def test_winner(self):
        for a,b,k in [(200,409,'A'),(409,200,'B')]:
            self.assertEqual(winner(dict(A=a,B=b)),k)
        for status in [200,409]:
            with self.assertRaises(AssertionError):
                winner(dict(A=status,B=status))

    def test_response(self):
        cmd = dict(action='pickup',target=DROP['id'],request_id='one')
        r = SimpleNamespace(request=SimpleNamespace(post_data_json=cmd),status=200,json=lambda:ACK)
        check_response(DROP,cmd,r)
        r.status = 409
        r.json = lambda: dict(code='DROP_GONE',committed=False)
        check_response(DROP,cmd,r,'DROP_GONE')
        with self.assertRaises(AssertionError):
            check_response(DROP,cmd,r,'PROTECTED')

    def test_ledger(self):
        verify_claim(CASE,[ROW],IDS)
        verify_claim(dict(CASE,mode='expiry'),[],IDS)
        auto = dict(CASE,mode='auto',winner='A')
        verify_claim(auto,[dict(ROW,cid='21',at=100,request='tick-'+'a'*32)],IDS)
        for rows in ([],[ROW,ROW],[dict(ROW,at=15099)],[dict(ROW,at=120100)],
                     [dict(ROW,cid='21')],[dict(ROW,removed=False)],[dict(ROW,version=8)]):
            with self.assertRaises(AssertionError):
                verify_claim(CASE,rows,IDS)
        with self.assertRaises(AssertionError):
            verify_claim(auto,[dict(ROW,cid='21')],IDS)
        with self.assertRaises(AssertionError):
            verify_claim(dict(CASE,mode='expiry'),[ROW],IDS)
