"""T251 offline synthetic HTTP/browser mocks; never read runtime var or use Git."""
import _paths
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace, ModuleType
import unittest
from unittest.mock import patch

import test_created_character_entry_harness as entry_vectors
import test_starter_reward_snapshot as vectors
import test_starter_reward_journal as journal_vectors
from starter_reward_journal import StarterRewardJournal, SCHEMA, _validate
from starter_reward_snapshot import canonical_baseline, compare_postcondition

SOURCE=Path(__file__).resolve().parents[1]/'browser/test_starter_reward_observe_live.py'

def load():
    spec=importlib.util.spec_from_file_location('t251_test',SOURCE)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

p=load()
ID='fixed-prior-request'


def evidence(destination='missing', historical=False, mismatch=False):
    baseline=canonical_baseline(vectors.snapshot())
    manifest=vectors.manifest()
    posts=dict(destination_entry=None,reentry=None)
    if destination!='missing':
        value=vectors.destination()
        if destination=='mismatch':value['world']['player']['gold']=100
        posts['destination_entry']=compare_postcondition(baseline,value,manifest,'destination_entry')
    if historical:
        posts['reentry']=compare_postcondition(baseline,vectors.destination(12,1),manifest,'reentry')
    op=dict(request=journal_vectors.request(ID),baseline=baseline,manifest=manifest,revision=3,
        delivery=dict(state='may_have_sent',reason=None),source=dict(state='sealed',reason='logout',
        write_sequence=50,last_sequence=50,events=[]),postcondition=posts,persistence={'state':'unverified'})
    initial=dict(schema=SCHEMA,profile=p.PROFILE,revision=4,epoch_high_water=13,tombstone=ID,operations=[op])
    _validate(initial)
    final=copy.deepcopy(initial)
    current=vectors.destination(14,1)
    if mismatch:current['world']['player']['gold']=100
    if not historical:
        final['operations'][0]['postcondition']['reentry']=compare_postcondition(baseline,current,manifest,'reentry')
        final['operations'][0]['revision']=5
    final.update(revision=6,epoch_high_water=15)
    _validate(final)
    return initial,final,current


def receipt(data,loaded=False,online_revision=None):
    # Pure projection only: no journal/store constructor, lock or filesystem.
    value=StarterRewardJournal._receipt(SimpleNamespace(_loaded={ID} if loaded else set(),
        _data=data,_uncertain_mark=None,faulted=False),data['operations'][0])
    if online_revision is not None:value['journal_revision']=online_revision
    return value


def prior_report(initial,include_receipt=False):
    row=receipt(initial)
    result=dict(tool='T248',status='failed',actual_game_server=True,synthetic_events=False,
        first_grant=True,fixed_target=p.reentry.NEW,reward_intent=row['intent'],
        requests=[dict(method='POST',path=p.reward.REWARD,stage='submit',cycle=0)])
    if include_receipt:result['destination_receipt']=row
    return result


def public(current):
    return p.reward.public_snapshot(dict(epoch=current['epoch'],phase='online',ready=True,retry=0,world=current['world']))


