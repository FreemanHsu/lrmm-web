"""Privately held store evidence must agree with the role, clock and send count."""
import _paths
import unittest

from review_guild_store_reads import audit_counts, audit_journal, overlap, Mismatch


class StoreAudit(unittest.TestCase):
    def test_busy_and_release_have_different_traffic(self):
        state = dict(packet_counts={'zone:send:200':2,'zone:receive:200':3})
        audit_counts(state,'LB')
        with self.assertRaises(Mismatch):
            audit_counts(state,'LR')
        state['packet_counts']['zone:send:200'] = 3
        audit_counts(state,'LR')
        for actions in ('LB','MM','L'):
            with self.assertRaises(Mismatch):
                audit_counts(state,actions)

    def test_scope_and_status_cannot_be_inferred_from_zero_counts(self):
        player = dict(name='West',guild=dict(id=4,name='Pines'))
        state = dict(epoch=7,entry_generation=4,world=dict(player=player))
        row = dict(epoch=7,entry=4,owner='West',guild=4,name='Pines',slot=0,status='busy',counts=None)
        audit_journal([row],state,'B','B')
        for patch in (dict(owner='North'),dict(slot=2),dict(entry=5),dict(epoch=6),dict(guild=5),
                      dict(status='received'),dict(counts=[0,0]),dict(status='released_request')):
            with self.assertRaises(Mismatch):
                audit_journal([{**row,**patch}],state,'B','B')
        with self.assertRaises(Mismatch):
            audit_journal([row],state,'E','')

    def test_first_contention_and_later_read_must_not_be_swapped(self):
        intervals = {1727:(1,2),579:(3,4),1729:(5,6),1747:(7,10),599:(8,9),601:(12,13)}
        self.assertEqual(overlap(intervals),[1000,2000,3000,5000,6000])
        for epoch,value in [(599,(8,11)),(601,(9,11)),(579,(2,4))]:
            with self.assertRaises(Mismatch):
                overlap({**intervals,epoch:value})
