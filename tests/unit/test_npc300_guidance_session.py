"""Offline real T1054 model/DialogSession with finite applied-packet host.

Only the inherited host readiness/I/O boundary is synthetic. NPC300 protocol,
read provenance, pure write reservation, observations and lifecycle are real.
"""
import _paths
import asyncio
from copy import deepcopy
import itertools
import struct
import unittest
from unittest.mock import patch

from dialogs import DialogSession
from npc import npc_dialog
from npc300_guidance import GuidanceIntent
from npc300_guidance_session import NPC300GuidanceSession
from quest_state import parse_quest_snapshot, parse_quest_update
from skill_learning_session import SkillLearningSession
from test_quest_action_session import Host as OldHost, Client, update


ROWS = {
    'open': ((0, '最后一战。这个地方是很危险的，你确定你想要去那里？'), (2, '是的，我想')),
    'no_pass': ((0, '你没有废墟通行证或者友谊的信物'), (12, '友谊的信物？')),
    'pass': ((0, '这个地方是很危险的，要小心。'), (22, '立即出发')),
    'read12': ((0, '您可以从布买的沃普那里获得。'), (32, '我要怎么做呢？')),
    'guidance': ((0, '你可以问沃普，他会告诉你的'),),
}


def dialog(branch, npc=3):
    rows = ROWS[branch]
    return struct.pack('<BHB', 0xa7, npc, len(rows)) + b''.join(
        struct.pack('<H', number) + value.encode('gb18030') + b'\0' for number, value in rows)


class Host(NPC300GuidanceSession, OldHost):
    def __init__(self):
        OldHost.__init__(self)
        self.world['map'] = '113'
        self.world['entities']['5:3']['resource'] = 300
        self.latest[0]['position_valid'] = True

    def _learning_other_idle(self, operation=None):
        self.check_skill_idle()
        OldHost._learning_other_idle(self, operation)

    def read(self, choice=1, request_id='open', branch='open', *, notify=True):
        flow = self.dialog_session
        result, send = flow.request(request_id, 3, 300, choice, None if choice == 1 else flow.revision)
        assert send
        if notify:
            self.publish_dialog(result)
        self.receive(dialog(branch), notify=notify)

    def envelope(self, request_id='write'):
        return self.npc300_guidance_view()['candidate'] | dict(request_id=request_id)

    def receive(self, body, *, notify=True, project=True):
        self.skill_rx_seq += 1
        if project and body[0] == 0x42:
            row = parse_quest_update(body)
            self.world['quests'][str(row['quest'])] = row['state']
        elif project and body[0] == 0x43:
            self.world['quests'] = parse_quest_snapshot(body)
        elif body[0] == 0xa7:
            result = self.dialog_session.receive(npc_dialog(body), 300)
            if notify and result is not None:
                self.publish_dialog(result)
        self.observe_skill_learning(body, self.skill_rx_seq)
        self.check_skill_learning_continuity()