class PureTests(unittest.TestCase):
    def test_import_and_missing_optins_are_inert(self):
        with patch('socket.socket',side_effect=AssertionError),patch('urllib.request.build_opener',side_effect=AssertionError),\
             patch('subprocess.check_output',side_effect=AssertionError),patch.object(Path,'read_bytes',side_effect=AssertionError):
            module=load()
            for args in ([],['--allow-passive-observation'],['--print-source-digest','--request-id',ID]):
                with self.subTest(args=args),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):module.main(args)

    def test_digest_does_not_run_commit_network_or_store(self):
        with patch.object(p,'hashes',return_value={'mock':'sha'}),patch.object(p.selection,'commit',side_effect=AssertionError),\
             patch.object(p,'Run',side_effect=AssertionError),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(p.main(['--print-source-digest']),0)

    def test_loaded_gateway_is_separately_pinned_to_actual_git_bytes(self):
        commit='a'*40
        with patch.object(p.subprocess,'check_output',side_effect=['gateway/a.py\n',b'content']),\
             patch.object(p.creation,'read_regular',return_value=b'content'):
            self.assertEqual(p.loaded_gateway_sources(commit),{'gateway/a.py':hashlib.sha256(b'content').hexdigest()})
        for original,current in ((b'old',b'new'),):
            with patch.object(p.subprocess,'check_output',side_effect=['gateway/a.py\n',original]),\
                 patch.object(p.creation,'read_regular',return_value=current),self.assertRaises(Exception):
                p.loaded_gateway_sources(commit)
        for invalid in ('main','a'*39,'a'*40+':gateway/a.py'):
            with patch.object(p.subprocess,'check_output',side_effect=AssertionError),self.assertRaises(Exception):
                p.loaded_gateway_sources(invalid)

    def test_marked_journal_qualifies_without_destination_or_prior_receipt(self):
        initial,_,_=evidence()
        prior=p.prior_evidence(prior_report(initial),ID)
        self.assertEqual(prior['receipts'],[])
        with patch.object(StarterRewardJournal,'__init__',side_effect=AssertionError),\
             patch('durable_json_store.AtomicJSONStore.__init__',side_effect=AssertionError):
            self.assertEqual(p.operation_evidence(initial,prior)['postcondition']['destination_entry'],None)

    def test_prior_identity_sha_and_unique_attempt_are_required(self):
        initial,_,_=evidence()
        report=prior_report(initial)
        for change in ('id','missing_post','duplicate_post','synthetic','not_failed','wrong_role'):
            value=copy.deepcopy(report)
            if change=='id':value['reward_intent']['request_id']='other'
            if change=='missing_post':value['requests']=[]
            if change=='duplicate_post':value['requests']*=2
            if change=='synthetic':value['synthetic_events']=True
            if change=='not_failed':value['status']='passed'
            if change=='wrong_role':value['fixed_target']={'slot':0}
            with self.subTest(change=change),self.assertRaises(Exception):p.prior_evidence(value,ID)
        raw=json.dumps(report).encode()
        with patch.object(p.creation,'read_regular',return_value=raw):
            p.read_prior(Path('/unused/mock/report.json'),hashlib.sha256(raw).hexdigest(),ID)
            with self.assertRaises(Exception):p.read_prior(Path('/unused/mock/report.json'),'0'*64,ID)

    def test_unsent_and_wrong_tombstone_or_full_intent_are_rejected(self):
        initial,_,_=evidence()
        prior=p.prior_evidence(prior_report(initial),ID)
        for state in ('prepared','not_sent'):
            changed=copy.deepcopy(initial);changed['tombstone']=None
            changed['operations'][0].update(delivery=dict(state=state,reason='closed' if state=='not_sent' else None),
                source=dict(state='unobserved',reason=None,write_sequence=None,last_sequence=None,events=[]))
            _validate(changed)
            with self.subTest(state=state),self.assertRaises(Exception):p.operation_evidence(changed,prior)
        for key,value in (('tombstone','different'),('intent',None)):
            changed=copy.deepcopy(initial)
            if key=='tombstone':changed[key]=value
            else:changed['operations'][0]['request']['npc']['id']=2
            with self.subTest(key=key),self.assertRaises(Exception):p.operation_evidence(changed,prior)

    def test_destinations_missing_mismatch_and_match_are_preserved(self):
        for destination in ('missing','mismatch','match'):
            initial,final,current=evidence(destination)
            prior=p.prior_evidence(prior_report(initial,True),ID)
            op,comparison=p.journal_evidence(final,prior,initial['operations'][0],receipt(final,online_revision=5),public(current))
            self.assertEqual(op['postcondition']['destination_entry'],initial['operations'][0]['postcondition']['destination_entry'])
            self.assertEqual(comparison['kind'],'new_reentry')
            self.assertTrue(comparison['current_public_matches_stored_snapshot'])

    def test_historical_reentry_is_never_relabelled_or_overwritten(self):
        for mismatch in (False,True):
            initial,final,current=evidence('mismatch',historical=True,mismatch=mismatch)
            prior=p.prior_evidence(prior_report(initial,True),ID)
            before=copy.deepcopy(initial['operations'][0]['postcondition'])
            op,comparison=p.journal_evidence(final,prior,initial['operations'][0],receipt(final,True,4),public(current))
            self.assertEqual(op['postcondition'],before)
            self.assertEqual(comparison['kind'],'historical_public_comparison')
            self.assertEqual(comparison['stored_snapshot_epoch'],12)
            self.assertEqual(comparison['current_epoch'],14)
            self.assertEqual(comparison['current_public_matches_stored_snapshot'],not mismatch)
            self.assertEqual(comparison['differences'],['player'] if mismatch else [])
            self.assertFalse(comparison['current_barriers_inferred'])

    def test_receipt_or_snapshot_tamper_cannot_hide_behind_digest(self):
        initial,final,current=evidence('mismatch')
        prior=p.prior_evidence(prior_report(initial),ID)
        for change in ('intent','source','postcondition','public','delivery','revision','destination'):
            data,row,value=copy.deepcopy(final),receipt(final,online_revision=5),public(current)
            if change=='intent':row['intent']['npc_key']='5:2'
            if change=='source':row['source']['observation_count']=1
            if change=='postcondition':row['postcondition']['reentry']['checks']=[]
            if change=='public':value['player']['gold']=4
            if change=='delivery':row['stored_delivery']['state']='not_sent'
            if change=='revision':row['journal_revision']=99
            if change=='destination':data['operations'][0]['postcondition']['destination_entry']=None
            with self.subTest(change=change),self.assertRaises(Exception):
                p.journal_evidence(data,prior,initial['operations'][0],row,value)

    def test_restart_projection_and_private_data_exclusion(self):
        initial,final,current=evidence()
        initial['operations'][0]['source'].update(state='observing',reason=None)
        final['operations'][0]['source'].update(state='observing',reason=None)
        prior=p.prior_evidence(prior_report(initial),ID)
        row=receipt(final,True,5)
        self.assertEqual(row['source']['reason'],'restart')
        p.journal_evidence(final,prior,initial['operations'][0],row,public(current))
        state=dict(epoch=14,phase='online',ready=True,retry=0,world=copy.deepcopy(current['world']),token='SECRET')
        state['world']['entities']={'other':'FOREIGN_PLAYER'}
        self.assertNotIn('FOREIGN_PLAYER',json.dumps(p.reward.public_snapshot(state)))
        self.assertNotIn('SECRET',json.dumps(p.reward.public_snapshot(state)))

    def test_passive_allowlist_budget_and_packets(self):
        identity={'epoch':14,'selection_id':2}
        for path in (p.reward.REWARD,'/api/npc/open','/api/npc/close','/api/npc/select','/api/move','/api/pet/revive'):
            for method in ('GET','POST'):
                self.assertFalse(p.reentry.permitted_request(method,p.ORIGIN+path,{path},'observe',True,{},identity))
        for url in ('https://127.0.0.1:18800/api/state',p.ORIGIN+'/api/state?x',p.ORIGIN+'/api/state#x','http://other/api/state'):
            self.assertFalse(p.reentry.permitted_request('GET',url,{'/'},'observe',True))
        budget=p.reentry.Once();budget.claim('/api/logout')
        with self.assertRaises(Exception):budget.claim('/api/characters/cancel')
        for op in (166,0x9f,0x8d,0x48,0x98,0x84,0x70):
            with self.subTest(op=op),self.assertRaises(Exception):
                p.reentry.audit_packets({'packet_counts':{f'zone:send:{op}':1}},selected=True,complete=False)


