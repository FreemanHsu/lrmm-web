"""Pure asyncio coordinator checks; no transport or real name-policy assets."""
import _paths
import asyncio
from copy import deepcopy
import unittest
from unittest.mock import patch

from character_creation_draft import CharacterCreationDraft
from character_creation_intent import CharacterCreationIntent
from manager_creation_command import ManagerCreationCommand


class ManagerCreationCommandTests(unittest.IsolatedAsyncioTestCase):
    def intent(self, epoch=8, selection_id=9):
        templates = [dict(type=i, str=4, dex=5, aim=6, luck=7, points=5)
                     for i in range(4)]
        draft = CharacterCreationDraft(epoch, selection_id, 1, [], templates)
        draft.allocate('str', 5)
        # Name validation is an explicit seam, not a forged production policy.
        with patch('character_creation_intent.validate_creation_name',
                   side_effect=lambda name, policy: name.encode('ascii')):
            return CharacterCreationIntent('request-1', draft, 'Probe1707', object())

    def rows(self):
        return [dict(slot=1, name='Probe1707', type=0, level=1, stats=[1, 2, 3],
                     status=0, status_time=0, pets=[])]

    def queued(self, callback=None):
        command = ManagerCreationCommand(8, 9, on_change=callback)
        intent = self.intent()
        command.queue(intent, 8, 9)
        return command, intent

    def sending(self, callback=None):
        command, intent = self.queued(callback)
        command.mark_sending(intent, 8, 9)
        return command, intent

    async def failed(self, command, intent, action, status='unconfirmed'):
        with self.assertRaises(ValueError):
            action()
        with self.assertRaises(ValueError):
            await command.wait(intent, 8, 9)
        self.assertFalse(command.pending)
        self.assertFalse(command.active)
        self.assertEqual(command.public()['status'], status)
        self.assertEqual(command.public()['phase'], 'failed')

    async def test_strict_constructor_and_readonly_properties(self):
        class Integer(int):
            pass
        for epoch, selection_id in ((True, 9), (8, True), (8.0, 9), (8, '9'),
                                    (Integer(8), 9), (-1, 9), (8, 0)):
            with self.assertRaises(ValueError):
                ManagerCreationCommand(epoch, selection_id)
        command = ManagerCreationCommand(8, 9)
        self.assertIsNone(command.payload)
        self.assertFalse(command.pending)
        self.assertFalse(command.wake.is_set())
        for attribute in ('wake', 'payload', 'active', 'pending', 'sent', 'needs_list'):
            with self.assertRaises(AttributeError):
                setattr(command, attribute, None)
        self.assertFalse(hasattr(command, 'future'))

    async def test_queue_validation_does_not_consume_the_only_slot(self):
        command = ManagerCreationCommand(8, 9)
        for intent in (object(), self.intent(epoch=7), self.intent(selection_id=10)):
            with self.assertRaises(ValueError):
                command.queue(intent, 8, 9)
        begun = self.intent()
        begun.begin(8, 9)
        with self.assertRaises(ValueError):
            command.queue(begun, 8, 9)
        intent = self.intent()
        command.queue(intent, 8, 9)
        self.assertTrue(command.wake.is_set())
        self.assertEqual(command.payload, intent.payload)
        self.assertEqual(len(command.payload), 27)
        self.assertEqual(intent.public()['status'], 'prepared')
        command.close()
        self.assertEqual((await command.wait(intent, 8, 9))['status'], 'cancelled')

    async def test_zero_requires_subsequent_complete_list_and_never_means_saved(self):
        changes = []
        command, intent = self.queued(changes.append)
        waiter = asyncio.create_task(command.wait(intent, 8, 9))
        await asyncio.sleep(0)
        self.assertFalse(waiter.done())
        command.mark_sending(intent, 8, 9)
        self.assertEqual(intent.public()['status'], 'pending')
        self.assertFalse(command.wake.is_set())
        accepted = command.accept_result(b'\x05\x00', intent, 8, 9)
        self.assertEqual(accepted['status'], 'created_unverified')
        self.assertFalse(accepted['listed'])
        self.assertTrue(command.needs_list)
        await asyncio.sleep(0)
        self.assertFalse(waiter.done())
        command.accept_list(self.rows(), intent, 8, 9)
        result = await waiter
        self.assertEqual(result['status'], 'created_unverified')
        self.assertTrue(result['listed'])
        self.assertFalse(command.needs_list)
        self.assertEqual(result['phase'], 'completed')
        self.assertEqual([item['phase'] for item in changes],
                         ['queued', 'awaiting_result', 'awaiting_list', 'completed'])
        self.assertNotIn('saved', result)

    async def test_refusals_complete_without_list_but_cannot_requeue(self):
        for code, status in ((1, 'name_taken'), (2, 'slot_occupied')):
            command, intent = self.sending()
            command.accept_result(bytes([5, code]), intent, 8, 9)
            self.assertEqual((await command.wait(intent, 8, 9))['status'], status)
            for next_intent in (intent, self.intent()):
                with self.assertRaises(ValueError):
                    command.queue(next_intent, 8, 9)
            with self.assertRaises(ValueError):
                command.mark_sending(intent, 8, 9)
            self.assertEqual(intent.public()['status'], status)
            self.assertEqual((await command.wait(intent, 8, 9))['status'], status)

    async def test_duplicate_queue_cannot_replace_inflight_intent(self):
        command, intent = self.sending()
        before = command.public()
        for other in (intent, self.intent()):
            with self.assertRaises(ValueError):
                command.queue(other, 8, 9)
            self.assertEqual(command.public(), before)
        command.close()
        self.assertEqual((await command.wait(intent, 8, 9))['status'], 'unconfirmed')

    async def test_cancelled_http_waiter_never_cancels_future_or_reopens_send(self):
        command, intent = self.sending()
        first = asyncio.create_task(command.wait(intent, 8, 9))
        second = asyncio.create_task(command.wait(intent, 8, 9))
        await asyncio.sleep(0)
        first.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await first
        self.assertTrue(command.pending)
        self.assertTrue(command.sent)
        self.assertEqual(intent.public()['status'], 'pending')
        command.accept_result(b'\x05\x01', intent, 8, 9)
        self.assertEqual((await second)['status'], 'name_taken')
        self.assertEqual((await command.wait(intent, 8, 9))['status'], 'name_taken')

    async def test_http_wait_timeout_is_not_owner_timeout(self):
        command, intent = self.sending()
        with self.assertRaises(TimeoutError):
            await asyncio.wait_for(command.wait(intent, 8, 9), timeout=0.001)
        self.assertTrue(command.pending)
        self.assertTrue(command.active)
        command.accept_result(b'\x05\x02', intent, 8, 9)
        self.assertEqual((await command.wait(intent, 8, 9))['status'], 'slot_occupied')

    async def test_owner_close_before_and_after_sending_is_terminal(self):
        for sent in (False, True):
            command, intent = self.sending() if sent else self.queued()
            command.close()
            command.close()
            result = await command.wait(intent, 8, 9)
            self.assertEqual(result['status'], 'unconfirmed' if sent else 'cancelled')
            self.assertEqual(intent.public()['status'], 'unconfirmed' if sent else 'prepared')
            self.assertEqual(result['phase'], 'closed')
            self.assertTrue(command.wake.is_set())
            with self.assertRaises(ValueError):
                command.accept_result(b'\x05\x00', intent, 8, 9)
            with self.assertRaises(ValueError):
                command.queue(self.intent(), 8, 9)
            self.assertEqual((await command.wait(intent, 8, 9))['status'], result['status'])

    async def test_owner_cancel_finally_closes_its_command(self):
        command, intent = self.sending()
        entered = asyncio.Event()

        async def owner():
            try:
                entered.set()
                await asyncio.Event().wait()
            finally:
                command.close()

        task = asyncio.create_task(owner())
        await entered.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual((await command.wait(intent, 8, 9))['status'], 'unconfirmed')

    async def test_close_or_timeout_after_zero_preserves_unverified_terminal(self):
        for expired in (False, True):
            command, intent = self.sending()
            command.accept_result(b'\x05\x00', intent, 8, 9)
            if expired:
                command.timeout()
                with self.assertRaises(TimeoutError):
                    await command.wait(intent, 8, 9)
            else:
                command.close()
                await command.wait(intent, 8, 9)
            self.assertEqual(command.public()['status'], 'created_unverified')
            self.assertFalse(command.public()['listed'])
            self.assertFalse(command.pending)
            with self.assertRaises(ValueError):
                command.accept_list(self.rows(), intent, 8, 9)

    async def test_owner_timeout_settles_queued_or_sent_and_publishes_failure(self):
        for sent in (False, True):
            changes = []
            command, intent = self.sending(changes.append) if sent else self.queued(changes.append)
            command.timeout()
            command.timeout()
            with self.assertRaises(TimeoutError):
                await command.wait(intent, 8, 9)
            self.assertEqual(command.public()['status'], 'unconfirmed' if sent else 'cancelled')
            self.assertEqual(changes[-1]['phase'], 'failed')
            self.assertFalse(command.pending)
            with self.assertRaises(ValueError):
                command.queue(self.intent(), 8, 9)

    async def test_old_context_or_different_original_object_never_poisons_current(self):
        class Integer(int):
            pass
        command, intent = self.sending()
        other = self.intent()  # Identical public request fields, distinct object.
        identities = [(intent, 7, 9), (intent, 8, 10), (intent, True, 9),
                      (intent, 8, 9.0), (intent, Integer(8), 9), (other, 8, 9)]
        for identity in identities:
            before = command.public()
            for action in (lambda: command.mark_sending(*identity),
                           lambda: command.accept_result(b'bad', *identity),
                           lambda: command.accept_list(None, *identity)):
                with self.assertRaises(ValueError):
                    action()
                self.assertEqual(command.public(), before)
                self.assertTrue(command.pending)
            with self.assertRaises(ValueError):
                await command.wait(*identity)
        command.accept_result(b'\x05\x00', intent, 8, 9)
        before = command.public()
        with self.assertRaises(ValueError):
            command.accept_list(self.rows(), other, 8, 9)
        self.assertEqual(command.public(), before)
        command.accept_list(self.rows(), intent, 8, 9)
        self.assertTrue((await command.wait(intent, 8, 9))['listed'])

    async def test_current_wrong_phase_and_double_send_fail_without_hanging(self):
        command, intent = self.queued()
        await self.failed(command, intent,
                          lambda: command.accept_result(b'\x05\x00', intent, 8, 9), 'cancelled')
        command, intent = self.queued()
        await self.failed(command, intent,
                          lambda: command.accept_list(self.rows(), intent, 8, 9), 'cancelled')
        command, intent = self.sending()
        await self.failed(command, intent, lambda: command.mark_sending(intent, 8, 9))
        command, intent = self.sending()
        await self.failed(command, intent,
                          lambda: command.accept_list(self.rows(), intent, 8, 9))

    async def test_all_unknown_and_malformed_current_results_latch_unconfirmed(self):
        bodies = [bytes([5, code]) for code in range(3, 256)]
        bodies += [b'', b'\x05', b'\x05\x00\x00', b'\x06\x00', None, [5, 0], '05']
        for body in bodies:
            with self.subTest(body=body):
                command, intent = self.sending()
                await self.failed(command, intent,
                                  lambda: command.accept_result(body, intent, 8, 9))
                with self.assertRaises(ValueError):
                    command.accept_result(b'\x05\x00', intent, 8, 9)
                self.assertEqual(intent.public()['status'], 'unconfirmed')

    async def test_duplicate_zero_cannot_complete_without_real_list(self):
        command, intent = self.sending()
        command.accept_result(b'\x05\x00', intent, 8, 9)
        await self.failed(command, intent,
                          lambda: command.accept_result(b'\x05\x00', intent, 8, 9),
                          'created_unverified')

    async def test_entire_list_validated_and_missing_or_wrong_match_fails(self):
        row = self.rows()[0]
        bad_lists = [None, [], [dict(row, slot=2)], [dict(row, name='Other')],
                     [dict(row, type=1)], [row, row], [row, dict(row, slot=True)],
                     [row, dict(row, slot=2, stats=[1])],
                     [row, dict(row, slot=2, pets=[dict(slot=0, resource=-1)])]]
        for rows in bad_lists:
            with self.subTest(rows=rows):
                command, intent = self.sending()
                command.accept_result(b'\x05\x00', intent, 8, 9)
                await self.failed(command, intent,
                                  lambda: command.accept_list(rows, intent, 8, 9),
                                  'created_unverified')
                self.assertFalse(command.public()['listed'])

    async def test_completed_success_is_single_use_and_late_list_cannot_rewrite(self):
        command, intent = self.sending()
        command.accept_result(b'\x05\x00', intent, 8, 9)
        command.accept_list(self.rows(), intent, 8, 9)
        result = await command.wait(intent, 8, 9)
        for action in (lambda: command.accept_list([], intent, 8, 9),
                       lambda: command.accept_result(b'\x05\x01', intent, 8, 9),
                       lambda: command.queue(self.intent(), 8, 9)):
            with self.assertRaises(ValueError):
                action()
        self.assertEqual(await command.wait(intent, 8, 9), result)
        self.assertEqual(intent.public()['status'], 'created_unverified')
        self.assertTrue(intent.public()['listed'])

    async def test_public_callback_and_wait_results_are_independent(self):
        changes = []

        def publish(state):
            changes.append(deepcopy(state))
            state.update(status='saved', name='Changed', listed=False)

        command, intent = self.sending(publish)
        command.public().update(status='saved', name='Changed')
        command.accept_result(bytearray([5, 0]), intent, 8, 9)
        rows = self.rows()
        accepted = command.accept_list(rows, intent, 8, 9)
        rows[0]['name'] = 'Changed'
        accepted['status'] = 'saved'
        result = await command.wait(intent, 8, 9)
        result.update(status='saved', listed=False)
        fresh = await command.wait(intent, 8, 9)
        self.assertEqual(fresh['name'], 'Probe1707')
        self.assertEqual(fresh['status'], 'created_unverified')
        self.assertTrue(fresh['listed'])
        self.assertEqual(command.public(), fresh)
        self.assertEqual(changes[-1], fresh)

    async def test_callback_exception_at_each_transition_settles_and_does_not_recurse(self):
        for failed_phase in ('queued', 'awaiting_result', 'awaiting_list', 'completed', 'closed'):
            calls = []
            error = RuntimeError('publisher failed')

            def publish(state):
                calls.append(state['phase'])
                if state['phase'] == failed_phase:
                    raise error

            command = ManagerCreationCommand(8, 9, on_change=publish)
            intent = self.intent()
            with self.assertRaises(RuntimeError) as caught:
                command.queue(intent, 8, 9)
                command.mark_sending(intent, 8, 9)
                if failed_phase == 'closed':
                    command.close()
                else:
                    command.accept_result(b'\x05\x00', intent, 8, 9)
                    command.accept_list(self.rows(), intent, 8, 9)
            self.assertIs(caught.exception, error)
            with self.assertRaises(RuntimeError) as waited:
                await command.wait(intent, 8, 9)
            self.assertIs(waited.exception, error)
            self.assertFalse(command.pending)
            self.assertFalse(command.active)
            self.assertEqual(calls.count(failed_phase), 1)

    async def test_callback_async_or_reentrant_forms_rejected(self):
        async def async_publish(state):
            return state

        with self.assertRaises(ValueError):
            ManagerCreationCommand(8, 9, on_change=async_publish)
        command = ManagerCreationCommand(8, 9, on_change=lambda state: async_publish(state))
        intent = self.intent()
        with self.assertRaises(ValueError):
            command.queue(intent, 8, 9)
        with self.assertRaises(ValueError):
            await command.wait(intent, 8, 9)
        command = ManagerCreationCommand(8, 9, on_change=lambda state: command.close())
        intent = self.intent()
        with self.assertRaises(ValueError):
            command.queue(intent, 8, 9)
        with self.assertRaises(ValueError):
            await command.wait(intent, 8, 9)
        self.assertEqual(command.public()['status'], 'cancelled')

    async def test_protocol_error_then_failed_publisher_preserves_first_wait_error(self):
        calls = []

        def publish(state):
            calls.append(state['phase'])
            if state['phase'] == 'failed':
                raise RuntimeError('failure publisher failed')

        command, intent = self.sending(publish)
        with self.assertRaises(RuntimeError):
            command.accept_result(b'\x05\xff', intent, 8, 9)
        with self.assertRaises(ValueError):
            await command.wait(intent, 8, 9)
        self.assertEqual(calls.count('failed'), 1)
        self.assertFalse(command.pending)
        self.assertEqual(command.public()['status'], 'unconfirmed')

    async def test_callback_cancellation_is_terminal_not_a_pending_leak(self):
        def publish(state):
            if state['phase'] == 'awaiting_result':
                raise asyncio.CancelledError()

        command, intent = self.queued(publish)
        with self.assertRaises(asyncio.CancelledError):
            command.mark_sending(intent, 8, 9)
        with self.assertRaises(asyncio.CancelledError):
            await command.wait(intent, 8, 9)
        self.assertFalse(command.pending)
        self.assertFalse(command.active)
        self.assertEqual(command.public()['status'], 'unconfirmed')

    async def test_external_intent_mutation_is_detected_before_send(self):
        command, intent = self.queued()
        intent.begin(8, 9)
        await self.failed(command, intent, lambda: command.mark_sending(intent, 8, 9), 'cancelled')

    async def test_close_idle_permanently_rejects_queue(self):
        command = ManagerCreationCommand(8, 9)
        command.close()
        self.assertFalse(command.active)
        self.assertTrue(command.wake.is_set())
        with self.assertRaises(ValueError):
            command.queue(self.intent(), 8, 9)


if __name__ == '__main__':
    unittest.main()
