"""Synthetic, offline Manager choice lifecycle; no config or socket imports."""
import _paths
import asyncio
from copy import deepcopy
import unittest

from character_selection_session import CharacterSelectionSession
from entry import characters


def row(slot=0, name='Synthetic', **changes):
    return {'slot': slot, 'name': name, 'type': 3, 'level': 200,
            'stats': [4, 5, 6], 'status': 0, 'status_time': 0,
            'pets': [{'slot': 0, 'resource': 543}], **changes}


class FakeBridge(CharacterSelectionSession):
    def __init__(self):
        self.client = object()
        self.epoch = 7
        self.phase = 'characters'
        self.desired = True
        self.request_lock = asyncio.Lock()
        self.events = []
        self.init_character_selection()

    def emit(self, kind, **data):
        # Retain references to catch accidental cross-event mutation.
        self.events.append({'type': kind, **data})

    def set_phase(self, phase):
        self.phase = phase
        if phase != 'selecting':
            self.invalidate_character_selection()
        self.emit('phase', phase=phase)


class CharacterSelectionSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bridge = FakeBridge()
        self.tasks = []

    async def asyncTearDown(self):
        for task in self.tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)

    async def waiting(self, rows=None, bridge=None):
        bridge = bridge or self.bridge
        task = asyncio.create_task(bridge.choose_character(
            bridge.client, [row()] if rows is None else rows))
        self.tasks.append(task)
        await asyncio.sleep(0)
        return task

    def request(self, **changes):
        selection = self.bridge.character_selection
        return {'epoch': self.bridge.epoch, 'selection_id': selection['selection_id'],
                'slot': 0, 'name': 'Synthetic', **changes}

    async def test_initial_state_and_no_redundant_invalidation_event(self):
        b = self.bridge
        self.assertIsNone(b.character_selection)
        self.assertFalse(b._manual_character_selection)
        self.assertIsNone(b._selected_character)
        b.invalidate_character_selection()
        self.assertEqual(b.events, [])

    async def test_waiting_then_submission_fixes_only_slot_and_name(self):
        b = self.bridge
        task = await self.waiting()
        self.assertFalse(task.done())
        self.assertEqual(b.events[0], {'type': 'phase', 'phase': 'selecting'})
        waiting = deepcopy(b.events[1])
        self.assertEqual(b.character_selection, {'epoch': 7, 'selection_id': 1,
                         'status': 'waiting', 'characters': [row()]})
        result = await b.select_character(self.request())
        self.assertEqual(result, {'selected': True, 'epoch': 7, 'selection_id': 1, 'slot': 0})
        self.assertEqual(b.character_selection['status'], 'submitted')
        self.assertIsNone(b._selected_character)  # Await continuation rechecks context.
        self.assertEqual(await task, {'slot': 0, 'name': 'Synthetic'})
        self.assertEqual(b._selected_character, {'slot': 0, 'name': 'Synthetic'})
        self.assertEqual(b.events[1], waiting)

    async def test_real_parser_public_record_shape_and_full_wire_values(self):
        packet = (b'\x02\x01\x02Hero\0\xff\xff\xff'
                  b'\x00\x00\xff\xff\x01\x00\xff\xff\xff\xff\xff'
                  b'\x01\xff\xff\xff')
        rows = characters(packet)
        task = await self.waiting(rows)
        self.assertEqual(self.bridge.character_selection['characters'], rows)
        await self.bridge.select_character(self.request(slot=2, name='Hero'))
        self.assertEqual(await task, {'slot': 2, 'name': 'Hero'})

    async def test_input_public_event_and_cached_result_are_isolated(self):
        b = self.bridge
        rows = [row()]
        task = await self.waiting(rows)
        rows[0]['name'] = 'Changed'
        rows[0]['pets'][0]['resource'] = 999
        rows[0]['stats'][0] = 999
        b.character_selection['characters'][0]['name'] = 'Changed'
        b.character_selection['characters'][0]['stats'][1] = 999
        b.events[1]['selection']['characters'][0]['pets'][0]['resource'] = 999
        with self.assertRaises(ValueError):
            await b.select_character(self.request(name='Changed'))
        await b.select_character(self.request())
        self.assertEqual(b.character_selection['characters'], [row()])
        result = await task
        result['name'] = 'Changed'
        self.assertEqual(b._selected_character, {'slot': 0, 'name': 'Synthetic'})

    async def test_extra_identity_fields_never_reach_public_state(self):
        source = row(private_identity='synthetic-private')
        source['pets'][0]['private_identity'] = 'synthetic-private'
        await self.waiting([source])
        self.assertEqual(self.bridge.character_selection['characters'], [row()])
        self.assertNotIn('synthetic-private', repr(self.bridge.events))

    async def test_empty_list_stays_waiting_until_cancelled(self):
        task = await self.waiting([])
        self.assertEqual(self.bridge.character_selection['characters'], [])
        with self.assertRaises(ValueError):
            await self.bridge.select_character(self.request())
        self.assertFalse(task.done())
        self.bridge.set_phase('offline')
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertIsNone(self.bridge._selected_character)

    async def test_duplicate_slots_and_invalid_list_shapes_are_atomic(self):
        for rows in (None, (), {}, [row()] * 2, [row(i) for i in range(4)],
                     [{}], [row(slot=True)], [row(slot=-1)], [row(slot=3)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                await self.bridge.choose_character(self.bridge.client, rows)
            self.assertEqual(self.bridge.events, [])
            self.assertEqual(self.bridge._character_selection_serial, 0)

    async def test_invalid_names_are_rejected_before_lobby(self):
        for name in ('', 'a' * 13, '中' * 7, 'a\0b', '\ufffd', '\ud800',
                     None, True, 123, b'name'):
            with self.subTest(name=repr(name)), self.assertRaises(ValueError):
                await self.bridge.choose_character(self.bridge.client, [row(name=name)])
            self.assertEqual(self.bridge.events, [])

    async def test_maximum_gb18030_name_roundtrips(self):
        task = await self.waiting([row(name='中' * 6)])
        await self.bridge.select_character(self.request(name='中' * 6))
        self.assertEqual((await task)['name'], '中' * 6)

    async def test_bad_public_wire_fields_are_rejected_atomically(self):
        for change in ({'type': True}, {'type': 256}, {'level': -1},
                       {'level': 65536}, {'stats': [1, 2]}, {'stats': [1, 2, True]},
                       {'status': -1}, {'status_time': 2**32}, {'pets': None},
                       {'pets': [{'slot': 0, 'resource': True}]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                await self.bridge.choose_character(self.bridge.client, [row(**change)])
            self.assertEqual(self.bridge.events, [])

    async def test_requests_require_exact_fields_and_builtin_integer_types(self):
        await self.waiting()
        valid = self.request()
        invalid = [None, [], {}, {**valid, 'extra': 1},
                   {key: value for key, value in valid.items() if key != 'name'}]
        class IntegerSubclass(int):
            pass
        for key in ('epoch', 'selection_id', 'slot'):
            for value in (True, False, 1.0, '1', None, IntegerSubclass(valid[key])):
                invalid.append({**valid, key: value})
        for change in ({'epoch': 6}, {'selection_id': 0}, {'selection_id': 2},
                       {'slot': -1}, {'slot': 3}, {'slot': 1}, {'name': 'Other'},
                       {'name': 'synthetic'}, {'name': 'Synthetic\0'}, {'name': '\ufffd'}):
            invalid.append({**valid, **change})
        before = deepcopy(self.bridge.events)
        for obj in invalid:
            with self.subTest(obj=obj), self.assertRaises(ValueError):
                await self.bridge.select_character(obj)
            self.assertEqual(self.bridge.events, before)
            self.assertFalse(self.bridge._character_selection_future.done())

    async def test_double_submission_completes_once(self):
        task = await self.waiting()
        obj = self.request()
        results = await asyncio.gather(self.bridge.select_character(obj),
                                       self.bridge.select_character(obj), return_exceptions=True)
        self.assertEqual(sum(isinstance(result, ValueError) for result in results), 1)
        self.assertEqual(await task, {'slot': 0, 'name': 'Synthetic'})
        with self.assertRaises(ValueError):
            await self.bridge.select_character(obj)
        self.assertEqual([event['selection']['status'] for event in self.bridge.events
                          if event['type'] == 'character_selection'], ['waiting', 'submitted'])

    async def test_queued_request_rechecks_context_after_lock(self):
        await self.waiting()
        async with self.bridge.request_lock:
            submit = asyncio.create_task(self.bridge.select_character(self.request()))
            self.tasks.append(submit)
            await asyncio.sleep(0)
            self.bridge.client = object()
        with self.assertRaises(ValueError):
            await submit

    async def test_epoch_client_desired_and_phase_changes_reject_submission(self):
        for field, value in (('epoch', 8), ('epoch', 7.0), ('client', object()),
                             ('desired', False), ('phase', 'entering')):
            b = FakeBridge()
            await self.waiting(bridge=b)
            obj = {'epoch': 7, 'selection_id': 1, 'slot': 0, 'name': 'Synthetic'}
            setattr(b, field, value)
            with self.subTest(field=field), self.assertRaises(ValueError):
                await b.select_character(obj)
            self.assertFalse(b._character_selection_future.done())

    async def test_submitted_then_context_change_never_fixes_selection(self):
        for field, value in (('epoch', 8), ('client', object()),
                             ('desired', False), ('phase', 'entering')):
            b = FakeBridge()
            task = await self.waiting(bridge=b)
            await b.select_character({'epoch': 7, 'selection_id': 1,
                                      'slot': 0, 'name': 'Synthetic'})
            setattr(b, field, value)
            with self.subTest(field=field), self.assertRaises(ValueError):
                await task
            self.assertIsNone(b._selected_character)
            self.assertIsNone(b.character_selection)

    async def test_old_callback_and_old_finally_cannot_clear_replacement(self):
        b = self.bridge
        old_client = b.client
        old_task = await self.waiting()
        old_request = self.request()
        b.client = object()
        b.epoch += 1
        new_task = await self.waiting([row(2, 'New')])
        current = deepcopy(b.character_selection)
        with self.assertRaises(asyncio.CancelledError):
            await old_task
        with self.assertRaises(ValueError):
            await b.choose_character(old_client, [row()])
        with self.assertRaises(ValueError):
            await b.select_character(old_request)
        self.assertEqual(b.character_selection, current)
        self.assertFalse(new_task.done())
        self.assertEqual(current['selection_id'], 2)

    async def test_duplicate_current_callback_does_not_replace_lobby(self):
        task = await self.waiting()
        before = deepcopy(self.bridge.character_selection)
        with self.assertRaises(ValueError):
            await self.bridge.choose_character(self.bridge.client, [row(2, 'Other')])
        self.assertEqual(self.bridge.character_selection, before)
        self.assertFalse(task.done())

    async def test_cancelling_callback_clears_only_its_owned_future(self):
        task = await self.waiting()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertIsNone(self.bridge.character_selection)
        self.assertIsNone(self.bridge._character_selection_future)
        self.assertEqual(self.bridge.events[-1], {'type': 'character_selection', 'selection': None})

    async def test_recovery_requires_same_slot_and_name_and_returns_copy(self):
        b = self.bridge
        task = await self.waiting()
        await b.select_character(self.request())
        await task
        b.set_phase('reconnecting')
        b.client = object()
        b.epoch += 1
        events = deepcopy(b.events)
        for rows in ([], [row(1)], [row(name='Other')], [row(1), row(name='Other')]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                await b.choose_character(b.client, rows)
        restored = await b.choose_character(b.client, [row(level=201)])
        self.assertEqual(restored, {'slot': 0, 'name': 'Synthetic'})
        restored['slot'] = 2
        self.assertEqual(b._selected_character['slot'], 0)
        self.assertEqual(b.events, events)

    async def test_invalidation_preserves_manual_mode_and_selected_identity(self):
        b = self.bridge
        b._manual_character_selection = True
        task = await self.waiting()
        await b.select_character(self.request())
        await task
        b.invalidate_character_selection()
        b.invalidate_character_selection()
        self.assertTrue(b._manual_character_selection)
        self.assertEqual(b._selected_character, {'slot': 0, 'name': 'Synthetic'})
        self.assertEqual(sum(event == {'type': 'character_selection', 'selection': None}
                             for event in b.events), 1)

    async def test_logout_then_new_login_resets_identity_but_not_selection_serial(self):
        b = self.bridge
        old_task = await self.waiting()
        old_request = self.request()
        # Owner integration responsibilities, with no real client or network.
        b.desired = False
        b.epoch += 1
        b._manual_character_selection = False
        b._selected_character = None
        b.set_phase('offline')
        with self.assertRaises(asyncio.CancelledError):
            await old_task
        b.client = object()
        b.desired = True
        b._manual_character_selection = True
        await self.waiting([row(2, 'New')])
        with self.assertRaises(ValueError):
            await b.select_character(old_request)
        self.assertEqual(b.character_selection['selection_id'], 2)

    async def test_stale_initial_callback_has_no_side_effects(self):
        b = self.bridge
        for field, value in (('desired', False), ('epoch', True), ('epoch', -1)):
            previous = getattr(b, field)
            setattr(b, field, value)
            with self.subTest(field=field), self.assertRaises(ValueError):
                await b.choose_character(b.client, [row()])
            setattr(b, field, previous)
        for client in (None, object()):
            with self.assertRaises(ValueError):
                await b.choose_character(client, [row()])
        self.assertEqual(b.events, [])


if __name__ == '__main__':
    unittest.main()
