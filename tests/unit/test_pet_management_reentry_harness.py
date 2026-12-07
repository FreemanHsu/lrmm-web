"""T369 offline synthetic tests; no real session/report is created."""
import _paths
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from owner_pet_session import _rows
from pet_view import PetView
import test_pet_management_live_harness as mf

SOURCE = Path(__file__).resolve().parents[1]/'browser/test_pet_management_reentry_live.py'
spec = importlib.util.spec_from_file_location('t369_test',SOURCE)
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
PRIOR_RAW = (p.ROOT/p.PRIOR).read_bytes()
PRIOR = p.pinned_prior(PRIOR_RAW)


def public():
    value = p.copy(PRIOR['after_public']); value['epoch'] = 43
    value['player']['entity_id'] += 1
    for generation,row in enumerate(value['pets'].values(),1): row['generation'] = generation
    return value


def online():
    state = mf.online()[0]
    state.update(epoch=43,retry=0)
    state['world'].update({k:v for k,v in public().items() if k != 'epoch'})
    state['world']['pet_operation'] = None
    state['starter_reward']['operations'] = [p.copy(PRIOR['original_receipt_before'])]
    return state


def closed():
    state = mf.sf.fixtures.closed(44,43)
    state['packet_counts'] = p.copy(online()['packet_counts'])
    return state


class FakeOpener:
    def __init__(self):
        self.state=online(); self.posts=[]; self.after_config=None; self.fail_post=False
        self.config={'token':'synthetic-token'}

    def open(self,request,timeout):
        if isinstance(request,str):
            if request == p.ORIGIN+'/api/state':
                return mf.sf.fixtures.Reply(request,self.state)
            assert request == p.ORIGIN+'/api/config'
            if self.after_config is not None:self.state=self.after_config
            return mf.sf.fixtures.Reply(request,self.config)
        path=p.urlsplit(request.full_url).path
        self.posts.append(path)
        if self.fail_post:raise OSError('synthetic token must not leak')
        assert path == '/api/logout'
        self.state=closed()
        return mf.sf.fixtures.Reply(request.full_url,{})


