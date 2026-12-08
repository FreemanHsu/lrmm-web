"""Offline actual Standalone packet/lifecycle and Connection write-lock tests.

The adapter supplies only root's pending MRO/dialog/packet hooks and the bounded
NPC policy. All assets and A7 packets are synthetic; no network or credentials.
"""
import _paths
import asyncio
from copy import deepcopy
from itertools import permutations
import json
import struct
import unittest
from unittest.mock import patch

import standalone
from standalone import StandaloneBridge
from skill_learning_session import SkillLearningSession
from dialogs import DialogSession
import test_standalone
import test_pet_summon_session as fixture

WIRED = issubclass(StandaloneBridge, SkillLearningSession)
Base = StandaloneBridge if WIRED else type('LearningSessionBridge', (SkillLearningSession, StandaloneBridge), {})


class LearningBridge(Base):
    def _skill_learning_profile(self, skill):
        return (dict(skill=1, prerequisite_group=0, learning_gold=3000, learning_sp=0)
                if type(skill) is int and skill == 1 else None)

    def publish_dialog(self, result=None):
        super().publish_dialog(result)
        if not WIRED:
            self.observe_skill_learning_dialog(result)

    async def on_packet(self, body, timestamp):
        await super().on_packet(body, timestamp)
        if not WIRED and self.world:
            self.observe_skill_learning(body, self.skill_rx_seq)
            self.check_skill_learning_continuity()


def dialog(*options, npc=32, text='合成原菜单'):
    items = [(0, text), *((n, str(n)) for n in options)]
    return struct.pack('<BHB', 0xa7, npc, len(items)) + b''.join(
        struct.pack('<H', n) + value.encode('gb18030') + b'\0' for n, value in items)


def gold(value=9000):
    return b'\xbe' + struct.pack('<I', value)


def points(value=5):
    return b'\x46' + struct.pack('<H', value)


def learned(skill=1, level=0, allocated=0):
    return b'\x49' + struct.pack('<BBH4x', skill, level, allocated)


