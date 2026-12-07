"""T384 offline contracts. Synthetic transport is blocked from all real IO."""
import _paths
import contextlib
import hashlib
import importlib.util
import io
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import test_shop_sale_live_driver as sf

spec = importlib.util.spec_from_file_location('t384_test',Path(__file__).resolve().parents[2]/'tools/check_shop_sale_reentry.py')
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
PRIOR_RAW = (p.ROOT/p.PRIOR).read_bytes()
PRIOR = p.pinned_prior(PRIOR_RAW)


def online():
    state = sf.online(); public = p.copy(PRIOR['after_public']); public['epoch'] = 47
    public['player']['entity_id'] += 1
    for generation,row in enumerate(public['pets'].values(),1): row['generation'] = generation
    state['epoch'] = 47
    state['world'].update({k:v for k,v in public.items() if k != 'epoch'})
    state.update(shop_sale_operation=dict(PRIOR['confirmation']['receipt'],prior_session=True),
                 shop_sale_operations=[],shop_sale_session=dict(pending=None,offer=None,uncertain=False))
    return state


def closed():
    state = p.copy(PRIOR['last_terminal_state']); state['epoch'] = 48
    state['transport']['last_close']['epoch'] = 47
    state['packet_counts'] = p.copy(online()['packet_counts'])
    return state


class FakeOpener(sf.rf.FakeOpener):
    def __init__(self):
        super().__init__(); self.state = online()

    def open(self,request,timeout):
        if isinstance(request,str): return super().open(request,timeout)
        path = p.urlsplit(request.full_url).path
        self.posts.append(path)
        if self.fail_post: raise OSError('synthetic secret never recorded')
        assert path == '/api/logout'
        self.state = closed()
        return sf.rf.mf.sf.fixtures.Reply(request.full_url,{})


class DriverTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack(); self.addCleanup(self.stack.close)
        for name in ('socket.socket','socket.create_connection','subprocess.Popen','urllib.request.urlopen'):
            self.stack.enter_context(patch(name,side_effect=AssertionError('real IO forbidden')))
        self.stack.enter_context(patch.object(p.creation,'read_regular',side_effect=AssertionError('runtime file forbidden')))
        self.stack.enter_context(patch.object(p.helper,'static_paths',return_value=p.REQUIRED_STATIC))
        self.stack.enter_context(patch.object(p.base.menu.urllib.request,'build_opener',return_value=Mock()))
        self.stack.enter_context(patch.object(p,'unchanged'))

    def fixture(self):
        run = p.Run(Path('/synthetic/var/t384-shop-sale-reentry-test'),{},'a'*40,'b'*64,46,45,1,'c'*40,{},
                    prior=PRIOR,owner_pid=123,owner_cwd=str(p.ROOT))
        run.save = Mock(); run.record = Mock(); run.epoch = 47; run.owned = True; run.stage = 'observe'
        run.budget.claim('/api/login'); run.budget.claim('/api/characters/select')
        run.identity = dict(epoch=47,selection_id=1); run.opener.opener = FakeOpener()
        run.capture_close(online())
        return run

    def test_pinned_actual_sale_and_closed_zone_identity(self):
        self.assertEqual(p.pinned_prior(PRIOR_RAW),PRIOR)
        self.assertEqual(PRIOR['after_public']['player']['gold'],275)
        self.assertEqual(PRIOR['last_terminal_state']['transport']['zone_connections'],0)
        for raw in (PRIOR_RAW+b' ',b'{}'):
            with self.assertRaises(AssertionError): p.pinned_prior(raw)
        run = self.fixture()
        _,close = run.offline_preflight(PRIOR['last_terminal_state'])
        self.assertEqual(close['roles'],['login','manager','zone'])
        for key,value in (('zone_connections',1),('last_close',None)):
            state = p.copy(PRIOR['last_terminal_state']); state['transport'][key] = value
            with self.assertRaises(AssertionError): run.offline_preflight(state)

    def test_functional_comparison_keeps_raw_and_gp275(self):
        current = p.sale.current_assets(online(),47); original = p.copy(current)
        parsed = p.parsed_assets(current)
        self.assertEqual(parsed['player']['gold'],275); self.assertEqual(len(parsed['inventory']['pocket']),11)
        self.assertTrue(p.compare_reentry(PRIOR['after_public'],current)['parsed_functional_assets_match'])
        self.assertEqual(current,original)
        raw = bytes.fromhex(current['pets']['1:0']['record_hex'])
        current['pets']['1:0'] = sf.replace_raw(current['pets']['1:0'],96,raw[96]^255)
        proof = p.compare_reentry(PRIOR['after_public'],current)
        self.assertTrue(proof['parsed_functional_assets_match'])
        self.assertEqual(proof['raw_comparison']['1:0']['changed_offsets'],[96])
        self.assertEqual(proof['same_entry_raw_exclusions'],[])
        self.assertNotEqual(proof['raw_comparison']['1:0']['before_sha256'],proof['raw_comparison']['1:0']['after_sha256'])

    def test_unrelated_functional_assets_not_hidden(self):
        for field in ('gold','slot3','item_count','item_duration','hp','cell','skills','pet_hp','pet_raw','duplicate'):
            current = p.sale.current_assets(online(),47)
            if field == 'gold': current['player']['gold'] = 276
            elif field == 'slot3': current['inventory']['pocket']['3'] = p.copy(PRIOR['before_public']['inventory']['pocket']['3'])
            elif field == 'item_count': current['inventory']['pocket']['2']['count'] -= 1
            elif field == 'item_duration': current['inventory']['pocket']['0']['duration'] -= 1
            elif field == 'hp': current['player']['hp'] -= 1
            elif field == 'cell': current['player']['cell'][0] += 1
            elif field == 'skills': current['skill_points'] += 1
            elif field == 'pet_hp': current['pets']['1:0']['hp'] -= 1
            elif field == 'pet_raw': current['pets']['1:0']['raw_hash'] = '0'*64
            else: current['pets']['1:0']['generation'] = current['pets']['1:2']['generation']
            with self.subTest(field=field):
                try: proof=p.compare_reentry(PRIOR['after_public'],current)
                except AssertionError: continue
                self.assertFalse(proof['parsed_functional_assets_match'])

    def test_inspection_preserves_actual_raw_drift_and_rejects_same_entry_drift(self):
        run = self.fixture(); run.inspect(online()); run.baseline = p.sale.current_assets(online(),47)
        state = online(); row = state['world']['pets']['1:0']; raw=bytes.fromhex(row['record_hex'])
        state['world']['pets']['1:0'] = sf.replace_raw(row,96,raw[96]^255)
        with self.assertRaises(AssertionError): run.inspect(state)
        self.assertEqual(run.report['last_public']['pets']['1:0'],state['world']['pets']['1:0'])
        self.assertEqual(run.report['comparison']['raw_comparison']['1:0']['changed_offsets'],[96])

    def test_historical_receipt_is_exact_and_not_current(self):
        p.historical_receipt(online(),PRIOR)
        for field in ('prior_session','receipt','history','offer','uncertain','epoch'):
            state=online()
            if field=='prior_session': state['shop_sale_operation'].pop('prior_session')
            elif field=='receipt': state['shop_sale_operation']['request_id']='wrong'
            elif field=='history': state['shop_sale_operations']=[state['shop_sale_operation']]
            elif field=='offer': state['shop_sale_session']['offer']={}
            elif field=='uncertain': state['shop_sale_session']['uncertain']=True
            else: state['epoch']=45
            with self.subTest(field=field),self.assertRaises(AssertionError):p.historical_receipt(state,PRIOR)

    def test_packets_forbid_any_action_or_incomplete_entry(self):
        p.audit_packets(online(),selected=True,complete=True)
        for key in ('zone:send:155','zone:send:158','zone:send:141','zone:send:140','zone:send:131',
                    'zone:send:195','zone:send:166','zone:receive:133','zone:receive:156','zone:receive:164'):
            state=online();state['packet_counts'][key]=1
            with self.subTest(key=key),self.assertRaises(AssertionError):p.audit_packets(state,selected=True,complete=True)
        state=online();state['packet_counts']['zone:receive:103']=5
        with self.assertRaises(AssertionError):p.audit_packets(state,selected=True,complete=True)

    def test_route_and_budget_only_three_posts_no_retry(self):
        for path in ('/api/characters/cancel',p.sale.OPEN,p.sale.SELL,'/api/resync','/api/move'):
            run=self.fixture()
            route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json={}))
            run.guard(route);route.abort.assert_called_once();route.continue_.assert_not_called()
            with self.assertRaises(AssertionError):run.budget.claim(path)
        budget=p.Budget()
        for path in p.POSTS:
            budget.claim(path)
            with self.assertRaises(AssertionError):budget.claim(path)

    def test_single_owned_logout_and_no_retry_after_uncertain_delivery(self):
        run=self.fixture();run.cleanup()
        self.assertEqual(run.opener.opener.posts,['/api/logout']);self.assertTrue(run.report['ended_offline'])
        run=self.fixture();run.opener.opener.fail_post=True
        with self.assertRaises(OSError):run.cleanup()
        with self.assertRaises(AssertionError):run.cleanup()
        self.assertEqual(run.opener.opener.posts,['/api/logout'])

    def test_cleanup_never_adopts_another_owner(self):
        for change in ('epoch','retry','map','name'):
            run=self.fixture();state=run.opener.opener.state
            if change in ('epoch','retry'):state[change]+=1
            elif change=='map':state['world']['map']='111'
            else:state['world']['player']['name']='other'
            with self.subTest(change=change),self.assertRaises(AssertionError):run.cleanup()
            self.assertEqual(run.opener.opener.posts,[])
        run=self.fixture();after=online();after['epoch']+=1;run.opener.opener.after_config=after
        with self.assertRaises(AssertionError):run.cleanup()
        self.assertEqual(run.opener.opener.posts,[])

    def test_failed_execution_remains_failed_and_retains_observation(self):
        run=self.fixture();run.normal=Mock(side_effect=TimeoutError('synthetic secret never recorded'))
        with patch.object(p,'pinned_prior',return_value=PRIOR),contextlib.redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(run.execute(),1)
        self.assertEqual(run.report['status'],'failed');self.assertTrue(run.report['ended_offline'])
        self.assertEqual(run.report['last_owned_observation']['public']['player']['gold'],275)
        self.assertEqual(run.opener.opener.posts,['/api/logout'])
        self.assertNotIn('synthetic secret',str(run.report)+stdout.getvalue())

    def test_lobby_cleanup_uses_logout_not_character_cancel(self):
        run=self.fixture();state=online()
        state.update(world=None,phase='selecting',ready=False,
                     character_selection=dict(epoch=47,selection_id=1,status='waiting'))
        state['transport']['zone_connections']=0
        run.opener.opener.state=state;run.close_observation=None
        # This fake reply models the normal no-Zone closure, never a real login.
        original=run.opener.opener.open
        def reply(request,timeout):
            result=original(request,timeout)
            if not isinstance(request,str):run.opener.opener.state['transport']['last_close']['roles']=['login','manager']
            return result
        run.opener.opener.open=reply
        run.cleanup()
        self.assertEqual(run.opener.opener.posts,['/api/logout'])
        self.assertEqual(run.report['closes'],[dict(epoch=47,complete=True,roles=['login','manager'])])

    def test_panel_observation_uses_only_normal_shop_and_bag_buttons(self):
        run=self.fixture();run.inspect(online());run.baseline=p.sale.current_assets(online(),47)
        view=dict(operation=None,previous=run.report['historical_sale_receipt'],
            flow=dict(pending=None,offer=None,uncertain=False),gold=275,inventory=run.baseline['inventory'],
            status='上次出售记录；此记录不确认当前操作。',confirm_disabled=True,source_disabled=True)
        bag=dict(gold='金币 275 GP',count='背包 11/80 · 槽位编号 0–79',empty3='背包槽 3 空',
            items=[dict(slot=r['slot'],item=r['item'],count=r['count']) for _,r in
                   sorted(run.baseline['inventory']['pocket'].items(),key=lambda kv:int(kv[0]))])
        run.page=Mock();run.page.evaluate.side_effect=[view,bag];run.shot=Mock()
        run.observe_panels()
        self.assertEqual([call.args[0] for call in run.page.locator.call_args_list],
            ['[data-panel-target="shop-panel"]','[data-panel-target="bag-panel"]'])
        self.assertEqual(run.page.locator.return_value.click.call_count,2)
        self.assertTrue(run.report['normal_shop_and_bag_ui_verified'])
        self.assertEqual(run.report['bag_view']['items'],bag['items'])
        for changed in (dict(view,operation=view['previous']),dict(view,source_disabled=False),
                        dict(view,gold=0),dict(view,flow=dict(pending=None,offer={},uncertain=False))):
            run.page.evaluate.side_effect=[changed,bag]
            with self.assertRaises(AssertionError):run.observe_panels()

    def test_success_report_requires_exact_assets_close_three_posts_and_source(self):
        current=p.sale.current_assets(online(),47)
        report=dict(tool='T384',status='observed',errors=[],synthetic_events=False,actual_game_server=True,
            observation_only=True,ended_offline=True,passive_reentry_matches=True,original_reward_unchanged=True,
            source_hashes_stable=True,assets_stable=True,normal_shop_and_bag_ui_verified=True,
            prior_report=p.PRIOR,prior_report_sha256=p.PRIOR_SHA,prior_after_public=PRIOR['after_public'],
            reentry_public=current,last_public=p.copy(current),comparison=p.compare_reentry(PRIOR['after_public'],current),
            last_terminal_state=closed(),closes=[dict(epoch=47,complete=True,roles=['login','manager','zone'])],
            requests=[dict(method='POST',path=path) for path in p.POSTS],
            historical_sale_receipt=dict(PRIOR['confirmation']['receipt'],prior_session=True),
            original_reward_operation_sha256=p.OPERATION_SHA,original_reward_operation_sha256_after=p.OPERATION_SHA,
            original_receipt_before=PRIOR['original_receipt_before'],original_receipt_last=PRIOR['original_receipt_before'],
            source_sha256_start={},source_sha256_end={},source_digest=p.digest({}),commit_start='a'*40,commit_end='a'*40)
        with patch.object(p,'pinned_prior',return_value=PRIOR):
            self.assertTrue(p.validate_report(report)['parsed_functional_assets_match'])
            for field in ('posts','assets','receipt','close','source','ui','cleanup'):
                bad=p.copy(report)
                if field=='posts':bad['requests'].insert(2,dict(method='POST',path=p.sale.OPEN))
                elif field=='assets':bad['last_public']['player']['gold']=0
                elif field=='receipt':bad['historical_sale_receipt']['prior_session']=False
                elif field=='close':bad['last_terminal_state']['transport']['last_close']['complete']=False
                elif field=='source':bad['commit_end']='b'*40
                elif field=='ui':bad['normal_shop_and_bag_ui_verified']=False
                else:bad['cleanup_error']={}
                with self.subTest(field=field),self.assertRaises(AssertionError):p.validate_report(bad)

    def test_cli_missing_duplicate_and_digest_only_are_offline(self):
        for argv in ([],['--exclusive-root-lease'],['--print-source-digest','--allow-passive-reentry'],
                     ['--expected-offline-epoch','46','--expected-offline-epoch','46']):
            with self.subTest(argv=argv),self.assertRaises(AssertionError):p.main(argv)
        with patch.object(p,'hashes',return_value={'synthetic':'x'}),contextlib.redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(p.main(['--print-source-digest']),0)
        self.assertEqual(stdout.getvalue().strip(),p.digest({'synthetic':'x'}))


if __name__=='__main__':unittest.main()
