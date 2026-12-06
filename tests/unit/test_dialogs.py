"""Offline session lifecycle tests with synthetic, codec-parsed A7 replies."""
import _paths
from copy import deepcopy
import struct
import unittest

from dialogs import DialogSession
from npc import npc_dialog


def reply(npc=3, ids=(0, 256, 12)):
    return npc_dialog(struct.pack('<BHB', 0xa7, npc, len(ids)) + b''.join(
        struct.pack('<H', item_id) + b'text\0' for item_id in ids))


class DialogSessionTests(unittest.TestCase):
    def setUp(self):
        self.session = DialogSession()

    def opened(self, ids=(0, 256, 12)):
        self.session.request('open', 3, 281)
        self.session.receive(reply(ids=ids), 281)
        return self.session.revision

    def test_initial_state_and_pending_public_contract(self):
        self.assertEqual(self.session.view(),
                         {'dialog': None, 'pending': None, 'uncertain': False})
        self.assertEqual(self.session.requests, {})
        self.assertEqual(self.session.revision, 0)
        result, send = self.session.request('A-z_09', 63, 65535)
        self.assertTrue(send)
        self.assertEqual(result, {'request_id': 'A-z_09', 'npc': 63,
                                 'resource': 65535, 'choice': 1,
                                 'requested_revision': None, 'status': 'pending'})
        self.assertEqual(self.session.pending, {**result, 'closed': False})
        self.assertIsNot(self.session.pending, self.session.requests['A-z_09'])

    def test_request_ids_ascii_and_length_boundaries(self):
        for value in ('', 'a' * 81, 'é', '中', 'a b', 'a\n', '/', '.',
                      None, True, 1, [], b'id'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.session.request(value, 0, 1)
        for value in ('x', 'a' * 80, '-_AZaz09'):
            self.assertTrue(DialogSession().request(value, 0, 1)[1])

    def test_strict_types_and_bounds_do_not_mutate_state(self):
        class IntSubclass(int):
            pass
        for field in ('npc', 'resource', 'choice', 'revision'):
            invalid = [True, False, 1.0, '1', [], {}, IntSubclass(1), -1]
            if field != 'revision':
                invalid.append(None)
            if field in ('resource', 'choice'):
                invalid.extend([0, 65536])
            if field == 'npc':
                invalid.extend([64, 65535])
            for value in invalid:
                args = dict(request_id='bad', npc=3, resource=281)
                args[field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.session.request(**args)
                self.assertEqual(self.session.requests, {})
                self.assertIsNone(self.session.pending)

    def test_retry_same_id_returns_current_status_without_send(self):
        pending, _ = self.session.request('open', 3, 281)
        self.assertEqual(self.session.request('open', 3, 281), (pending, False))
        terminal = self.session.receive(reply(), 281)
        self.assertEqual(terminal['status'], 'received')
        self.assertEqual(self.session.request('open', 3, 281), (terminal, False))
        revision = self.session.revision
        self.session.request('select', 3, 281, 256, revision)
        self.assertEqual(self.session.request('open', 3, 281), (terminal, False))
        self.assertEqual(self.session.pending['request_id'], 'select')

    def test_reused_id_with_different_field_is_rejected(self):
        self.session.request('open', 3, 281)
        for change in ({'npc': 4}, {'resource': 295}, {'choice': 2}, {'revision': 0}):
            args = dict(request_id='open', npc=3, resource=281)
            args.update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.session.request(**args)
        self.assertEqual(len(self.session.requests), 1)

    def test_single_pending_blocks_new_intent(self):
        self.session.request('open', 3, 281)
        with self.assertRaises(ValueError):
            self.session.request('another', 4, 295)
        self.assertNotIn('another', self.session.requests)

    def test_initial_contact_requires_choice_one(self):
        with self.assertRaises(ValueError):
            self.session.request('open', 3, 281, 256)
        with self.assertRaises(ValueError):
            self.session.request('select', 3, 281, 1, 0)

    def test_selection_uses_returned_id_and_exact_identity_revision(self):
        revision = self.opened()
        for args in ((3, 281, 1, revision), (3, 281, 2, revision),
                     (4, 281, 256, revision), (3, 295, 256, revision),
                     (3, 281, 256, revision - 1), (3, 281, 256, revision + 1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.session.request('bad', *args)
        self.assertIsNotNone(self.session.dialog)
        result, send = self.session.request('select', 3, 281, 256, revision)
        self.assertTrue(send)
        self.assertEqual(result['requested_revision'], revision)
        self.assertIsNone(self.session.dialog)
        self.session.receive(reply(ids=(0, 65535)), 281)
        with self.assertRaises(ValueError):
            self.session.request('stale', 3, 281, 65535, revision)
        self.assertTrue(self.session.request('fresh', 3, 281, 65535,
                                             self.session.revision)[1])

    def test_duplicate_zero_and_body_ids_cannot_be_selected(self):
        revision = self.opened(ids=(77, 256, 0, 256, 12))
        for choice in (0, 77, 256):
            with self.subTest(choice=choice), self.assertRaises(ValueError):
                self.session.request('bad', 3, 281, choice, revision)
        self.assertTrue(self.session.request('unique', 3, 281, 12, revision)[1])

    def test_empty_dialog_retained_without_selectable_options(self):
        revision = self.opened(ids=())
        self.assertEqual(self.session.dialog['options'], [])
        self.assertEqual(self.session.dialog['items'], [])
        self.assertEqual(self.session.requests['open']['status'], 'received')
        with self.assertRaises(ValueError):
            self.session.request('bad', 3, 281, 1, revision)

    def test_close_keeps_pending_lock_and_late_reply_does_not_reopen(self):
        self.session.request('open', 3, 281)
        self.assertIsNone(self.session.close())
        self.assertEqual(self.session.revision, 1)
        self.assertTrue(self.session.pending['closed'])
        self.assertEqual(self.session.requests['open']['status'], 'pending')
        with self.assertRaises(ValueError):
            self.session.request('another', 3, 281)
        result = self.session.receive(reply(), 281)
        self.assertEqual(result['status'], 'closed')
        self.assertEqual(self.session.revision, 2)
        self.assertEqual(self.session.view(),
                         {'dialog': None, 'pending': None, 'uncertain': False})
        self.assertEqual(self.session.request('open', 3, 281), (result, False))
        self.assertTrue(self.session.request('new', 3, 281)[1])

    def test_close_received_dialog_invalidates_revision(self):
        revision = self.opened()
        self.session.close()
        self.assertEqual(self.session.revision, revision + 1)
        with self.assertRaises(ValueError):
            self.session.request('old', 3, 281, 256, revision)
        self.assertTrue(self.session.request('new', 3, 281)[1])

    def test_wrong_npc_resource_and_unsolicited_reply_are_ignored(self):
        self.assertIsNone(self.session.receive(reply(), 281))
        self.session.request('open', 3, 281)
        before = self.session.view()
        for parsed, resource in ((reply(4), 281), (reply(), 295),
                                 (reply(), None), (reply(), 281.0)):
            self.assertIsNone(self.session.receive(parsed, resource))
            self.assertEqual(self.session.view(), before)
            self.assertEqual(self.session.revision, 0)
        self.session.receive(reply(), 281)
        before = self.session.view()
        self.assertIsNone(self.session.receive(reply(ids=(0, 99)), 281))
        self.assertEqual(self.session.view(), before)

    def test_stale_timeout_cannot_expire_new_request(self):
        self.opened()
        self.session.request('new', 3, 281)
        before = self.session.view()
        self.assertIsNone(self.session.expire('open'))
        self.assertIsNone(self.session.expire('missing'))
        self.assertEqual(self.session.view(), before)
        self.assertEqual(self.session.requests['open']['status'], 'received')

    def test_expiry_blocks_new_intents_until_new_session(self):
        self.session.request('open', 3, 281)
        self.session.close()
        terminal = self.session.expire('open')
        self.assertEqual(terminal['status'], 'unconfirmed')
        self.assertEqual(self.session.view(),
                         {'dialog': None, 'pending': None, 'uncertain': True})
        self.assertIsNone(self.session.receive(reply(), 281))
        self.assertIsNone(self.session.expire('open'))
        self.session.close()
        with self.assertRaises(ValueError):
            self.session.request('new', 3, 281)
        self.assertEqual(self.session.request('open', 3, 281), (terminal, False))
        self.assertTrue(DialogSession().request('new', 3, 281)[1])

    def test_request_limit_never_evicts_and_still_deduplicates(self):
        for index in range(256):
            self.session.request(str(index), 3, 281)
            self.session.receive(reply(), 281)
        before = self.session.view()
        with self.assertRaises(ValueError):
            self.session.request('overflow', 3, 281)
        self.assertEqual(len(self.session.requests), 256)
        self.assertEqual(self.session.view(), before)
        self.assertFalse(self.session.request('0', 3, 281)[1])
        self.assertEqual(self.session.requests['0']['status'], 'received')

    def test_returned_objects_and_parsed_input_are_isolated(self):
        result, _ = self.session.request('open', 3, 281)
        result['status'] = 'changed'
        retry, _ = self.session.request('open', 3, 281)
        retry['npc'] = 42
        view = self.session.view()
        view['pending']['closed'] = True
        self.assertFalse(self.session.pending['closed'])
        parsed = reply()
        original = deepcopy(parsed)
        terminal = self.session.receive(parsed, 281)
        terminal['status'] = 'changed'
        parsed['options'][0]['id'] = 99
        self.assertEqual(self.session.dialog['options'], original['options'])
        view = self.session.view()
        self.assertNotIn('requests', view)
        view['dialog']['items'][0]['text'] = 'changed'
        view['dialog']['options'].clear()
        self.assertEqual(self.session.dialog['items'], original['items'])
        self.assertEqual(self.session.dialog['options'], original['options'])
        self.assertEqual(self.session.requests['open']['status'], 'received')
        self.session.request('next', 3, 281)
        expired = self.session.expire('next')
        expired['status'] = 'changed'
        self.assertEqual(self.session.requests['next']['status'], 'unconfirmed')


if __name__ == '__main__':
    unittest.main()