class DriverTests(unittest.TestCase):
    def run_driver(self,mode='normal',historical=False,destination='missing',mismatch=False):
        initial,final,current_snapshot=evidence(destination,historical,mismatch)
        prior=p.prior_evidence(prior_report(initial),ID)
        identity=dict(entry_vectors.IDENTITY,epoch=14)
        def off():return entry_vectors.offline(13,['login','manager','zone'])
        def wait_state():
            value=entry_vectors.waiting();value['epoch']=14;value['character_selection']['epoch']=14
            if mode=='changed_old_row':value['character_selection']['characters'][0]['status_time']+=1
            return value
        def on():
            value=entry_vectors.online();value['epoch']=14;value['world']=copy.deepcopy(current_snapshot['world'])
            value['starter_reward']=dict(storage_fault=False,operations=[receipt(final,online_revision=5)])
            if mode=='missing_receipt':value['starter_reward']['operations']=[]
            if mode=='lost_owner':value['epoch']=999
            if mode=='not_ready_once':value.update(ready=False,phase='loading')
            if mode=='missing_barrier_once':value['world']['pets_snapshot_complete']=False
            return value
        current=on() if mode=='existing_session' else off()
        current['starter_reward']=dict(storage_fault=False,operations=[])
        if mode=='cross_zone_prior_close':
            current['transport']['last_close']=dict(epoch=11,complete=True,roles=['login','manager','zone','zone'])
        if mode=='incomplete_close':current['transport']['last_close']['complete']=False
        if mode=='unsent':
            initial['tombstone']=None
            initial['operations'][0].update(delivery=dict(state='prepared',reason=None),
                source=dict(state='unobserved',reason=None,write_sequence=None,last_sequence=None,events=[]))
        paths=[];events=[];callbacks={};reads=[];screens=[]
        class Reply(io.BytesIO):
            status=200
            def __init__(self,url,body=None):super().__init__(json.dumps(body or {}).encode());self.url=url
            def geturl(self):return self.url
        class HTTP:
            def open(self,req,timeout):
                nonlocal current
                if isinstance(req,str):
                    if req==p.ORIGIN+'/api/state':events.append('state');return Reply(req,current)
                    if req==p.ORIGIN+'/api/config':
                        if mode=='owner_changes_after_token':current['epoch']=999
                        return Reply(req,{'token':'MEMORY_ONLY_TOKEN'})
                    raise AssertionError('Unexpected HTTP read')
                self_token=req.get_header('X-bridge-token')
                if self_token!='MEMORY_ONLY_TOKEN':raise PermissionError('Missing authentication')
                paths.append(p.urlsplit(req.full_url).path);events.append('cleanup')
                current=entry_vectors.offline(15,['login','manager'] if mode in ('lobby_failure','changed_old_row') else ['login','manager','zone'])
                return Reply(req.full_url)
        def dispatch(path,body):
            nonlocal current
            def forwarded():
                nonlocal current
                key='close' if path=='/api/logout' else path
                self.assertIn(key,run.budget.used)
                paths.append(path)
                if path=='/api/login':current=wait_state()
                elif path=='/api/characters/select':current=on()
                else:
                    retained_counts=copy.deepcopy(current['packet_counts'])
                    current=entry_vectors.offline(15,['login','manager','zone'])
                    current['packet_counts']=retained_counts
                    events.append('normal_close')
                callbacks['response'](Reply(p.ORIGIN+path))
            callbacks['route'](SimpleNamespace(request=SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=body),
                continue_=forwarded,abort=lambda:events.append('abort')))
        class Locator:
            def __init__(self,name):self.name=name
            def click(self):
                if self.name=='#character-login':dispatch('/api/login',{'select_character':True})
                elif self.name=='confirm':dispatch('/api/characters/select',dict(identity,slot=1,name='1707120701'))
                elif self.name=='#live-disconnect':dispatch('/api/logout',{})
                else:raise AssertionError('Unapproved UI click')
            def check(self):events.append('manual_slot1')
            def screenshot(self,path):
                screens.append(self.name)
                if mode in ('screenshot_failure','owner_changes_after_token'):raise RuntimeError('SECRET_EXCEPTION_TEXT')
                Path(path).write_bytes(b'synthetic crop, not real image evidence')
        test=self
        class Page:
            def set_default_timeout(self,_):pass
            def on(self,name,callback):callbacks[name]=callback
            def goto(self,url):
                callbacks['route'](SimpleNamespace(request=SimpleNamespace(method='GET',url=p.ORIGIN+'/api/events'),continue_=lambda:None,abort=lambda:None))
                callbacks['response'](Reply(p.ORIGIN+'/api/events'))
            def wait_for_function(self,script,arg=None):
                if 'characterSelectionUI.visible' in script and mode=='lobby_failure':raise RuntimeError('PRIVATE')
                if 'starterRewardUI.state.operations.find' in script:
                    test.assertEqual(arg['epoch'],14)
                    test.assertEqual(arg['map'],current_snapshot['world']['map'])
                    test.assertIn('worldPreview.live.epoch===v.epoch',script)
                    test.assertIn('gameplay.world?.map===v.map',script)
                    test.assertEqual(arg['receipt']['postcondition']['reentry']['epoch'],12 if historical else 14)
            def locator(self,name):return Locator(name)
            def evaluate_handle(self,script):return SimpleNamespace(as_element=lambda:Locator('confirm'))
            def expect_response(self,predicate):return contextlib.nullcontext(SimpleNamespace(value=SimpleNamespace(status=200)))
            def wait_for_timeout(self,_):
                if mode not in ('not_ready_once','missing_barrier_once'):raise AssertionError('Unexpected polling')
                events.append('await_complete_current_entry')
                current.update(ready=True,phase='online')
                current['world']['pets_snapshot_complete']=True
        class Context:
            def route(self,pattern,callback):callbacks['route']=callback
            def route_web_socket(self,*args):pass
            def new_page(self):return Page()
        class Browser:
            version='MOCK ONLY'
            def new_context(self,**kwargs):events.append('browser');return Context()
            def close(self):pass
        runtime=SimpleNamespace(chromium=SimpleNamespace(launch=lambda **kw:Browser()),stop=lambda:None)
        playwright=ModuleType('playwright.sync_api')
        playwright.sync_playwright=lambda:SimpleNamespace(start=lambda:runtime)
        def read_regular(path,limit):
            self.assertEqual(path,p.JOURNAL)
            self.assertTrue(events and events[0]=='state')
            reads.append('journal')
            if len(reads)==1:
                self.assertEqual(paths,[])
                return json.dumps(initial).encode()
            self.assertEqual(paths,['/api/login','/api/characters/select','/api/logout'])
            self.assertIn('normal_close',events)
            return json.dumps(final).encode()
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp).resolve()
            with patch.object(p.helper,'static_paths',return_value={'/'}),patch('urllib.request.build_opener',return_value=HTTP()),\
                 patch.object(p,'unchanged'),patch.object(p.creation,'read_regular',side_effect=read_regular),\
                 patch.object(p.reward,'main',side_effect=AssertionError('Never call T248 main')),\
                 patch.object(StarterRewardJournal,'__init__',side_effect=AssertionError('Never construct store')),\
                 patch.dict('sys.modules',{'playwright.sync_api':playwright}),contextlib.redirect_stdout(io.StringIO()):
                run=p.Run(out,{},'synthetic',entry_vectors.OLD_HASH,13,prior,'a'*64,
                    close_epoch=11 if mode=='cross_zone_prior_close' else 12,
                    zone_connections=2 if mode=='cross_zone_prior_close' else 1)
                code=run.execute()
                report=json.loads((out/'report.json').read_text())
        self.assertNotIn('MEMORY_ONLY_TOKEN',json.dumps(report));self.assertNotIn('SECRET_EXCEPTION_TEXT',json.dumps(report))
        self.assertTrue(all(name=='#starter-reward-panel' for name in screens))
        return code,report,paths,events,reads

    def test_normal_three_posts_missing_destination_and_no_prior_receipt(self):
        code,report,paths,events,reads=self.run_driver()
        self.assertEqual(code,0,report)
        self.assertEqual(paths,['/api/login','/api/characters/select','/api/logout'])
        self.assertEqual(len(reads),2)
        self.assertIn('manual_slot1',events)
        self.assertEqual(report['status'],'observed')
        self.assertIsNone(report['journal_evidence']['postcondition']['destination_entry'])
        self.assertTrue(report['ended_offline'])

    def test_cross_zone_prior_close_only_observes_and_preserves_actual_metadata(self):
        code,report,paths,events,reads=self.run_driver('cross_zone_prior_close')
        self.assertEqual(code,0,report)
        self.assertEqual(paths,['/api/login','/api/characters/select','/api/logout'])
        self.assertEqual(report['prior_close_attestation'],dict(offline_epoch=13,connection_epoch=11,
            zone_connections=2,close=dict(epoch=11,complete=True,roles=['login','manager','zone','zone'])))
        initial,final,_=evidence()
        self.assertEqual(report['prior_journal_evidence'],initial['operations'][0])
        for key,data in (('prior_journal_metadata',initial),('final_journal_metadata',final)):
            self.assertEqual(report[key],{k:v for k,v in data.items() if k!='operations'})
        self.assertEqual(len(reads),2)

    def test_stored_post_does_not_skip_current_ready_or_full_barriers(self):
        for mode in ('not_ready_once','missing_barrier_once'):
            code,report,paths,events,reads=self.run_driver(mode,historical=True)
            self.assertEqual(code,0,report)
            self.assertEqual(events.count('await_complete_current_entry'),1)
            self.assertTrue(report['current_public']['pets_snapshot_complete'])
            self.assertEqual(len(report['screenshots']),1)

    def test_historical_mismatch_and_new_mismatch_are_successful_observations_only(self):
        for historical in (False,True):
            code,report,_,_,_=self.run_driver(historical=historical,destination='mismatch',mismatch=True)
            self.assertEqual(code,0,report)
            self.assertEqual(report['status'],'observed')
            self.assertEqual(report['journal_evidence']['postcondition']['destination_entry']['state'],'mismatch')
            self.assertEqual(report['current_public_matches_stored_snapshot'],not historical)
            self.assertEqual(report['current_public_comparison']['kind'],'historical_public_comparison' if historical else 'new_reentry')

    def test_existing_session_and_incomplete_close_never_read_journal_or_open_browser(self):
        for mode in ('existing_session','incomplete_close'):
            code,report,paths,events,reads=self.run_driver(mode)
            self.assertEqual(code,1)
            self.assertEqual(paths,[]);self.assertEqual(reads,[]);self.assertNotIn('browser',events)

    def test_prepared_record_never_logs_in(self):
        code,report,paths,events,reads=self.run_driver('unsent')
        self.assertEqual(code,1);self.assertEqual(paths,[]);self.assertEqual(len(reads),1)
        self.assertNotIn('browser',events)

    def test_screenshot_failure_uses_one_authenticated_logout_no_second_journal_read(self):
        code,report,paths,events,reads=self.run_driver('screenshot_failure')
        self.assertEqual(code,1);self.assertTrue(report['ended_offline'])
        self.assertEqual(paths,['/api/login','/api/characters/select','/api/logout'])
        self.assertEqual(len(reads),1);self.assertIn('cleanup',events)
        self.assertNotIn('journal_evidence',report)

    def test_lobby_failure_uses_guarded_cancel_and_no_select(self):
        code,report,paths,events,reads=self.run_driver('lobby_failure')
        self.assertEqual(code,1);self.assertTrue(report['ended_offline'])
        self.assertEqual(paths,['/api/login','/api/characters/cancel'])
        self.assertEqual(len(reads),1)

    def test_changed_old_full_public_row_prevents_select(self):
        code,report,paths,events,reads=self.run_driver('changed_old_row')
        self.assertEqual(code,1);self.assertTrue(report['ended_offline'])
        self.assertEqual(paths,['/api/login','/api/characters/cancel'])
        self.assertNotIn('manual_slot1',events)

    def test_lost_owner_and_owner_change_after_token_never_close_replacement(self):
        for mode in ('lost_owner','owner_changes_after_token'):
            code,report,paths,events,reads=self.run_driver(mode)
            self.assertEqual(code,1);self.assertTrue(report['root_action_required'])
            self.assertEqual(paths,['/api/login','/api/characters/select'])
            self.assertEqual(len(reads),1)

    def test_missing_current_receipt_logs_out_without_game_action(self):
        code,report,paths,events,reads=self.run_driver('missing_receipt')
        self.assertEqual(code,1);self.assertTrue(report['ended_offline'])
        self.assertEqual(paths,['/api/login','/api/characters/select','/api/logout'])
        self.assertEqual(len(reads),1)


if __name__=='__main__':unittest.main()