class NPC300SessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.patches = [patch.object(SkillLearningSession, method, create=True) for method in (
            'init_shop_purchase', 'reset_shop_purchase_entry', 'invalidate_shop_purchase',
            'check_shop_purchase_idle', 'check_skill_idle', 'observe_skill_learning_dialog',
            'observe_skill_learning', 'check_skill_learning_continuity')]
        self.parents = [p.start() for p in self.patches]
        self.hosts = []
        self.fresh()

    def fresh(self, quests=None):
        self.b = Host()
        self.hosts.append(self.b)
        if quests is not None:
            self.b.world['quests'] = deepcopy(quests)
        self.b.read()
        return self.b

    async def asyncTearDown(self):
        for host in self.hosts:
            for timer in host.timers:
                timer.close()
        for p in reversed(self.patches):
            p.stop()

    async def submit(self, request_id='write', **changes):
        return await self.b.npc300_guidance_action(self.b.envelope(request_id) | changes)

    def result(self):
        return self.b.npc300_guidance_view()['operation']

    async def guidance_menu(self, quests=None):
        if quests is not None:
            self.fresh(quests)
        await self.submit('passage')
        self.b.receive(dialog('no_pass'))
        self.b.read(12, 'read12', 'read12')
        self.assertEqual(self.b.envelope()['action'], 'ask_guidance')

    async def test_real_model_complete_menu_chain_and_exactly_one_write_per_action(self):
        before = deepcopy(self.b.world)
        first = await self.submit('passage')
        self.assertEqual(first['status'], 'pending')
        self.assertIsInstance(self.b.npc300_guidance_pending['pure'], GuidanceIntent)
        self.assertEqual(self.b.world, before)
        self.b.receive(dialog('no_pass'))
        self.assertEqual(self.result()['status'], 'reply_observed')
        self.assertEqual(self.result()['result'], 'no_pass')
        self.assertIsNone(self.b.npc300_guidance_pending)
        self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
        self.b.read(12, 'read12', 'read12')
        await self.submit('guidance')
        self.b.receive(update(1, 165))
        self.b.receive(dialog('guidance'))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.result()['result'], 'started')
        self.assertEqual(self.b.client.sent, [b'\xa6\x03\0\x02\0', b'\xa6\x03\0\x20\0'])
        self.assertFalse(self.result()['persistence_verified'])
        self.assertEqual(self.b.phase, 'online')
        self.assertTrue(all(mock.called for mock in self.parents[:2]))

    async def test_pass_all_task_before_states_and_all_packet_orders(self):
        for before165, before167 in itertools.product((None, 1, 2, 255), repeat=2):
            before = {'99': 7, **{str(q): s for q, s in ((165, before165), (167, before167)) if s is not None}}
            packets = [update(2, q) for q in (165, 167) if before.get(str(q)) == 1] + [dialog('pass')]
            for ordered in itertools.permutations(packets):
                with self.subTest(before=before, order=ordered):
                    self.fresh(before)
                    await self.submit()
                    for packet in ordered:
                        self.b.receive(packet)
                    expected = dict(before)
                    for q in ('165', '167'):
                        if expected.get(q) == 1:
                            expected[q] = 2
                    self.assertEqual(self.b.world['quests'], expected)
                    self.assertEqual(self.result()['status'], 'confirmed' if len(packets) > 1 else 'reply_observed')
                    self.assertEqual(self.b.phase, 'online')
                    self.assertEqual(self.b.dialog_session.dialog['options'][0]['id'], 22)
                    self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
                    with self.assertRaises(ValueError):
                        await self.b.npc300_guidance_action(dict(self.b.npc300_guidance_requests['write']['intent'], action='22'))

    async def test_guidance_missing_active_restart_raw_state_both_orders(self):
        for state, reverse in itertools.product((None, 0, 1, 2, 255), (False, True)):
            before = {} if state is None else {'165': state}
            await self.guidance_menu(before)
            await self.submit('guidance')
            packets = ([] if state == 1 else [update(1, 165)]) + [dialog('guidance')]
            for packet in reversed(packets) if reverse else packets:
                self.b.receive(packet)
            self.assertEqual(self.result()['status'], 'reply_observed' if state == 1 else 'confirmed')
            self.assertEqual(self.result()['result'], 'already_active' if state == 1 else 'started' if state is None else 'restarted')
            self.assertEqual(self.b.phase, 'online')

    async def test_menu_requires_actual_read_requests_and_unique_current_options(self):
        self.fresh()
        self.b.dialog_session = DialogSession()
        self.b.reset_shop_purchase_entry()
        self.b.read(notify=False)
        self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
        for branch in ('read12', 'pass', 'guidance'):
            self.fresh()
            self.b.read(request_id='unexpected', branch=branch)
            self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
        self.fresh()
        self.b.dialog_session.dialog['options'].append(deepcopy(self.b.dialog_session.dialog['options'][0]))
        self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
        self.fresh()
        with self.assertRaises(ValueError):
            self.b.read(12, 'skip', 'read12')
        self.assertEqual(self.b.client.sent, [])

    async def test_candidate_fields_200_limit_and_preconditions(self):
        envelope = self.b.envelope()
        for changes in (dict(epoch=True), dict(revision=True), dict(expected_resource=True),
                        dict(request_id='bad space'), dict(action='other'), dict(extra=1),
                        dict(expected={}), dict(npc_key='5:4')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                await self.b.npc300_guidance_action(envelope | changes)
        mutations = [lambda b: b.world.update(quests_snapshot_complete=False),
            lambda b: b.world.update(map='003'), lambda b: b.world['player'].update(hp=0),
            lambda b: b.world['entities']['5:3'].update(resource=301),
            lambda b: b.world['entities']['5:3'].update(id=64),
            lambda b: b.latest[0].update(cell=[1, 1], target=[1, 1]),
            lambda b: b.latest[0].update(target=[164, 89]),
            lambda b: b.latest[0].update(position_valid=False),
            lambda b: setattr(b, 'motion_proof', False), lambda b: setattr(b, 'shared_busy', True),
            lambda b: setattr(b, 'storage_busy', True), lambda b: setattr(b, 'quest_ready', False)]
        for mutate in mutations:
            self.fresh()
            mutate(self.b)
            self.assertIsNone(self.b.npc300_guidance_view()['candidate'])

    async def test_log_capacity_hides_ask_candidate(self):
        self.fresh({str(n): 2 for n in range(200)})
        await self.submit('passage')
        self.b.receive(dialog('no_pass'))
        self.b.read(12, 'read12', 'read12')
        self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
        self.assertEqual(len(self.b.client.sent), 1)

    async def test_observed_candidate_aba_never_revives(self):
        cases = [
            (lambda b: b.world['player'].update(gold=4101), lambda b: b.world['player'].update(gold=4100)),
            (lambda b: b.latest[0].update(cell=[161, 89], target=[161, 89]), lambda b: b.latest[0].update(cell=[162, 89], target=[162, 89])),
            (lambda b: b.world['entities']['5:3']['cell'].__setitem__(0, 164), lambda b: b.world['entities']['5:3']['cell'].__setitem__(0, 163)),
        ]
        for change, restore in cases:
            self.fresh()
            change(self.b)
            self.b.check_skill_learning_continuity()
            restore(self.b)
            self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
        self.fresh()
        original = self.b.world['entities']['5:3']
        self.b.world['entities']['5:3'] = deepcopy(original)
        self.b.check_skill_learning_continuity()
        self.b.world['entities']['5:3'] = original
        self.assertIsNone(self.b.npc300_guidance_view()['candidate'])

    async def test_write_guard_rechecks_context_object_assets_and_pending_tokens(self):
        mutations = [lambda b: setattr(b, 'epoch', b.epoch + 1),
            lambda b: setattr(b, 'client', Client()), lambda b: setattr(b, 'world', deepcopy(b.world)),
            lambda b: setattr(b.client, 'zone', Client().zone),
            lambda b: setattr(b, 'entry_generation', b.entry_generation + 1),
            lambda b: setattr(b, 'dialog_session', DialogSession()),
            lambda b: setattr(b, 'owner_pet_context', object()),
            lambda b: b.world['entities'].__setitem__('5:3', deepcopy(b.world['entities']['5:3'])),
            lambda b: b.world['entities']['5:3']['cell'].__setitem__(0, 164),
            lambda b: b.world['player'].update(gold=1), lambda b: b.pets['5'].update(raw='changed'),
            lambda b: b.world['skills'][0].update(level=2), lambda b: setattr(b, 'shared_busy', True),
            lambda b: setattr(b, 'storage_busy', True), lambda b: b.dialog_session.close(),
            lambda b: setattr(b.dialog_session, 'pending', deepcopy(b.dialog_session.pending)),
            lambda b: b.dialog_session.requests.__setitem__('write', deepcopy(b.dialog_session.requests['write']))]
        for mutate in mutations:
            self.fresh()
            old = self.b.client
            async def before():
                mutate(self.b)
            old.before = before
            self.assertEqual((await self.submit())['status'], 'unconfirmed')
            self.assertEqual(old.sent, [])
            if self.b.client is not old:
                self.assertEqual(self.b.client.zone.writer.transport.aborts, 0)

    async def test_complete_assets_checked_before_final_evidence(self):
        mutations = [lambda b: b.world['player'].update(gold=7100), lambda b: b.world['player'].update(hp=21),
            lambda b: b.world['inventory']['equipment'].update({'0': {'bad': True}}),
            lambda b: b.world['quests'].update({'99': 1}), lambda b: b.world['skills'][0].update(level=2),
            lambda b: b.world.update(skill_points=2), lambda b: b.pets['5'].update(raw='changed')]
        for mutate in mutations:
            self.fresh({'165': 1, '167': 1})
            await self.submit()
            self.b.receive(update(2, 165))
            self.b.receive(update(2, 167))
            operation = self.b.npc300_guidance_pending
            mutate(self.b)
            self.b.receive(dialog('pass'))
            self.assertEqual(self.result()['status'], 'conflict')
            self.assertIsNone(operation['pure'].public()['observed']['dialog'])

    async def test_only_actual_42_advances_expected_table(self):
        self.fresh({'165': 1, '167': 1})
        await self.submit()
        self.b.world['quests']['167'] = 2
        self.b.receive(update(2, 165))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertIsNone(self.result()['observed'])
        for packet, options in ((update(2, 165), dict(project=False)), (update(2, 99), {}),
                                (update(1, 165), {}), (dialog('pass'), dict(notify=False)),
                                (dialog('pass', 4), {})):
            self.fresh({'165': 1})
            await self.submit()
            self.b.receive(packet, **options)
            self.assertEqual(self.result()['status'], 'conflict')

    async def test_a7_identity_sequence_and_metadata_tokens(self):
        for field, wrong in (('choice', 32), ('requested_revision', 999), ('request_id', 'other')):
            self.fresh()
            await self.submit()
            self.b.skill_rx_seq += 1
            packet = dialog('no_pass')
            result = self.b.dialog_session.receive(npc_dialog(packet), 300)
            result[field] = wrong
            self.b.publish_dialog(result)
            self.b.observe_npc300_guidance(packet, self.b.skill_rx_seq)
            self.assertEqual(self.result()['status'], 'conflict')
        self.fresh()
        await self.submit()
        self.b.skill_rx_seq += 1
        packet = dialog('no_pass')
        result = self.b.dialog_session.receive(npc_dialog(packet), 300)
        self.b.publish_dialog(result)
        self.b.dialog_session.requests['write'] = deepcopy(result)
        self.b.observe_npc300_guidance(packet, self.b.skill_rx_seq)
        self.assertEqual(self.result()['status'], 'conflict')

    async def test_actual_write_floor_single_reservation_and_duplicate_42(self):
        self.fresh({'165': 1, '167': 1})
        async def before():
            self.b.skill_rx_seq = 200
        self.b.client.before = before
        await self.submit()
        self.assertEqual(self.result()['write_sequence'], 200)
        self.assertFalse(self.b.client.guards[0]())
        self.b.observe_npc300_guidance(update(2, 165), 200)
        self.assertIsNone(self.result()['observed'])
        for packet in (update(2, 165), update(2, 165), dialog('pass'), update(2, 167)):
            self.b.receive(packet)
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(len(self.b.client.sent), 1)

    async def test_idempotence_strict_intent_limit_and_concurrency(self):
        obj = self.b.envelope()
        entered, release = asyncio.Event(), asyncio.Event()
        async def before():
            entered.set()
            await release.wait()
        self.b.client.before = before
        first = asyncio.create_task(self.b.npc300_guidance_action(obj))
        await entered.wait()
        duplicate = asyncio.create_task(self.b.npc300_guidance_action(obj))
        different = asyncio.create_task(self.b.npc300_guidance_action(obj | dict(request_id='different')))
        release.set()
        self.assertEqual(await first, await duplicate)
        with self.assertRaises(ValueError):
            await different
        self.b.receive(dialog('no_pass'))
        self.assertEqual((await self.b.npc300_guidance_action(obj))['status'], 'reply_observed')
        with self.assertRaises(ValueError):
            await self.b.npc300_guidance_action(obj | dict(action='ask_guidance'))
        self.b.npc300_guidance_requests.update({str(i): {} for i in range(256)})
        with self.assertRaises(ValueError):
            await self.b.npc300_guidance_action(obj | dict(request_id='overflow'))
        self.assertEqual(len(self.b.client.sent), 1)

    async def test_close_retains_pending_lock_and_accepts_attributed_closed_reply(self):
        self.fresh({'165': 1})
        await self.submit()
        self.b.dialog_session.close()
        self.b.publish_dialog()
        for method in (self.b.check_shop_purchase_idle, self.b.check_skill_idle):
            with self.assertRaises(ValueError):
                method()
        self.b.receive(update(2, 165))
        self.b.receive(dialog('pass'))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertIsNone(self.b.dialog_session.dialog)
        self.assertEqual(len(self.b.client.sent), 1)

    async def test_timeout_and_43_never_ack_and_all_history_ids_reserved(self):
        self.fresh({'165': 1, '167': 1})
        obj = self.b.envelope()
        await self.b.npc300_guidance_action(obj)
        self.b.receive(update(2, 165))
        timer = self.b.timers.pop()
        with patch('npc300_guidance_session.REPLY_TIMEOUT', 0):
            await timer
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.b.reenter()
        self.b.receive(b'\x43\x00\0')
        self.assertTrue(self.result()['prior_session'])
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.b.read(request_id='new-read')
        with self.assertRaises(ValueError):
            await self.submit('write')
        self.assertEqual(self.b.client.sent, [])
        self.fresh()
        await self.submit()
        self.b.receive(b'\x43\x01\0\xa5\0\x01')
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.b.phase, 'reconnecting')

    async def test_send_unknown_cancellation_and_success_wins_drain_error(self):
        for error in (OSError('unknown'), asyncio.CancelledError()):
            self.fresh()
            obj = self.b.envelope()
            async def after():
                raise error
            self.b.client.after = after
            if isinstance(error, asyncio.CancelledError):
                with self.assertRaises(asyncio.CancelledError):
                    await self.b.npc300_guidance_action(obj)
            else:
                await self.b.npc300_guidance_action(obj)
            self.assertEqual(self.result()['status'], 'unconfirmed')
            self.assertEqual((await self.b.npc300_guidance_action(obj))['status'], 'unconfirmed')
            self.assertEqual(len(self.b.client.sent), 1)
        self.fresh()
        async def after_success():
            self.b.receive(dialog('no_pass'))
            raise OSError('late drain')
        self.b.client.after = after_success
        self.assertEqual((await self.submit())['status'], 'reply_observed')
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 0)

    async def test_old_timer_context_zone_and_character_isolation(self):
        await self.submit()
        old = self.b.npc300_guidance_pending
        old_timer = self.b.timers.pop()
        self.b.reenter()
        self.assertTrue(self.result()['prior_session'])
        self.b.read(request_id='new-read')
        await self.submit('new-write')
        current = self.b.npc300_guidance_pending
        with patch('npc300_guidance_session.REPLY_TIMEOUT', 0):
            await old_timer
        self.b._recover_npc300_guidance(old)
        self.assertIs(self.b.npc300_guidance_pending, current)
        self.assertEqual(self.b.phase, 'online')
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 0)
        self.b.reenter(same_character=False)
        self.assertIsNone(self.result())

    async def test_terminal_watch_survives_reads_and_retires_at_new_write(self):
        for stage in ('before_read', 'pending_read', 'after_read'):
            self.fresh({'165': 2})
            await self.submit('passage')
            self.b.receive(dialog('no_pass'))
            receipt = deepcopy(self.result())
            if stage == 'pending_read':
                flow = self.b.dialog_session
                result, _ = flow.request('read12', 3, 300, 12, flow.revision)
                self.b.publish_dialog(result)
            elif stage == 'after_read':
                self.b.read(12, 'read12', 'read12')
            self.b.receive(update(1, 165))
            self.assertEqual(self.result(), receipt)
            self.assertEqual(self.b.phase, 'reconnecting')
            self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
        await self.guidance_menu({'165': 2})
        watch = self.b._npc300_guidance_watch
        self.assertIsNotNone(watch)
        await self.submit('guidance')
        self.assertIsNone(self.b._npc300_guidance_watch)
        self.b.receive(update(1, 165))
        self.b.receive(dialog('guidance'))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.phase, 'online')
        self.b.receive(update(2, 165))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.phase, 'reconnecting')

    async def test_queued_write_observed_aba_cannot_revive(self):
        obj = self.b.envelope()
        async def before():
            self.b.world['player']['gold'] += 1
            self.b.check_skill_learning_continuity()
            self.b.world['player']['gold'] -= 1
        self.b.client.before = before
        outcome = await self.b.npc300_guidance_action(obj)
        self.assertEqual(outcome['status'], 'unconfirmed')
        self.assertFalse(outcome['may_have_sent'])
        self.assertEqual(self.b.client.sent, [])
        self.assertEqual(self.b.phase, 'reconnecting')

    async def test_owner_context_change_seals_pending_and_recovers_owned_zone(self):
        await self.submit()
        self.b.owner_pet_context = object()
        self.b.receive(dialog('no_pass'))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertIsNone(self.result()['observed'])
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 1)
        self.assertIsNone(self.b.npc300_guidance_pending)

    async def test_read_request_complete_preimage_and_entity_are_frozen(self):
        mutations = [lambda b: b.world['player'].update(gold=4101),
            lambda b: b.world['entities'].__setitem__('5:3', deepcopy(b.world['entities']['5:3'])),
            lambda b: setattr(b, 'owner_pet_context', object()),
            lambda b: b.latest[0].update(cell=[161, 89], target=[161, 89])]
        for mutate in mutations:
            self.fresh()
            result, _ = self.b.dialog_session.request('read-again', 3, 300)
            self.b.publish_dialog(result)
            mutate(self.b)
            self.b.receive(dialog('open'))
            self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
        self.fresh()
        result, _ = self.b.dialog_session.request('read-again', 3, 300)
        self.b.publish_dialog(result)
        self.b.world['player']['gold'] += 1
        self.b.check_skill_learning_continuity()
        self.b.world['player']['gold'] -= 1
        self.b.receive(dialog('open'))
        self.assertIsNone(self.b.npc300_guidance_view()['candidate'])

    async def test_inherited_and_host_busy_gates_remain_exclusive(self):
        mutations = [lambda b: setattr(b, 'quest_action_pending', {}),
            lambda b: setattr(b, '_quest_action_uncertain', True),
            lambda b: setattr(b, 'quest_handoff_pending', {}),
            lambda b: setattr(b, '_handoff_uncertain', True),
            lambda b: setattr(b, 'pending', object()),
            lambda b: setattr(b, 'inventory_intent', object()),
            lambda b: b.world['combat'].update(target='target'),
            lambda b: b.world['pickup_pending'].update({'1': True}),
            lambda b: setattr(b, 'shared_busy', True), lambda b: setattr(b, 'storage_busy', True)]
        for mutate in mutations:
            self.fresh()
            obj = self.b.envelope()
            mutate(self.b)
            with self.assertRaises(ValueError):
                await self.b.npc300_guidance_action(obj)
            self.assertEqual(self.b.client.sent, [])
        self.fresh()
        await self.submit()
        self.assertIsNone(self.b._npc300_idle_owner)
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        with self.assertRaises(ValueError):
            self.b.check_shop_idle()

    async def test_cancel_before_actual_write_and_close_preview_never_send(self):
        self.b.dialog_session.close()
        self.b.publish_dialog()
        self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
        self.assertEqual(self.b.client.sent, [])
        self.fresh()
        obj = self.b.envelope()
        entered = asyncio.Event()
        async def before():
            entered.set()
            await asyncio.Future()
        self.b.client.before = before
        pending = asyncio.create_task(self.b.npc300_guidance_action(obj))
        await entered.wait()
        pending.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await pending
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.result()['may_have_sent'])
        self.assertEqual(self.b.client.sent, [])
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 1)

    async def test_no_pass_after_42_and_active_guidance_unexpected_42_conflict(self):
        self.fresh({'165': 1})
        await self.submit()
        self.b.receive(update(2, 165))
        self.b.receive(dialog('no_pass'))
        self.assertEqual(self.result()['status'], 'conflict')
        await self.guidance_menu({'165': 1})
        await self.submit('guidance')
        self.b.receive(update(1, 165))
        self.assertEqual(self.result()['status'], 'conflict')
        for quests, packet in (({}, update(2, 165)), ({'165': 2}, update(2, 165))):
            self.fresh(quests)
            await self.submit()
            self.b.receive(packet)
            self.assertEqual(self.result()['status'], 'conflict')

    async def test_single_evidence_never_confirms_and_late_packets_never_repair(self):
        for evidence in (dialog('pass'), update(2, 165)):
            self.fresh({'165': 1})
            await self.submit()
            self.b.receive(evidence)
            self.assertEqual(self.result()['status'], 'pending')
            timer = self.b.timers.pop()
            with patch('npc300_guidance_session.REPLY_TIMEOUT', 0):
                await timer
            receipt = deepcopy(self.result())
            self.b.receive(update(2, 165))
            self.b.receive(dialog('pass'))
            self.assertEqual(self.result(), receipt)
        await self.guidance_menu({})
        await self.submit('guidance')
        self.b.receive(dialog('guidance'))
        self.assertEqual(self.result()['status'], 'pending')

    async def test_terminal_watch_scope_and_open_read_boundary(self):
        self.fresh({'167': 1})
        await self.submit()
        self.b.receive(dialog('no_pass'))
        stable = deepcopy(self.result())
        self.b.read(request_id='reopen')
        self.b.receive(update(2, 167))
        self.assertEqual(self.result(), stable)
        self.assertEqual(self.b.phase, 'reconnecting')
        await self.guidance_menu({'165': 1})
        await self.submit('guidance')
        self.b.receive(dialog('guidance'))
        self.b.receive(update(2, 167))
        self.assertEqual(self.b.phase, 'online')
        self.assertEqual(self.result()['result'], 'already_active')

    async def test_old_epoch_http_rejected_and_public_copies_are_isolated(self):
        obj = self.b.envelope()
        result = await self.b.npc300_guidance_action(obj)
        result['expected']['quests']['165'] = 255
        self.assertNotIn('165', self.result()['expected']['quests'])
        self.b.reenter()
        with self.assertRaises(ValueError):
            await self.b.npc300_guidance_action(obj)
        self.assertEqual(self.b.client.sent, [])
        self.b.read(request_id='read2')
        candidate = self.b.envelope('second')
        candidate['expected']['gold'] = 0
        self.assertEqual(self.b.envelope('second')['expected']['gold'], 4100)
        self.b.observe_skill_learning(b'\x00', self.b.skill_rx_seq + 1)
        self.b.check_skill_learning_continuity()
        self.assertTrue(all(mock.called for mock in self.parents))


    async def test_npc_removal_after_closed_a7_retains_uncertain_write(self):
        self.fresh({'165': 1})
        await self.submit()
        self.b.dialog_session.close()
        self.b.publish_dialog()
        self.b.receive(dialog('pass'))
        self.assertEqual(self.result()['status'], 'pending')
        self.assertIsNone(self.b.dialog_session.pending)
        self.assertIsNone(self.b.dialog_session.dialog)
        self.b.world['entities'].pop('5:3')
        self.b.invalidate_npc300_guidance_npc('5:3')
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.b.phase, 'reconnecting')
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 1)
        self.assertEqual(len(self.b.client.sent), 1)
        self.fresh()
        self.b.invalidate_npc300_guidance_npc('5:4')
        self.assertIsNotNone(self.b.npc300_guidance_view()['candidate'])
        self.b.invalidate_npc300_guidance_npc('5:3')
        self.assertIsNone(self.b.npc300_guidance_view()['candidate'])
        self.assertEqual(self.b.client.sent, [])


    async def test_malformed_new_related_packets_seal_without_model_evidence(self):
        for packet in (b'\x42', b''):
            self.fresh({'165': 1})
            await self.submit()
            operation = self.b.npc300_guidance_pending
            self.b.skill_rx_seq += 1
            self.b.observe_npc300_guidance(packet, self.b.skill_rx_seq)
            self.assertEqual(self.result()['status'], 'unconfirmed')
            self.assertIsNone(operation['pure'].public()['observed'])
            self.assertEqual(self.b.phase, 'reconnecting')
        self.fresh()
        await self.submit()
        self.b.skill_rx_seq += 1
        result = self.b.dialog_session.receive(npc_dialog(dialog('no_pass')), 300)
        self.b.publish_dialog(result)
        self.b.observe_npc300_guidance(b'\xa7', self.b.skill_rx_seq)
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertIsNone(self.result()['observed'])

    async def test_received_revision_must_be_exact_and_closed_token_real(self):
        for mutate in (lambda b: setattr(b.dialog_session, 'revision', b.dialog_session.revision + 1),
                       lambda b: b.npc300_guidance_pending['flow_pending'].update(closed=True)):
            self.fresh()
            await self.submit()
            self.b.skill_rx_seq += 1
            result = self.b.dialog_session.receive(npc_dialog(dialog('no_pass')), 300)
            mutate(self.b)
            self.b.publish_dialog(result)
            self.b.observe_npc300_guidance(dialog('no_pass'), self.b.skill_rx_seq)
            self.assertEqual(self.result()['status'], 'conflict')


if __name__ == '__main__':
    unittest.main()
