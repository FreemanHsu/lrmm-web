"""Synthetic real storage/owner reducers and GameClient guard, no live claims.

Standalone is composed below without changing production hook ownership: tests
invoke the specified hook only after its real owner reducer has committed.
"""
import _paths
import asyncio
from copy import deepcopy
import struct
import unittest
from unittest.mock import patch

from client import ProtocolError
from owner_pet_session import OwnerPetSession, _rows
from pet_snapshot import PetSnapshot
from storage_pet_session import StoragePetSession, REQUIRED
from test_storage_gold_session import Host as GoldHost
import test_storage_session as read_fixture
from test_storage_session import catalog, FakeConnection
from test_storage_pet import raw
from test_storage_pet_detail import catalog as pet_catalog, detail as pet_detail


class Host(StoragePetSession, OwnerPetSession, GoldHost):
    def __init__(self):
        super().__init__()
        self.world.update(inventory={'pocket': {}, 'equipment': {}}, skills=[], skill_points=1,
                          quests={}, quests_snapshot_complete=True, combat={'target': None})
        self.pending = None
        self.loaded = True
        self.pet_snapshot = PetSnapshot()
        self.init_owner_pet_session()
        self.reset_owner_pet_entry()
        self.seen = set(REQUIRED)
        self.profile = dict(duration=0, duration_type=0, restrict_type=2)
        for slot in range(6):
            self.owner(b'\x67' + bytes.fromhex(raw(slot=slot, marker=17+slot)))
        self.pet_snapshot.finish()

    def _storage_pet_policy(self, resource):
        return deepcopy(self.profile) if type(resource) is int and resource == 208 else None

    def receive(self, body):
        self.skill_rx_seq += 1
        self.observe_storage(body, 1)
        self.check_storage_pet_continuity()

    def owner(self, body):
        self.skill_rx_seq += 1
        before = self.owner_pets
        self.observe_owner_pet(body, 1)
        after = self.owner_pets
        self.observe_storage_pet_owner(body, before, after)
        self.check_storage_pet_continuity()

    def pet_body(self, request_id='pet', direction='deposit', source_slot=None):
        slot = (5 if direction == 'deposit' else 0) if source_slot is None else source_slot
        source = (self.world['pets'][f'1:{slot}'] if direction == 'deposit'
                  else self.storage_state.pet_details[str(slot)])
        keys = ('record_hex', 'generation', 'projection_revision') if direction == 'deposit' else ('record_hex', 'raw_hash')
        return dict(epoch=self.epoch, request_id=request_id, session_id=self.storage_session_id,
                    generation=self.storage_generation, revision=self.storage_state.revision,
                    direction=direction, source_slot=slot,
                    expected_source={key: source[key] for key in keys})

    def operation(self):
        return self.storage_pet_operation_view()

    def evidence(self):
        op = self.operation()
        source = op['expected_source_record_hex']
        if op['direction'] == 'deposit':
            return (lambda: self.receive(bytes((248,7,1,op['target_slot'])) + bytes.fromhex(source)),
                    lambda: self.owner(bytes((145,op['source_slot']))))
        target = bytes((1,op['target_slot'])) + bytes.fromhex(source)[2:]
        return (lambda: self.owner(b'\x67' + target),
                lambda: self.receive(bytes((248,7,0,op['source_slot']))))


