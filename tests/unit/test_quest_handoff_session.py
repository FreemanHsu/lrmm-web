"""Finite offline host boundary: real dialog/intent/journal, synthetic assets."""
import _paths
import asyncio
from copy import deepcopy
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import uuid

from client import ProtocolError
from dialogs import DialogSession
from quest_action_session import QuestActionSession
from quest_handoff import HANDOFF_TEXT
from quest_handoff_session import QuestHandoffSession
from skill_learning_session import SkillLearningSession
from test_quest_action_session import Host as OldHost, Client, dialog


class Host(QuestHandoffSession, OldHost):
    def __init__(self, directory):
        OldHost.__init__(self)
        self.world['map'] = '017'
        self.world.update(synthesis_techniques_complete=True, synthesis_techniques=[], skill_effects={})
        self.world['quests'] = {'2': 2}
        self.world['entities']['5:3']['resource'] = 251
        self.latest[0]['position_valid'] = True
        self.client.character = dict(slot=2, name='synthetic', type=0)
        self.init_quest_handoff(directory)
        self.advance_quest_handoff_epoch()
        self.handled_dialogs = []

    def task(self, coroutine):
        task = asyncio.create_task(coroutine)
        self.timers.append(task)
        return task

    def _learning_other_idle(self, operation=None):
        self.check_skill_idle()
        OldHost._learning_other_idle(self, operation)

    def publish_dialog(self, result=None):
        if hasattr(self, 'handled_dialogs'):
            self.handled_dialogs.append(deepcopy(result))
        super().publish_dialog(result)

    def request(self):
        return self.quest_handoff_view()['candidates'][0] | dict(request_id=str(uuid.uuid4()))

    def receive(self, body):
        self.skill_rx_seq += 1
        if body[0] == 0xa7:
            consumed = self.route_quest_handoff_dialog(body, self.skill_rx_seq)
            if not consumed:
                return False
        self.check_quest_handoff_continuity()
        return True

    def reenter(self, same_character=True):
        OldHost.reenter(self, same_character)
        self.client.character = dict(slot=2, name=self.world['player']['name'], type=0)
        self.advance_quest_handoff_epoch()


class HandoffSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.patches = [patch.object(SkillLearningSession, name) for name in (
            'init_shop_purchase', 'reset_shop_purchase_entry', 'invalidate_shop_purchase',
            'check_shop_purchase_idle', 'observe_skill_learning_dialog',
            'observe_skill_learning', 'check_skill_learning_continuity')]
        self.patches.append(patch.object(SkillLearningSession, 'check_skill_idle', create=True))
        for p in self.patches:
            p.start()
        self.tmp = tempfile.TemporaryDirectory()
        self.b = Host(Path(self.tmp.name).resolve() / 'journal')
        self.obj = self.b.request()

    async def asyncTearDown(self):
        for task in self.b.timers:
            task.cancel()
        await asyncio.gather(*self.b.timers, return_exceptions=True)
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    async def submit(self, obj=None):
        return await self.b.quest_handoff_action(obj or self.obj)

    def operation(self):
        records = self.b._handoff_records(dict(slot=2, name='synthetic', type=0))
        return self.b._handoff_public(records[-1])

    async def test_explicit_one_write_exact_text_keeps_hidden_unknown(self):
        result = await self.submit()
        self.assertEqual(result['status'], 'pending')
        self.assertEqual(self.b.client.sent, [b'\xa6\x03\x00\x01\x00'])
        self.assertTrue(self.b.dialog_session.pending['closed'])
        self.assertIsNone(self.b.dialog_session.dialog)
        self.b.receive(dialog(HANDOFF_TEXT))
        op = self.operation()
        self.assertEqual(op['status'], 'reply_observed')
        self.assertEqual(op['observed']['texts'], [HANDOFF_TEXT])
        self.assertEqual((op['hidden_count'], op['hidden_write_verified'], op['persistence_verified']), (None, False, False))
        self.assertIsNone(self.b.dialog_session.pending)
        self.assertIsNone(self.b.dialog_session.dialog)
        self.assertEqual(self.b.handled_dialogs[-1]['status'], 'closed')
        self.assertFalse(self.b.quest_handoff_view()['blocks_actions'])
        self.assertTrue(self.b.quest_handoff_view()['prevents_repeat'])
        self.assertEqual(await self.submit(), op)
        with self.assertRaises(ValueError):
            await self.submit(self.obj | dict(request_id=str(uuid.uuid4())))
        self.assertEqual(len(self.b.client.sent), 1)

    async def test_same_id_different_envelope_is_rejected(self):
        await self.submit()
        with self.assertRaises(ValueError):
            await self.submit(self.obj | dict(revision=self.obj['revision'] + 1))
        self.assertEqual(len(self.b.client.sent), 1)

    async def test_old_complete_ordinary_open_policy_is_unchanged(self):
        from quest_action_profile import menu_allowed
        self.assertFalse(menu_allowed(251, self.b.world))
        self.assertTrue(self.b.quest_handoff_view()['available'])

    async def test_strict_stage_alive_stationary_and_complete_barriers(self):
        for edit in (
            lambda b: b.world['quests'].update({'3': 1}),
            lambda b: b.world['quests'].update({'9': 2}),
            lambda b: b.world['quests'].update({'12': 0}),
            lambda b: b.world['quests'].update({'2': True}),
            lambda b: b.world['quests'].update({'2': 2.0}),
            lambda b: b.world.update(map='003'),
            lambda b: b.world['player'].update(hp=0),
            lambda b: b.world['player'].update(status=1),
            lambda b: b.latest[0].update(target=[163, 89]),
            lambda b: b.latest[0].update(position_valid=False),
            lambda b: b.latest[0].update(position_requires_resync=True),
            lambda b: b.world.update(quests_snapshot_complete=False),
            lambda b: b.client.character.update(name='other'),
        ):
            world, latest, character = deepcopy(self.b.world), deepcopy(self.b.latest), deepcopy(self.b.client.character)
            edit(self.b)
            self.assertFalse(self.b.quest_handoff_view()['available'])
            self.b.world.clear(); self.b.world.update(world)
            self.b.latest = latest; self.b.client.character = character
        self.assertEqual(self.b.client.sent, [])

    async def test_candidate_revision_detects_asset_and_entity_aba(self):
        first = self.b.request()
        self.b.world['inventory']['pocket']['1'] = {'item': 1}
        second = self.b.request()
        self.b.world['inventory']['pocket'].clear()
        third = self.b.request()
        self.assertLess(first['revision'], second['revision'])
        self.assertLess(second['revision'], third['revision'])
        self.b.world['entities']['5:3'] = deepcopy(self.b.world['entities']['5:3'])
        fourth = self.b.request()
        self.assertGreater(fourth['revision'], third['revision'])
        with self.assertRaises(ValueError):
            await self.submit(first)
        self.assertEqual(self.b.client.sent, [])

    async def test_bad_confirm_fields_fail_before_prepare(self):
        for change in (dict(epoch=True), dict(revision=1.0), dict(expected_resource=True),
                       dict(npc_key='5:03'), dict(request_id='not-uuid'), dict(choice=1)):
            with self.assertRaises(ValueError):
                await self.submit(self.obj | change)
        self.assertEqual(self.b.quest_handoff_view()['operations'], [])

    async def test_actual_write_guard_sees_asset_change(self):
        async def before():
            self.b.world['player']['gold'] += 1
        self.b.client.before = before
        result = await self.submit()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(result['delivery'], 'not_sent')
        self.assertFalse(result['may_have_sent'])
        self.assertEqual(self.b.client.sent, [])
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 1)

    async def test_actual_write_guard_rejects_same_key_replacement(self):
        async def before():
            self.b.world['entities']['5:3'] = deepcopy(self.b.world['entities']['5:3'])
        self.b.client.before = before
        result = await self.submit()
        self.assertEqual(result['delivery'], 'not_sent')
        self.assertEqual(self.b.client.sent, [])

    async def test_prewrite_and_wrong_npc_a7_cannot_consume_reservation(self):
        async def before():
            self.b.receive(dialog(HANDOFF_TEXT))
            self.assertIsNotNone(self.b.dialog_session.pending)
            self.assertIsNone(self.b.dialog_session.dialog)
        self.b.client.before = before
        await self.submit()
        self.b.receive(dialog(HANDOFF_TEXT, npc=4))
        self.assertEqual(self.operation()['status'], 'pending')
        self.assertIsNotNone(self.b.dialog_session.pending)
        self.b.receive(dialog(HANDOFF_TEXT))
        self.assertEqual(self.operation()['status'], 'reply_observed')
        self.assertEqual(len(self.b.client.sent), 1)

    async def test_other_legal_reply_only_text_and_no_options(self):
        await self.submit()
        self.b.receive(dialog('其它原回复', choices=(12, 13)))
        result = self.operation()
        self.assertEqual(result['status'], 'unexpected_reply')
        self.assertEqual(result['observed']['texts'], ['其它原回复', '12', '13'])
        self.assertIsNone(self.b.dialog_session.dialog)
        self.assertFalse(self.b.quest_handoff_view()['available'])

    async def test_malformed_reply_seals_unknown_without_menu(self):
        await self.submit()
        self.b.receive(b'\xa7\x03')
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertTrue(self.operation()['may_have_sent'])
        self.assertIsNone(self.b.dialog_session.pending)
        self.assertIsNone(self.b.dialog_session.dialog)
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 1)

    async def test_late_drain_error_does_not_downgrade_reply_or_abort(self):
        async def after():
            self.b.receive(dialog(HANDOFF_TEXT))
            raise OSError('synthetic late drain error')
        self.b.client.after = after
        result = await self.submit()
        self.assertEqual(result['status'], 'reply_observed')
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 0)

    async def test_send_failure_after_write_is_maybe_sent(self):
        async def after():
            raise OSError('synthetic drain error')
        self.b.client.after = after
        result = await self.submit()
        self.assertEqual(result['delivery'], 'may_have_sent')
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(len(self.b.client.sent), 1)
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 1)

    async def test_old_send_callback_never_closes_replacement_world(self):
        old = self.b.client
        async def after():
            self.b.reenter()
            raise OSError('old connection failure')
        old.after = after
        result = await self.submit()
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 0)
        self.assertEqual(self.b.epoch, 6)
        self.assertTrue(self.b.quest_handoff_view()['prevents_repeat'])

    async def test_http_waiter_cancel_does_not_cancel_single_owner_send(self):
        entered, release = asyncio.Event(), asyncio.Event()
        async def before():
            entered.set()
            await release.wait()
        self.b.client.before = before
        waiter = asyncio.create_task(self.submit())
        await entered.wait()
        waiter.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await waiter
        release.set()
        await self.b.timers[0]
        self.assertEqual(len(self.b.client.sent), 1)
        self.b.receive(dialog(HANDOFF_TEXT))
        self.assertEqual(self.operation()['status'], 'reply_observed')

    async def test_shared_gates_block_other_actions_and_owned_guard_passes(self):
        await self.submit()
        with self.assertRaises(ValueError):
            self.b.check_shop_purchase_idle()
        with self.assertRaises(ValueError):
            self.b.check_skill_idle()
        self.b._handoff_continuity(self.b.quest_handoff_pending)
        self.assertIsNone(self.b._handoff_idle_owner)
        self.b.quest_action_pending = object()
        with self.assertRaises(ValueError):
            self.b._handoff_continuity(self.b.quest_handoff_pending)
        self.assertIsNone(self.b._handoff_idle_owner)
        self.b.quest_action_pending = None

    async def test_full_asset_drift_after_write_seals_unknown(self):
        await self.submit()
        self.b.world['inventory']['pocket']['7'] = {'item': 999}
        self.b.check_quest_handoff_continuity()
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertIsNone(self.b.dialog_session.pending)
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 1)

    async def test_mark_failure_cannot_publish_not_sent_or_leak_pending(self):
        with patch.object(self.b._handoff_journal, 'mark_may_have_sent', side_effect=OSError('fault')):
            result = await self.submit()
        self.assertEqual(result['delivery'], 'may_have_sent')
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertTrue(result['storage_fault'])
        self.assertIsNone(self.b.quest_handoff_pending)
        self.assertIsNone(self.b.dialog_session.pending)
        self.assertEqual(self.b.client.sent, [])
        self.assertEqual(self.b.client.zone.writer.transport.aborts, 1)

    async def test_finish_storage_failure_keeps_unknown_and_blocks_replay(self):
        await self.submit()
        with patch.object(self.b._handoff_journal, 'finish', side_effect=OSError('fault')):
            self.b.receive(dialog(HANDOFF_TEXT))
        self.assertIsNone(self.b.quest_handoff_pending)
        self.assertEqual(self.operation()['status'], 'unconfirmed')
        self.assertTrue(self.operation()['storage_fault'])
        self.assertEqual(self.operation()['delivery'], 'may_have_sent')
        self.assertIsNone(self.b.dialog_session.dialog)

    async def test_restart_and_role_isolation_preserve_history_without_send(self):
        await self.submit()
        self.b.receive(dialog(HANDOFF_TEXT))
        self.b.reenter()
        self.assertTrue(self.operation()['prior_session'])
        self.assertEqual((await self.submit())['status'], 'reply_observed')
        self.assertEqual(self.b.client.sent, [])
        self.b.reenter(False)
        self.assertEqual(self.b.quest_handoff_view()['operations'], [])
        self.assertTrue(self.b.quest_handoff_view()['available'])


if __name__ == '__main__':
    unittest.main()