def observed_report():
    current = public()
    return dict(tool='T369',status='observed',errors=[],synthetic_events=False,actual_game_server=True,
        observation_only=True,ended_offline=True,passive_reentry_matches=True,original_reward_unchanged=True,
        source_hashes_stable=True,assets_stable=True,prior_report=p.PRIOR,prior_report_sha256=p.PRIOR_SHA,
        prior_after_public=p.copy(PRIOR['after_public']),reentry_public=current,last_public=p.copy(current),
        comparison=p.compare_reentry(PRIOR['after_public'],current),last_terminal_state=closed(),
        closes=[dict(epoch=43,complete=True,roles=['login','manager','zone'])],
        requests=[dict(method='POST',path=path) for path in ('/api/login','/api/characters/select','/api/logout')],
        original_reward_operation_sha256=p.OPERATION_SHA,original_reward_operation_sha256_after=p.OPERATION_SHA,
        original_receipt_before=p.copy(PRIOR['original_receipt_before']),original_receipt_last=p.copy(PRIOR['original_receipt_before']),
        source_sha256_start={},source_sha256_end={},source_digest=p.digest({}),commit_start='a'*40,commit_end='a'*40)


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack(); self.addCleanup(self.stack.close)
        for name in ('socket.socket','socket.create_connection','subprocess.Popen','urllib.request.urlopen'):
            self.stack.enter_context(patch(name,side_effect=AssertionError('real IO forbidden')))
        self.stack.enter_context(patch.object(p.creation,'read_regular',side_effect=AssertionError('runtime file forbidden')))
        self.stack.enter_context(patch.object(p.helper,'static_paths',return_value=p.REQUIRED_STATIC))
        self.stack.enter_context(patch.object(p.base.menu.urllib.request,'build_opener',return_value=Mock()))
        self.stack.enter_context(patch.object(p,'unchanged'))

    def fixture(self):
        run = p.Run(Path('/synthetic/var/t369-pet-management-reentry-test'),{},'a'*40,'b'*64,42,41,1,'c'*40,{},prior=PRIOR)
        run.save = Mock(); run.record = Mock()
        opener = FakeOpener()
        run.opener.opener = opener
        run.epoch = 43; run.owned = True; run.stage = 'observe'
        run.budget.claim('/api/login'); run.budget.claim('/api/characters/select')
        run.identity = dict(epoch=43,selection_id=1)
        run.capture_close(opener.state)
        return run

    def test_pinned_actual_prior_is_packet_not_conversion(self):
        self.assertEqual(p.pinned_prior(PRIOR_RAW),PRIOR)
        row = PRIOR['after_public']['pets']['1:0']
        self.assertEqual((row['provenance'],row['projection_revision'],row['generation']),('packet',0,9))
        self.assertEqual(len(p.management.packet_row(row)),120)
        for raw in (PRIOR_RAW+b' ',b'{}'):
            with self.assertRaises(Exception):p.pinned_prior(raw)

    def test_exact_reentry_allows_only_session_fields_without_mutation(self):
        current = public(); old = p.copy(PRIOR['after_public']); before = p.copy(current)
        proof = p.compare_reentry(old,current)
        self.assertTrue(proof['matches']); self.assertEqual(proof['raw_byte_exclusions'],[])
        self.assertEqual(current,before); self.assertEqual(old,PRIOR['after_public'])
        for change in ('same_epoch','generation_bool','duplicate_generation','extra_pet','wrong_slot','derived'):
            altered=p.copy(current)
            if change=='same_epoch':altered['epoch']=41
            elif change=='generation_bool':altered['pets']['1:0']['generation']=True
            elif change=='duplicate_generation':altered['pets']['1:0']['generation']=altered['pets']['1:2']['generation']
            elif change=='extra_pet':altered['pets']['1:1']=p.copy(altered['pets']['1:0'])
            elif change=='wrong_slot':altered['pets']['1:0']['slot']=1
            else:
                altered['pets']['1:0']['provenance']='conversion'
                altered['pets']['1:0'].pop('record_hex')
            with self.subTest(change=change),self.assertRaises(Exception):p.compare_reentry(old,altered)

    def test_every_raw_byte_is_covered_even_reparsed_opaque_duration_changes(self):
        # New validly parsed/hash-consistent packets still fail when any byte
        # differs. Includes own time92..99, equipment and every non-target pet.
        for key in public()['pets']:
            for offset in range(120):
                current=public(); row=current['pets'][key]
                raw=bytearray.fromhex(row['record_hex']); raw[offset]^=1
                with self.subTest(key=key,offset=offset),self.assertRaises(Exception):
                    projected=PetView.from_packet(b'\x67'+raw).public()
                    current['pets'][key]=_rows({'row':dict(generation=row['generation'],projection=projected)})['row']
                    p.compare_reentry(PRIOR['after_public'],current)

    def test_other_complete_assets_and_barriers_are_not_normalized(self):
        for part in ('gold','cell','hp','inventory','equipment','skills','quests','barrier'):
            current=public()
            if part in ('gold','hp'):current['player'][part]+=1
            elif part=='cell':current['player']['cell'][0]+=1
            elif part=='inventory':current['inventory']['pocket']['2']['count']=8
            elif part=='equipment':current['inventory']['equipment']['0']={'item':1}
            elif part=='barrier':current['pets_snapshot_complete']=False
            else:current[part]=[{'unexpected':1}]
            with self.subTest(part=part),self.assertRaises(Exception):p.compare_reentry(PRIOR['after_public'],current)

    def test_passive_http_and_packet_budget_rejects_all_actions_and_reentry(self):
        identity=dict(epoch=43,selection_id=1)
        for path in ('/api/pets/summon','/api/pets/recall','/api/pets/revive/scroll','/api/move',
                     '/api/npc/starter-reward','/api/resync','/api/attack','/api/pets/move'):
            self.assertFalse(p.reentry.permitted_request('POST',p.ORIGIN+path,set(),'observe',True,{},identity))
        budget=p.reentry.Once(); budget.claim('/api/logout')
        for path in ('/api/logout','/api/characters/cancel'):
            with self.assertRaises(Exception):budget.claim(path)
        for opcode in (141,140,195,117,129,131,159):
            state=online();state['packet_counts'][f'zone:send:{opcode}']=1
            with self.assertRaises(Exception):p.audit_packets(state,selected=True,complete=True)
        p.audit_packets(online(),selected=True,complete=True)
        state=online();state['packet_counts']['zone:receive:103']=7
        with self.assertRaises(Exception):p.audit_packets(state,selected=True,complete=True)

    def test_inspect_preserves_changed_full_assets_before_failure(self):
        run=self.fixture();state=online();state['world']['inventory']['pocket']['2']['count']=8
        with self.assertRaises(Exception):run.inspect(state)
        self.assertEqual(run.report['last_public']['inventory']['pocket']['2']['count'],8)
        self.assertEqual(run.report['last_owned_observation']['public']['inventory']['pocket']['2']['count'],8)
        self.assertTrue(run.save.called);self.assertNotIn('comparison',run.report)
        self.assertEqual(run.opener.opener.posts,[])

    def test_same_entry_generation_change_is_not_ignored(self):
        run=self.fixture();run.inspect(online());run.baseline=public();state=online()
        state['world']['pets']['1:0']['generation']=99
        with self.assertRaises(Exception):run.inspect(state)

    def test_cleanup_rechecks_owner_after_config_and_never_adopts_retry(self):
        for change in ('epoch','retry','name','type','map'):
            run=self.fixture();replacement=online()
            if change in ('epoch','retry'):replacement[change]+=1
            elif change=='map':replacement['world']['map']='111'
            else:replacement['world']['player'][change]='other' if change=='name' else 1
            run.opener.opener.after_config=replacement
            with self.subTest(change=change),self.assertRaises(Exception):run.cleanup()
            self.assertEqual(run.opener.opener.posts,[])

    def test_cleanup_full_config_large_than_64k_single_close_and_terminal_saved(self):
        run=self.fixture()
        run.opener.opener.config={'token':'synthetic-token','state':'x'*70000}
        run.cleanup()
        self.assertEqual(run.opener.opener.posts,['/api/logout'])
        self.assertTrue(run.report['ended_offline'])
        self.assertEqual(run.report['last_terminal_state']['epoch'],44)
        self.assertNotIn('token',json.dumps(run.report))
        self.assertEqual(run.budget.used,{'/api/login','/api/characters/select','close'})

    def test_uncertain_close_is_never_resent(self):
        run=self.fixture();run.opener.opener.fail_post=True
        with self.assertRaises(Exception):run.cleanup()
        with self.assertRaises(Exception):run.cleanup()
        self.assertEqual(run.opener.opener.posts,['/api/logout'])
        self.assertIn('last_owned_observation',run.report)

    def test_failure_remains_failed_after_successful_cleanup(self):
        run=self.fixture();run.normal=Mock(side_effect=AssertionError('different assets'))
        with patch.object(p,'pinned_prior',return_value=PRIOR),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(run.execute(),1)
        self.assertEqual(run.report['status'],'failed');self.assertTrue(run.report['ended_offline'])
        self.assertEqual(run.report['failed_stage'],'observe')

    def test_pure_report_validator_requires_exact_final_assets_close_and_reward(self):
        with patch.object(p,'pinned_prior',return_value=PRIOR):
            p.validate_report(observed_report())
            for key in ('status','receipt','prior','close','post','last','source'):
                report=observed_report()
                if key=='status':report['status']='failed'
                elif key=='receipt':report['original_receipt_last']['blocks_actions']=True
                elif key=='prior':report['prior_after_public']['inventory']['pocket']['2']['count']=8
                elif key=='close':report['last_terminal_state']['retry']=1
                elif key=='post':report['requests'].append(dict(method='POST',path='/api/pets/recall'))
                elif key=='last':report['last_public']['player']['hp']=1
                else:report['source_sha256_end']={'changed':'1'}
                with self.subTest(key=key),self.assertRaises(Exception):p.validate_report(report)

    def test_help_digest_and_import_do_not_create_a_run(self):
        with patch.object(p,'Run') as run,patch.object(p,'hashes',return_value={}):
            with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as done:p.main(['--help'])
            self.assertEqual(done.exception.code,0)
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(p.main(['--print-source-digest']),0)
            for args in ([],['--print-source-digest','--exclusive-root-lease'],['--allow-passive-reentry','--allow-passive-reentry']):
                with self.assertRaises(Exception):p.main(args)
            run.assert_not_called()
            fresh=importlib.util.module_from_spec(spec);spec.loader.exec_module(fresh)

    def test_source_freeze_requires_new_tool_tests_docs_and_prior(self):
        names=set(p.OWN)|{p.PRIOR}
        with patch.object(p.management,'tool_tree_sources',return_value={name:'a' for name in names}):
            self.assertEqual(set(p.tool_tree_sources({},'a'*40)),names)
        with patch.object(p.management,'tool_tree_sources',return_value={}),self.assertRaises(Exception):p.tool_tree_sources({},'a'*40)

    def test_normal_ui_only_login_select_passive_panel_and_logout(self):
        run=self.fixture();run.owned=False;run.epoch=None;run.stage='preflight'
        run.budget=p.reentry.Once();run.close_observation=None
        run.opener.opener.state=mf.sf.fixtures.closed(42,41)
        run.journal=Mock(return_value=({'synthetic':'operation'},'a'*64))
        identity=dict(epoch=43,selection_id=1)
        clicks=[]
        class Element:
            def __init__(self,selector):self.selector=selector
            def check(self):clicks.append(('check',self.selector))
            def get_by_role(self,*args,**kwargs):return self
            def screenshot(self,**kwargs):clicks.append(('screenshot',self.selector))
            def click(self):
                clicks.append(('click',self.selector))
                if self.selector=='[data-panel-target="pets-panel"]':return
                path={'#character-login':'/api/login','#character-selection':'/api/characters/select',
                      '#live-disconnect':'/api/logout'}[self.selector]
                body={'/api/login':{'select_character':True},'/api/characters/select':dict(identity,slot=1,name='1707120701'),'/api/logout':{}}[path]
                route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=body))
                run.guard(route);route.continue_.assert_called_once()
                if path=='/api/login':
                    state=online();state.update(phase='selecting',ready=False,world=None,latest=[],
                        character_selection=dict(identity,status='waiting'),starter_reward=mf.sf.fixtures.reward_summary(False,selecting=True))
                    state['transport']={'zone_connections':0}
                    state['packet_counts']={k:v for k,v in state['packet_counts'].items() if not k.startswith('zone:') and not k.endswith(':6')}
                elif path=='/api/characters/select':state=online()
                else:state=closed()
                run.opener.opener.state=state
        page=Mock();page.locator.side_effect=Element
        response=Mock();response.__enter__=Mock(return_value=SimpleNamespace(value=SimpleNamespace(status=200)))
        response.__exit__=Mock(return_value=False);page.expect_response.return_value=response
        context=Mock();context.new_page.return_value=page
        browser=Mock(version='synthetic');browser.new_context.return_value=context
        playwright=Mock();playwright.chromium.launch.return_value=browser
        starter=Mock();starter.start.return_value=playwright
        module=SimpleNamespace(sync_playwright=lambda:starter)
        run.report['assets']={key:'synthetic' for key in p.REQUIRED_STATIC}
        run.report['responses']=[dict(path='/api/events',status=200)]
        with patch.dict('sys.modules',{'playwright.sync_api':module}),patch.object(p.reentry,'lobby',return_value=identity),patch.object(Path,'read_bytes',return_value=b'synthetic-image'):
            run.normal()
        self.assertEqual([r['path'] for r in run.report['requests'] if r['method']=='POST'],
                         ['/api/login','/api/characters/select','/api/logout'])
        self.assertEqual(run.report['status'],'observed');self.assertTrue(run.report['ended_offline'])
        self.assertEqual(run.report['reentry_public'],public())
        self.assertEqual([item for action,item in clicks if action=='click'],
            ['#character-login','#character-selection','[data-panel-target="pets-panel"]','#live-disconnect'])
        page.reload.assert_not_called();page.wait_for_timeout.assert_not_called()


if __name__ == '__main__':unittest.main()
