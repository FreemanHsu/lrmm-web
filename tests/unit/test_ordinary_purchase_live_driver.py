"""Offline T552 protections; production records and archived actual state shapes."""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock
import uuid

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t552_driver', ROOT/'tests/browser/test_ordinary_purchase_live.py')
d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
sys.path.insert(0, str(ROOT/'gateway'))
from storage_state import StorageState
from storage_gold import StorageGoldTransfer
from storage_session import StorageSession
from shop_purchase import OrdinaryPurchase
from shop_purchase_profile import ordinary_purchase_profile
from shop_session import shop_capabilities
sys.path.pop(0)


def fresh(): return str(uuid.uuid4())


def state():
    r = d.read(ROOT/d.REPORT)
    s = deepcopy(next(x['state'] for x in r['steps'] if x['step'] == 'catalog_received'))
    s['epoch'] = 150; s['world']['map_collision']['epoch'] = 150
    s['world']['player']['cell'] = [85, 92]
    s['latest'][0].update(cell=[85, 92], target=[86, 92], position_valid=True, position_requires_resync=False)
    s['pending'] = None
    s['shop_capabilities'] = shop_capabilities()
    return s


def storage(s):
    n = d.npc(s, 84)
    st = StorageState(150, 1, n['key'], 84)
    # Build via the actual production reducer, using parser's public event schema.
    st.observe(dict(kind='list', unowned=0, item_capacity=60, pet_capacity=60,
        items={}, pets={}, stored_gold=4199999900), epoch=150, generation=1)
    class Host: pass
    h = Host(); h.storage_session_id = 'session-test'; h.storage_generation = 1
    h.storage_npc_key = n['key']; h.storage_resource = 84; h.storage_state = st
    h.storage_pending = h.storage_quote = None; h.storage_uncertain = h.storage_closed = False
    s['storage_session'] = StorageSession.storage_session_view(h)
    return h


def budget_to_gold():
    b = d.Budget()
    for p, body in ((d.LOGIN, dict(select_character=True)), (d.SELECT, {}), (d.OPEN, dict(request_id=fresh()))):
        b.claim(p, body, body)
    body = dict(request_id=fresh(), direction='withdraw', amount=10000, expected_gold=9100, expected_stored_gold=4199999900)
    b.claim(d.GOLD, body, body)
    return b, body