class _SkillLearningSessionFixture(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        with patch.object(test_standalone, 'StandaloneBridge', LearningBridge):
            await fixture.PetSummonSessionTests.asyncSetUp(self)
        self.policy = patch.dict(standalone.POLICY, {267: dict(open='read_only',
            choices={n: 'read_only' for n in (53, 72, 82, 121, 202)})})
        self.policy.start()
        self.b.world['map'] = '057'
        cell = list(self.b.latest[0]['cell'])
        self.b.world['entities']['5:32'] = dict(id=32, kind=5, resource=267, cell=cell)
        await self.receive(b'\x4a\x00')
        await self.receive(points())
        await self.receive(gold(12000))
        self.menu_index = 0
        self.frames.clear()
        self.sent = []
        self.aborted = False
        original = self.b.client.send_guarded

        async def send(payload, guard):
            def record():
                allowed = guard()
                if allowed:
                    self.sent.append(payload)
                return allowed
            return await original(payload, record)
        self.b.client.send_guarded = send
        await self.chain()
        self.obj = self.envelope()
        self.frames.clear()
        self.sent.clear()

    async def asyncTearDown(self):
        self.policy.stop()
        await fixture.PetSummonSessionTests.asyncTearDown(self)

    async def receive(self, body):
        await self.b.on_packet(body, 110 + self.b.skill_rx_seq)

    async def menu(self, choice, options):
        self.menu_index += 1
        obj = dict(epoch=self.b.epoch, request_id=f'menu{self.menu_index}',
                   npc_key='5:32', expected_resource=267)
        if choice != 1:
            obj.update(choice=choice, revision=self.b.dialog_session.revision)
        await self.b.npc_action('/api/npc/open' if choice == 1 else '/api/npc/select', obj)
        await self.receive(dialog(*options))

    async def chain(self):
        for choice, options in ((1, [53]), (53, [72]), (72, [82]), (82, [121]), (121, [201, 202])):
            await self.menu(choice, options)

    def envelope(self):
        candidate = self.b.skill_learning_view()['candidate']
        self.assertIsNotNone(candidate)
        return {k: v for k, v in candidate.items() if k != 'cost'} | {'request_id': 'learn'}

    async def submit(self, **changes):
        return await self.b.skill_learning_action(self.obj | changes)

    def result(self):
        return self.b.skill_learning_view()['operation']

    async def expire(self):
        with patch('skill_learning_session.REPLY_TIMEOUT', 0):
            await self.timers.pop()

    async def queued(self):
        lock = self.b.client.zone.lock
        await lock.acquire()
        task = asyncio.create_task(self.submit())
        for _ in range(30):
            if self.b.skill_learning_pending is not None:
                break
            await asyncio.sleep(0)
        self.assertIsNotNone(self.b.skill_learning_pending)
        return lock, task

    async def complete(self, packets=None):
        for packet in packets or (points(), gold(), learned(), dialog(text='文字不作成功依据')):
            await self.receive(packet)


class SkillLearningSessionTests(_SkillLearningSessionFixture):
    async def test_real_connection_one_a6_three_receipts_plus_a7_no_prediction(self):
        before = deepcopy(self.b.world)
        self.assertEqual((await self.submit())['status'], 'pending')
        self.assertEqual(self.b.world, before)
        self.assertEqual(self.sent, [bytes.fromhex('a62000c900')])
        await self.receive(points())
        await self.receive(gold())
        await self.receive(learned())
        self.assertEqual(self.result()['status'], 'pending')
        await self.receive(dialog(text='任意文字，包括拒绝文字'))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual((await self.submit()), self.result())
        self.b.check_shop_idle()
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_a7_first_is_not_an_economic_ack(self):
        await self.submit()
        await self.receive(dialog(text='成功'))
        self.assertEqual(self.result()['status'], 'pending')
        await self.receive(learned())
        await self.receive(gold())
        self.assertEqual(self.result()['status'], 'pending')
        await self.receive(points())
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_all_four_proof_orderings(self):
        # Fresh, independent entry for each order; no retries of a live request.
        for index, order in enumerate(permutations((points(), gold(), learned(), dialog()))):
            with self.subTest(order=[p[0] for p in order]):
                if index:
                    await self.receive(b'\xb0')
                    data = json.loads((_paths.ROOT / 'tests/fixtures/transition-entry-fixture.json').read_text())
                    from test_owner_pet_session import packet
                    for encoded in data['entry_packets']:
                        body = bytes.fromhex(encoded)
                        if body[0] == 0x67:
                            continue
                        if body[0] == 0x68:
                            await self.receive(packet(slot=19))
                        await self.receive(body)
                    self.b.world['map'] = '057'
                    self.b.world['entities']['5:32'] = dict(id=32, kind=5, resource=267,
                                                         cell=list(self.b.latest[0]['cell']))
                    await self.receive(b'\x4a\x00')
                    await self.receive(points())
                    await self.receive(gold(12000))
                    await self.chain()
                    self.obj = self.envelope() | {'request_id': f'order{index}'}
                await self.submit()
                for body in order[:-1]:
                    await self.receive(body)
                    self.assertEqual(self.result()['status'], 'pending')
                await self.receive(order[-1])
                self.assertEqual(self.result()['status'], 'confirmed')

    async def test_missing_a7_is_unknown_even_with_economic_success(self):
        await self.submit()
        await self.complete((points(), gold(), learned()))
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_missing_zero_cost_46_is_unknown(self):
        await self.submit()
        await self.complete((gold(), learned(), dialog()))
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_a7_without_economy_times_out_no_refusal_guess(self):
        await self.submit()
        await self.receive(dialog(text='GP不够'))
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.b.world['player']['gold'], 12000)

    async def test_schema_and_stale_expected_rejected_zero_frames(self):
        for change in ({'epoch': True}, {'revision': True}, {'request_id': ''}, {'skill': True},
                       {'expected_resource': True}, {'npc_key': []}, {'cost': {'gold': 1}},
                       {'expected': {}}, {'expected': self.obj['expected'] | {'gold': True}},
                       {'profile': {}}, {'choice': 201}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.submit(**change)
        self.assertEqual(self.frames, [])

    async def test_duplicate_ids_strict_parallel_and_no_resend(self):
        first, second = await asyncio.gather(self.submit(), self.submit())
        self.assertEqual(first, second)
        with self.assertRaises(ValueError):
            await self.submit(expected=self.obj['expected'] | {'gold': 12001})
        with self.assertRaises(ValueError):
            await self.submit(request_id='second')
        self.assertEqual(len(self.frames), 1)

    async def test_no_201_through_ordinary_npc_action(self):
        with self.assertRaises(ValueError):
            await self.b.npc_action('/api/npc/select', self.obj | {'choice': 201})
        self.assertEqual(self.frames, [])

    async def test_cancel202_clears_chain_and_close_preview_sends_nothing(self):
        await self.menu(202, [53])
        self.assertIsNone(self.b.skill_learning_view()['candidate'])
        await self.chain()
        active = self.b.dialog_session.dialog
        before = len(self.frames)
        await self.b.npc_action('/api/npc/close', dict(epoch=self.b.epoch, request_id=active['request_id']))
        self.assertIsNone(self.b.skill_learning_view()['candidate'])
        self.assertEqual(len(self.frames), before)
        with self.assertRaises(ValueError):
            await self.submit()

    async def test_jump_to121_without_received_chain_never_candidates(self):
        await self.menu(1, [121])
        await self.menu(121, [201, 202])
        self.assertIsNone(self.b.skill_learning_view()['candidate'])
        with self.assertRaises(ValueError):
            await self.submit(revision=self.b.dialog_session.revision)

    async def test_duplicate201_and_wrong_entity_clear_candidate(self):
        self.b.dialog_session.dialog['options'].append(dict(id=201, text='duplicate'))
        self.assertIsNone(self.b.skill_learning_view()['candidate'])
        self.b.dialog_session.dialog['options'].pop()
        self.b.world['entities']['5:32'] = deepcopy(self.b.world['entities']['5:32'])
        self.assertIsNone(self.b.skill_learning_view()['candidate'])

    async def test_default_profile_has_no_quote_and_current_assets_refresh_candidate(self):
        with patch.object(self.b, '_skill_learning_profile', return_value=None):
            self.assertIsNone(self.b.skill_learning_view()['candidate'])
            with self.assertRaises(ValueError):
                await self.submit()
        await self.receive(gold(14000))
        events = [e for e in self.b.events if e['type'] == 'skill_learning']
        self.assertEqual(events[-1]['state']['candidate']['expected']['gold'], 14000)
        with self.assertRaises(ValueError):
            await self.submit()

    async def test_shared_gates_and_complete_snapshot(self):
        for owner, field in ((self.b, 'growth_pending'), (self.b, 'skill_allocation_pending'),
                             (self.b, 'equipment_pending'), (self.b, 'shop_sale_pending'),
                             (self.b, 'shop_purchase_intent'), (self.b, 'skill_intent'),
                             (self.b, 'pending'), (self.b, 'inventory_intent'),
                             (self.b, 'pet_revive_scroll_pending')):
            with self.subTest(field=field), patch.object(owner, field, object()):
                self.assertIsNone(self.b.skill_learning_view()['candidate'])
                with self.assertRaises(ValueError):
                    await self.submit()
        with patch.dict(self.b.world, {'skills_snapshot_complete': False}):
            self.assertIsNone(self.b.skill_learning_view()['candidate'])
        await self.submit()
        with self.assertRaises(ValueError):
            self.b.check_shop_idle()

    async def test_connection_guard_rechecks_gold_no_write(self):
        lock, task = await self.queued()
        self.b.world['player']['gold'] += 1
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_connection_guard_rechecks_close_no_write(self):
        lock, task = await self.queued()
        self.b.dialog_session.close()
        self.b.publish_dialog()
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])

    async def test_connection_guard_rechecks_profile_no_write(self):
        lock, task = await self.queued()
        with patch.object(self.b, '_skill_learning_profile', return_value=None):
            lock.release()
            self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])

    async def test_actual_write_floor_excludes_queued_zero_cost_receipt(self):
        lock, task = await self.queued()
        await self.receive(points())
        floor = self.b.skill_rx_seq
        lock.release()
        await task
        self.assertEqual(self.b.skill_learning_pending['sequence'], floor)
        await self.complete((gold(), learned(), dialog()))
        self.assertEqual(self.result()['status'], 'pending')
        await self.receive(points())
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_cross_asset_change_conflicts_not_confirmed(self):
        await self.submit()
        self.b.world['inventory']['pocket']['0'] = {'unexpected': True}
        await self.receive(gold())
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_gold_rollback_after_economic_completion_before_a7_conflicts(self):
        await self.submit()
        await self.complete((gold(), points(), learned()))
        await self.receive(gold(12000))
        self.assertEqual(self.result()['status'], 'conflict')

    async def test_different_skill_result_and_full_snapshot_conflict(self):
        await self.submit()
        await self.receive(learned(skill=2))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_full4a_cannot_replace49(self):
        await self.submit()
        await self.receive(b'\x4a\x00')
        self.assertEqual(self.result()['status'], 'conflict')

    async def test_malformed_observation_is_conflict_and_does_not_project(self):
        await self.submit()
        before = deepcopy(self.b.world)
        self.b.observe_skill_learning(b'\x49', self.b.skill_rx_seq + 1)
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(before['skills'], self.b.world['skills'])

    async def test_late_drain_exception_does_not_override_four_confirmations(self):
        async def confirm_fail():
            await self.complete()
            raise OSError('synthetic late drain failure')
        self.drain_hook = confirm_fail
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertFalse(self.aborted)

    async def test_send_timeout_is_unknown_once(self):
        async def block():
            await asyncio.Event().wait()
        self.drain_hook = block
        with patch('skill_learning_session.SEND_TIMEOUT', .01):
            self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertTrue(self.aborted)
        self.assertEqual(len(self.frames), 1)

    async def test_send_cancellation_is_unknown_once(self):
        entered = asyncio.Event()
        async def block():
            entered.set()
            await asyncio.Event().wait()
        self.drain_hook = block
        task = asyncio.create_task(self.submit())
        await entered.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.aborted)

    async def test_replaced_world_timer_cannot_publish_or_abort_new_owner(self):
        await self.submit()
        operation = self.b.skill_learning_pending
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.dialog_session = DialogSession()
        self.b.invalidate_shop_purchase()
        self.b.entry_generation += 1
        self.b.reset_shop_purchase_entry()
        self.b.reset_owner_pet_entry()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.result()['prior_session'])
        count = len(self.b.events)
        await self.expire()
        self.b._recover_learning(operation)
        self.assertEqual(len(self.b.events), count)
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.frames), 1)
        self.b.world['player']['name'] = 'other'
        self.b.reset_shop_purchase_entry()
        self.assertIsNone(self.result())

    async def test_replaced_owner_while_waiting_lock_zero_bytes(self):
        lock, task = await self.queued()
        self.b.invalidate_shop_purchase()
        self.b.entry_generation += 1
        self.b.reset_shop_purchase_entry()
        self.b.reset_owner_pet_entry()
        count = len(self.b.events)
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertFalse(self.aborted)
        self.assertEqual(len(self.b.events), count)

    async def test_close_sent_dialog_still_accepts_matching_a7(self):
        await self.submit()
        self.b.dialog_session.close()
        self.b.publish_dialog()
        await self.complete()
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertIsNone(self.b.dialog_session.dialog)

    async def test_wrong_a7_npc_never_completes(self):
        await self.submit()
        await self.complete((points(), gold(), learned(), dialog(npc=31)))
        self.assertEqual(self.result()['status'], 'pending')
        await self.expire()
        self.assertEqual(self.result()['status'], 'unconfirmed')

    async def test_entity_index_bounds_and_distance_are_checked(self):
        entity = self.b.world['entities']['5:32']
        for index in (-1, 64, 65535, True):
            self.b.world['entities'][f'5:{index}'] = dict(entity, id=index)
            with self.subTest(index=index), self.assertRaises(ValueError):
                self.b._learning_entity(f'5:{index}')
        with patch.dict(entity, {'cell': [0, 0]}):
            self.assertIsNone(self.b.skill_learning_view()['candidate'])
        self.assertEqual(self.frames, [])

    async def test_phase_revocation_seals_current_receipt_before_new_entry(self):
        await self.submit()
        self.b.set_phase('reconnecting', reason='synthetic transport closure')
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertIsNone(self.b.skill_learning_view()['candidate'])
        self.assertIsNone(self.b.skill_learning_pending)

    async def test_initial_and_replaced_context_views_are_safe(self):
        with patch.object(self.b, '_skill_learning_context', None):
            self.assertIsNone(self.b.skill_learning_view()['candidate'])
        with patch.dict(self.b.world, {'pets_snapshot_complete': False}):
            self.assertIsNone(self.b.skill_learning_view()['candidate'])
        with patch.object(self.b, 'ready', False):
            self.b.observe_skill_learning(b'\x00', self.b.skill_rx_seq + 1)
            events = [e for e in self.b.events if e['type'] == 'skill_learning']
            self.assertIsNone(events[-1]['state']['candidate'])

    async def test_published_views_are_copies_and_identical_packets_do_not_spam(self):
        view = self.b.skill_learning_view()
        view['candidate']['expected']['skills'].append({'skill': 1})
        self.assertEqual(self.b.skill_learning_view()['candidate']['expected']['skills'], [])
        before = len([e for e in self.b.events if e['type'] == 'skill_learning'])
        await self.receive(points())
        await self.receive(points())
        self.assertEqual(len([e for e in self.b.events if e['type'] == 'skill_learning']), before)

    async def test_npc_replacement_before_final_economic_result_conflicts(self):
        await self.submit()
        await self.receive(dialog())
        self.b.world['entities']['5:32'] = deepcopy(self.b.world['entities']['5:32'])
        await self.receive(points())
        self.assertEqual(self.result()['status'], 'conflict')

    async def test_other49_after_economic_success_before_a7_conflicts(self):
        await self.submit()
        await self.complete((gold(), points(), learned()))
        await self.receive(learned(skill=2))
        self.assertEqual(self.result()['status'], 'conflict')

    async def test_same49_duplicate_evidence_is_idempotent_before_a7(self):
        await self.submit()
        await self.complete((gold(), points(), learned()))
        # The dispatcher may conservatively resync duplicate49; here exercise
        # the adapter's already projected identical evidence without appending.
        self.b.skill_rx_seq += 1
        self.b.observe_skill_learning(learned(), self.b.skill_rx_seq)
        self.assertEqual(self.result()['status'], 'pending')
        await self.receive(dialog())
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_actual_guard_rechecks_npc_and_full_unselected_skills(self):
        lock, task = await self.queued()
        self.b.world['entities']['5:32']['cell'][0] += 1
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])

    async def test_same_character_history_never_automatically_resends(self):
        await self.submit()
        await self.expire()
        previous = deepcopy(self.result())
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.dialog_session = DialogSession()
        self.b.reset_shop_purchase_entry()
        self.b.reset_owner_pet_entry()
        self.assertEqual(self.result(), previous | {'prior_session': True})
        with self.assertRaises(ValueError):
            await self.submit()
        with self.assertRaisesRegex(ValueError, '历史'):
            await self.submit(epoch=self.b.epoch)
        self.assertEqual(len(self.frames), 1)

    async def test_owner_replaced_during_drain_is_never_aborted(self):
        async def replace():
            self.b.invalidate_shop_purchase()
            self.b.client.zone = object()
            self.b.world = deepcopy(self.b.world)
            self.b.entry_generation += 1
            self.b.reset_shop_purchase_entry()
            self.b.reset_owner_pet_entry()
            self.after_replacement = deepcopy(self.b.world), len(self.b.events)
        self.drain_hook = replace
        self.assertEqual((await self.submit())['status'], 'unconfirmed')
        self.assertFalse(self.aborted)
        self.assertEqual((self.b.world, len(self.b.events)), self.after_replacement)

    async def test_unknown_same_id_returns_old_receipt_without_new_write(self):
        await self.submit()
        await self.expire()
        result = self.result()
        self.assertEqual(await self.submit(), result)
        self.assertEqual(len(self.frames), 1)
        with self.assertRaises(ValueError):
            await self.submit(expected=self.obj['expected'] | {'gold': 12001})

    async def test_current_entry_request_cap_does_not_evict(self):
        self.b.skill_learning_requests = {str(i): {'retained': i} for i in range(256)}
        with self.assertRaisesRegex(ValueError, '上限'):
            await self.submit()
        self.assertEqual(len(self.b.skill_learning_requests), 256)
        self.assertEqual(self.frames, [])

    async def test_legitimate_role_and_pet_stat_packets_preserve_learning(self):
        from test_owner_pet_session import packet, stats, delta
        # Add a complete active pet before freezing the learning preimage.
        await self.receive(packet(storage=0, slot=2))
        self.obj = self.envelope()
        await self.submit()
        player = self.b.world['player']
        await self.receive(struct.pack('<BB14HHB', 0xbc, 3, *player['stats'], 2, player['budget']))
        await self.receive(struct.pack('<BBBH', 0xbd, 3, 11, 45))
        await self.receive(stats())
        await self.receive(delta(index=11, value=45))
        self.assertEqual(self.result()['status'], 'pending')
        await self.complete()
        self.assertEqual(self.result()['status'], 'confirmed')


