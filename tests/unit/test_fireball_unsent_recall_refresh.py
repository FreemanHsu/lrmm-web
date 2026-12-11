"""Actual989 stale source, with explicit proof doubles; no new live operation."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import gzip
import hashlib
import json
import unittest
from unittest.mock import Mock
from fireball_growth_once import recheck_unsent_recall, UnsentRecallSourceChanged

ROOT=Path(__file__).resolve().parents[2]


class UnsentRecallRefreshTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder=ROOT/'docs/evidence/t1776-unsent-recall-source'
        payload=(folder/'report.json.gz').read_bytes()
        assert hashlib.sha256(payload).hexdigest()==json.loads((folder/'PINS.json').read_text())['report.json.gz']
        cls.report=json.loads(gzip.decompress(payload))

    def case(self):
        r=self.report
        prior=deepcopy(next(v['state']for v in r['steps']if v['step']=='growth_cycle_0_before_recall_candidate_unvalidated'))
        c=deepcopy(r['business_prewrite_candidates'][0])
        owner=SimpleNamespace(armed=None,report=dict(requests=[],errors=[]),
            growth=SimpleNamespace(previous=prior,recall_only=True),
            hooks=SimpleNamespace(check=Mock(return_value=dict(full_assets_verified=True,motion=dict(full_motion_verified=True)))),save=Mock())
        return owner,c['before'],c['body']

    def test_actual_natural_delta_requires_full_proof_before_signal(self):
        owner,state,body=self.case();before=deepcopy((state,body,owner.growth.previous))
        with self.assertRaises(UnsentRecallSourceChanged):recheck_unsent_recall(owner,state,body)
        owner.hooks.check.assert_called_once_with('recall_eligibility',state,state)
        self.assertEqual((state,body,owner.growth.previous),before)
        self.assertEqual(len(owner.report['unsent_recall_source_refreshes']),1)
        self.assertEqual(owner.report['requests'],[])

    def test_dispatch_and_non_recall_only_never_signal_refresh(self):
        owner,state,body=self.case()
        recheck_unsent_recall(owner,state,body,dispatch=True)
        owner.growth.recall_only=False;recheck_unsent_recall(owner,state,body)
        owner.hooks.check.assert_not_called()

    def test_full_proof_failure_or_incomplete_proof_is_not_retryable(self):
        for proof in ({},dict(full_assets_verified=True),dict(full_assets_verified=False,motion=dict(full_motion_verified=True))):
            owner,state,body=self.case();owner.hooks.check.return_value=proof
            with self.assertRaises(AssertionError)as caught:recheck_unsent_recall(owner,state,body)
            self.assertNotIsInstance(caught.exception,UnsentRecallSourceChanged)
            self.assertNotIn('unsent_recall_source_refreshes',owner.report)
        owner,state,body=self.case();owner.hooks.check.side_effect=AssertionError('missing BD payload')
        with self.assertRaisesRegex(AssertionError,'missing BD payload'):recheck_unsent_recall(owner,state,body)

    def test_unsafe_or_different_sources_never_reach_proof(self):
        def stat(state,index,value):
            p=state['world']['pets']['0:0'];p['stats'][index]=value
            if index==10:p['hp']=value
        cases=[lambda o,s,b:setattr(o,'armed',('recall',)),
               lambda o,s,b:o.report['requests'].append(dict(path='/api/pets/recall')),
               lambda o,s,b:o.report.update(dispatch_business=[dict(kind='recall')]),
               lambda o,s,b:o.report['errors'].append(dict(type='uncertain')),
               lambda o,s,b:s['world']['pets']['0:0'].update(generation=99),
               lambda o,s,b:s['world']['pets']['0:0'].update(projection_revision=True),
               lambda o,s,b:s['world']['pets']['0:0'].update(provenance='unknown'),
               lambda o,s,b:stat(s,10,80),lambda o,s,b:stat(s,11,18),
               lambda o,s,b:stat(s,0,1),lambda o,s,b:b.update(request_id='already-made'),
               lambda o,s,b:s.update(epoch=s['epoch']+1)]
        for mutate in cases:
            owner,state,body=self.case();mutate(owner,state,body)
            with self.assertRaises(AssertionError)as caught:recheck_unsent_recall(owner,state,body)
            self.assertNotIsInstance(caught.exception,UnsentRecallSourceChanged)
            owner.hooks.check.assert_not_called()


if __name__=='__main__':unittest.main()