class DriverTests(unittest.TestCase):
    def test_actual_baseline_and_fresh_offline_are_distinct(self):
        ref = d.historical(); self.assertEqual(ref['player']['gold'], 9100)
        s = d.read(ROOT/d.OFFLINE); d.offline(s, archived=True)
        with self.assertRaises(AssertionError): d.offline(s)
        s['transport']['last_close'] = None; d.offline(s)
        s['epoch'] = 147
        with self.assertRaises(AssertionError): d.offline(s)
        s = d.read(ROOT/d.OFFLINE); s['epoch'] = 151; s['transport']['last_close']['epoch'] = 150
        d.offline(s, archived=True, before_epoch=151)
        with self.assertRaises(AssertionError): d.offline(s, archived=True)
        s['transport']['last_close'] = None; d.offline(s, before_epoch=151)
        s = state(); s['epoch'] = 152; s['world']['map_collision']['epoch'] = 152
        d.assets(ref, s, initial=True, epoch=152)
        with self.assertRaises(AssertionError): d.assets(ref, s, initial=True)
        intent = d.expected_post(d.SHOP, s, {'request_id': fresh()}, epoch=152)
        self.assertEqual(intent['epoch'],152)

    def test_complete_assets_all_stages_and_non_target_mutations(self):
        ref = d.historical(); s = state(); d.assets(ref, s, initial=True)
        baseline = d.assets(ref, s, initial=True)
        s['world']['player']['gold'] = 19100; d.assets(baseline, s, withdrawn=True)
        s['world']['player']['gold'] = 9100; s['world']['inventory']['pocket']['12'] = deepcopy(d.NEW_ITEM)
        d.assets(baseline, s, withdrawn=True, purchased=True)
        mutations = [lambda w: w['inventory']['pocket']['12'].update(count=1),
            lambda w: w['inventory']['pocket']['0'].update(duration=0),
            lambda w: w['pets']['1:5'].update(record_hex='00'*120),
            lambda w: w['player'].update(free_points=23), lambda w: w.update(skill_points=0),
            lambda w: w['inventory']['equipment'].update({'0': {}}), lambda w: w.update(quests={}),
            lambda w: w['player'].update(name='1707120701')]
        for mutate in mutations:
            bad = deepcopy(s); mutate(bad['world'])
            if bad == s: continue
            with self.subTest(mutation=mutate), self.assertRaises(AssertionError):
                d.assets(baseline, bad, withdrawn=True, purchased=True)

    def test_real_storage_public_shape_and_current_intent(self):
        s = state(); storage(s); f = d.warehouse(s, 4199999900)
        self.assertNotIn('epoch', f)
        body = d.expected_post(d.GOLD, s, {'request_id': fresh()})
        self.assertEqual(body['amount'], 10000); self.assertEqual(body['expected_stored_gold'], 4199999900)
        bad = deepcopy(s); bad['storage_session']['state']['epoch'] = 148
        with self.assertRaises(AssertionError): d.warehouse(bad, 4199999900)

    def test_production_gold_receipt_attribution_and_dual_proof(self):
        before = state(); h = storage(before)
        body = d.expected_post(d.GOLD, before, {'request_id': fresh()})
        model = StorageGoldTransfer(body['request_id'], 'withdraw', 10000, 9100, 4199999900, 0)
        model.observe_gold(19100, 1); model.observe_reply(dict(kind='gold_update', action=11, mode=1, stored_gold=4199989900), 2)
        after = deepcopy(before); after['world']['player']['gold'] = 19100
        h.storage_state.observe(dict(kind='gold_update', action=11, mode=1, stored_gold=4199989900), epoch=150, generation=1)
        after['storage_session'] = StorageSession.storage_session_view(h)
        op = dict(model.public(), **{k: body[k] for k in ('epoch','session_id','generation','revision')},
                  npc_key=h.storage_npc_key, npc_resource=84)
        after['storage_gold_operation'] = op; after['storage_gold_operations'] = [op]
        for key in ('zone:send:247','zone:receive:248','zone:receive:190'):
            after['packet_counts'][key] = before['packet_counts'].get(key,0)+1
        self.assertEqual(d.receipt(after, d.GOLD, body, before), op)
        for field, value in [('request_id', fresh()), ('epoch', 149), ('stored_gold_observed', False), ('status', 'unconfirmed'), ('prior_session', True)]:
            bad = deepcopy(after); bad['storage_gold_operation'][field] = value
            with self.subTest(field=field), self.assertRaises(AssertionError): d.receipt(bad, d.GOLD, body, before)

    def test_actual_catalog_and_production_buy_receipt(self):
        before = state(); before['world']['player']['gold'] = 19100
        c, row = d.catalog(before); self.assertNotIn('epoch', c)
        body = d.expected_post(d.BUY, before, {'request_id': fresh()})
        model = OrdinaryPurchase(body['request_id'], before['world']['inventory']['pocket'], 19100, 0,
            profile=ordinary_purchase_profile(3704), quantity=2, unit_price=row['base_price'])
        after = deepcopy(before); after['world']['inventory']['pocket']['12'] = deepcopy(d.NEW_ITEM); after['world']['player']['gold'] = 9100
        model.observe_inventory(after['world']['inventory']['pocket'], 12, 1); model.observe_gold(9100, 2)
        op = dict(model.public(), epoch=150, npc_key=body['npc_key'], npc_resource=90, catalog_revision=c['revision'], catalog_slot=row['slot'])
        after['world']['shop_operation'] = op
        for key in ('zone:send:157','zone:receive:133','zone:receive:190'):
            after['packet_counts'][key] = before['packet_counts'].get(key,0)+1
        self.assertEqual(d.receipt(after, d.BUY, body, before), op)
        for field, value in [('quantity', True), ('slot', 13), ('gold_observed', False), ('profile_id', 'wrong'), ('catalog_slot', 15), ('prior_session', True)]:
            bad = deepcopy(after); bad['world']['shop_operation'][field] = value
            with self.subTest(field=field), self.assertRaises(AssertionError): d.receipt(bad, d.BUY, body, before)
        for change in ('price','tax','profile','full'):
            bad = deepcopy(before)
            if change == 'price': bad['shop_session']['catalog']['items'][row['slot']]['base_price'] = 5001
            elif change == 'tax': bad['shop_session']['catalog']['tax_ratio'] = 101
            elif change == 'profile': bad['shop_capabilities']['90']['purchase_profiles']['3704']['max_count'] = 1000
            else: bad['world']['inventory']['pocket'] = {str(i):dict(d.NEW_ITEM,slot=i) for i in range(80)}
            with self.subTest(change=change), self.assertRaises(AssertionError): d.catalog(bad)

    def test_budget_unknown_cleanup_only_and_no_retry(self):
        b, body = budget_to_gold()
        with self.assertRaises(AssertionError): b.claim(d.GOLD, body, body)
        self.assertEqual(b.counts[d.GOLD], 1); self.assertTrue(b.poisoned)
        with self.assertRaises(AssertionError): b.claim(d.SHOP, {'request_id':fresh()}, {'request_id':fresh()})
        b.claim(d.LOGOUT, {}, {})
        with self.assertRaises(AssertionError): b.claim(d.LOGIN, {}, {})

    def test_budget_quantity_id_and_verified_order(self):
        b, _ = budget_to_gold()
        with self.assertRaises(AssertionError): b.claim(d.SHOP, {}, {})
        for quantity in (1, True, 3, '2'):
            b, _ = budget_to_gold(); b.terminal(d.GOLD, True)
            body = dict(request_id=fresh()); b.claim(d.SHOP, body, body)
            buy = dict(request_id=fresh(), expected=dict(d.EXPECTED_BUY, quantity=quantity))
            with self.subTest(quantity=quantity), self.assertRaises(AssertionError): b.claim(d.BUY, buy, buy)
        b, gold = budget_to_gold(); b.terminal(d.GOLD, True)
        body = dict(request_id=fresh()); b.claim(d.SHOP, body, body)
        buy = dict(request_id=gold['request_id'], expected=d.EXPECTED_BUY)
        with self.assertRaises(AssertionError): b.claim(d.BUY, buy, buy)
        b, _ = budget_to_gold()
        with self.assertRaises(AssertionError): b.terminal(d.GOLD, False)
        with self.assertRaises(AssertionError): b.claim(d.MOVE, {}, {})

    def test_authority_range_rejects_old_start_and_no_permissive_packets(self):
        s = state(); d.npc(s,84,near=True); d.npc(s,90,near=True)
        s['latest'][0].update(cell=[75,91], target=[94,98])
        with self.assertRaises(AssertionError): d.npc(s,90,near=True)
        b = d.Budget(); s['packet_counts']['zone:send:157'] = 1
        with self.assertRaises(AssertionError): d.audit(s,b)
        s = state(); s['latest'][0].update(cell=[94,98], target=[94,98], received_ms=s['bridge_ms'])
        plan = d.navigation(s, d.npc(s,84))
        self.assertGreater(len(plan['path']),1); self.assertLessEqual(len(plan['path']),17)
        self.assertTrue(all(70 <= x <= 110 and 80 <= y <= 114 for x,y in plan['path']))
        self.assertTrue(3 <= max(abs(plan['target'][i]-[72,82][i]) for i in (0,1)) <= 15)
        with self.assertRaises(AssertionError): d.npc(s,84,near=True)  # Plan never grants range.
        a = state(); z = deepcopy(a); z['packet_counts']['zone:send:None'] = 10; z['packet_counts']['zone:receive:106'] = 99
        self.assertEqual(d.business_counts(a), d.business_counts(z))

    def test_owned_cleanup_ignores_evidence_failure_and_never_replays_logout(self):
        args = argparse.Namespace(before_epoch=149, source_commit='a'*40, loaded_gateway_commit='a'*40,
            gateway_pid=123, root_lease_sha256='b'*64, offline_state_sha256=d.PINS[d.OFFLINE])
        with tempfile.TemporaryDirectory() as tmp:
            for reserved in (False, True):
                run = d.Run(args, {}, {}, Path(tmp)); run.owned = True
                run.budget.counts[d.LOGIN] = 1
                if reserved: run.budget.counts[d.LOGOUT] = 1
                run.page = Mock(); run.state = Mock(return_value=state())
                ended = d.read(ROOT/d.OFFLINE); ended['epoch'] = 151
                ended['transport']['last_close']['epoch'] = 150
                run.wait = Mock(return_value=ended)
                run.snapshot = Mock(side_effect=OSError('disk full'))
                run.frozen = Mock(side_effect=AssertionError('changed source'))
                run.save = Mock(side_effect=OSError('disk full'))
                run.cleanup()
                self.assertFalse(run.owned); self.assertTrue(run.report['ended_offline'])
                self.assertEqual(run.page.evaluate.call_count, int(not reserved))
                run.frozen.assert_not_called()
            run = d.Run(args, {}, {}, Path(tmp)); run.page = Mock(); run.state = Mock()
            run.cleanup(); run.state.assert_not_called()
            run = d.Run(args, {}, {}, Path(tmp)); run.owned = True; run.armed = d.LOGOUT
            run.before = state(); run.budget.counts[d.LOGIN] = 1
            run.frozen = Mock(side_effect=AssertionError('changed source'))
            run.save = Mock(side_effect=OSError('disk full'))
            route = Mock(); route.request.url = d.ORIGIN+d.LOGOUT
            route.request.method = 'POST'; route.request.post_data_json = {}
            run.guard(route)
            route.continue_.assert_called_once(); route.abort.assert_not_called()
            run.frozen.assert_not_called(); self.assertEqual(run.budget.counts[d.LOGOUT],1)

    def test_no_runtime_imports_on_digest_or_missing_optin(self):
        with patch.object(d, 'hashes', return_value={}), patch.object(d.Run, 'execute', side_effect=AssertionError('must not execute')):
            self.assertEqual(d.main(['--print-source-digest']),0)
            with self.assertRaises(AssertionError): d.main([])
        self.assertNotIn('playwright.sync_api', sys.modules)


if __name__ == '__main__': unittest.main()
