"""T379 offline driver contract tests; synthetic IO never reaches a live service."""
import _paths
import contextlib
import importlib.util
import io
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from owner_pet_session import _rows
from pet_view import PetView
import test_pet_management_reentry_harness as rf

SOURCE = Path(__file__).resolve().parents[2]/'tools/check_shop_sale_live.py'
spec = importlib.util.spec_from_file_location('t379_test', SOURCE)
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
PRIOR = rf.PRIOR
NPC = dict(key='5:7', id=7, resource=90, cell=[100,104])
SERVICE = dict(request_id='synthetic-open', npc=7, resource=90, revision=1, mode=1, sell_type=2, sell_ratio=50,
               quotes=[p.copy(p.QUOTE)])


def online():
    state = rf.online()
    state['world']['entities'] = {'5:7':dict(NPC, kind=5)}
    state.update(shop_sale_session=dict(pending=None, offer=None, uncertain=False),
                 shop_sale_operation=None, shop_sale_operations=[])
    return state


def opened():
    state = online()
    state['shop_sale_session']['offer'] = p.copy(SERVICE)
    state['packet_counts'].update({'zone:send:155':1, 'zone:receive:156':1})
    return state


def sale_body():
    return dict(epoch=43, request_id='synthetic-sale', npc_key='5:7', expected_resource=90,
                service_request_id=SERVICE['request_id'], revision=1, item_slot=3,
                expected_item=p.copy(PRIOR['after_public']['inventory']['pocket']['3']), expected_gold=0,
                expected_quote=p.copy(p.QUOTE))


def confirmed():
    state = opened(); body = sale_body()
    del state['world']['inventory']['pocket']['3']; state['world']['player']['gold'] = 275
    state['packet_counts']['zone:send:158'] = 1
    state['packet_counts']['zone:receive:133'] = 1
    state['packet_counts']['zone:receive:190'] = state['packet_counts'].get('zone:receive:190', 0)+1
    op = dict(kind='shop_sell_one', request_id=body['request_id'], epoch=43, item_slot=3,
        item=5904, quantity=1, item_count_before=1, offer={k:SERVICE[k] for k in ('npc','mode','sell_type','sell_ratio')},
        base_price=550, revenue=275, gold_before=0, expected_gold_after=275, status='confirmed',
        inventory_observed=True, gold_received=True, npc_key='5:7', npc_resource=90,
        service_request_id='synthetic-open', service_revision=1)
    state.update(shop_sale_operation=op, shop_sale_operations=[p.copy(op)])
    return state


def replace_raw(row, offset, value):
    raw = bytearray.fromhex(row['record_hex']); raw[offset] = value
    return _rows({'row':dict(generation=row['generation'], projection=PetView.from_packet(b'\x67'+raw).public())})['row']


class FakeOpener(rf.FakeOpener):
    def __init__(self):
        super().__init__(); self.state = online()


class DriverTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack(); self.addCleanup(self.stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'subprocess.Popen', 'urllib.request.urlopen'):
            self.stack.enter_context(patch(name, side_effect=AssertionError('real IO forbidden')))
        self.stack.enter_context(patch.object(p.creation, 'read_regular', side_effect=AssertionError('runtime file forbidden')))
        self.stack.enter_context(patch.object(p.helper, 'static_paths', return_value=p.REQUIRED_STATIC))
        self.stack.enter_context(patch.object(p.base.menu.urllib.request, 'build_opener', return_value=Mock()))
        self.stack.enter_context(patch.object(p, 'unchanged'))

    def run_fixture(self):
        run = p.Run(Path('/synthetic/var/t379-shop-sale-test'), {}, 'a'*40, 'b'*64, 42, 41, 1, 'c'*40, {},
                    prior=PRIOR, owner_pid=123, owner_cwd=str(p.ROOT))
        run.save = Mock(); run.record = Mock()
        run.epoch = 43; run.owned = True; run.stage = 'open'
        run.budget.claim('/api/login'); run.budget.claim('/api/characters/select')
        run.identity = dict(epoch=43, selection_id=1)
        run.npc = p.copy(NPC)
        run.baseline = p.current_assets(online(),43)
        run.opener.opener = FakeOpener()
        run.capture_close(online())
        return run

    def test_historical_functional_compare_preserves_original_raw(self):
        before = p.copy(PRIOR['after_public']); after = p.current_assets(online(),43)
        row = after['pets']['1:0']; oldbyte = bytes.fromhex(row['record_hex'])[96]
        after['pets']['1:0'] = replace_raw(row,96,oldbyte ^ 255)
        frozen = p.copy(after)
        proof = p.compare_history(before,after)
        self.assertTrue(proof['parsed_functional_assets_match'])
        self.assertEqual(proof['raw_comparison']['1:0']['changed_offsets'],[96])
        self.assertFalse(proof['historical_raw_equality_required'])
        self.assertEqual(proof['same_entry_raw_exclusions'],[])
        self.assertEqual(after,frozen); self.assertEqual(before,PRIOR['after_public'])
        p.compare_assets(after,p.copy(after))
        reverted = p.copy(after); reverted['pets']['1:0'] = row
        with self.assertRaises(AssertionError):p.compare_assets(after,reverted)

    def test_historical_changed_functional_assets_and_raw_self_inconsistency_rejected(self):
        for mode in ('stats','items','gold','cell','hash','generation','duplicate'):
            after = p.current_assets(online(),43)
            if mode == 'stats': after['pets']['1:0']['hp'] -= 1
            elif mode == 'items': after['inventory']['pocket']['2']['count'] -= 1
            elif mode == 'gold': after['player']['gold'] = 1
            elif mode == 'cell': after['player']['cell'][0] += 1
            elif mode == 'hash': after['pets']['1:0']['raw_hash'] = '0'*64
            elif mode == 'generation': after['pets']['1:0']['generation'] = True
            else: after['pets']['1:0']['generation'] = after['pets']['1:2']['generation']
            with self.subTest(mode=mode), self.assertRaises(AssertionError):p.compare_history(PRIOR['after_public'],after)

    def test_same_entry_partial_and_final_assets_are_exact(self):
        before = p.current_assets(online(),43); after = p.current_assets(confirmed(),43)
        p.compare_assets(before,after,submitted=True,confirmed=True)
        partial = p.copy(after); partial['player']['gold'] = 0
        p.compare_assets(before,partial,submitted=True)
        with self.assertRaises(AssertionError):p.compare_assets(before,partial,submitted=True,confirmed=True)
        reverse = p.copy(before); reverse['player']['gold'] = 275
        with self.assertRaises(AssertionError):p.compare_assets(before,reverse,submitted=True)
        for mode in ('petraw','extra_item','equipment','skills','epoch','gold'):
            bad = p.copy(after)
            if mode == 'petraw': bad['pets']['1:0'] = replace_raw(bad['pets']['1:0'],96,255)
            elif mode == 'extra_item': bad['inventory']['pocket']['4']['item'] = 5906
            elif mode == 'equipment': bad['inventory']['equipment']['1'] = bad['inventory']['pocket']['4']
            elif mode == 'skills': bad['skills'] = ['unexpected']
            elif mode == 'epoch': bad['epoch'] += 1
            else: bad['player']['gold'] = 276
            with self.subTest(mode=mode), self.assertRaises(AssertionError):p.compare_assets(before,bad,submitted=True,confirmed=True)

    def test_exact_current_offer_and_intent(self):
        self.assertEqual(p.target(online()),NPC)
        self.assertEqual(p.offer(opened(),NPC,'synthetic-open'),SERVICE)
        baseline = p.current_assets(online(),43)
        body = sale_body(); self.assertEqual(p.intent(p.SELL,body,43,NPC,baseline,SERVICE),body)
        for key,value in (('epoch',True),('item_slot',4),('expected_gold',1),('revision',2),('service_request_id','other'),
                          ('expected_resource',91),('npc_key','5:8'),('expected_quote',dict(p.QUOTE,revenue=276)),
                          ('expected_item',dict(body['expected_item'],count=2)),('request_id','synthetic-open')):
            bad = dict(body); bad[key] = value
            with self.subTest(key=key), self.assertRaises(AssertionError):p.intent(p.SELL,bad,43,NPC,baseline,SERVICE)
        for key,value in (('mode',0),('sell_ratio',51),('sell_type',1),('revision',True),('quotes',[])):
            state = opened(); state['shop_sale_session']['offer'][key] = value
            with self.subTest(key=key), self.assertRaises(AssertionError):p.offer(state,NPC,'synthetic-open')

    def test_normal_confirmation_requires_full_receipt_history_and_wire_counts(self):
        baseline = p.current_assets(online(),43); state = confirmed(); counts = p.selection.counters(opened())
        proof = p.confirmation(state,baseline,sale_body(),SERVICE,counts)
        self.assertEqual(proof['full_same_entry_pet_bytes'],720)
        self.assertFalse(proof['raw_wire_capture'])
        for mode in ('http_only','pending','unconfirmed','wrong_id','old_history','extra_history','no85','noBE','twice'):
            bad = p.copy(state)
            if mode == 'http_only': bad['shop_sale_operation'] = None
            elif mode in ('pending','unconfirmed'): bad['shop_sale_operation']['status'] = mode
            elif mode == 'wrong_id': bad['shop_sale_operation']['request_id'] = 'wrong'
            elif mode == 'old_history': bad['shop_sale_operation']['prior_session'] = True
            elif mode == 'extra_history': bad['shop_sale_operations'].append(p.copy(bad['shop_sale_operation']))
            elif mode == 'no85': bad['packet_counts']['zone:receive:133'] = 0
            elif mode == 'noBE': bad['packet_counts']['zone:receive:190'] -= 1
            else: bad['packet_counts']['zone:send:158'] = 2
            with self.subTest(mode=mode), self.assertRaises(AssertionError):p.confirmation(bad,baseline,sale_body(),SERVICE,counts)

    def test_allowlist_and_once_budget(self):
        args = dict(static=p.REQUIRED_STATIC,stage='sell',owned=True,body=sale_body(),
                    identity=dict(epoch=43,selection_id=1),npc=NPC,baseline=p.current_assets(online(),43),service=SERVICE)
        self.assertTrue(p.permitted('POST',p.ORIGIN+p.SELL,**args))
        for url in (p.ORIGIN+p.SELL+'?', p.ORIGIN+p.SELL+'#x', p.ORIGIN+'/api/move',
                    p.ORIGIN+'/api/shop/sell/close', p.ORIGIN+'/api/pets/summon', p.ORIGIN+'/api/npc/starter-reward',
                    p.ORIGIN+'/api/pets/revive/scroll', 'http://elsewhere'+p.SELL):
            self.assertFalse(p.permitted('POST',url,**args))
        for stage in ('preview','cancel_preview','refresh','cleanup'):
            self.assertFalse(p.permitted('POST',p.ORIGIN+p.SELL,**dict(args,stage=stage)))
        budget = p.Budget()
        for path in ('/api/login','/api/characters/select',p.OPEN,p.SELL,'/api/logout'):
            budget.claim(path)
            with self.assertRaises(AssertionError):budget.claim(path)
        with self.assertRaises(AssertionError):budget.claim('/api/characters/cancel')

    def test_gate_preserves_single_attempt_even_if_forwarding_throws(self):
        run = self.run_fixture()
        body = dict(epoch=43,request_id='synthetic-open',npc_key='5:7',expected_resource=90)
        route = Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+p.OPEN,post_data_json=body))
        route.continue_.side_effect = OSError('synthetic secret never recorded')
        run.guard(route)
        self.assertIn(p.OPEN,run.budget.used); route.abort.assert_called_once()
        self.assertEqual(len(run.report['requests']),1)
        self.assertNotIn('synthetic secret',str(run.report))
        run.guard(route)
        self.assertEqual(route.continue_.call_count,1)

    def test_cancel_and_unconfirmed_cannot_authorize_another_sale(self):
        run = self.run_fixture(); run.stage = 'sell'; run.service = p.copy(SERVICE)
        run.intents[p.OPEN] = dict(request_id='synthetic-open')
        run.budget.claim(p.OPEN); run.opener.opener.state = opened()
        route = Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+p.SELL,post_data_json=sale_body()))
        run.guard(route); route.continue_.assert_not_called()
        self.assertNotIn(p.SELL,run.budget.used)
        run.report['errors'] = []; run.report['cancel_zero_post'] = True
        run.guard(route); self.assertEqual(route.continue_.call_count,1)
        run.guard(route); self.assertEqual(route.continue_.call_count,1)
        self.assertIn(p.SELL,run.budget.used)

    def test_owned_cleanup_and_final_sale_evidence_preserved(self):
        run = self.run_fixture(); run.opener.opener.state = confirmed()
        run.cleanup()
        self.assertEqual(run.opener.opener.posts,['/api/logout'])
        self.assertTrue(run.report['ended_offline'])
        self.assertEqual(run.report['last_sale_observation']['shop_sale_operation']['status'],'confirmed')
        self.assertEqual(run.report['last_owned_observation']['public']['player']['gold'],275)
        with self.assertRaises(AssertionError):run.budget.claim('/api/logout')

    def test_replaced_owner_cleanup_never_posts(self):
        for change in ('epoch','retry','name','map'):
            run = self.run_fixture(); state = run.opener.opener.state
            if change in ('epoch','retry'): state[change] += 1
            elif change == 'name': state['world']['player']['name'] = 'another'
            else: state['world']['map'] = '111'
            with self.subTest(change=change), self.assertRaises(AssertionError):run.cleanup()
            self.assertEqual(run.opener.opener.posts,[])

    def test_refresh_ignores_remote_broadcasts_but_rejects_action_or_owner_replay(self):
        before = p.selection.counters(confirmed()); after = p.copy(before)
        after['zone:send:None'] = after.get('zone:send:None',0)+1
        after['zone:receive:117'] = after.get('zone:receive:117',0)+1
        p.refresh_counts(before,after)
        for key in ('zone:send:158','zone:send:155','zone:send:114','zone:receive:133','zone:receive:190','zone:receive:103'):
            bad = dict(after); bad[key] = bad.get(key,0)+1
            with self.subTest(key=key), self.assertRaises(AssertionError):p.refresh_counts(before,bad)

    def test_timeout_after_submit_retains_failure_and_does_not_resell(self):
        run = self.run_fixture(); run.stage = 'sell'; run.budget.claim(p.OPEN); run.budget.claim(p.SELL)
        run.opener.opener.state = confirmed()
        run.normal = Mock(side_effect=TimeoutError('synthetic secret must never leak'))
        with patch.object(p.history,'pinned_prior',return_value=PRIOR), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(run.execute(),1)
        self.assertEqual(run.report['status'],'failed'); self.assertEqual(run.report['failed_stage'],'sell')
        self.assertTrue(run.report['ended_offline']); self.assertEqual(run.opener.opener.posts,['/api/logout'])
        self.assertEqual(run.report['last_sale_observation']['shop_sale_operation']['status'],'confirmed')
        self.assertNotIn('synthetic secret',str(run.report)+out.getvalue())

    def test_cli_missing_or_duplicate_identity_refuses_before_io(self):
        for argv in ([], ['--exclusive-root-lease'], ['--print-source-digest','--fresh-start'],
                     ['--expected-offline-epoch','44','--expected-offline-epoch','44']):
            with self.subTest(argv=argv), self.assertRaises(AssertionError):p.main(argv)
        with patch.object(p,'hashes',return_value={'synthetic':'x'}), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(p.main(['--print-source-digest']),0)
        self.assertEqual(out.getvalue().strip(),p.digest({'synthetic':'x'}))


if __name__ == '__main__': unittest.main()
