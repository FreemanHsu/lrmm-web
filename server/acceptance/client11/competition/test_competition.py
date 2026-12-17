"""Offline checks only. The UI scenarios require a separate controlled run."""
from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import uuid

from server.acceptance.client11.competition import main as m


class Competition(unittest.TestCase):
    def setUp(self):
        self.cmds = {k:dict(action='offer', key='T', trade_version=2, request_id=k,
                            offer=dict(gp=gp, items=[], pets=[])) for k,gp in zip('AB',(3,1))}
        self.terms = dict(phase='open',id='T',history=[],sides=[
            dict(character_id=k,gp=gp,locked=False,confirmed=False,items=[],pets=[])
            for k,gp in zip('ab',(3,0))])

    def test_race(self):
        for k in 'AB':
            statuses = {p:200 if k==p else 409 for p in 'AB'}
            self.assertEqual(k, m.winner(self.cmds,statuses,'T',2))
        for status in (200,409):
            with self.assertRaises(AssertionError):
                m.winner(self.cmds,dict(A=status,B=status),'T',2)
        for field,value in [('request_id','A'),('trade_version',3),('key','U'),('offer',{})]:
            with self.assertRaises(AssertionError):
                cmds = deepcopy(self.cmds)
                cmds['B'][field] = value
                m.winner(cmds,dict(A=200,B=409),'T',2)

    def test_rollback(self):
        ids = dict(A='a',B='b')
        m.terms(self.terms,'T',ids,(3,0))
        for field,value in [('confirmed',True),('locked',True),('items',[1]),('pets',[1]),('gp',1)]:
            with self.assertRaises(AssertionError):
                bad = deepcopy(self.terms)
                bad['sides'][1][field] = value
                m.terms(bad,'T',ids,(3,0))

    def test_rejection(self):
        cmd = self.cmds['B']
        r = SimpleNamespace(status=409,request=SimpleNamespace(post_data_json=cmd),
                            json=lambda:dict(code='TRADE_STALE',committed=False))
        m.response(r,cmd,'TRADE_STALE')
        with self.assertRaises(AssertionError):
            m.response(r,self.cmds['A'],'TRADE_STALE')
        r.json = lambda:dict(code='TRADE_STALE',committed=True)
        with self.assertRaises(AssertionError):
            m.response(r,cmd,'TRADE_STALE')

    @patch.object(m.flow,'log')
    def test_owner_lookup(self, log):
        p = Mock()
        r = p.context.request.get.return_value
        rid = str(uuid.uuid4())
        receipt = dict(version=8,result='交易完成 T')
        r.status = 200
        r.json.return_value = dict(receipt,request_id=rid,replayed=True)
        m.lookup(p,'A',rid,receipt)
        p.context.request.get.assert_called_once_with(m.lab.BASE+'/api/operations/'+rid,max_redirects=0)
        with self.assertRaises(AssertionError):
            m.lookup(p,'C',rid)
        r.status = 404
        r.json.return_value = dict(code='NOT_FOUND',committed=False)
        m.lookup(p,'C',rid)
        with self.assertRaises(AssertionError):
            m.lookup(p,'A',rid,receipt)
        with self.assertRaises(ValueError):
            m.lookup(p,'C','../../unsafe')
        self.assertEqual(log.call_count,2)
        self.assertEqual(r.dispose.call_count,4)

    def test_ledger(self):
        before = dict(accounts=13,characters=9,gold=7000,bank=23,active=0)
        after = dict(before,characters=12,gold=9045)
        self.assertEqual(m.ledger(before,after,2045)['gold'],2045)
        for key in after:
            with self.assertRaises(AssertionError):
                m.ledger(before,dict(after,**{key:after[key]+1}),2045)