class PetSessionTests(unittest.IsolatedAsyncioTestCase):
    setUp = read_fixture.StorageSessionTests.setUp

    async def host(self, direction='deposit'):
        h = Host()
        self.addCleanup(h.cleanup)
        if direction == 'withdraw':
            h.owner(b'\x91\x05')
        await h.read()
        h.receive(pet_catalog() if direction == 'withdraw' else catalog())
        if direction == 'withdraw':
            await h.storage_action('/api/storage/pet_detail', dict(epoch=h.epoch,
                request_id='detail', session_id=h.storage_session_id, generation=h.storage_generation,
                revision=h.storage_state.revision, slot=0, expected=deepcopy(h.storage_state.catalog['pets']['0'])))
            h.receive(pet_detail())
        return h

    async def expire(self, h, count=None):
        async def immediate(seconds):
            self.assertEqual(seconds, 3)
        with patch('storage_pet_session.asyncio.sleep', immediate):
            for _ in range(len(h.timers) if count is None else count):
                await h.timers.pop(0)

    async def test_two_directions_actual_owner_reduction_and_expected_invalidation(self):
        for direction in ('deposit', 'withdraw'):
            h = await self.host(direction)
            obj = h.pet_body(direction=direction)
            before, catalog_before = deepcopy(h.world), deepcopy(h.storage_state.catalog)
            result = await h.transfer_storage_pet(obj)
            self.assertEqual(result['status'], 'pending')
            self.assertEqual(h.world, before)
            self.assertEqual(h.client.zone.sent[-1], bytes((247,7,6,1 if direction=='deposit' else 2,obj['source_slot'])))
            first, second = h.evidence()
            first()
            self.assertEqual(h.operation()['status'], 'pending')
            self.assertTrue(h.operation()['destination_observed'])
            second()
            self.assertEqual(h.operation()['status'], 'confirmed')
            self.assertTrue(h.operation()['source_observed'])
            self.assertFalse(h.storage_state.complete)
            self.assertEqual(h.storage_state.catalog, catalog_before)
            self.assertEqual(h.storage_state.pet_details, {})
            self.assertEqual(h.storage_state.item_details, {})
            self.assertEqual(h.world['inventory'], before['inventory'])
            self.assertEqual(h.world['player']['gold'], before['player']['gold'])
            self.assertEqual('1:5' in h.world['pets'], direction == 'withdraw')
            sent = len(h.client.zone.sent)
            self.assertEqual((await h.transfer_storage_pet(obj))['status'], 'confirmed')
            self.assertEqual(len(h.client.zone.sent), sent)
            with self.assertRaises(ValueError):
                await h.transfer_storage_pet({**obj, 'request_id': 'next'})
            await self.expire(h)
            self.assertEqual(h.client.zone.aborts, 0)

    async def test_owl_core_deposit_keeps_other_same_species_slot(self):
        from standalone import StandaloneBridge
        h = await self.host()
        h._storage_pet_policy = StandaloneBridge._storage_pet_policy.__get__(h)
        h._storage_pets = StandaloneBridge._storage_pets
        for slot in (6, 18):
            row = bytearray.fromhex(raw(slot=slot, marker=slot+20))
            struct.pack_into('<H', row, 2, 197)
            struct.pack_into('<H', row, 35, 11)
            h.owner(b'\x67' + row)
        old = deepcopy(h.world['pets']['1:18'])
        request = h.pet_body(source_slot=6)
        await h.transfer_storage_pet(request)
        first, second = h.evidence()
        first()
        self.assertEqual(h.operation()['status'], 'pending')
        second()
        self.assertEqual(h.operation()['status'], 'confirmed')
        self.assertNotIn('1:6', h.world['pets'])
        self.assertEqual(h.world['pets']['1:18'], old)

    async def test_no_evidence_from_catalog_detail_or_unapplied_owner(self):
        for body in (pet_catalog(), pet_detail(), b'\xf8\x03\x02', b'\xf8\x0c'):
            h = await self.host()
            await h.transfer_storage_pet(h.pet_body())
            h.receive(body)
            self.assertEqual(h.operation()['status'], 'unconfirmed')
            self.assertFalse(h.operation()['source_observed'])
            self.assertFalse(h.operation()['destination_observed'])
            self.assertEqual(h.client.zone.aborts, 1)
        h = await self.host()
        await h.transfer_storage_pet(h.pet_body())
        h.skill_rx_seq += 1
        h.observe_storage_pet_owner(b'\x91\x05', h.owner_pets, h.owner_pets)
        self.assertEqual(h.operation()['status'], 'unconfirmed')
        self.assertIn('1:5', h.world['pets'])

    async def test_refusals_2_to_6_only_before_success_evidence(self):
        for direction in ('deposit','withdraw'):
            for code in range(2,7):
                for partial in (False,True):
                    h = await self.host(direction)
                    obj = h.pet_body(direction=direction)
                    await h.transfer_storage_pet(obj)
                    if partial:
                        h.evidence()[0]()
                    h.receive(bytes((248,7,code)))
                    self.assertEqual(h.operation()['status'], 'conflict' if partial else 'rejected')
                    self.assertEqual(h.operation()['raw_result'], code)
                    self.assertEqual(h.client.zone.aborts, int(partial))
                    self.assertEqual((await h.transfer_storage_pet(obj))['raw_result'], code)

    async def test_strict_record_drift_wrong_slot_and_other_pet_never_confirm(self):
        for direction in ('deposit','withdraw'):
            for offset in (29,30,37,91,92,93,94,95,100):
                h = await self.host(direction)
                await h.transfer_storage_pet(h.pet_body(direction=direction))
                op = h.operation(); b = bytearray.fromhex(op['expected_source_record_hex'])
                b[offset] ^= 1
                if direction == 'deposit':
                    h.receive(b'\xf8\x07\x01\x00' + b)
                else:
                    b[:2] = bytes((1,op['target_slot']))
                    h.owner(b'\x67' + b)
                self.assertEqual(h.operation()['status'],'conflict')
                self.assertEqual(h.client.zone.aborts,1)
        for packet in (b'\x91\x04', b'\x67'+bytes.fromhex(raw(slot=3))):
            h = await self.host()
            await h.transfer_storage_pet(h.pet_body())
            h.owner(packet)
            self.assertEqual(h.operation()['status'],'conflict')

    async def test_packet_local_time_difference_preserves_actual_raw_and_needs_both_proofs(self):
        for direction in ('deposit','withdraw'):
            for offset in range(96,100):
                h=await self.host(direction)
                obj=h.pet_body(direction=direction)
                await h.transfer_storage_pet(obj)
                actual=bytearray.fromhex(obj['expected_source']['record_hex']);actual[offset]^=1
                if direction=='deposit':h.receive(b'\xf8\x07\x01\x00'+actual)
                else:
                    actual[:2]=bytes((1,5));h.owner(b'\x67'+actual)
                op=h.operation()
                self.assertEqual(op['status'],'pending');self.assertTrue(op['destination_observed'])
                self.assertFalse(op['source_observed']);self.assertEqual(op['destination_record_hex'],actual.hex())
                self.assertEqual(op['expected_source_record_hex'],obj['expected_source']['record_hex'])
                self.assertEqual(h.client.zone.aborts,0)
                h.evidence()[1]()
                self.assertEqual(h.operation()['status'],'confirmed')
                self.assertEqual(h.operation()['destination_record_hex'],actual.hex())
                if direction=='withdraw':self.assertEqual(h.world['pets']['1:5']['record_hex'],actual.hex())

    async def test_all_asset_drift_recovers_and_natural_hp_mp_is_allowed(self):
        mutations = [lambda h:h.world['player'].update(gold=1001),
            lambda h:h.world['skills'].append({'skill':1,'level':1}),
            lambda h:h.world.update(skill_points=2), lambda h:h.world['quests'].update({'9':1}),
            lambda h:h.world.update(quests_snapshot_complete=False),
            lambda h:h.world['inventory']['pocket'].update({'0': {}}),
            lambda h:h.world['inventory']['equipment'].update({'0': {}}),
            lambda h:h.storage_state.catalog.update(stored_gold=98),
            lambda h:h.storage_state.catalog['items']['2'].update(count=8),
            lambda h:h.storage_state.item_details.update({'2': {}}),
            lambda h:h.storage_state.pet_details.update({'0': {}}),
            lambda h:setattr(h.storage_state,'revision',99),
            lambda h:h.world['pets']['1:0'].update(generation=99),
            lambda h:h.client.character.update(slot=1),
            lambda h:h.world['entities']['5:7'].update(cell=[63,63])]
        for mutate in mutations:
            h = await self.host()
            await h.transfer_storage_pet(h.pet_body())
            receipt = h.storage_pet_pending['receipt']
            h.world['player'].update(hp=99,mp=21)
            h.check_storage_pet_continuity()
            self.assertIsNotNone(h.storage_pet_pending)
            mutate(h); h.check_storage_pet_continuity()
            self.assertEqual(receipt['result']['status'],'conflict')
            self.assertEqual(h.client.zone.aborts,1)

    async def test_guard_rechecks_profile_source_all_assets_and_gates(self):
        mutations = [lambda h:h.profile.update(duration=1),
            lambda h:h.profile.update(restrict_type=10), lambda h:setattr(h,'busy',True),
            lambda h:h.world['player'].update(gold=1001), lambda h:h.world.update(skill_points=2),
            lambda h:h.world['pets']['1:5'].update(projection_revision=1),
            lambda h:h.world['entities'].clear(), lambda h:setattr(h,'motion_proof',False),
            lambda h:h.storage_state.catalog['items']['2'].update(count=8)]
        for mutate in mutations:
            h = await self.host()
            async def before():mutate(h)
            h.client.zone.before=before
            result=await h.transfer_storage_pet(h.pet_body())
            self.assertEqual(result['status'],'unconfirmed')
            self.assertEqual(len(h.client.zone.sent),1)
            self.assertEqual(h.client.zone.aborts,1)

    async def test_exact_fields_source_types_dead_pet_and_policy(self):
        h=await self.host(); obj=h.pet_body()
        bad=[None,{},dict(obj,extra=1),dict(obj,source_slot=True),dict(obj,epoch=True),dict(obj,direction='x')]
        for patch_source in ({'generation':True},{'projection_revision':True},{'generation':99},
                             {'projection_revision':1},{'extra':1},{'record_hex':raw(marker=99)}):
            bad.append(dict(obj,expected_source=dict(obj['expected_source'],**patch_source)))
        for value in bad:
            with self.assertRaises(ValueError):await h.transfer_storage_pet(value)
        for profile in (None, {}, {'duration_type':False,'duration':0,'restrict_type':2},
                        {'duration_type':1,'duration':0,'restrict_type':2},
                        {'duration_type':0,'duration':1,'restrict_type':2},
                        {'duration_type':0,'duration':0,'restrict_type':10}):
            h.profile=profile
            with self.assertRaises(ValueError):await h.transfer_storage_pet(obj)
        h.profile=dict(duration_type=0,duration=0,restrict_type=2)
        self.assertEqual(h.world['pets']['1:5']['variant'],1)
        self.assertEqual((await h.transfer_storage_pet(obj))['status'],'pending')
        h=await self.host('withdraw');h.profile['restrict_type']=10
        self.assertEqual((await h.transfer_storage_pet(h.pet_body(direction='withdraw')))['status'],'pending')

    async def test_incomplete_owner_or_equipped_source_never_sends(self):
        for mutate in (lambda h:h.seen.discard(0x66),lambda h:h.seen.discard(0x68),
                       lambda h:h.world.update(skills_snapshot_complete=False),
                       lambda h:h.world.update(pets_snapshot_complete=False),
                       lambda h:h.world['player'].update(hp=0),
                       lambda h:setattr(h,'owner_pet_context',None),
                       lambda h:setattr(h.pet_snapshot,'complete',False),
                       lambda h:h.world.update(quests_snapshot_complete=False)):
            h=await self.host();obj=h.pet_body()
            mutate(h)
            with self.assertRaises(ValueError):await h.transfer_storage_pet(obj)
            self.assertEqual(len(h.client.zone.sent),1)
        for offset in (101,102,104,108,110,114,116):
            h=await self.host();h.owner(b'\x67'+bytes.fromhex(raw(**{str(offset):1})))
            with self.assertRaises(ValueError):await h.transfer_storage_pet(h.pet_body())
        h=await self.host();h.owner(b'\xa4\x05')
        with self.assertRaises(ValueError):await h.transfer_storage_pet(h.pet_body())

    async def test_shared_lock_and_read_timer_cannot_terminate_pet(self):
        h=await self.host();await h.transfer_storage_pet(h.pet_body())
        with self.assertRaises(ValueError):await h.read('other')
        with self.assertRaises(ValueError):await h.transfer_storage_gold(h.gold_body())
        with self.assertRaises(ValueError):await h.transfer_storage_pet(h.pet_body('other'))
        await self.expire(h,1)
        self.assertEqual(h.operation()['status'],'pending')
        self.assertFalse(h._recover_storage(h._storage_context,{}))
        self.assertEqual(h.client.zone.aborts,0)
        h.evidence()[0](); await self.expire(h)
        self.assertEqual(h.operation()['status'],'unconfirmed')
        self.assertTrue(h.operation()['destination_observed'])
        self.assertFalse(h.operation()['source_observed'])

    async def test_pet_none_delegates_gold_purchase_full68_and_timers(self):
        for kind in ('gold','purchase'):
            for timer in (False,True):
                h=await self.host()
                if kind=='gold':
                    await h.transfer_storage_gold(h.gold_body())
                    token=h.storage_gold_pending
                else:
                    h.world['player']['gold']=30000
                    await h.read('quote','quote');h.receive(b'\xf8\x02\x01'+struct.pack('<I',20000))
                    await h.purchase_storage(dict(epoch=h.epoch,request_id='buy',session_id=h.storage_session_id,
                        generation=h.storage_generation,revision=h.storage_state.revision,
                        expected_quote=deepcopy(h.storage_quote),expected_gold=30000))
                    token=h.storage_purchase_pending
                if timer: await self.expire(h)
                else: h._recover_storage(h._storage_context,token)
                result = h.storage_gold_operation_view() if kind=='gold' else h.storage_purchase_operation_view()
                self.assertEqual(result['status'],'unconfirmed')
                self.assertEqual(h.client.zone.aborts,1)

    async def test_partial_disconnect_close_full68_and_prior_session_not_ack(self):
        for direction in ('deposit','withdraw'):
            for interruption in ('phase','close','full68','npc'):
                h=await self.host(direction);await h.transfer_storage_pet(h.pet_body(direction=direction))
                h.evidence()[0]()
                if interruption=='phase':h.set_phase('offline')
                elif interruption=='close':
                    await h.close()
                    self.assertIsNotNone(h.storage_pet_pending)
                    with self.assertRaises(ValueError):h.check_storage_idle()
                    h.check_storage_pet_continuity()
                elif interruption=='npc':h.invalidate_storage_npc('5:7')
                else:
                    # Root owns this pre-68 dispatch; full snapshot is no ACK.
                    h._recover_storage(h._storage_context,h.storage_pet_pending)
                self.assertEqual(h.operation()['status'],'unconfirmed')
                self.assertTrue(h.operation()['destination_observed'])
                h.ready,h.phase=True,'online';h.world=deepcopy(h.world)
                h.reset_storage_entry()
                self.assertTrue(h.operation()['prior_session'])
                self.assertFalse(h.operation()['source_observed'])
                self.assertEqual(h.storage_pet_operations_view(),[])
                h.client.character['slot']=1;h.reset_storage_entry()
                self.assertIsNone(h.operation())

    async def test_cache_bounded_isolated_copies_and_changed_semantics(self):
        h=await self.host(); first=h.pet_body('0')
        for i in range(256):
            await h.transfer_storage_pet(h.pet_body(str(i)));h.receive(b'\xf8\x07\x06')
        with self.assertRaises(ValueError):await h.transfer_storage_pet(h.pet_body('overflow'))
        row=await h.transfer_storage_pet(first);row['status']='fake'
        self.assertEqual((await h.transfer_storage_pet(first))['status'],'rejected')
        rows=h.storage_pet_operations_view();rows[0]['raw_result']=99
        self.assertEqual(h.storage_pet_operations_view()[0]['raw_result'],6)
        with self.assertRaises(ValueError):await h.transfer_storage_pet(dict(first,revision=99))
        self.assertEqual(len(h.client.zone.sent),257)

    async def test_write_barrier_stale_f8_and_owner_cannot_ack(self):
        h=await self.host();await h.client.zone.lock.acquire()
        sending=asyncio.create_task(h.transfer_storage_pet(h.pet_body()))
        while h.storage_pet_pending is None:await asyncio.sleep(0)
        h.skill_rx_seq=50;h.client.zone.lock.release();await sending
        self.assertEqual(h.storage_pet_pending['barrier'],50)
        state=deepcopy(h.storage_state.public())
        h.observe_storage(b'\xf8\xff',1)
        h.observe_storage_pet_owner(b'\x91\x05',h.owner_pets,h.owner_pets)
        self.assertEqual(h.storage_state.public(),state)
        self.assertEqual(h.operation()['status'],'pending')
        h.evidence()[0]();h.evidence()[1]()
        self.assertEqual(h.operation()['status'],'confirmed')

    async def test_send_error_cancel_synchronous_success_and_old_context(self):
        for error in (OSError(),ProtocolError(),TimeoutError(),asyncio.CancelledError()):
            h=await self.host()
            async def after():raise error
            h.client.zone.after=after
            if isinstance(error,asyncio.CancelledError):
                with self.assertRaises(asyncio.CancelledError):await h.transfer_storage_pet(h.pet_body())
            else:self.assertEqual((await h.transfer_storage_pet(h.pet_body()))['status'],'unconfirmed')
            self.assertEqual(h.client.zone.aborts,1)
        h=await self.host()
        async def success():
            h.evidence()[0]();h.evidence()[1]();raise OSError()
        h.client.zone.after=success
        self.assertEqual((await h.transfer_storage_pet(h.pet_body()))['status'],'confirmed')
        self.assertEqual(h.client.zone.aborts,0)
        for dimension in ('world','zone','epoch','reset'):
            h=await self.host();oldzone=h.client.zone
            async def replace():
                if dimension=='world':h.world=deepcopy(h.world)
                elif dimension=='zone':h.client.zone=FakeConnection()
                elif dimension=='epoch':h.epoch+=1
                else:h.reset_storage_entry()
                raise OSError()
            oldzone.after=replace
            self.assertEqual((await h.transfer_storage_pet(h.pet_body()))['status'],'unconfirmed')
            await self.expire(h)
            self.assertEqual(oldzone.aborts,0);self.assertEqual(h.client.zone.aborts,0)

    async def test_expected_state_invalidation_is_exact_not_blanket_exception(self):
        for mutate in (lambda h:setattr(h.storage_state,'revision',h.storage_state.revision+1),
                       lambda h:h.storage_state.catalog['items']['2'].update(count=8),
                       lambda h:setattr(h.storage_state,'epoch',99)):
            h=await self.host();await h.transfer_storage_pet(h.pet_body())
            mutate(h);h.evidence()[0]()
            self.assertEqual(h.operation()['status'],'conflict')
            self.assertFalse(h.operation()['destination_observed'])
        h=await self.host();await h.transfer_storage_pet(h.pet_body())
        h.skill_rx_seq+=1
        from storage import storage_event
        h.observe_storage_operation(storage_event(b'\xf8\x07\x01\x00'+bytes.fromhex(raw())))
        self.assertEqual(h.operation()['status'],'conflict')

    async def test_active_hp_mp_allowed_but_owner_generation_or_pocket_raw_changes_conflict(self):
        h=await self.host()
        h.world['clock']={'server_tick':1}
        active=bytes((0,0))+bytes.fromhex(raw())[2:]
        h.owner(b'\x67'+active)
        await h.transfer_storage_pet(h.pet_body())
        h.owner(b'\xbd\x00\x0a'+struct.pack('<H',11))
        h.owner(b'\xbd\x00\x0b'+struct.pack('<H',12))
        self.assertEqual(h.operation()['status'],'pending')
        h.evidence()[0]();h.evidence()[1]()
        self.assertEqual(h.operation()['status'],'confirmed')
        h=await self.host();await h.transfer_storage_pet(h.pet_body())
        # A raw equal replacement still changes the non-target generation.
        h.owner(b'\x67'+bytes.fromhex(raw(slot=0)))
        self.assertEqual(h.operation()['status'],'conflict')

    async def test_old_pet_timer_cannot_revoke_new_pet_or_another_entry(self):
        h=await self.host();await h.transfer_storage_pet(h.pet_body())
        old=h.storage_pet_pending;context=h._storage_context
        h.receive(b'\xf8\x07\x06')
        await h.transfer_storage_pet(h.pet_body('next'))
        current=h.storage_pet_pending
        await self.expire(h,2)  # completed read + old pet, not current timer
        self.assertIs(h.storage_pet_pending,current)
        self.assertFalse(h._recover_storage(context,old))
        self.assertEqual(h.client.zone.aborts,0)
        h.set_phase('offline');h.phase,h.ready='online',True
        h.client.zone=FakeConnection();h.reset_storage_entry();h.reset_owner_pet_entry()
        h._finish_storage_pet(old,abnormal=True)
        self.assertFalse(h._recover_storage(context,old))
        self.assertEqual(h.client.zone.aborts,0)

    async def test_all_warehouse_owners_block_pet_preparation(self):
        for name in ('storage_pending','storage_gold_pending','storage_purchase_pending','storage_item_pending'):
            h=await self.host();setattr(h,name,{})
            with self.assertRaises(ValueError):await h.transfer_storage_pet(h.pet_body())
            setattr(h,name,None)
            self.assertEqual(len(h.client.zone.sent),1)

    async def test_actual_wait_timeout_partial_cancel_and_unwritten_packet(self):
        h=await self.host()
        async def suspend():await asyncio.Event().wait()
        h.client.zone.after=suspend
        real_wait=asyncio.wait_for
        async def short(coro,timeout):return await real_wait(coro,0.002)
        with patch('storage_pet_session.asyncio.wait_for',short):
            result=await h.transfer_storage_pet(h.pet_body())
        self.assertEqual(result['status'],'unconfirmed');self.assertEqual(h.client.zone.aborts,1)
        h=await self.host();entered=asyncio.Event()
        async def cut():
            h.evidence()[0]();entered.set();await asyncio.Event().wait()
        h.client.zone.after=cut
        sending=asyncio.create_task(h.transfer_storage_pet(h.pet_body()))
        await entered.wait();sending.cancel()
        with self.assertRaises(asyncio.CancelledError):await sending
        self.assertTrue(h.operation()['destination_observed'])
        self.assertEqual(h.operation()['status'],'unconfirmed')
        h=await self.host()
        async def before():h.receive(b'\xf8\x07\x06')
        h.client.zone.before=before
        result=await h.transfer_storage_pet(h.pet_body())
        self.assertEqual(result['status'],'unconfirmed')
        self.assertEqual(len(h.client.zone.sent),1)


class StandalonePetTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        import test_storage_integration as integration
        from standalone import StandaloneBridge
        if issubclass(StandaloneBridge, StoragePetSession):
            # Once integrated, exercise the production host without hook shims.
            PetBridge = StandaloneBridge
        else:
            class PetBridge(StoragePetSession, StandaloneBridge):
                def _storage_pet_policy(self, resource):
                    return dict(duration_type=0,duration=0,restrict_type=2) if resource==208 else None
                def observe_owner_pet(self, body, t):
                    before,context=self.owner_pets,self.owner_pet_context
                    parsed=super().observe_owner_pet(body,t)
                    after=self.owner_pets
                    if (after is not before and context is self.owner_pet_context
                            and self._owner_pet_current() and after.snapshot()['last_sequence']==self.skill_rx_seq):
                        self.observe_storage_pet_owner(body,before,after)
                    return parsed
                async def on_packet(self, body, t):
                    await super().on_packet(body,t)
                    # Test-only root-required hook, after real full inventory reduction.
                    if body[0]==0x68 and self.storage_pet_pending is not None:
                        self._recover_storage(self._storage_context,self.storage_pet_pending)
                    self.check_storage_pet_continuity()
        with patch('test_standalone.StandaloneBridge',PetBridge):
            await integration.StorageIntegrationTests.asyncSetUp(self)
        self.b.world['player'].update(name='arlen1707',type=0,gold=9000,hp=100,max_hp=100,status=0)
        self.b.world.update(skills=[],skill_points=1,skills_snapshot_complete=True,
                            quests={},quests_snapshot_complete=True,pets_snapshot_complete=True,initial_sections={})
        self.b.seen=set(REQUIRED);self.b.reset_owner_pet_entry()
        await self.b.on_packet(b'\x67'+bytes.fromhex(raw()),90)
        self.b.pet_snapshot.finish()
        self.b.gold_context=(self.b.epoch,self.b.client,self.b.world)
        await integration.StorageIntegrationTests.open(self)
        await self.b.on_packet(integration.LIST,100)

    async def asyncTearDown(self):
        import test_storage_integration as integration
        await integration.StorageIntegrationTests.asyncTearDown(self)

    def intent(self):
        b=self.b;row=b.world['pets']['1:5']
        return dict(epoch=b.epoch,request_id='standalone-pet',session_id=b.storage_session_id,
            generation=b.storage_generation,revision=b.storage_state.revision,direction='deposit',source_slot=5,
            expected_source={key:row[key] for key in ('record_hex','generation','projection_revision')})

    async def test_real_standalone_f8_owner_and_shared_gates(self):
        await self.b.transfer_storage_pet(self.intent())
        self.assertEqual(self.sent[-1],bytes.fromhex('f707060105'))
        for gate in (self.b.check_shop_idle,self.b._pet_summon_other_idle,self.b._pet_revive_other_idle):
            with self.assertRaises(ValueError):gate()
        await self.b.on_packet(b'\xf8\x07\x01\x00'+bytes.fromhex(raw()),101)
        self.assertEqual(self.b.storage_pet_operation_view()['status'],'pending')
        await self.b.on_packet(b'\x91\x05',102)
        self.assertEqual(self.b.storage_pet_operation_view()['status'],'confirmed')
        self.assertNotIn('1:5',self.b.world['pets'])
        self.assertFalse(self.b.storage_state.complete)

    async def test_real_full68_does_not_ack(self):
        await self.b.transfer_storage_pet(self.intent())
        await self.b.on_packet(b'\xf8\x07\x01\x00'+bytes.fromhex(raw()),101)
        await self.b.on_packet(bytes.fromhex('680000'),102)
        row=self.b.storage_pet_operation_view()
        self.assertEqual(row['status'],'unconfirmed');self.assertTrue(row['destination_observed'])
        self.assertFalse(row['source_observed']);self.assertTrue(self.aborted)

    async def test_real_non_target_inventory_drift_conflicts(self):
        await self.b.transfer_storage_pet(self.intent())
        await self.b.on_packet(b'\x85\x00\x01'+struct.pack('<HHBBIBB',5904,1,0,0,0,0,0),101)
        self.assertEqual(self.b.storage_pet_operation_view()['status'],'conflict')
        self.assertTrue(self.aborted)
        self.assertEqual(self.b.world['inventory']['pocket']['0']['item'],5904)

    async def test_actual_standalone_logout_requires_explicit_history_clear(self):
        from standalone import StandaloneBridge
        # Do not place a logout override ahead of the real host in this fixture.
        self.assertNotIn('logout', StoragePetSession.__dict__)
        self.assertIs(type(self.b).logout, StandaloneBridge.logout)
        await self.b.transfer_storage_pet(self.intent())
        await self.b.on_packet(b'\xf8\x07\x06',101)
        self.assertEqual(len(self.b.storage_pet_operations_view()),1)
        # Disable only the explicit hook. This works both before and after root
        # adds the production call, and demonstrates why host wiring is needed.
        with patch.object(self.b, 'clear_storage_pet_history'):
            await self.b.logout()
        self.assertIsNotNone(self.b._storage_pet_result)
        self.assertEqual(len(self.b.storage_pet_requests),1)
        self.assertIsNone(self.b.storage_pet_operation_view())  # hidden, not cleared
        # Root must perform this inside successful logout's own lock, after
        # set_phase('offline'). This isolated test does not claim that wiring.
        async with self.b.request_lock:
            self.b.clear_storage_pet_history()
        self.assertEqual(self.b.storage_pet_requests,{})
        self.assertIsNone(self.b.storage_pet_pending)
        self.assertIsNone(self.b._storage_pet_result)
        self.assertIsNone(self.b._storage_pet_character)

    async def test_stale_selection_guard_preserves_active_pet_receipt(self):
        await self.b.transfer_storage_pet(self.intent())
        token=self.b.storage_pet_pending
        receipt=deepcopy(self.b.storage_pet_requests)
        result=deepcopy(self.b._storage_pet_result)
        epoch,world,client=self.b.epoch,self.b.world,self.b.client
        with patch.object(self.b,'clear_storage_pet_history',
                          wraps=self.b.clear_storage_pet_history) as clear:
            with self.assertRaises(ValueError):
                await self.b.logout(selection_guard={'epoch':epoch-1,'selection_id':0})
            clear.assert_not_called()
        self.assertIs(self.b.storage_pet_pending,token)
        self.assertEqual(self.b.storage_pet_requests,receipt)
        self.assertEqual(self.b._storage_pet_result,result)
        self.assertEqual(self.b.epoch,epoch)
        self.assertIs(self.b.world,world);self.assertIs(self.b.client,client)
        self.assertEqual(self.b.storage_pet_operation_view()['status'],'pending')


if __name__ == '__main__':unittest.main()
