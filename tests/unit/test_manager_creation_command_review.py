"""T177 independent offline lifecycle review, with an explicit name-policy seam.

No transport/config/resources. Parsed 02 rows below are synthetic and cannot
establish freshness, same-Manager provenance, or persisted character creation.
"""
import _paths
import asyncio
import unittest
from unittest.mock import patch

from character_creation_draft import CharacterCreationDraft
from character_creation_intent import CharacterCreationIntent
from manager_creation_command import ManagerCreationCommand


class ManagerCreationCommandIndependentReviewTests(unittest.IsolatedAsyncioTestCase):
    CONTEXT = (31, 47)

    def intent(self):
        templates = [dict(type=kind, str=12, dex=13, aim=14, luck=15, points=3)
                     for kind in range(4)]
        draft = CharacterCreationDraft(*self.CONTEXT, 2, [], templates)
        draft.select_type(3)
        draft.allocate('luck', 3)
        seam = object()

        def validate(name, policy):
            self.assertEqual(name, 'Review177')
            self.assertIs(policy, seam)
            return b'Review177'

        with patch('character_creation_intent.validate_creation_name', side_effect=validate):
            return CharacterCreationIntent('review177', draft, 'Review177', seam)

    def row(self, **changes):
        row = dict(slot=2, name='Review177', type=3, level=1, stats=[12, 13, 14],
                   status=0, status_time=0, pets=[])
        row.update(changes)
        return row

    def queued(self, callback=None):
        command = ManagerCreationCommand(*self.CONTEXT, on_change=callback)
        intent = self.intent()
        command.queue(intent, *self.CONTEXT)
        return command, intent

    def send(self, command, intent):
        command.mark_sending(intent, *self.CONTEXT)

    def result(self, command, intent, code=0):
        command.accept_result(bytes((5, code)), intent, *self.CONTEXT)

    async def test_same_fields_from_another_owner_cannot_touch_any_phase(self):
        old, old_intent = self.queued()
        old.close()
        command, intent = self.queued()
        self.assertEqual(old_intent.public(), intent.public())
        for phase in ('queued', 'awaiting_result', 'awaiting_list', 'completed', 'closed'):
            with self.subTest(phase=phase):
                before = command.public()
                for action in (
                    lambda: command.mark_sending(old_intent, *self.CONTEXT),
                    lambda: command.accept_result(b'\x05\xff', old_intent, *self.CONTEXT),
                    lambda: command.accept_list(None, old_intent, *self.CONTEXT),
                ):
                    with self.assertRaises(ValueError):
                        action()
                    self.assertEqual(command.public(), before)
                with self.assertRaises(ValueError):
                    await command.wait(old_intent, *self.CONTEXT)
                if phase == 'queued':
                    self.send(command, intent)
                elif phase == 'awaiting_result':
                    self.result(command, intent)
                elif phase == 'awaiting_list':
                    command.accept_list([self.row()], intent, *self.CONTEXT)
                elif phase == 'completed':
                    command.close()
        self.assertTrue((await command.wait(intent, *self.CONTEXT))['listed'])

    async def test_cancelled_queued_waiter_does_not_remove_send_or_second_waiter(self):
        command, intent = self.queued()
        cancelled = asyncio.create_task(command.wait(intent, *self.CONTEXT))
        retained = asyncio.create_task(command.wait(intent, *self.CONTEXT))
        await asyncio.sleep(0)
        cancelled.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await cancelled
        self.assertTrue(command.pending)
        self.assertTrue(command.wake.is_set())
        self.assertFalse(command.sent)
        self.send(command, intent)
        self.result(command, intent, 2)
        self.assertEqual((await retained)['status'], 'slot_occupied')
        with self.assertRaises(ValueError):
            command.queue(self.intent(), *self.CONTEXT)

    async def test_cancellation_after_resolution_keeps_cached_result_for_other_waiters(self):
        command, intent = self.queued()
        waiter = asyncio.create_task(command.wait(intent, *self.CONTEXT))
        await asyncio.sleep(0)
        self.send(command, intent)
        self.result(command, intent, 1)
        waiter.cancel()  # Resolution occurred, but the waiter has not resumed.
        with self.assertRaises(asyncio.CancelledError):
            await waiter
        self.assertFalse(command.pending)
        self.assertEqual((await command.wait(intent, *self.CONTEXT))['status'], 'name_taken')

    async def test_completed_snapshot_is_not_current_owner_liveness(self):
        command, intent = self.queued()
        self.send(command, intent)
        self.result(command, intent)
        command.accept_list([self.row()], intent, *self.CONTEXT)
        command.close()
        result = await command.wait(intent, *self.CONTEXT)
        self.assertTrue(result['active'])  # Completion-time snapshot by contract.
        self.assertFalse(command.public()['active'])
        self.assertTrue(result['listed'])
        self.assertEqual(result['status'], 'created_unverified')
        with self.assertRaises(ValueError):
            command.queue(self.intent(), *self.CONTEXT)

    async def test_cancelled_callback_at_refusal_list_and_close_settles_waiters(self):
        for terminal in ('refusal', 'list', 'close'):
            with self.subTest(terminal=terminal):
                calls = []
                error = asyncio.CancelledError('synthetic publisher cancellation')

                def publish(state):
                    calls.append(state['phase'])
                    if state['phase'] in ('completed', 'closed'):
                        raise error

                command, intent = self.queued(publish)
                self.send(command, intent)
                if terminal == 'list':
                    self.result(command, intent)
                with self.assertRaises(asyncio.CancelledError) as owner_error:
                    if terminal == 'refusal':
                        self.result(command, intent, 1)
                    elif terminal == 'list':
                        command.accept_list([self.row()], intent, *self.CONTEXT)
                    else:
                        command.close()
                self.assertIs(owner_error.exception, error)
                with self.assertRaises(asyncio.CancelledError) as waiter_error:
                    await command.wait(intent, *self.CONTEXT)
                self.assertIs(waiter_error.exception, error)
                self.assertFalse(command.pending)
                self.assertFalse(command.active)
                self.assertEqual(command.public()['phase'], 'failed')
                count = len(calls)
                command.close()
                command.timeout()
                self.assertEqual(len(calls), count)
                expected = dict(refusal='name_taken', list='created_unverified', close='unconfirmed')
                self.assertEqual(command.public()['status'], expected[terminal])
                self.assertEqual(command.public()['listed'], terminal == 'list')

    async def test_future_returning_callback_is_rejected_without_hanging_command(self):
        returned = asyncio.get_running_loop().create_future()
        command = ManagerCreationCommand(*self.CONTEXT, on_change=lambda _: returned)
        intent = self.intent()
        try:
            with self.assertRaises(ValueError):
                command.queue(intent, *self.CONTEXT)
            with self.assertRaises(ValueError):
                await command.wait(intent, *self.CONTEXT)
            self.assertFalse(command.pending)
            self.assertFalse(command.active)
            self.assertEqual(intent.public()['status'], 'prepared')
        finally:
            returned.cancel()  # Callback-created work remains the callback owner's responsibility.

    async def test_caught_callback_reentry_cannot_mutate_the_outer_transition(self):
        attempts = []
        intent = self.intent()

        def publish(state):
            if state['phase'] != 'awaiting_result':
                return
            for action in (
                lambda: command.queue(intent, *self.CONTEXT),
                lambda: command.mark_sending(intent, *self.CONTEXT),
                lambda: command.accept_result(b'\x05\x00', intent, *self.CONTEXT),
                lambda: command.accept_list([self.row()], intent, *self.CONTEXT),
                command.close,
                command.timeout,
            ):
                with self.assertRaises(ValueError):
                    action()
                attempts.append(command.public())

        command = ManagerCreationCommand(*self.CONTEXT, on_change=publish)
        command.queue(intent, *self.CONTEXT)
        self.send(command, intent)
        self.assertEqual(len(attempts), 6)
        self.assertTrue(all(state == command.public() for state in attempts))
        self.assertTrue(command.pending)
        self.result(command, intent, 2)
        self.assertEqual((await command.wait(intent, *self.CONTEXT))['status'], 'slot_occupied')

    async def test_matching_last_slot_in_unordered_full_list_requires_every_row_valid(self):
        good = [self.row(slot=1, name='Other1', type=1),
                self.row(), self.row(slot=0, name='Other0', type=0)]
        for malformed in (False, True):
            with self.subTest(malformed=malformed):
                command, intent = self.queued()
                self.send(command, intent)
                self.result(command, intent)
                rows = [dict(row) for row in good]
                if malformed:
                    rows[-1]['status_time'] = True
                    with self.assertRaises(ValueError):
                        command.accept_list(rows, intent, *self.CONTEXT)
                    with self.assertRaises(ValueError):
                        await command.wait(intent, *self.CONTEXT)
                    self.assertFalse(command.public()['listed'])
                else:
                    command.accept_list(rows, intent, *self.CONTEXT)
                    self.assertTrue((await command.wait(intent, *self.CONTEXT))['listed'])
                self.assertEqual(command.public()['status'], 'created_unverified')


if __name__ == '__main__':
    unittest.main()
