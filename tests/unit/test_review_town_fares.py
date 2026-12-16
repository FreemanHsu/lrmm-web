"""Fail closed when a successful HTTP response lacks matching payment evidence."""
from copy import deepcopy
import unittest

import _paths
from review_town_fares import Mismatch, trace


def example():
    old=dict(operation=dict(request_id='old',status='confirmed'))
    before=dict(resource=229,epoch=44,gold=2000)
    op=dict(request_id='new',epoch=44,before_gold=2000,after_gold=1500,status='confirmed',
            resource=229,landed=True,charged=True,ring_unchanged=True)
    def wire(epoch,opcode):
        return dict(epoch=epoch,type='protocol',direction='send' if opcode==166 else 'receive',opcode=opcode)
    def state(status):
        done=status=='confirmed'
        return dict(epoch=44+int(done),type='fare_state',fare_candidate=None,
                    fare_operation=dict(op,status=status,landed=done,ring_unchanged=done))
    rows=[wire(44,166),wire(44,167),dict(epoch=44,type='fare_state',fare_candidate=before,
                                        fare_operation=old['operation']),wire(44,166),
          dict(epoch=44,type='gold',gold=1500),state('pending'),wire(44,176),state('transitioning'),
          dict(epoch=45,type='phase',phase='transitioning'),
          dict(epoch=45,type='map_leave',previous_epoch=44,from_map='057'),wire(45,177),
          dict(epoch=45,type='gold',gold=1500),state('confirmed'),dict(epoch=45,type='phase',phase='online')]
    return deepcopy(rows), dict(before=before,operation=op), old


class PaymentTrace(unittest.TestCase):
    def test_complete_and_missing_steps(self):
        rows,receipt,old=example()
        trace(rows,receipt,old)
        for n in range(len(rows)):
            with self.subTest(n=n), self.assertRaises(Mismatch):
                trace(rows[:n]+rows[n+1:],receipt,old)

    def test_duplicate_send_and_inverted_transition(self):
        rows,receipt,old=example()
        with self.assertRaises(Mismatch):
            trace(rows[:4]+rows[3:],receipt,old)
        rows[6],rows[10]=rows[10],rows[6]
        with self.assertRaises(Mismatch):
            trace(rows,receipt,old)

    def test_balance_menu_and_confirmation_substitution(self):
        for n,field,value in [(2,'fare_candidate',{'resource':233}),(4,'gold',1000),(9,'from_map','067'),
                              (11,'gold',2000),(12,'epoch',46)]:
            rows,receipt,old=example()
            rows[n][field]=value
            with self.subTest(n=n), self.assertRaises(Mismatch):
                trace(rows,receipt,old)
        for key,value in [('request_id','old'),('status','pending'),('ring_unchanged',False),('resource',233)]:
            rows,receipt,old=example()
            rows[12]['fare_operation'][key]=value
            with self.subTest(key=key), self.assertRaises(Mismatch):
                trace(rows,receipt,old)
