"""Finite offline host: real DialogSession/model, synthetic applied packets.

No Standalone/network/asset builder/driver imports. The fake host supplies the
already-tested complete asset barrier and shared gate, not protocol evidence.
"""
import _paths
import asyncio
from copy import deepcopy
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from client import ProtocolError
from dialogs import DialogSession
from npc import npc_dialog
from quest_action import _ACCEPT_TEXT, _SUBMIT_TEXT
from quest_action_session import QuestActionSession
from quest_state import parse_quest_snapshot, parse_quest_update
from skill_learning_session import SkillLearningSession


def dialog(text='合成菜单', choices=(), npc=3):
    items = [(0, text)] + [(choice, str(choice)) for choice in choices]
    return struct.pack('<BHB', 0xa7, npc, len(items)) + b''.join(
        struct.pack('<H', n) + value.encode('gb18030') + b'\0' for n, value in items)


def update(state, quest=1):
    return struct.pack('<BHB', 0x42, quest, state)


class Transport:
    def __init__(self):
        self.aborts = 0

    def abort(self):
        self.aborts += 1


class Client:
    def __init__(self):
        self.zone = SimpleNamespace(writer=SimpleNamespace(transport=Transport()))
        self.character = dict(slot=2)
        self.before = None
        self.after = None
        self.sent = []
        self.guards = []

    async def send_guarded(self, body, guard):
        if self.before is not None:
            await self.before()
        self.guards.append(guard)
        if not guard():
            raise ProtocolError('Guard rejected')
        self.sent.append(body)
        if self.after is not None:
            await self.after()


class Host(QuestActionSession):
    def __init__(self):
        self.epoch = 5
        self.entry_generation = 2
        self.skill_rx_seq = 100
        self.client = Client()
        self.world = dict(map='057', player=dict(name='synthetic', type=0, gold=4100,
            hp=22, stats=[0] * 14, nickname=0), quests={}, quests_snapshot_complete=True,
            inventory=dict(pocket={}, equipment={}), skills=[dict(skill=1, level=1, allocated_sp=4)],
            skill_points=1, entities={'5:3': dict(id=3, kind=5, resource=210, cell=[163, 89])},
            combat=dict(target=None), pickup_pending={})
        self.owner_pet_context = object()
        self.pets = {str(i): dict(raw=f'synthetic-{i}', generation=1) for i in range(6)}
        self.owner_ready = self.quest_ready = self.ready = True
        self.loaded = True
        self.phase = 'online'
        self.latest = {0: dict(cell=[162, 89], target=[162, 89])}
        self.motion_proof = True
        self.motion_attack_tainted = False
        self.width = self.height = 256
        self.flags = bytes(256 * 256)
        self.dialog_session = DialogSession()
        self.request_lock = asyncio.Lock()
        self.shared_busy = self.storage_busy = False
        self.pending = self.inventory_intent = None
        self.events = []
        self.timers = []
        self.init_shop_purchase()
        self.reset_shop_purchase_entry()

    def emit(self, kind, **data):
        self.events.append((kind, data))

    def task(self, coroutine):
        self.timers.append(coroutine)

    def set_phase(self, phase, **kwargs):
        self.phase = phase
        self.ready = False
        self.owner_ready = False
        self.quest_ready = False
        self.invalidate_shop_purchase()

    def _owner_pet_current(self):
        return self.owner_ready

    def _quest_current(self):
        return self.quest_ready

    def _skill_allocation_ready(self):
        if not self.ready or not self.owner_ready or not self.loaded or self.phase != 'online':
            raise ValueError('Incomplete authoritative asset barrier')
        return deepcopy(self.pets)

    def _learning_other_idle(self, operation=None):
        flow = self.dialog_session
        if (self.shared_busy or self.pending or self.inventory_intent
                or self.world['combat']['target'] or self.world['pickup_pending']
                or flow.uncertain or flow.pending is not None and (
                    operation is None or flow is not operation['context'][5]
                    or flow.pending['request_id'] != operation['request']['request_id'])):
            raise ValueError('Busy host')

    def check_storage_idle(self):
        if self.storage_busy:
            raise ValueError('Storage busy')

    def check_shop_idle(self):
        self.check_shop_purchase_idle()

    def publish_dialog(self, result=None):
        self.observe_skill_learning_dialog(result)

    def menu(self, action='accept', request_id='read'):
        # Current server reply through the real dialog state machine.
        self.dialog_session.close()
        pending, _ = self.dialog_session.request(request_id, 3, 210)
        self.publish_dialog(pending)
        packet = dialog(choices=(6 if action == 'accept' else 12,))
        result = self.dialog_session.receive(npc_dialog(packet), 210)
        self.publish_dialog(result)

    def envelope(self, request_id='quest'):
        return self.quest_action_view()['candidate'] | dict(request_id=request_id)

    def receive(self, body, *, notify=True, project=True):
        self.skill_rx_seq += 1
        if project and body[0] == 0x42:
            row = parse_quest_update(body)
            self.world['quests'][str(row['quest'])] = row['state']
        elif project and body[0] == 0x43:
            self.world['quests'] = parse_quest_snapshot(body)
        elif body[0] == 0xa7:
            result = self.dialog_session.receive(npc_dialog(body), 210)
            if notify and result is not None:
                self.publish_dialog(result)
        self.observe_skill_learning(body, self.skill_rx_seq)
        self.check_skill_learning_continuity()

    def reenter(self, same_character=True):
        self.invalidate_shop_purchase()
        self.epoch += 1
        self.entry_generation += 1
        self.world = deepcopy(self.world)
        if not same_character:
            self.world['player']['name'] = 'other'
        self.client = Client()
        self.dialog_session = DialogSession()
        self.owner_pet_context = object()
        self.owner_ready = self.quest_ready = self.ready = self.loaded = True
        self.phase = 'online'
        self.reset_shop_purchase_entry()


class QuestActionSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        # Deliberately finite boundary stubs; actual delegation is asserted too.
        self.patches = [patch.object(SkillLearningSession, method) for method in (
            'init_shop_purchase', 'reset_shop_purchase_entry', 'invalidate_shop_purchase',
            'check_shop_purchase_idle', 'observe_skill_learning_dialog',
            'observe_skill_learning', 'check_skill_learning_continuity')]
        self.parents = [p.start() for p in self.patches]
        self.b = Host()
        self.b.menu()
        self.obj = self.b.envelope()

    async def asyncTearDown(self):
        for timer in self.b.timers:
            timer.close()
        for p in reversed(self.patches):
            p.stop()

    async def submit(self, **changes):
        return await self.b.quest_action(self.obj | changes)

    def result(self):
        return self.b.quest_action_view()['operation']

    async def timeout(self):
        timer = self.b.timers.pop()
        with patch('quest_action_session.REPLY_TIMEOUT', 0):
            await timer

    async def test_accept_both_orders_one_write_no_prediction(self):
        for reverse in (False, True):
            with self.subTest(reverse=reverse):
                if reverse:
                    self.b.reenter()
                    self.b.world['quests'] = {}
                    self.b.menu(request_id='read2')
                    self.obj = self.b.envelope('second')
                before = deepcopy(self.b.world)
                self.assertEqual((await self.submit())['status'], 'pending')
                self.assertEqual(self.b.world, before)
                self.assertEqual(self.b.client.sent, [b'\xa6\x03\x00\x06\x00'])
                packets = [update(1), dialog(_ACCEPT_TEXT)]
                if reverse:
                    packets.reverse()
                self.b.receive(packets[0])
                self.assertEqual(self.result()['status'], 'pending')
                self.b.receive(packets[1])
                self.assertEqual(self.result()['status'], 'confirmed')
                self.assertEqual(self.b.world['player']['gold'], 4100)
                self.assertIsNone(self.b.quest_action_pending)
                self.assertEqual(self.b.client.zone.writer.transport.aborts, 0)

    async def test_submit_exact_success_and_missing_bead_refusal(self):
        self.b.world['quests'] = {'1': 1, '65535': 254}
        self.b.menu('submit', 'read-submit')
        self.obj = self.b.envelope()
        await self.submit()
        before = deepcopy(self.b.world)
        self.b.receive(dialog('你有没有物品 声音的起源,声音的传播,声音的消失'))
        self.assertEqual(self.result()['status'], 'rejected')
        self.assertEqual(self.b.world, before)
        self.b.menu('submit', 'read-again')
        self.obj = self.b.envelope('second')
        await self.submit()
        self.b.receive(dialog(_SUBMIT_TEXT))
        self.b.receive(update(2))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertEqual(self.b.world['player']['gold'], 4100)
        self.assertEqual(self.b.world['inventory'], before['inventory'])
        self.assertEqual(self.b.world['quests'], {'1': 2, '65535': 254})

    async def test_refusal_late_42_applies_then_recovers_without_rewriting_receipt(self):
        self.b.world['quests'] = {'1': 1}
        self.b.menu('submit', 'read-submit')
        self.obj = self.b.envelope()
        await self.submit()
        self.b.receive(dialog('你有没有物品 声音的起源'))
        self.assertEqual(self.result()['status'], 'rejected')
        self.b.receive(update(2))
        self.assertEqual(self.b.world['quests']['1'], 2)
        self.assertEqual(self.result()['status'], 'rejected')
        self.assertEqual(self.b.phase, 'reconnecting')
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 1)

    async def test_idempotence_strict_intent_and_256_limit(self):
        first = await self.submit()
        self.assertEqual(await self.submit(), first)
        for changes in (dict(action='submit'), dict(expected=dict(self.obj['expected'], gold=4101))):
            with self.assertRaises(ValueError):
                await self.submit(**changes)
        self.assertEqual(len(self.b.client.sent), 1)
        self.b.receive(update(1))
        self.b.receive(dialog(_ACCEPT_TEXT))
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.b.quest_action_requests.update({str(i): {} for i in range(256)})
        with self.assertRaises(ValueError):
            await self.submit(request_id='overflow')

    async def test_strict_fields_and_candidate_preconditions(self):
        for changes in (dict(epoch=True), dict(revision=True), dict(expected_resource=True),
                        dict(request_id='bad space'), dict(action='other'), dict(extra=1),
                        dict(expected={}), dict(npc_key='5:4')):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                await self.submit(**changes)
        mutations = [lambda: self.b.world.update(quests_snapshot_complete=False),
            lambda: self.b.world['quests'].update({'1': 1}),
            lambda: self.b.world.update(map='003'),
            lambda: self.b.world['entities']['5:3'].update(resource=211),
            lambda: self.b.latest[0].update(cell=[1, 1], target=[1, 1]),
            lambda: setattr(self.b, 'motion_proof', False),
            lambda: setattr(self.b, 'shared_busy', True),
            lambda: setattr(self.b, 'storage_busy', True),
            lambda: self.b.dialog_session.dialog['options'].append(dict(id=6)),
            lambda: self.b.dialog_session.dialog['options'].append(dict(id=12)),
            lambda: setattr(self.b, 'quest_ready', False)]
        for mutate in mutations:
            self.b = Host()
            self.b.menu()
            mutate()
            self.assertIsNone(self.b.quest_action_view()['candidate'])
        self.assertEqual(self.b.client.sent, [])

    async def test_write_guard_rechecks_every_coordinate_flow_entity_and_assets(self):
        mutations = [lambda: setattr(self.b, 'epoch', self.b.epoch + 1),
            lambda: setattr(self.b, 'client', Client()),
            lambda: setattr(self.b, 'world', deepcopy(self.b.world)),
            lambda: setattr(self.b.client, 'zone', Client().zone),
            lambda: setattr(self.b, 'entry_generation', self.b.entry_generation + 1),
            lambda: setattr(self.b, 'dialog_session', DialogSession()),
            lambda: self.b.world['entities'].__setitem__('5:3', deepcopy(self.b.world['entities']['5:3'])),
            lambda: self.b.world['entities']['5:3']['cell'].__setitem__(0, 164),
            lambda: self.b.world['player'].update(gold=1),
            lambda: self.b.pets['5'].update(raw='changed'),
            lambda: self.b.world['skills'][0].update(level=2),
            lambda: setattr(self.b, 'shared_busy', True),
            lambda: setattr(self.b, 'storage_busy', True),
            lambda: self.b.dialog_session.close()]
        for mutate in mutations:
            with self.subTest(mutation=mutate):
                self.b = Host()
                self.b.menu()
                self.obj = self.b.envelope()
                old = self.b.client
                async def before():
                    mutate()
                old.before = before
                result = await self.submit()
                self.assertEqual(result['status'], 'unconfirmed')
                self.assertEqual(old.sent, [])
                if self.b.client is not old:
                    self.assertEqual(self.b.client.zone.writer.transport.aborts, 0)

    async def test_old_menu_entity_replacement_and_result_identity_rejected(self):
        self.b.world['entities']['5:3'] = deepcopy(self.b.world['entities']['5:3'])
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        self.b.menu(request_id='new-menu')
        self.obj = self.b.envelope()
        await self.submit()
        self.b.skill_rx_seq += 1
        packet = dialog(_ACCEPT_TEXT)
        result = self.b.dialog_session.receive(npc_dialog(packet), 210)
        self.b.publish_dialog(result)
        self.b.dialog_session.requests['quest'] = deepcopy(result)
        self.b.observe_quest_action(packet, self.b.skill_rx_seq)
        self.assertEqual(self.result()['status'], 'conflict')

    async def test_all_past_ids_reserved_across_reentry(self):
        await self.submit()
        self.b.receive(update(1))
        self.b.receive(dialog(_ACCEPT_TEXT))
        self.b.menu('submit', 'submit-menu')
        self.obj = self.b.envelope('second')
        await self.submit()
        self.b.receive(dialog('你有没有物品 声音的起源'))
        self.b.reenter()
        self.b.menu('submit', 'new-menu')
        self.obj = self.b.envelope('quest')
        with self.assertRaises(ValueError):
            await self.submit()
        self.assertEqual(self.b.client.sent, [])

    async def test_missing_bead_refusal_with_any_asset_drift_is_conflict(self):
        self.b.world['quests'] = {'1': 1}
        self.b.menu('submit', 'submit-menu')
        self.obj = self.b.envelope()
        await self.submit()
        self.b.world['player']['gold'] += 3000
        self.b.receive(dialog('你有没有物品 声音的起源'))
        self.assertEqual(self.result()['status'], 'conflict')
        self.assertEqual(self.b.world['player']['gold'], 7100)
        self.assertEqual(self.b.phase, 'reconnecting')

    async def test_actual_write_floor_and_guard_is_single_use(self):
        async def before():
            self.b.skill_rx_seq = 200
        self.b.client.before = before
        await self.submit()
        operation = self.b.quest_action_pending
        self.assertEqual(operation['sequence'], 200)
        self.assertFalse(self.b.client.guards[0]())
        self.b.observe_quest_action(update(1), 200)
        self.assertIsNone(self.result()['observed'])
        self.b.receive(update(1))
        self.b.receive(dialog(_ACCEPT_TEXT))
        self.assertEqual(self.result()['status'], 'confirmed')

    async def test_final_packet_drift_checks_all_assets_before_model_confirmation(self):
        changes = [lambda: self.b.world['player'].update(gold=7100),
            lambda: self.b.world['player'].update(hp=21),
            lambda: self.b.world['inventory']['equipment'].update({'0': {'bad': True}}),
            lambda: self.b.world['quests'].update({'2': 1}),
            lambda: self.b.world['skills'][0].update(level=2),
            lambda: self.b.world.update(skill_points=2),
            lambda: self.b.pets['5'].update(raw='changed')]
        for mutate in changes:
            self.b = Host()
            self.b.menu()
            self.obj = self.b.envelope()
            await self.submit()
            self.b.receive(update(1))
            operation = self.b.quest_action_pending
            mutate()
            self.b.receive(dialog(_ACCEPT_TEXT))
            self.assertEqual(self.result()['status'], 'conflict')
            self.assertIsNone(operation['pure'].public()['observed']['dialog'])
            for timer in self.b.timers:
                timer.close()
            self.b.timers.clear()

    async def test_unapplied_or_wrong_42_and_unattributed_a7_conflict(self):
        for packet, options in ((update(1), dict(project=False)), (update(1, 2), {}),
                                (dialog(_ACCEPT_TEXT), dict(notify=False)),
                                (dialog(_ACCEPT_TEXT, npc=4), {}),
                                (dialog('unknown'), {})):
            self.b = Host()
            self.b.menu()
            self.obj = self.b.envelope()
            await self.submit()
            self.b.receive(packet, **options)
            self.assertEqual(self.result()['status'], 'conflict')
            for timer in self.b.timers:
                timer.close()
            self.b.timers.clear()

    async def test_concurrent_same_id_is_serialized_and_conflicting_intent_rejected(self):
        entered, release = asyncio.Event(), asyncio.Event()
        async def before():
            entered.set()
            await release.wait()
        self.b.client.before = before
        first = asyncio.create_task(self.submit())
        await entered.wait()
        duplicate = asyncio.create_task(self.submit())
        different = asyncio.create_task(self.submit(request_id='different'))
        release.set()
        self.assertEqual(await first, await duplicate)
        with self.assertRaises(ValueError):
            await different
        self.assertEqual(len(self.b.client.sent), 1)

    async def test_cancellation_while_queued_seals_without_any_write(self):
        entered, release = asyncio.Event(), asyncio.Event()
        async def before():
            entered.set()
            await release.wait()
        self.b.client.before = before
        task = asyncio.create_task(self.submit())
        await entered.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertFalse(self.result()['write_started'])
        self.assertEqual(self.b.client.sent, [])
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 1)

    async def test_a7_metadata_revision_choice_and_uuid_binding(self):
        for field, wrong in (('choice', 12), ('requested_revision', 999), ('request_id', 'other')):
            self.b = Host()
            self.b.menu()
            self.obj = self.b.envelope()
            await self.submit()
            self.b.skill_rx_seq += 1
            packet = dialog(_ACCEPT_TEXT)
            result = self.b.dialog_session.receive(npc_dialog(packet), 210)
            result[field] = wrong
            self.b.publish_dialog(result)
            self.b.observe_quest_action(packet, self.b.skill_rx_seq)
            self.assertEqual(self.result()['status'], 'conflict')
            for timer in self.b.timers:
                timer.close()
            self.b.timers.clear()

    async def test_close_after_send_retains_lock_accepts_exact_response(self):
        await self.submit()
        self.b.dialog_session.close()
        self.b.publish_dialog()
        with self.assertRaises(ValueError):
            self.b.check_shop_purchase_idle()
        self.b.receive(update(1))
        self.b.receive(dialog(_ACCEPT_TEXT))
        self.assertEqual(self.result()['status'], 'confirmed')
        self.assertIsNone(self.b.dialog_session.dialog)
        self.assertEqual(len(self.b.client.sent), 1)

    async def test_timeout_single_42_and_new_43_do_not_complete_old_receipt(self):
        await self.submit()
        self.b.receive(update(1))
        await self.timeout()
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.result()['observed']['quest'], dict(quest=1, state=1))
        self.assertIsNone(self.result()['observed']['dialog'])
        self.assertEqual(self.b.phase, 'reconnecting')
        self.b.reenter()
        self.b.receive(b'\x43\x01\x00\x01\x00\x01')
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertTrue(self.result()['prior_session'])
        self.assertEqual(self.b.client.sent, [])

    async def test_live_snapshot_cannot_ack(self):
        await self.submit()
        self.b.receive(b'\x43\x00\x00')
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertEqual(self.b.phase, 'reconnecting')

    async def test_send_error_or_cancellation_no_resend(self):
        for error in (OSError('uncertain'), asyncio.CancelledError()):
            self.b = Host()
            self.b.menu()
            self.obj = self.b.envelope()
            async def after():
                raise error
            self.b.client.after = after
            if isinstance(error, asyncio.CancelledError):
                with self.assertRaises(asyncio.CancelledError):
                    await self.submit()
            else:
                self.assertEqual((await self.submit())['status'], 'unconfirmed')
            self.assertEqual(len(self.b.client.sent), 1)
            self.assertEqual((await self.submit())['status'], 'unconfirmed')
            self.assertEqual(len(self.b.client.sent), 1)
            self.assertEqual(self.b.client.zone.writer.transport.aborts, 1)

    async def test_received_success_wins_over_later_send_failure(self):
        async def after():
            self.b.receive(update(1))
            self.b.receive(dialog(_ACCEPT_TEXT))
            raise OSError('drain failed after result')
        self.b.client.after = after
        self.assertEqual((await self.submit())['status'], 'confirmed')
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 0)

    async def test_reentry_old_timeout_callback_and_character_receipt_isolation(self):
        await self.submit()
        old_timer = self.b.timers.pop()
        old_operation = self.b.quest_action_pending
        self.b.reenter()
        self.assertTrue(self.result()['prior_session'])
        self.b.menu(request_id='new-read')
        self.obj = self.b.envelope('new-write')
        await self.submit()
        current = self.b.quest_action_pending
        with patch('quest_action_session.REPLY_TIMEOUT', 0):
            await old_timer
        self.b._recover_quest_action(old_operation)
        self.assertIs(self.b.quest_action_pending, current)
        self.assertEqual(self.b.phase, 'online')
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 0)
        self.b.reenter(same_character=False)
        self.assertIsNone(self.result())

    async def test_invalidation_seals_offline_receipt_and_delegates_parent_hooks(self):
        await self.submit()
        self.b.set_phase('offline')
        self.assertEqual(self.result()['status'], 'unconfirmed')
        self.assertIsNone(self.b.quest_action_view()['candidate'])
        self.b.observe_skill_learning(b'\x00', self.b.skill_rx_seq + 1)
        self.b.check_skill_learning_continuity()
        for mock in self.parents:
            self.assertTrue(mock.called)


if __name__ == '__main__':
    unittest.main()
