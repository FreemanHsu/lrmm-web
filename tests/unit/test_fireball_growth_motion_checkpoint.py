"""Real archived 923 checkpoint; explicitly synthetic negative/idle boundaries."""
from pathlib import Path
from copy import deepcopy
import sys
import unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'tests/unit'),str(ROOT/'gateway')]
from fireball_growth_motion_ledger import MotionLedger, digest
from test_fireball_growth_actual_replay import replay

class MotionCheckpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actual=replay('t1647-first-slot2-growth',False)

    def factory(self,previous=None,fresh=None,rows=None,events=None):
        a=self.actual
        return MotionLedger.from_checkpoint(previous if previous is not None else a.motion,
            fresh if fresh is not None else a.final, rows if rows is not None else a.rows,
            events if events is not None else a.events)

    def test_actual923_checkpoint_keeps_full_prefix_and_counts(self):
        old=self.actual.motion;before=deepcopy(old.__dict__);new=self.factory()
        self.assertEqual(old.__dict__,before)
        self.assertEqual(new._registered,{})
        self.assertEqual(new._observed,set())
        self.assertEqual(new.previous,self.actual.final)
        self.assertEqual(new._raw,old._raw)
        self.assertEqual(new._events,old._events)
        self.assertEqual(new.previous['packet_counts'],old.previous['packet_counts'])
        proof=new.checkpoint_proof
        self.assertEqual(proof['boundary_sha256'],digest(self.actual.final))
        self.assertIsNone(proof['parent_sha256'])
        self.assertFalse(proof['full_assets_verified'])
        proof['boundary_sha256']='changed'
        self.assertNotEqual(new.checkpoint_proof,proof)
        new.check('fresh',new.initial,new.initial,None,self.actual.rows,self.actual.events)
        with self.assertRaises(AssertionError):self.factory(previous=new)

    def test_rx_mutation_and_truncation(self):
        for truncate in (False,True):
            with self.subTest(truncate=truncate):
                rows=deepcopy(self.actual.rows)
                if truncate: rows.pop(0)
                else: rows[0]['data']=rows[0]['data'][:-2]+format(int(rows[0]['data'][-2:],16)^1,'02x')
                with self.assertRaises(AssertionError):self.factory(rows=rows)

    def test_sse_mutation_and_truncation(self):
        for truncate in (False,True):
            with self.subTest(truncate=truncate):
                events=deepcopy(self.actual.events)
                if truncate: events.pop(0)
                else: events[0]['bridge_ms']+=.25
                with self.assertRaises(AssertionError):self.factory(events=events)

    def test_unregistered_or_unobserved_recall(self):
        for missing in ('registered','observed'):
            with self.subTest(missing=missing):
                old=deepcopy(self.actual.motion)
                if missing=='registered':old._registered.pop('recall')
                else:old._observed.remove('recall')
                with self.assertRaises(AssertionError):self.factory(previous=old)

    def test_context_change_and_old_boundary(self):
        for key in ('epoch','entry_generation','retry'):
            with self.subTest(key=key):
                fresh=deepcopy(self.actual.final);fresh[key]+=1
                with self.assertRaises(AssertionError):self.factory(fresh=fresh)
        with self.assertRaises(AssertionError):self.factory(fresh=self.actual.initial)

    def test_later_boundary_requires_explicit_idle_edge(self):
        # Synthetic clock-only observation, no invented packet/receipt/result.
        old=deepcopy(self.actual.motion);fresh=deepcopy(self.actual.final)
        fresh['bridge_ms']+=.25
        with self.assertRaises(AssertionError):self.factory(previous=old,fresh=fresh)
        old.check('complete',old.initial,fresh,None,self.actual.rows,self.actual.events)
        new=self.factory(previous=old,fresh=fresh)
        self.assertEqual(new.previous,fresh)

    def test_late76_cannot_be_relabelled_idle_or_checkpoint(self):
        old=deepcopy(self.actual.motion);fresh=deepcopy(self.actual.final)
        rows=deepcopy(self.actual.rows)
        late=deepcopy(next(r for r in rows if r['data'].startswith('76')))
        late['received_ms']=fresh['bridge_ms']+.25
        fresh['bridge_ms']+=.5;fresh['packet_counts']['zone:receive:118']+=1
        rows.append(late);rows.sort(key=lambda r:r['received_ms'])
        with self.assertRaises(AssertionError):self.factory(previous=old,fresh=fresh,rows=rows)
        with self.assertRaises(AssertionError):old.check('complete',old.initial,fresh,None,rows,self.actual.events)
        self.assertEqual(old.previous,self.actual.final)

    def test_recall_evidence_tamper(self):
        old=deepcopy(self.actual.motion);old._registered['recall']['body']['active_slot']=1
        with self.assertRaises(AssertionError):self.factory(previous=old)

if __name__=='__main__':unittest.main()
