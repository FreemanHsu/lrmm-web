"""Offline owner/reducer integration with real durable files in temp directories."""
import _paths
import asyncio
from copy import deepcopy
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from client import ProtocolError
from dialogs import DialogSession
from entry import map_entry
from pet_snapshot import PetSnapshot
from shop_catalog_session import ShopCatalogSession
from starter_reward_session import StarterRewardSession
from test_starter_reward_snapshot_adapter import Host as SnapshotHost, entry_packet
from test_starter_reward_snapshot import manifest, pet_packet


class Sender:
    def __init__(self, character):
        self.character = character
        self.aborts = 0
        self.zone = SimpleNamespace(writer=SimpleNamespace(transport=self))
        self.calls = []
        self.writes = []
        self.before = asyncio.Event()
        self.proceed = asyncio.Event()
        self.proceed.set()
        self.drained = asyncio.Event()
        self.drained.set()
        self.during_guard = None
        self.fail_after_write = False

    def abort(self):
        self.aborts += 1

    async def send_guarded(self, payload, guard):
        self.calls.append(payload)
        self.before.set()
        await self.proceed.wait()
        if self.during_guard:
            self.during_guard()
        if not guard():
            raise ProtocolError('guard rejected')
        self.writes.append(payload)  # No await after guard, as in Connection.
        await self.drained.wait()
        if self.fail_after_write:
            raise OSError('synthetic send failure')


class Host(StarterRewardSession, SnapshotHost):
    def __init__(self, path):
        SnapshotHost.__init__(self)
        self.client = Sender(self.client.character)
        self.tasks = set()
        self.events = []
        self.request_lock = asyncio.Lock()
        self.width = self.height = 256
        self.flags = bytes(65536)
        self.inventory_intent = None
        self.shop_session = ShopCatalogSession()
        self.blockers = set()
        self.init_starter_reward_session(path)
        self.install_entry(7)
        self.complete()
        self.open_menu()

    def emit(self, event, **kwargs):
        if hasattr(self, 'events'):
            self.events.append((event, kwargs))

    def task(self, coro):
        task = asyncio.create_task(coro)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        return task

    def check_skill_idle(self):
        if 'skill' in self.blockers:
            raise ValueError('skill pending')

    def check_shop_purchase_idle(self):
        if 'purchase' in self.blockers:
            raise ValueError('purchase pending')

    def check_pet_summon_idle(self):
        if 'summon' in self.blockers:
            raise ValueError('summon pending')

    def check_pet_revive_idle(self):
        if 'revive' in self.blockers:
            raise ValueError('revive pending')

    def set_phase(self, phase, **kwargs):
        if phase != 'online':
            self.invalidate_starter_reward('disconnected')
            self.entry_generation += 1
            self.invalidate_starter_snapshot_context()
            self.invalidate_owner_pet_context()
            self.invalidate_quest_context()
        self.phase = phase

    def install_entry(self, epoch, destination=False, new_client=False, title=0):
        if new_client:
            self.client = Sender(self.client.character)
        self.epoch = epoch
        self.entry_generation += 1
        body = bytearray(entry_packet())
        if destination:
            struct.pack_into('<H', body, 7 + 14, 57)
            body[7 + 16:7 + 18] = bytes((90, 110))
        struct.pack_into('<H', body, 7 + 104, title)
        body = bytes(body)
        self.world = map_entry(body, 0)
        self.world.update(inventory={'pocket': {}, 'equipment': {}},
                          pets_snapshot_complete=False, skills=[], skill_points=None,
                          skills_snapshot_complete=False, pickup_pending={}, combat={'target': None})
        self.world['player'].update(hp=16, max_hp=16)
        cell = self.world['player']['cell']
        self.latest = {0: {'cell': cell, 'target': cell, 'position_valid': True}}
        self.pet_snapshot = PetSnapshot()
        self.seen = {0x66}
        self.gold_context = self.epoch, self.client, self.world
        self.phase = 'online'
        self.ready = self.loaded = True
        self.reset_owner_pet_entry()
        self.reset_quest_entry()
        self.reset_starter_snapshot_entry(body)
        self.dialog_session = DialogSession()
        self.reset_starter_reward_entry()

    def open_menu(self):
        self.world['entities']['5:1'] = dict(kind=5, id=1, resource=383, cell=[134, 151])
        flow = self.dialog_session
        flow.request('menu', 1, 383)
        flow.receive(dict(npc=1, options=[dict(id=2, text='奖励', text_encoding_valid=True)]), 383)

    def receive(self, body, observe=True):
        SnapshotHost.receive(self, body, observe)
        if observe:
            self.observe_starter_reward_packet(body)
            self.compare_starter_reward_entry()

    def request(self, identity='reward'):
        candidate = self.starter_reward_summary()['candidate']
        if candidate is None:
            raise AssertionError(self.starter_reward_summary())
        return dict(candidate, request_id=identity)

    def reward_entry(self, epoch=8, omit=None, new_client=False, match=False):
        self.install_entry(epoch, destination=True, new_client=new_client, title=1 if match else 0)
        for i, resource in enumerate((208, 208, 208, 341, 327, 278)):
            self.receive(pet_packet(i, resource, i))
        inventory = bytearray((0x68, len(manifest()['item_calls'])))
        for slot, call in enumerate(manifest()['item_calls']):
            inventory.extend(bytes((slot,)) + struct.pack('<HHBBIBB', call['resource'],
                call['expected_quantity'], 0, 0, 0x12345678 if call['resource'] == 8326 else 0, 0, 0))
        inventory.append(0)
        for packet in (bytes(inventory) if match else b'\x68\0\0', b'\x4a\0', b'\x46\0\0', b'\x43\0\0'):
            if packet[0] != omit:
                self.receive(packet)
        # Full inventories are installed through the real68 codec, then deltas
        # can arrive afterwards. Tests intentionally compare at first FULL state.


class StarterRewardSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name).resolve() / 'starter.json'
        self.host = Host(self.path)
        self.hosts = [self.host]

    async def asyncTearDown(self):
        for host in self.hosts:
            tasks = list(host.tasks)
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        self.temp.cleanup()

    def disk(self):
        return json.loads(self.path.read_bytes())

    async def blocked_action(self, mutation):
        host = self.host
        request = host.request()
        host.client.proceed.clear()
        action = asyncio.create_task(host.starter_reward_action(request))
        await host.client.before.wait()
        mutation()
        host.client.proceed.set()
        result = await action
        self.assertEqual(result['delivery']['state'], 'not_sent')
        self.assertEqual(host.client.writes, [])
        return result

    async def test_single_wire_prepare_mark_before_write_and_no_dialog_request(self):
        host = self.host
        obj = host.request()
        writes = []
        original = host.starter_reward_journal._store.write
        def write(value):
            writes.append((value['operations'][0]['delivery']['state'], len(host.client.writes)))
            return original(value)
        with patch.object(host.starter_reward_journal._store, 'write', side_effect=write):
            result = await host.starter_reward_action(obj)
        self.assertEqual(writes, [('prepared', 0), ('may_have_sent', 0)])
        self.assertEqual(host.client.writes, [b'\xa6\x01\0\x02\0'])
        self.assertEqual(result['delivery']['state'], 'may_have_sent')
        self.assertIsNone(host.dialog_session.pending)
        self.assertEqual(set(host.dialog_session.requests), {'menu'})
        self.assertEqual(self.disk()['tombstone'], 'reward')

    async def test_same_id_original_envelope_after_epoch_change_is_read_only(self):
        host = self.host
        obj = host.request()
        await host.starter_reward_action(obj)
        host.invalidate_starter_reward('entry_changed')
        host.epoch += 1
        before = self.path.read_bytes()
        with patch.object(host.starter_reward_journal._store, 'write') as write:
            result = await host.starter_reward_action(obj)
            write.assert_not_called()
        self.assertEqual(result['intent'], obj)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(len(host.client.calls), 1)
        for field, bad in (('epoch', host.epoch), ('expected_resource', 383.0),
                           ('revision', True), ('npc_key', '5:2'), ('baseline_digest', '0' * 64)):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    await host.starter_reward_action(dict(obj, **{field: bad}))
        with self.assertRaises(ValueError):
            await host.starter_reward_action(dict(obj, request_id='new'))

    async def test_http_cancel_before_guard_owner_continues_once(self):
        host = self.host
        obj = host.request()
        host.client.proceed.clear()
        action = asyncio.create_task(host.starter_reward_action(obj))
        await host.client.before.wait()
        self.assertEqual(host.starter_reward_journal.get('reward')['delivery']['state'], 'prepared')
        action.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await action
        self.assertFalse(host._starter_reward_operation['task'].cancelled())
        cached = await host.starter_reward_action(obj)
        self.assertEqual(cached['delivery']['state'], 'prepared')
        host.client.proceed.set()
        result = await host._starter_reward_operation['task']
        self.assertEqual(result['delivery']['state'], 'may_have_sent')
        self.assertEqual(len(host.client.writes), 1)

    async def test_http_cancel_during_drain_and_owner_cancel_keep_tombstone(self):
        host = self.host
        host.client.drained.clear()
        action = asyncio.create_task(host.starter_reward_action(host.request()))
        await host.client.before.wait()
        await asyncio.sleep(0)
        action.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await action
        host._starter_reward_operation['task'].cancel()
        with self.assertRaises(asyncio.CancelledError):
            await host._starter_reward_operation['task']
        receipt = host.starter_reward_journal.get('reward')
        self.assertEqual(receipt['delivery']['state'], 'may_have_sent')
        self.assertEqual(receipt['source']['reason'], 'cancelled')
        self.assertEqual(len(host.client.writes), 1)

    async def test_logout_pre_mark_prevents_queued_send(self):
        await self.blocked_action(lambda: self.host.invalidate_starter_reward('logout'))
        self.assertEqual(self.host.client.aborts, 0)

    async def test_guard_rechecks_all_five_coordinates_and_npc_identity(self):
        cases = ('epoch', 'client', 'world', 'zone', 'generation', 'entity', 'cell', 'menu', 'baseline', 'life', 'range')
        for index, case in enumerate(cases):
            with self.subTest(case=case):
                host = Host(Path(self.temp.name).resolve() / f'{index}.json')
                self.hosts.append(host)
                obj, sender = host.request(), host.client
                sender.proceed.clear()
                action = asyncio.create_task(host.starter_reward_action(obj))
                await sender.before.wait()
                if case == 'epoch': host.epoch += 1
                elif case == 'client': host.client = Sender(sender.character)
                elif case == 'world': host.world = deepcopy(host.world)
                elif case == 'zone': host.client.zone = object()
                elif case == 'generation': host.entry_generation += 1
                elif case == 'entity': host.world['entities']['5:1'] = deepcopy(host.world['entities']['5:1'])
                elif case == 'cell': host.world['entities']['5:1']['cell'][0] += 1
                elif case == 'menu': host.dialog_session.close()
                elif case == 'baseline': host.receive(b'\xbe\x01\0\0\0')
                elif case == 'life': host.world['player']['hp'] = 0
                else: host.latest[0]['target'] = [230, 230]
                sender.proceed.set()
                result = await action
                self.assertEqual(result['delivery']['state'], 'not_sent')
                self.assertEqual(sender.writes, [])
                self.assertEqual(sender.aborts, 0)

    async def test_all_shared_blockers_initial_and_guard(self):
        for blocker in ('skill', 'purchase', 'summon', 'revive'):
            self.host.blockers.add(blocker)
            self.assertFalse(self.host.starter_reward_summary()['available'])
            self.host.blockers.clear()
        await self.blocked_action(lambda: self.host.blockers.add('purchase'))

    async def test_candidate_requires_real43_and_unique_current_menu_and_alive(self):
        host = self.host
        host.install_entry(8)
        host.complete(omit=0x43)
        host.open_menu()
        self.assertFalse(host.starter_reward_summary()['available'])
        host.receive(b'\x43\0\0')
        self.assertTrue(host.starter_reward_summary()['available'])
        host.dialog_session.dialog['options'].append(dict(id=2))
        self.assertFalse(host.starter_reward_summary()['available'])

    async def test_observe_success_only_whitelist_raw67_and_rx_floor(self):
        host = self.host
        await host.starter_reward_action(host.request())
        self.assertFalse(host.observe_starter_reward_packet(b'\x57\x01\0'))
        for packet in (b'\x85\0\0', pet_packet(0, 208), b'\x42\xa1\0\x02', b'\x57\x01\0'):
            host.receive(packet)
        stored = self.disk()['operations'][0]['source']
        self.assertEqual([event['kind'] for event in stored['events']], ['85', '67', '42', '57'])
        self.assertEqual(stored['events'][1]['payload']['record_hex'], pet_packet(0, 208)[1:].hex())
        before = self.path.read_bytes()
        for packet in (b'\x43\0\0', b'\xbe\0\0\0\0', b'\xf3\0\0\0', b'\x68\0\0'):
            self.assertFalse(host.observe_starter_reward_packet(packet))
        self.assertFalse(host.observe_starter_reward_packet(b'\x57\x01\0'))
        self.assertEqual(before, self.path.read_bytes())

    async def test_source_after_boundary_cannot_append_or_abort_new_zone(self):
        host = self.host
        sender = host.client
        sender.drained.clear()
        action = asyncio.create_task(host.starter_reward_action(host.request()))
        await sender.before.wait()
        await asyncio.sleep(0)
        host.invalidate_starter_reward('entry_changed')
        host.install_entry(8, destination=True, new_client=True)
        sender.fail_after_write = True
        sender.drained.set()
        await action
        host.receive(b'\x57\x01\0')
        receipt = host.starter_reward_journal.get('reward')
        self.assertEqual(receipt['source']['reason'], 'entry_changed')
        self.assertEqual(receipt['source']['observation_count'], 0)
        self.assertEqual(host.client.aborts, 0)
        self.assertEqual(sender.aborts, 0)

    async def test_storage_prepare_mark_observe_and_seal_failures_lock_without_world_rollback(self):
        for index, point in enumerate(('prepare', 'mark', 'observe', 'seal')):
            with self.subTest(point=point):
                host = Host(Path(self.temp.name).resolve() / f'fault{index}.json')
                self.hosts.append(host)
                obj = host.request()
                if point in ('observe', 'seal'):
                    await host.starter_reward_action(obj)
                original = host.starter_reward_journal._store.write
                def fail(value):
                    if point == 'mark' and value['operations'][0]['delivery']['state'] == 'prepared':
                        return original(value)
                    raise OSError('synthetic durable failure')
                with patch.object(host.starter_reward_journal._store, 'write', side_effect=fail):
                    if point == 'prepare':
                        with self.assertRaises(OSError):
                            await host.starter_reward_action(obj)
                    elif point == 'mark': await host.starter_reward_action(obj)
                    elif point == 'observe': host.receive(b'\x57\x01\0')
                    else: host.invalidate_starter_reward('logout')
                self.assertTrue(host.starter_reward_summary()['storage_fault'])
                with self.assertRaises(ValueError): host.check_starter_reward_idle()
                if point == 'observe': self.assertEqual(host.world['player']['nickname'], 1)
                if point in ('prepare', 'mark'): self.assertEqual(host.client.writes, [])
                if point == 'mark':
                    self.assertEqual(host.starter_reward_journal.get('reward')['delivery']['state'], 'may_have_sent')

    async def test_observer_projection_failure_latches_only_reward_world_kept(self):
        host = self.host
        await host.starter_reward_action(host.request())
        host.skill_rx_seq += 1
        self.assertFalse(host.observe_starter_reward_packet(b'\x57\x01\0'))
        self.assertEqual(host._starter_reward_fault, 'observation_unavailable')
        self.assertEqual(host.world['player']['nickname'], 0)
        with self.assertRaises(ValueError): host.check_starter_reward_idle()
        host.receive(b'\x57\x02\0')
        self.assertEqual(host.world['player']['nickname'], 2)
        self.assertEqual(self.disk()['operations'][0]['source']['events'], [])

    async def test_post_first_full_stage_missing43_and_second_map_not_reentry(self):
        host = self.host
        await host.starter_reward_action(host.request())
        host.invalidate_starter_reward('entry_changed')
        host.reward_entry(omit=0x43)
        receipt = host.starter_reward_journal.get('reward')
        self.assertIsNone(receipt['postcondition']['destination_entry'])
        host.receive(b'\x43\0\0')
        receipt = host.starter_reward_journal.get('reward')
        self.assertEqual(receipt['postcondition']['destination_entry']['state'], 'mismatch')
        self.assertTrue(receipt['blocks_actions'])
        revision = receipt['operation_revision']
        host.receive(b'\x57\x01\0')
        self.assertEqual(host.starter_reward_journal.get('reward')['operation_revision'], revision)
        host.invalidate_starter_reward('entry_changed')
        host.install_entry(9, destination=True)
        self.assertIsNone(host._starter_reward_post_entry)
        host.complete()
        self.assertIsNone(host.starter_reward_journal.get('reward')['postcondition']['reentry'])
        host.invalidate_starter_reward('logout')
        host.install_entry(10, destination=True, new_client=True)
        host.complete()
        self.assertIsNotNone(host.starter_reward_journal.get('reward')['postcondition']['reentry'])

    async def test_restart_receipt_no_automatic_send_and_filtered_summary(self):
        host = self.host
        obj = host.request()
        await host.starter_reward_action(obj)
        restored = Host(self.path)
        self.hosts.append(restored)
        restored.install_entry(8, new_client=True)
        restored.complete()
        receipt = await restored.starter_reward_action(obj)
        self.assertTrue(receipt['prior_session'])
        self.assertEqual(receipt['source']['reason'], 'restart')
        self.assertEqual(restored.client.calls, [])
        self.assertEqual(restored.starter_reward_epoch_high_water, 8)
        restored.client.character['name'] = 'someone_else'
        self.assertEqual(restored.starter_reward_summary()['operations'], [])

    async def test_epoch_failure_does_not_interrupt_lifecycle_or_retry_store(self):
        host = self.host
        host.epoch = 8
        with patch.object(host.starter_reward_journal._store, 'write', side_effect=OSError('fault')) as write:
            self.assertFalse(host.advance_starter_reward_epoch())
            host.invalidate_starter_reward('logout')
            self.assertFalse(host.advance_starter_reward_epoch())
            self.assertEqual(write.call_count, 1)


    async def test_complete_destination_and_reentry_match_keep_source_and_tombstone_independent(self):
        host = self.host
        obj = host.request()
        await host.starter_reward_action(obj)
        host.receive(b'\x57\x01\0')
        host.invalidate_starter_reward('entry_changed')
        source = deepcopy(host.starter_reward_journal.get('reward')['source'])
        host.reward_entry(match=True, omit=0x43)
        self.assertIsNone(host.starter_reward_journal.get('reward')['postcondition']['destination_entry'])
        host.receive(b'\x43\0\0')
        receipt = host.starter_reward_journal.get('reward')
        self.assertEqual(receipt['postcondition']['destination_entry']['state'], 'visible_targets_match')
        self.assertFalse(receipt['blocks_actions'])
        host.check_starter_reward_idle()
        self.assertTrue(receipt['prevents_profile_repeat'])
        self.assertEqual(receipt['persistence']['state'], 'unverified')
        self.assertEqual(receipt['source'], source)
        host.invalidate_starter_reward('logout')
        host.reward_entry(epoch=9, match=True, new_client=True)
        receipt = host.starter_reward_journal.get('reward')
        self.assertEqual(receipt['postcondition']['reentry']['state'], 'visible_targets_match')
        self.assertEqual(receipt['source'], source)
        self.assertEqual(receipt['delivery']['state'], 'may_have_sent')
        with self.assertRaises(ValueError):
            await host.starter_reward_action(dict(obj, request_id='never_repeat'))

    async def test_owner_cancel_before_mark_is_not_sent_and_new_explicit_id_can_work(self):
        host = self.host
        host.client.proceed.clear()
        action = asyncio.create_task(host.starter_reward_action(host.request()))
        await host.client.before.wait()
        host._starter_reward_operation['task'].cancel()
        with self.assertRaises(asyncio.CancelledError): await action
        self.assertEqual(host.starter_reward_journal.get('reward')['delivery']['state'], 'not_sent')
        self.assertEqual(host.client.writes, [])
        host.dialog_session = DialogSession()
        host.open_menu()
        host.client.proceed.set()
        result = await host.starter_reward_action(host.request('new_explicit'))
        self.assertEqual(result['delivery']['state'], 'may_have_sent')
        self.assertEqual(len(host.client.writes), 1)

    async def test_send_failure_resync_aborts_original_despite_generation_invalidation(self):
        host = self.host
        host.client.fail_after_write = True
        old_generation = host.entry_generation
        result = await host.starter_reward_action(host.request())
        self.assertEqual(result['source']['reason'], 'send_failed')
        self.assertEqual(host.phase, 'reconnecting')
        self.assertGreater(host.entry_generation, old_generation)
        self.assertEqual(host.client.aborts, 1)
        self.assertEqual(len(host.client.calls), 1)

    async def test_phase_callback_replacing_zone_world_or_epoch_never_aborts(self):
        for index, field in enumerate(('zone', 'world', 'epoch', 'client')):
            with self.subTest(field=field):
                host = Host(Path(self.temp.name).resolve() / f'replace{index}.json')
                self.hosts.append(host)
                sender = host.client
                sender.fail_after_write = True
                original = host.set_phase
                def replacement(phase, **kwargs):
                    original(phase, **kwargs)
                    if field == 'zone': host.client.zone = object()
                    elif field == 'world': host.world = deepcopy(host.world)
                    elif field == 'epoch': host.epoch += 1
                    else: host.client = Sender(sender.character)
                host.set_phase = replacement
                await host.starter_reward_action(host.request())
                self.assertEqual(sender.aborts, 0)
                if field == 'client': self.assertEqual(host.client.aborts, 0)

    async def test_timeout_only_seals_and_resyncs_current_source_no_resend(self):
        host = self.host
        with patch('starter_reward_session.SOURCE_TIMEOUT', 0):
            await host.starter_reward_action(host.request())
            await asyncio.gather(*list(host.tasks))
        receipt = host.starter_reward_journal.get('reward')
        self.assertEqual(receipt['source']['reason'], 'timeout')
        self.assertEqual(host.client.aborts, 1)
        self.assertEqual(len(host.client.writes), 1)

    async def test_first_incomplete_reentry_cannot_be_relabelled_by_next_same_client_map(self):
        host = self.host
        await host.starter_reward_action(host.request())
        host.invalidate_starter_reward('logout')
        host.install_entry(8, destination=True, new_client=True)
        host.complete(omit=0x43)
        self.assertIsNotNone(host._starter_reward_post_entry)
        host.invalidate_starter_reward('entry_changed')
        host.install_entry(9, destination=True)
        self.assertIsNone(host._starter_reward_post_entry)
        host.complete()
        self.assertIsNone(host.starter_reward_journal.get('reward')['postcondition']['reentry'])

    async def test_postcondition_storage_failure_preserves_completed_world(self):
        host = self.host
        await host.starter_reward_action(host.request())
        host.invalidate_starter_reward('entry_changed')
        host.reward_entry(match=True, omit=0x43)
        with patch.object(host.starter_reward_journal._store, 'write', side_effect=OSError('post fault')):
            host.receive(b'\x43\0\0')
        self.assertEqual(len(host.world['pets']), 6)
        self.assertTrue(host.world['quests_snapshot_complete'])
        self.assertTrue(host.starter_reward_summary()['storage_fault'])
        self.assertIsNone(host.starter_reward_journal.get('reward')['postcondition']['destination_entry'])

    async def test_extra_fields_strict_numbers_and_identity_are_not_candidate_authority(self):
        host = self.host
        obj = host.request()
        for mutated in (dict(obj, choice=2), dict(obj, epoch=True), dict(obj, revision=1.0),
                        dict(obj, expected_resource=True), dict(obj, baseline_digest='A' * 64)):
            with self.assertRaises(ValueError): await host.starter_reward_action(mutated)
        self.assertFalse(self.path.exists())
        host.client.character['slot'] = 0
        self.assertFalse(host.starter_reward_summary()['available'])
        self.assertEqual(host.client.calls, [])

    async def test_movement_inventory_combat_and_dialog_reservations_each_block(self):
        host = self.host
        mutations = ((host, 'pending', {}), (host, 'inventory_intent', object()),
                     (host.dialog_session, 'pending', {}), (host.dialog_session, 'uncertain', True),
                     (host.shop_session, 'pending', {}), (host.shop_session, 'uncertain', True))
        for owner, key, value in mutations:
            original = getattr(owner, key)
            setattr(owner, key, value)
            self.assertFalse(host.starter_reward_summary()['available'], key)
            setattr(owner, key, original)
        for field in ('pickup_pending', 'combat'):
            original = host.world[field]
            host.world[field] = {'x': 1} if field == 'pickup_pending' else {'target': 'monster'}
            self.assertFalse(host.starter_reward_summary()['available'], field)
            host.world[field] = original
        self.assertTrue(host.starter_reward_summary()['available'])


    async def test_local_observer_fault_only_recovers_on_durable_full_new_client_reentry_match(self):
        host = self.host
        await host.starter_reward_action(host.request())
        host.skill_rx_seq += 1
        host.observe_starter_reward_packet(b'\x57\x01\0')  # Not applied: fail closed.
        host.invalidate_starter_reward('entry_changed')
        host.reward_entry(match=True)
        self.assertEqual(host.starter_reward_journal.get('reward')['postcondition']['destination_entry']['state'],
                         'visible_targets_match')
        self.assertEqual(host._starter_reward_fault, 'observation_unavailable')
        with self.assertRaises(ValueError): host.check_starter_reward_idle()
        host.invalidate_starter_reward('logout')
        host.reward_entry(epoch=9, match=True, new_client=True, omit=0x43)
        self.assertEqual(host._starter_reward_fault, 'observation_unavailable')
        source = host.starter_reward_journal.get('reward')['source']
        host.receive(b'\x43\0\0')
        self.assertIsNone(host._starter_reward_fault)
        host.check_starter_reward_idle()
        result = host.starter_reward_journal.get('reward')
        self.assertEqual(result['source'], source)
        self.assertEqual(result['source']['state'], 'sealed')
        self.assertEqual(result['delivery']['state'], 'may_have_sent')
        self.assertTrue(result['prevents_profile_repeat'])

    async def test_local_observer_fault_is_not_cleared_by_complete_reentry_mismatch(self):
        host = self.host
        await host.starter_reward_action(host.request())
        host.skill_rx_seq += 1
        host.observe_starter_reward_packet(b'\x57\x01\0')
        host.invalidate_starter_reward('logout')
        host.reward_entry(epoch=8, match=False, new_client=True)
        self.assertEqual(host.starter_reward_journal.get('reward')['postcondition']['reentry']['state'], 'mismatch')
        self.assertEqual(host._starter_reward_fault, 'observation_unavailable')
        with self.assertRaises(ValueError): host.check_starter_reward_idle()

    async def test_stale_epoch_below_journal_water_has_no_candidate(self):
        host = self.host
        host.starter_reward_journal.advance_epoch(host.epoch + 1)
        self.assertFalse(host.starter_reward_summary()['available'])
        self.assertEqual(host.client.calls, [])
