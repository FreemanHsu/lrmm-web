"""Frozen lifecycle prefix timing; synthetic RX only, no live operations."""
import _paths
from copy import deepcopy
import struct
import unittest
import test_pet_positive_live_driver as old

d=old.d

class SnapshotPrefixTests(unittest.TestCase):
    def test_later_natural_mp_is_retained_but_not_folded_into_old_snapshot(self):
        s,rows=old.fixture(active=True);raw=deepcopy(rows)
        late=dict(epoch=s['epoch'],received_ms=s['bridge_ms']+4.385833,
                  data=struct.pack('<BBBH',0xbd,0,11,53).hex())
        rows.append(late)
        life=d.preparation_lifecycle(s,rows)
        self.assertEqual(d._rows(life.snapshot()['records']),s['world']['pets'])
        self.assertEqual(life.snapshot()['revision'],s['world']['pet_roster_revision'])
        self.assertEqual(rows,raw+[late])
        later=deepcopy(s);later['bridge_ms']=late['received_ms']
        life.apply(bytes.fromhex(late['data']),s['epoch'],life.snapshot()['last_sequence']+1)
        later['world']['pets']=d._rows(life.snapshot()['records'])
        later['world']['pet_roster_revision']=life.snapshot()['revision']
        self.assertEqual(d.preparation_lifecycle(later,rows).snapshot(),life.snapshot())
        # Inclusive boundary must not hide an update the frozen snapshot omits.
        at=deepcopy(rows);at[-1]['received_ms']=s['bridge_ms']
        with self.assertRaises(AssertionError):d.preparation_lifecycle(s,at)

    def test_action_window_retains_gap_update_and_ignores_snapshot_edges(self):
        from copy import copy
        before,prefix=old.fixture(active=True)
        life=d.preparation_lifecycle(before,prefix)
        gap=dict(epoch=before['epoch'],received_ms=before['bridge_ms']+1,
                 data=struct.pack('<BBBH',0xbd,0,11,53).hex())
        advanced=copy(life);advanced.apply(bytes.fromhex(gap['data']),before['epoch'],advanced.snapshot()['last_sequence']+1)
        source=deepcopy(before);source['bridge_ms']+=2
        source['world']['pets']=d._rows(advanced.snapshot()['records']);source['world']['pet_roster_revision']=advanced.snapshot()['revision']
        after,recall=old.transfer(source,advanced,summon=False)
        body=dict(epoch=before['epoch'],active_slot=0,expected_source=before['world']['pets']['0:0'])
        old_edge=dict(gap,received_ms=before['bridge_ms'])
        future=dict(epoch=before['epoch'],received_ms=after['bridge_ms']+1,data='5300')
        evidence=[old_edge,gap]+recall+[future]
        proved=d.positive_lifecycle(before,after,body,'rid',copy(life),evidence,summon=False)
        self.assertEqual(proved['raw'],[gap]+recall)
        self.assertEqual(proved['receipt']['status'],'confirmed')
        with self.assertRaises((AssertionError,ValueError)):
            d.positive_lifecycle(before,after,body,'rid',copy(life),recall,summon=False)
        at=deepcopy(evidence);at[-1]['received_ms']=after['bridge_ms']
        with self.assertRaises((AssertionError,ValueError)):
            d.positive_lifecycle(before,after,body,'rid',copy(life),at,summon=False)

    def test_bad_missing_or_reversed_clocks_reject_without_sorting(self):
        s,rows=old.fixture(active=True)
        for value in (None,True,-1,float('nan'),float('inf'),'0'):
            bad=deepcopy(rows);bad[-1]['received_ms']=value
            with self.subTest(row_clock=value),self.assertRaises(AssertionError):d.preparation_lifecycle(s,bad)
            snapshot=deepcopy(s);snapshot['bridge_ms']=value
            with self.subTest(snapshot_clock=value),self.assertRaises(AssertionError):d.preparation_lifecycle(snapshot,rows)
        missing=deepcopy(rows);missing[-1].pop('received_ms')
        with self.assertRaises(AssertionError):d.preparation_lifecycle(s,missing)
        reverse=deepcopy(rows);reverse[-2]['received_ms']=2;reverse[-1]['received_ms']=1
        with self.assertRaises(AssertionError):d.preparation_lifecycle(s,reverse)

    def test_missing_66_missing_packet_or_equal_clock_wrong_order_still_rejects(self):
        s,rows=old.fixture(active=True)
        for broken in (rows[1:],rows[:-1],rows+rows[:1],rows[:-2]+list(reversed(rows[-2:]))):
            with self.subTest(packets=len(broken)),self.assertRaises((AssertionError,ValueError)):
                d.preparation_lifecycle(s,broken)
        future=deepcopy(rows);future[0]['received_ms']=s['bridge_ms']+1
        with self.assertRaises(AssertionError):d.preparation_lifecycle(s,future)

if __name__=='__main__':unittest.main()
