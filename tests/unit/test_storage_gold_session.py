"""Offline real Gold/Purchase/Item/Storage composition and GameClient write lock.

The gold F8 dispatcher shim below is the root-owned pending delta integration:
decode -> StorageState.observe -> economic hook. Other F8 packets use the real
StorageSession dispatcher. No synthetic observation claims a live server ACK.
"""
import _paths
import asyncio
from copy import deepcopy
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import settings
from client import ProtocolError
from storage import storage_event
from storage_gold import GOLD_CAP
from storage_gold_session import StorageGoldSession
from storage_item_session import StorageItemSession
from storage_purchase_session import StoragePurchaseSession
from test_storage_session import Host as ReadHost, catalog, detail, client, FakeConnection


class Host(StorageGoldSession, StoragePurchaseSession, StorageItemSession):
    _storage_policy = ReadHost._storage_policy
    check_storage_shared_idle = ReadHost.check_storage_shared_idle
    emit = ReadHost.emit
    set_phase = ReadHost.set_phase
    task = ReadHost.task
    cleanup = ReadHost.cleanup
    body = ReadHost.body
    read = ReadHost.read
    close = ReadHost.close

    def __init__(self):
        ReadHost.__init__(self)
        self.world.update(player=dict(name='hero', type=1, hp=100, max_hp=100,
                                      mp=20, gold=1000, status=0),
                          inventory=dict(pocket={'1': {'item': 42, 'count': 7}}, equipment={}),
                          pets_snapshot_complete=True, skills_snapshot_complete=True)
        self.client.character = dict(slot=0, name='hero')
        self.seen = {0x66, 0x68}
        self.pet_assets = {'3:1': dict(generation=2, origin='pocket',
                                      view=dict(resource=7, slot=1, equipment_items={}))}
        self.owner_current = True

    def _owner_pet_current(self):
        return self.owner_current

    def _storage_item_assets(self):
        assets = super()._storage_item_assets()
        assets['pets'] = deepcopy(self.pet_assets)
        return assets

    def gold_body(self, request_id='gold', direction='deposit', amount=10):
        return dict(epoch=self.epoch, request_id=request_id, session_id=self.storage_session_id,
                    generation=self.storage_generation, revision=self.storage_state.revision,
                    direction=direction, amount=amount, expected_gold=self.world['player']['gold'],
                    expected_stored_gold=self.storage_state.catalog['stored_gold'])

    def receive(self, body):
        self.skill_rx_seq += 1
        if body[:2] == b'\xf8\x0b':
            # Root must add gold_update to BOTH StorageSession delta sets.
            # This shim models its already-reduced dispatch without modifying
            # the shared production module assigned to the root agent.
            if not self._storage_current(self._storage_context):
                return
            if self.skill_rx_seq <= self._storage_last_rx:
                return
            self._storage_last_rx = self.skill_rx_seq
            event = storage_event(body)
            if not self.storage_closed:
                self.storage_state.observe(event, epoch=self.epoch, generation=self.storage_generation)
            self.observe_storage_operation(event)
            self._publish_storage()
        else:
            self.observe_storage(body, 1)
        self.check_storage_gold_continuity()

    def gold(self, value):
        self.skill_rx_seq += 1
        self.world['player']['gold'] = value
        self.observe_storage_gold(value)
        self.observe_storage_purchase_gold(value)
        self.check_storage_gold_continuity()

    def stored(self, value):
        self.receive(b'\xf8\x0b\x01' + struct.pack('<I', value))

    def operation(self):
        return self.storage_gold_operation_view()


class StorageGoldSessionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        runtime = TemporaryDirectory(prefix='t513-')
        self.addCleanup(runtime.cleanup)
        runtime_patch = patch.object(settings, 'RUNTIME', Path(runtime.name))
        runtime_patch.start()
        self.addCleanup(runtime_patch.stop)

    async def host(self, gold=1000, stored=99):
        h = Host()
        self.addCleanup(h.cleanup)
        h.world['player']['gold'] = gold
        await h.read()
        h.receive(catalog()[:-4] + struct.pack('<I', stored))
        return h

    async def expire(self, h):
        async def immediate(seconds):
            self.assertEqual(seconds, 3)
        with patch('storage_gold_session.asyncio.sleep', immediate):
            while h.timers:
                await h.timers.pop(0)

    def success(self, h, reverse=False):
        row = h.operation()
        if reverse:
            h.stored(row['expected_stored_gold_after'])
            h.gold(row['expected_gold_after'])
        else:
            h.gold(row['expected_gold_after'])
            h.stored(row['expected_stored_gold_after'])

    async def test_two_directions_both_orders_and_no_local_balance_writes(self):
        for direction in ('deposit', 'withdraw'):
            for reverse in (False, True):
                h = await self.host()
                world, original = deepcopy(h.world), deepcopy(h.storage_state.catalog)
                result = await h.transfer_storage_gold(h.gold_body(direction=direction))
                self.assertEqual(result['status'], 'pending')
                self.assertEqual(h.world, world)
                self.assertEqual(h.storage_state.catalog, original)
                self.assertEqual(h.client.zone.sent[-1], bytes((247,7,10,
                    1 if direction == 'deposit' else 2)) + struct.pack('<I',10))
                self.success(h, reverse)
                self.assertEqual(h.operation()['status'], 'confirmed')
                self.assertTrue(h.operation()['gold_observed'])
                self.assertTrue(h.operation()['stored_gold_observed'])
                self.assertEqual(h.world['player']['gold'] + h.storage_state.catalog['stored_gold'],1099)
                self.assertTrue(h.storage_state.complete)
                self.assertEqual(h.world['inventory'], world['inventory'])
                await self.expire(h)
                self.assertEqual(h.client.zone.aborts, 0)

    async def test_cap_full_source_and_large_total(self):
        for direction, gold, stored, amount in (
                ('deposit', GOLD_CAP, 0, GOLD_CAP), ('withdraw', 0, GOLD_CAP, GOLD_CAP),
                ('deposit', 10, GOLD_CAP-10, 10), ('withdraw', GOLD_CAP-10,10,10),
                ('deposit', GOLD_CAP, GOLD_CAP-1,1)):
            h = await self.host(gold, stored)
            await h.transfer_storage_gold(h.gold_body(direction=direction,amount=amount))
            self.success(h)
            self.assertEqual(h.operation()['status'],'confirmed')

    async def test_original_refusals_and_destination_priority_without_other_owner_dispatch(self):
        cases = [('deposit', 1, 10, 2, 9), ('withdraw',10,1,2,9),
                 ('deposit', 1, GOLD_CAP, 2, 3), ('withdraw',GOLD_CAP,1,2,4)]
        for direction, gold, stored, amount, code in cases:
            h = await self.host(gold, stored)
            obj = h.gold_body(direction=direction, amount=amount)
            await h.transfer_storage_gold(obj)
            self.assertFalse(h.operation()['transfer_possible'])
            with patch.object(StoragePurchaseSession, 'observe_storage_operation',
                              side_effect=AssertionError('gold refusal leaked')):
                h.receive(bytes((248,5,code)))
            self.assertEqual(h.operation()['status'], 'rejected')
            self.assertEqual(h.operation()['raw_result'], code)
            self.assertEqual(h.world['player']['gold'], gold)
            self.assertEqual(h.storage_state.catalog['stored_gold'],stored)
            self.assertEqual(h.client.zone.aborts, 0)
            self.assertEqual((await h.transfer_storage_gold(obj))['status'], 'rejected')

    async def test_wrong_refusal_and_partial_refusal_are_conflicts(self):
        for code in (2,3,4,9):
            for partial in ('none','gold','stored'):
                h = await self.host()
                await h.transfer_storage_gold(h.gold_body())
                if partial == 'gold':
                    h.gold(990)
                elif partial == 'stored':
                    h.stored(109)
                h.receive(bytes((248,5,code)))
                self.assertEqual(h.operation()['status'], 'conflict')
                self.assertEqual(h.operation()['raw_result'], code)
                self.assertEqual(h.client.zone.aborts,1)

    async def test_unique_pending_and_shared_gate_at_prepare(self):
        for other in ('storage_pending','storage_item_pending','storage_purchase_pending'):
            h = await self.host()
            setattr(h, other, {})
            with self.assertRaises(ValueError):
                await h.transfer_storage_gold(h.gold_body())
            setattr(h, other, None)
            self.assertEqual(len(h.client.zone.sent),1)
        h = await self.host()
        h.busy = True
        with self.assertRaises(ValueError):
            await h.transfer_storage_gold(h.gold_body())
        h.busy = False
        await h.transfer_storage_gold(h.gold_body())
        with self.assertRaises(ValueError):
            await h.read('new')
        with self.assertRaises(ValueError):
            h.check_storage_idle()
        with self.assertRaises(ValueError):
            await h.transfer_storage_gold(h.gold_body('another'))

    async def test_exact_cache_is_bounded_and_copied(self):
        h = await self.host(gold=0)
        first = h.gold_body('0', amount=1)
        for n in range(256):
            obj = h.gold_body(str(n), amount=1)
            await h.transfer_storage_gold(obj)
            h.receive(b'\xf8\x05\x09')
        with self.assertRaises(ValueError):
            await h.transfer_storage_gold(h.gold_body('overflow'))
        h.busy = True
        cached = await h.transfer_storage_gold(first)
        self.assertEqual(cached['status'],'rejected')
        cached['status'] = 'changed'
        self.assertEqual((await h.transfer_storage_gold(first))['status'],'rejected')
        for change in ({'amount':2}, {'direction':'withdraw'}, {'expected_gold':1}):
            with self.assertRaises(ValueError):
                await h.transfer_storage_gold({**first,**change})
        rows = h.storage_gold_operations_view()
        rows[0]['status']='changed'
        self.assertEqual(h.storage_gold_operations_view()[0]['status'],'rejected')
        view = h.operation()
        view['status']='changed'
        self.assertEqual(h.operation()['status'],'rejected')
        self.assertEqual(len(h.client.zone.sent),257)

    async def test_exact_fields_strict_values_and_preconditions(self):
        h = await self.host()
        obj = h.gold_body()
        bad = [None, {}, {**obj,'extra':1}]
        for field in ('epoch','generation','revision','amount','expected_gold','expected_stored_gold'):
            bad.extend({**obj,field:v} for v in (True,1.1,'1',-1))
        bad.extend({**obj, **change} for change in ({'amount':0},{'amount':GOLD_CAP+1},
            {'expected_gold':GOLD_CAP+1},{'expected_stored_gold':GOLD_CAP+1},
            {'direction':1},{'direction':'other'},{'request_id':''},{'session_id':'old'},
            {'revision':99},{'generation':99},{'expected_gold':999},{'expected_stored_gold':98}))
        for value in bad:
            with self.assertRaises(ValueError):
                await h.transfer_storage_gold(value)
        mutations = [lambda h:h.seen.discard(0x68),
            lambda h:h.world.update(pets_snapshot_complete=False),
            lambda h:h.world.update(skills_snapshot_complete=False),
            lambda h:h.world['player'].update(hp=0),
            lambda h:h.world['player'].update(status=1),
            lambda h:setattr(h,'owner_current',False),
            lambda h:h.storage_state.catalog.update(unowned=1),
            lambda h:setattr(h.storage_state,'complete',False),
            lambda h:setattr(h.client,'character',{})]
        for mutate in mutations:
            h = await self.host()
            mutate(h)
            with self.assertRaises(ValueError):
                await h.transfer_storage_gold(h.gold_body())
            self.assertEqual(len(h.client.zone.sent),1)

    async def test_guard_rechecks_locked_balances_assets_identity_and_all_gates(self):
        mutations = [lambda h:h.world['player'].update(gold=999),
            lambda h:h.storage_state.catalog.update(stored_gold=98),
            lambda h:h.world['inventory']['pocket']['1'].update(count=8),
            lambda h:h.world['inventory']['equipment'].update({'2':{'item':1,'count':1}}),
            lambda h:h.pet_assets['3:1']['view'].update(slot=2),
            lambda h:h.client.character.update(slot=1),
            lambda h:h.world['entities'].clear(),
            lambda h:h.world['entities']['5:7'].update(resource=99),
            lambda h:h.world['entities']['5:7'].update(cell=[63,63]),
            lambda h:h.world.update(map='058'),
            lambda h:setattr(h,'busy',True),
            lambda h:setattr(h,'motion_proof',False),
            lambda h:setattr(h,'motion_attack_tainted',True),
            lambda h:setattr(h.storage_state,'revision',99),
            lambda h:setattr(h.storage_state,'epoch',99),
            lambda h:setattr(h.storage_state,'npc_key','5:8'),
            lambda h:h.world.update(skills_snapshot_complete=False)]
        for mutate in mutations:
            h = await self.host()
            async def before():
                mutate(h)
            h.client.zone.before = before
            result = await h.transfer_storage_gold(h.gold_body())
            self.assertEqual(result['status'],'unconfirmed')
            self.assertEqual(len(h.client.zone.sent),1)
            self.assertEqual(h.client.zone.aborts,1)

    async def test_real_write_barrier_and_old_packet_before_state_reduction(self):
        h = await self.host()
        zone = h.client.zone
        await zone.lock.acquire()
        sending = asyncio.create_task(h.transfer_storage_gold(h.gold_body()))
        while h.storage_gold_pending is None:
            await asyncio.sleep(0)
        h.skill_rx_seq = 50
        zone.lock.release()
        await sending
        self.assertEqual(h.storage_gold_pending['barrier'],50)
        catalog_before = deepcopy(h.storage_state.public())
        h.observe_storage(b'\xf8\xff',1)
        h.observe_storage(b'\xf8\x0b\x01'+struct.pack('<I',109),1)
        h.observe_storage_gold(990)
        self.assertEqual(h.storage_state.public(),catalog_before)
        self.assertFalse(h.operation()['gold_observed'])
        self.success(h)
        self.assertEqual(h.operation()['status'],'confirmed')

    async def test_synchronous_reply_inside_send_guard_and_late_error_cannot_undo(self):
        for error in (None,OSError(),ProtocolError(),TimeoutError()):
            h = await self.host()
            async def after():
                self.success(h)
                if error:
                    raise error
            h.client.zone.after = after
            result = await h.transfer_storage_gold(h.gold_body())
            self.assertEqual(result['status'],'confirmed')
            self.assertEqual(h.client.zone.aborts,0)
            self.assertEqual(len(h.client.zone.sent),2)

    async def test_unwritten_observation_and_actual_cancellation_are_unknown(self):
        h = await self.host()
        async def before():
            h.gold(990)
        h.client.zone.before = before
        self.assertEqual((await h.transfer_storage_gold(h.gold_body()))['status'],'unconfirmed')
        self.assertEqual(len(h.client.zone.sent),1)
        self.assertEqual(h.client.zone.aborts,1)
        h = await self.host()
        entered = asyncio.Event()
        async def suspend():
            entered.set()
            await asyncio.Event().wait()
        h.client.zone.after = suspend
        sending = asyncio.create_task(h.transfer_storage_gold(h.gold_body()))
        await entered.wait()
        h.gold(990)
        sending.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await sending
        self.assertEqual(h.operation()['status'],'unconfirmed')
        self.assertTrue(h.operation()['gold_observed'])
        self.assertEqual(h.client.zone.aborts,1)

    async def test_natural_stats_allowed_but_inventory_pets_catalog_drift_recovers(self):
        for mutate in (lambda h:h.world['inventory']['pocket']['1'].update(count=8),
                       lambda h:h.pet_assets['3:1']['view'].update(resource=9),
                       lambda h:h.storage_state.catalog['items']['2'].update(count=8),
                       lambda h:h.storage_state.item_details.update({'2':{'other':1}}),
                       lambda h:setattr(h.storage_state,'revision',100),
                       lambda h:h.client.character.update(slot=1)):
            h = await self.host()
            await h.transfer_storage_gold(h.gold_body())
            h.world['player'].update(hp=90,mp=25)
            h.check_storage_gold_continuity()
            self.assertIsNotNone(h.storage_gold_pending)
            receipt = h.storage_gold_pending['receipt']
            mutate(h)
            h.check_storage_gold_continuity()
            self.assertEqual(receipt['result']['status'],'unconfirmed')
            self.assertEqual(h.client.zone.aborts,1)

    async def test_reduced_gold_revision_is_exact_and_duplicate_cannot_fill_other_domain(self):
        h = await self.host()
        await h.transfer_storage_gold(h.gold_body())
        original_revision = h.storage_state.revision
        h.stored(109)
        h.stored(109)
        self.assertEqual(h.operation()['status'],'pending')
        self.assertEqual(h.storage_state.revision,original_revision+2)
        h.gold(990)
        self.assertEqual(h.operation()['status'],'confirmed')
        for extra in ('revision','asset'):
            h = await self.host()
            await h.transfer_storage_gold(h.gold_body())
            if extra == 'revision':
                h.storage_state.revision += 1
            else:
                h.storage_state.catalog['items']['2']['count'] += 1
            h.stored(109)
            self.assertEqual(h.operation()['status'],'unconfirmed')
            self.assertEqual(h.client.zone.aborts,1)

    async def test_wrong_unapplied_and_unattributed_gold_recovers(self):
        h = await self.host()
        await h.transfer_storage_gold(h.gold_body())
        h.skill_rx_seq += 1
        h.observe_storage_gold(990)
        self.assertEqual(h.operation()['status'],'unconfirmed')
        self.assertEqual(h.world['player']['gold'],1000)
        for value in (989,1001,GOLD_CAP+1):
            h = await self.host()
            await h.transfer_storage_gold(h.gold_body())
            h.gold(value)
            self.assertEqual(h.operation()['status'],'conflict')
            self.assertEqual(h.client.zone.aborts,1)
        h = await self.host()
        await h.transfer_storage_gold(h.gold_body())
        h.world['player']['gold']=990
        h.check_storage_gold_continuity()
        self.assertEqual(h.operation()['status'],'unconfirmed')

    async def test_irrelevant_or_malformed_events_never_confirm(self):
        for body in (catalog(),detail(mode=1),b'\xf8\x03\x02',b'\xf8\x0c',b'\xf8\xff'):
            h = await self.host()
            await h.transfer_storage_gold(h.gold_body())
            if body == b'\xf8\xff':
                with self.assertRaises(ValueError):
                    h.receive(body)
            else:
                h.receive(body)
            self.assertEqual(h.operation()['status'],'unconfirmed')
            self.assertEqual(h.client.zone.aborts,1)

    async def test_local_close_keeps_lock_until_recovery_never_cancels_or_confirms(self):
        for first in ('none','gold','stored'):
            h = await self.host()
            obj = h.gold_body()
            await h.transfer_storage_gold(obj)
            if first=='gold':
                h.gold(990)
            elif first=='stored':
                h.stored(109)
            await h.close()
            self.assertIsNotNone(h.storage_gold_pending)
            with self.assertRaises(ValueError):
                h.check_storage_idle()
            h.stored(109)
            self.assertEqual(h.operation()['status'],'unconfirmed')
            self.assertTrue(h.storage_closed)
            self.assertEqual(h.client.zone.aborts,1)
            self.assertEqual((await h.transfer_storage_gold(obj))['status'],'unconfirmed')
            self.assertEqual(len(h.client.zone.sent),2)

    async def test_partial_timeout_old_read_timer_and_completed_gold_timer(self):
        for partial in ('none','gold','stored'):
            h = await self.host()
            obj = h.gold_body()
            await h.transfer_storage_gold(obj)
            if partial=='gold':
                h.gold(990)
            elif partial=='stored':
                h.stored(109)
            # The first timer belongs to the completed catalog read.
            async def immediate(seconds):
                pass
            with patch('storage_gold_session.asyncio.sleep',immediate):
                await h.timers.pop(0)
            self.assertIsNotNone(h.storage_gold_pending)
            await self.expire(h)
            self.assertEqual(h.operation()['status'],'unconfirmed')
            self.assertEqual((await h.transfer_storage_gold(obj))['status'],'unconfirmed')
            self.assertEqual(h.client.zone.aborts,1)
        h = await self.host()
        await h.transfer_storage_gold(h.gold_body())
        self.success(h)
        await h.transfer_storage_gold(h.gold_body('next'))
        async def immediate(seconds):
            pass
        with patch('storage_gold_session.asyncio.sleep',immediate):
            await h.timers.pop(0)
            await h.timers.pop(0)
        self.assertEqual(h.operation()['request_id'],'next')
        self.assertEqual(h.operation()['status'],'pending')
        self.assertEqual(h.client.zone.aborts,0)

    async def test_purchase_owned_timeout_and_replacement68_still_recover_through_gold_mixin(self):
        for interruption in ('timeout','full68'):
            h = await self.host(gold=30000)
            await h.read('quote','quote')
            h.receive(b'\xf8\x02\x01'+struct.pack('<I',20000))
            obj = dict(epoch=h.epoch,request_id='purchase',session_id=h.storage_session_id,
                       generation=h.storage_generation,revision=h.storage_state.revision,
                       expected_quote=deepcopy(h.storage_quote),expected_gold=30000)
            await h.purchase_storage(obj)
            self.assertIsNone(h.storage_gold_pending)
            self.assertIsNotNone(h.storage_purchase_pending)
            if interruption=='timeout':
                await self.expire(h)
            else:
                h._recover_storage(h._storage_context,h.storage_purchase_pending)
            self.assertEqual(h.storage_purchase_operation_view()['status'],'unconfirmed')
            self.assertIsNone(h.storage_purchase_pending)
            self.assertEqual(h.client.zone.aborts,1)
            self.assertTrue(h.storage_uncertain)
            self.assertEqual(len(h.client.zone.sent),3)

    async def test_send_failures_timeout_cancellation_and_queued_close(self):
        for error in (OSError(),ProtocolError(),TimeoutError(),asyncio.CancelledError()):
            h = await self.host()
            async def after():
                raise error
            h.client.zone.after = after
            if isinstance(error,asyncio.CancelledError):
                with self.assertRaises(asyncio.CancelledError):
                    await h.transfer_storage_gold(h.gold_body())
            else:
                self.assertEqual((await h.transfer_storage_gold(h.gold_body()))['status'],'unconfirmed')
            self.assertEqual(h.client.zone.aborts,1)
            self.assertFalse(h.request_lock.locked())
        h = await self.host()
        async def suspend():
            await asyncio.Event().wait()
        h.client.zone.after = suspend
        real_wait = asyncio.wait_for
        async def short(coro,timeout):
            return await real_wait(coro,0.002)
        with patch('storage_gold_session.asyncio.wait_for',short):
            self.assertEqual((await h.transfer_storage_gold(h.gold_body()))['status'],'unconfirmed')
        self.assertEqual(h.client.zone.aborts,1)
        h = await self.host()
        await h.client.zone.lock.acquire()
        sending = asyncio.create_task(h.transfer_storage_gold(h.gold_body()))
        while h.storage_gold_pending is None:
            await asyncio.sleep(0)
        h._storage_hide()
        h.client.zone.lock.release()
        self.assertEqual((await sending)['status'],'unconfirmed')
        self.assertEqual(len(h.client.zone.sent),1)

    async def test_replacement_context_old_timers_and_errors_never_abort_new_connection(self):
        for dimension in ('epoch','client','world','zone','entry_generation','reset'):
            h = await self.host()
            old_zone = h.client.zone
            async def after():
                if dimension=='epoch':
                    h.epoch += 1
                elif dimension=='client':
                    h.client = client()
                elif dimension=='world':
                    h.world = deepcopy(h.world)
                elif dimension=='zone':
                    h.client.zone = FakeConnection()
                elif dimension=='entry_generation':
                    h.entry_generation += 1
                else:
                    h.reset_storage_entry()
                raise OSError('old connection')
            old_zone.after = after
            result = await h.transfer_storage_gold(h.gold_body())
            self.assertEqual(result['status'],'unconfirmed')
            before = deepcopy(h.world)
            await self.expire(h)
            self.assertEqual(h.world,before)
            self.assertEqual(old_zone.aborts,0)
            self.assertEqual(h.client.zone.aborts,0)

    async def test_replaced_world_seals_receipt_before_same_character_reset(self):
        h = await self.host()
        await h.transfer_storage_gold(h.gold_body())
        h.gold(990)
        h.world = deepcopy(h.world)
        h.reset_storage_entry()
        self.assertEqual(h.operation()['status'],'unconfirmed')
        self.assertTrue(h.operation()['prior_session'])
        self.assertTrue(h.operation()['gold_observed'])
        self.assertFalse(h.operation()['stored_gold_observed'])
        self.assertEqual(h.client.zone.aborts,0)

    async def test_unknown_identity_and_stale_pending_observer_never_touch_new_owner(self):
        for selected in ({},{'slot':True,'name':'hero'},{'slot':256,'name':'hero'},
                         {'slot':0,'name':'other'}):
            h = await self.host()
            h.client.character = selected
            with self.assertRaises(ValueError):
                await h.transfer_storage_gold(h.gold_body())
        h = await self.host()
        await h.transfer_storage_gold(h.gold_body())
        old = h.storage_gold_pending
        old_context = old['context']
        h.set_phase('offline')
        h.ready,h.phase=True,'online'
        h.client.zone = FakeConnection()
        h.reset_storage_entry()
        await h.read('new')
        h.receive(catalog())
        await h.transfer_storage_gold(h.gold_body('newgold'))
        current = h.storage_gold_pending
        self.assertFalse(h._recover_storage(old_context,old))
        self.assertIsNone(h._gold_observation(old,gold=990))
        h._finish_storage_gold(old,abnormal=True)
        self.assertIs(h.storage_gold_pending,current)
        self.assertEqual(h.operation()['status'],'pending')
        self.assertEqual(h.client.zone.aborts,0)

    async def test_phase_npc_full68_and_prior_session_do_not_fill_missing_evidence(self):
        for interruption in ('phase','npc','full68'):
            h = await self.host()
            await h.transfer_storage_gold(h.gold_body())
            h.gold(990)
            if interruption=='phase':
                h.set_phase('offline')
            elif interruption=='npc':
                h.invalidate_storage_npc('5:8')
                self.assertIsNotNone(h.storage_gold_pending)
                h.invalidate_storage_npc('5:7')
            else:
                # Required root protocol: do this before applying replacement 68.
                h._recover_storage(h._storage_context,h.storage_gold_pending)
            self.assertEqual(h.operation()['status'],'unconfirmed')
            h.ready,h.phase=True,'online'
            h.reset_storage_entry()
            self.assertTrue(h.operation()['prior_session'])
            await h.read('reentry')
            h.receive(catalog()[:-4]+struct.pack('<I',109))
            self.assertEqual(h.operation()['status'],'unconfirmed')
            self.assertFalse(h.operation()['stored_gold_observed'])
            self.assertEqual(h.storage_gold_operations_view(),[])
            h.world['player']['name']='other'
            self.assertIsNone(h.operation())
            h.reset_storage_entry()
            self.assertIsNone(h.operation())


if __name__ == '__main__':
    unittest.main()