class SkillLearningFamilyTests(_SkillLearningSessionFixture):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.paths = {1: (1, 53, 72, 82, 121), 2: (1, 53, 74, 83, 121),
                      3: (1, 53, 72, 84, 121), 7: (1, 53, 72, 88, 121)}
        # Deliberately distinct synthetic costs exercise the injected provider;
        # these are not configuration evidence for the running server.
        self.profiles = {skill: dict(skill=skill, prerequisite_group=0,
                                    learning_gold=3000 + index * 1000, learning_sp=index)
                         for index, skill in enumerate(self.paths)}
        self.paths_patch = patch.object(self.b, '_skill_learning_paths', side_effect=lambda: self.paths)
        self.paths_patch.start()
        self.addCleanup(self.paths_patch.stop)
        self.profile_patch = patch.object(self.b, '_skill_learning_profile',
                                         side_effect=lambda skill: deepcopy(self.profiles.get(skill)))
        self.profile_mock = self.profile_patch.start()
        self.addCleanup(self.profile_patch.stop)
        self.family_policy = patch.dict(standalone.POLICY[267]['choices'],
                                        {n: 'read_only' for n in (74, 83, 84, 88)})
        self.family_policy.start()
        self.addCleanup(self.family_policy.stop)
        await self.receive(b'\x4a\x01' + learned(1, 2, 8)[1:])
        await self.choose(2)

    async def choose(self, skill):
        path = self.paths[skill]
        for index, choice in enumerate(path):
            await self.menu(choice, [path[index + 1]] if index + 1 < len(path) else [201, 202])
        self.obj = self.envelope() | {'request_id': f'learn-{skill}-{self.menu_index}'}
        self.frames.clear()
        self.sent.clear()

    def proofs(self, skill=None):
        skill = self.obj['skill'] if skill is None else skill
        profile = self.profiles[skill]
        return (points(self.obj['expected']['skill_points'] - profile['learning_sp']),
                gold(self.obj['expected']['gold'] - profile['learning_gold']),
                learned(skill, 0, profile['learning_sp']), dialog())

    async def test_all_four_paths_keep_public_fields_and_defined_49_projection(self):
        for skill in self.paths:
            with self.subTest(skill=skill):
                await self.receive(b'\x4a\x00')
                await self.receive(gold(12000))
                await self.receive(points())
                await self.choose(skill)
                candidate = self.b.skill_learning_view()['candidate']
                self.assertEqual(set(candidate), {'epoch', 'npc_key', 'expected_resource',
                                                  'revision', 'skill', 'expected', 'cost'})
                self.assertEqual(candidate['cost'], dict(gold=self.profiles[skill]['learning_gold'],
                                                        skill_points=self.profiles[skill]['learning_sp']))
                before = deepcopy(self.b.world)
                result = await self.submit()
                self.assertEqual(self.b.world, before)
                self.assertEqual(result['skill'], skill)
                self.assertEqual(set(result), {'kind', 'request_id', 'skill', 'expected', 'status',
                                               'observed', 'epoch', 'npc_key', 'revision'})
                self.assertEqual(self.sent, [bytes.fromhex('a62000c900')])
                p, g, row, reply = self.proofs()
                # Undefined 49 tail never reaches the public row.
                await self.complete((p, g, row[:-4] + b'\xde\xad\xbe\xef'))
                self.assertEqual(self.result()['status'], 'pending')
                await self.receive(reply)
                self.assertEqual(self.result()['status'], 'confirmed')
                self.assertEqual(self.result()['observed']['skill'],
                                 dict(skill=skill, level=0, allocated_sp=self.profiles[skill]['learning_sp']))
                self.assertEqual(await self.submit(), self.result())
                self.assertEqual(len(self.frames), 1)

    async def test_already_learned_one_can_learn_other_three_without_losing_it(self):
        await self.receive(gold(50000))
        await self.receive(points(20))
        for skill in (2, 3, 7):
            await self.choose(skill)
            before = deepcopy(self.b.world['skills'])
            await self.submit()
            await self.complete(self.proofs())
            self.assertEqual(self.result()['status'], 'confirmed')
            self.assertEqual(self.b.world['skills'][:-1], before)
            self.assertEqual(self.b.world['skills'][0], dict(skill=1, level=2, allocated_sp=8))

    async def test_default_paths_do_not_enable_other_skills_even_with_profiles(self):
        with patch.object(self.b, '_skill_learning_paths', return_value=SkillLearningSession._skill_learning_paths(self.b)):
            self.assertIsNone(self.b.skill_learning_view()['candidate'])
            await self.menu(1, [53])
            await self.menu(53, [74])
            await self.menu(74, [83])
            await self.menu(83, [121])
            await self.menu(121, [201])
            self.assertIsNone(self.b.skill_learning_view()['candidate'])
            with self.assertRaises(ValueError):
                await self.submit(revision=self.b.dialog_session.revision)

    async def test_shared_prefix_and_cross_branch_cannot_pick_a_profile(self):
        await self.menu(1, [53])
        await self.menu(53, [72, 74])
        self.profile_mock.reset_mock()
        self.assertIsNone(self.b.skill_learning_view()['candidate'])
        self.profile_mock.assert_not_called()
        await self.menu(72, [83])  # Magic skill under defense is not its path.
        await self.menu(83, [121])
        await self.menu(121, [201])
        self.assertIsNone(self.b.skill_learning_view()['candidate'])
        self.profile_mock.assert_not_called()

    async def test_duplicate_paths_are_ambiguous_even_after_final_page(self):
        self.paths[3] = self.paths[2]
        for index, choice in enumerate(self.paths[2]):
            await self.menu(choice, [self.paths[2][index + 1]] if index < 4 else [201])
        self.assertIsNone(self.b.skill_learning_view()['candidate'])

    async def test_paths_changed_between_request_and_reply_revoke_the_chain(self):
        await self.menu(1, [53])
        self.menu_index += 1
        await self.b.npc_action('/api/npc/select', dict(epoch=self.b.epoch,
            request_id=f'menu{self.menu_index}', npc_key='5:32', expected_resource=267,
            choice=53, revision=self.b.dialog_session.revision))
        self.paths[2] = (1, 53, 72, 83, 121)
        await self.receive(dialog(72))
        self.assertIsNone(self.b._skill_learning_chain)
        await self.menu(72, [83])
        await self.menu(83, [121])
        await self.menu(121, [201])
        self.assertIsNone(self.b.skill_learning_view()['candidate'])

    async def test_malformed_trusted_paths_cannot_survive_a_live_preview(self):
        for bad in (None, {True: (1, 53, 72, 82, 121)}, {2: [1, 53, 74, 83, 121]},
                    {2: (1, 53, 201, 121)}, {2: (1, 53, True, 121)}):
            with self.subTest(paths=bad), patch.object(self.b, '_skill_learning_paths', return_value=bad):
                self.assertIsNone(self.b.skill_learning_view()['candidate'])
                with self.assertRaises(ValueError):
                    await self.submit()
        self.assertEqual(self.frames, [])

    async def test_wrong_client_skill_never_selects_its_profile_or_reuses_id(self):
        self.profile_mock.reset_mock()
        with self.assertRaises(ValueError):
            await self.submit(skill=7)
        self.assertTrue(self.profile_mock.call_args_list)
        self.assertTrue(all(call.args == (2,) for call in self.profile_mock.call_args_list))
        self.assertEqual(self.frames, [])
        await self.submit()
        with self.assertRaisesRegex(ValueError, '不同确认'):
            await self.submit(skill=3)
        self.assertEqual(len(self.frames), 1)

    async def test_old_revision_and_noncontiguous_pages_never_submit(self):
        with self.assertRaises(ValueError):
            await self.submit(revision=self.obj['revision'] - 1)
        self.assertEqual(self.frames, [])
        await self.menu(1, [74])
        await self.menu(74, [83])
        await self.menu(83, [121])
        await self.menu(121, [201])
        self.assertIsNone(self.b.skill_learning_view()['candidate'])

    async def test_same_length_path_change_during_write_lock_writes_nothing(self):
        lock, task = await self.queued()
        self.paths[2] = (1, 53, 72, 83, 121)
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])
        self.assertTrue(self.aborted)

    async def test_selected_profile_change_during_write_lock_writes_nothing(self):
        lock, task = await self.queued()
        self.profiles[2]['learning_sp'] += 1
        lock.release()
        self.assertEqual((await task)['status'], 'unconfirmed')
        self.assertEqual(self.frames, [])

    async def test_configuration_change_after_write_conflicts_before_confirmation(self):
        await self.submit()
        await self.complete(self.proofs()[:-1])
        self.profiles[2]['learning_gold'] += 1
        await self.receive(dialog())
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_path_revocation_after_write_conflicts_without_resend(self):
        await self.submit()
        del self.paths[2]
        self.b.check_skill_learning_continuity()
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(await self.submit(), self.result())
        self.assertEqual(len(self.frames), 1)

    async def test_other_family_skill49_is_conflict(self):
        await self.submit()
        await self.receive(learned(3))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertTrue(self.aborted)

    async def test_cancel_closes_candidate_without_learning_and_restores_fresh_path(self):
        await self.menu(202, [53])
        self.assertIsNone(self.b.skill_learning_view()['candidate'])
        self.assertNotIn(bytes.fromhex('a62000c900'), self.sent)
        await self.choose(7)
        self.assertEqual(self.obj['skill'], 7)
        active = self.b.dialog_session.dialog
        await self.b.npc_action('/api/npc/close', dict(epoch=self.b.epoch, request_id=active['request_id']))
        self.assertEqual(self.frames, [])
        self.assertIsNone(self.b.skill_learning_view()['candidate'])

    async def test_partial_result_recovery_preserves_skill_history_never_resends(self):
        await self.submit()
        await self.receive(self.proofs()[1])
        await self.expire()
        previous = deepcopy(self.result())
        self.assertEqual(previous['skill'], 2)
        self.assertEqual(previous['status'], 'unconfirmed')
        self.b.epoch += 1
        self.b.world = deepcopy(self.b.world)
        self.b.dialog_session = DialogSession()
        self.b.reset_shop_purchase_entry()
        self.b.reset_owner_pet_entry()
        await self.receive(b'\x4a\x02' + learned(1, 2, 8)[1:] + learned(2, 0, 1)[1:])
        self.assertEqual(self.result(), previous | {'prior_session': True})
        with self.assertRaisesRegex(ValueError, '历史'):
            await self.submit(epoch=self.b.epoch)
        self.assertEqual(len(self.frames), 1)
