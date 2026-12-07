"""T248 guard/reconciliation tests; no gateway, browser or real journal reads."""
import _paths
import copy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from starter_reward_journal import StarterRewardJournal
from starter_reward_snapshot import canonical_baseline
import test_starter_reward_snapshot as vectors
import test_starter_reward_journal as journal_vectors

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t248_test',ROOT/'tests/browser/test_starter_reward_live.py')
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
INTENT=dict(epoch=11,request_id='once',profile='starter383-first-grant-v1',npc_key='5:7',
            expected_resource=383,revision=1,baseline_digest='a'*64)
IDENTITY=dict(epoch=11,selection_id=1)
NPC=dict(key='5:7')


class RewardHarnessTests(unittest.TestCase):
    def allowed(self,body,**overrides):
        args=dict(method='POST',url=p.ORIGIN+p.REWARD,static={'/'},stage='submit',owned=True,
                  body=body,identity=IDENTITY,npc=NPC,intent=INTENT,cycle=0)
        args.update(overrides)
        return p.permitted(**args)

    def test_only_exact_explicit_intent_in_first_cycle(self):
        self.assertTrue(self.allowed(INTENT))
        for field,value in [('epoch',True),('expected_resource',383.0),('request_id','another'),('revision',2)]:
            with self.subTest(field=field):self.assertFalse(self.allowed(dict(INTENT,**{field:value})))
        self.assertFalse(self.allowed(dict(INTENT,choice=2)))
        for overrides in ({'cycle':1},{'stage':'preview'},{'owned':False},
                          {'url':p.ORIGIN+p.REWARD+'?x=1'}, {'url':'https://example.test'+p.REWARD},
                          {'url':p.ORIGIN+'/api/npc/select'}, {'identity':None}):
            self.assertFalse(self.allowed(INTENT,**overrides))

    def test_no_action_from_static_or_get_escape(self):
        self.assertTrue(self.allowed(None,method='GET',url=p.ORIGIN+'/'))
        self.assertTrue(self.allowed(None,method='GET',url=p.ORIGIN+'/api/state'))
        self.assertFalse(self.allowed(None,method='GET',url=p.ORIGIN+'/api/teleporter',static={'/api/teleporter'}))
        self.assertFalse(self.allowed(None,method='GET',url=p.ORIGIN+'/api/state#x'))

    def test_budget_consumed_before_retry_and_global_reward_never_repeats(self):
        b=p.Budget()
        b.claim(0,p.REWARD)
        for cycle in (0,1):
            with self.assertRaises(Exception):b.claim(cycle,p.REWARD)
        b.claim(0,'/api/logout')
        with self.assertRaises(Exception):b.claim(0,'/api/characters/cancel')
        b.claim(1,'/api/logout')
        with self.assertRaises(Exception):b.claim(0,'/api/inventory/use-hp')

    def test_packet_budget_excludes_all_asset_movement_revive_actions(self):
        def state(op,count=1):return {'packet_counts':{f'zone:send:{op}':count}}
        self.assertEqual(p.audit(state(166,2),0,True)['zone:send:166'],2)
        for op in (0x9f,0x8d,0x48,0x98,0x84,0x70,0x78):
            with self.subTest(op=op),self.assertRaises(Exception):p.audit(state(op),0,True)
        for args in ((state(166,3),0,True),(state(166),1,False),(state(105,2),1,False)):
            with self.assertRaises(Exception):p.audit(*args)

    def test_durable_post_before_69_ready_does_not_end_observation(self):
        raw=vectors.destination()
        state=dict(ready=False,phase='transitioning',world=raw['world'],
            starter_reward={'operations':[{'request_id':'once','postcondition':{'destination_entry':{'state':'visible_targets_match'}}}]})
        self.assertFalse(p.stage_ready(state,'once','destination_entry'))
        state.update(ready=True,phase='online')
        self.assertTrue(p.stage_ready(state,'once','destination_entry'))
        state['world']['quests_snapshot_complete']=False
        self.assertFalse(p.stage_ready(state,'once','destination_entry'))

    def test_public_projection_never_includes_other_entities_or_auth(self):
        raw=vectors.destination()
        s=dict(epoch=raw['epoch'],phase='online',ready=True,retry=0,world=copy.deepcopy(raw['world']),token='SECRET_SENTINEL')
        s['world'].update(entities={'other':'PRIVATE_SENTINEL'},auth='SECRET_SENTINEL')
        result=p.public_snapshot(s)
        self.assertNotIn('SENTINEL',json.dumps(result))
        self.assertEqual(set(result),set(p.FIELDS))
        s['world']['quests_snapshot_complete']=False
        with self.assertRaises(Exception):p.public_snapshot(s)

    def make_evidence(self):
        folder=tempfile.TemporaryDirectory();self.addCleanup(folder.cleanup)
        path=Path(folder.name).resolve()/'journal.json'
        journal=StarterRewardJournal(path)
        journal.prepare(journal_vectors.request('once'),canonical_baseline(vectors.snapshot()),vectors.manifest())
        journal.mark_may_have_sent('once',50)
        journal.seal_source('once','entry_changed')
        journal.record_postcondition('once',vectors.destination(),'destination_entry')
        self.destination_receipt=journal.get('once')
        self.destination_public=p.public_snapshot(dict(epoch=11,phase='online',ready=True,retry=0,world=vectors.destination()['world']))
        after=vectors.destination(epoch=12,generation=1)
        journal.record_postcondition('once',after,'reentry')
        public=p.public_snapshot(dict(epoch=12,phase='online',ready=True,retry=0,world=after['world']))
        return json.loads(path.read_bytes()),journal.get('once'),public

    def test_saved_complete_evidence_bound_to_api_and_current_public(self):
        data,r,public=self.make_evidence()
        evidence=p.journal_evidence(data,'once',r,public)
        self.assertEqual(evidence['source']['reason'],'entry_changed')
        self.assertEqual(evidence['postcondition']['reentry']['snapshot']['epoch'],12)
        for changed in ('api','public','journal'):
            d,view,s=copy.deepcopy(data),copy.deepcopy(r),copy.deepcopy(public)
            if changed=='api':view['postcondition']['reentry']['digest']='0'*64
            if changed=='public':s['player']['gold']=1
            if changed=='journal':d['tombstone']='another'
            with self.subTest(changed=changed),self.assertRaises(Exception):p.journal_evidence(d,'once',view,s)

    def test_both_stage_public_and_submitted_intent_are_bound(self):
        data,r,public=self.make_evidence()
        kwargs=dict(intent=r['intent'],destination_receipt=self.destination_receipt,destination_public=self.destination_public)
        p.journal_evidence(data,'once',r,public,**kwargs)
        for changed in ('intent','source','postcondition','destination_public'):
            view,kw=copy.deepcopy(r),copy.deepcopy(kwargs)
            if changed=='intent':kw['intent']['revision']+=1
            if changed=='source':view['source']['observation_count']+=1
            if changed=='postcondition':view['postcondition']['destination_entry']['checks']=[]
            if changed=='destination_public':kw['destination_public']['player']['gold']=1
            with self.subTest(changed=changed),self.assertRaises(Exception):
                p.journal_evidence(data,'once',view,public,**kw)

    def test_no_execution_without_all_explicit_optins(self):
        with patch.object(p,'hashes',side_effect=AssertionError('must not read')),patch.object(p,'Run',side_effect=AssertionError('must not execute')):
            for args in ([],['--allow-first-grant'],['--print-source-digest','--allow-first-grant']):
                with self.subTest(args=args),patch('sys.stderr',io.StringIO()),self.assertRaises(SystemExit):p.main(args)

    def test_digest_mode_does_not_construct_or_connect(self):
        with patch.object(p,'hashes',return_value={'synthetic':'0'*64}),patch.object(p,'Run',side_effect=AssertionError('must not execute')),patch('sys.stdout',io.StringIO()):
            self.assertEqual(p.main(['--print-source-digest']),0)

    def test_ownership_only_allows_one_natural_handoff_and_no_other_character(self):
        run=object.__new__(p.Run)
        run.cycle=0;run.source_epoch=11;run.intent=INTENT;run.budget=p.Budget();run.budget.claim(0,p.REWARD)
        def state(epoch,name='1707120701'):return dict(mode='standalone',epoch=epoch,retry=0,world={'player':{'name':name}})
        self.assertEqual(run.owned_state(state(12))['epoch'],12)
        for s in (state(13),state(12,'other'),dict(state(12),retry=1)):
            with self.assertRaises(Exception):run.owned_state(s)
        run.cycle=1
        with self.assertRaises(Exception):run.owned_state(state(12))
