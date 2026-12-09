"""T1040 offline constructed vectors from T1035; none are actual sent packets."""
import _paths
import hashlib
import struct
import unittest

from npc import npc_dialog, npc_request
from quest_handoff import (CHOICE, HANDOFF_TEXT, MAP, NPC_RESOURCE, SOURCE_SHA256,
                           TreeHandoffIntent, handoff_request)


CAP = 2 ** 53 - 1
REPLY = bytes.fromhex(
    'a70300010000badcd2c5bab6a3acced2c3bbd3d0c4dcb9bbcdeac8abbbd6b8b4a3ac'
    'b5bdc2edbcaac0fbcbfe2028583a3130302c593a31303029d5d2d5bcb2b7caa6b0a2'
    'c4c8cbb9b0c9a3accbfdbfc9d2d4b0efd6faced200')


def dialog(items=None, npc=3):
    if items is None:
        items = [(0, HANDOFF_TEXT)]
    return struct.pack('<BHB', 0xa7, npc, len(items)) + b''.join(
        struct.pack('<H', item_id)
        + (text.encode('gb18030') if isinstance(text, str) else text) + b'\0'
        for item_id, text in items)


def intent(*, sent=True, **changes):
    use = TreeHandoffIntent(**(dict(request_id='tree-1', npc=3, sequence=10) | changes))
    if sent:
        assert use.mark_write_started(sequence=changes.get('sequence', 10))
    return use


class IntSubclass(int):
    pass


class StrSubclass(str):
    pass


class TreeHandoffTests(unittest.TestCase):
    def assertUnknownHidden(self, result):
        self.assertIsNone(result['hidden_count'])
        self.assertIs(result['hidden_write_verified'], False)
        self.assertIs(result['persistence_verified'], False)

    def test_t1035_original_text_derived_static_vectors(self):
        self.assertEqual((NPC_RESOURCE, CHOICE, MAP), (251, 1, '017'))
        self.assertEqual(SOURCE_SHA256,
                         '7c7cd1dd6f89771a38ee334d6cd355dc7cbfff7ecf9d277f1e5e2ced5dcdbffc')
        self.assertEqual(handoff_request(3), bytes.fromhex('a603000100'))
        self.assertEqual(dialog(), REPLY)
        self.assertEqual(len(REPLY), 89)
        self.assertEqual(hashlib.sha256(REPLY).hexdigest(),
                         '1cbc773cfde1e59448a32e16c4e339206f5bf738a4703c1f9db413a6ededb430')
        self.assertEqual(npc_dialog(REPLY)['items'], [dict(
            id=0, text=HANDOFF_TEXT, text_encoding_valid=True)])

    def test_only_fixed_request_and_no_resource_choice_skill_parameters(self):
        for npc in range(64):
            self.assertEqual(handoff_request(npc), npc_request(npc, 1))
        for field in ('choice', 'resource', 'skill', 'expected', 'map', 'quest'):
            with self.subTest(field=field), self.assertRaises(TypeError):
                TreeHandoffIntent('tree', npc=3, sequence=0, **{field: 1})
        with self.assertRaises(TypeError):
            handoff_request(3, 0)

    def test_strict_constructor_id_and_npc(self):
        for rid in ('', 'x' * 81, 'with space', 'a\n', '树', True, 1, None, [],
                    StrSubclass('tree')):
            with self.subTest(rid=rid), self.assertRaises(ValueError):
                intent(request_id=rid)
        for npc in (-1, 64, 251, 65535, True, False, 3.0, '3', None, [], IntSubclass(3)):
            with self.subTest(npc=npc):
                with self.assertRaises(ValueError):
                    intent(npc=npc)
                with self.assertRaises(ValueError):
                    handoff_request(npc)
        for rid in ('a', '_-09AZaz', 'x' * 80):
            self.assertEqual(intent(request_id=rid).public()['request_id'], rid)

    def test_sequence_types_and_bounds_every_entry(self):
        for seq in (-1, CAP + 1, True, False, 0.0, '0', None, [], IntSubclass(0)):
            with self.subTest(seq=seq):
                with self.assertRaises(ValueError):
                    intent(sequence=seq)
                use = intent(sent=False)
                before = use.public()
                with self.assertRaises(ValueError):
                    use.mark_write_started(sequence=seq)
                self.assertEqual(use.public(), before)
                with self.assertRaises(ValueError):
                    use.observe(REPLY, sequence=seq)
                self.assertEqual(use.public(), before)
        for npc in (0, 63):
            use = intent(npc=npc, sequence=0)
            self.assertEqual(use.observe(dialog(npc=npc), sequence=CAP), 'reply_observed')
        self.assertTrue(intent(sequence=CAP).public()['may_have_sent'])

    def test_public_exact_initial_fields_and_deepcopy(self):
        use = intent(sent=False)
        self.assertEqual(use.public(), dict(
            kind='quest_handoff', request_id='tree-1', quest=2, npc=3,
            resource=251, choice=1, status='pending', may_have_sent=False,
            initial_sequence=10, write_sequence=None, observed=None,
            hidden_count=None, hidden_write_verified=False, persistence_verified=False))
        exposed = use.public()
        exposed.update(npc=4, status='reply_observed', may_have_sent=True, hidden_count=1)
        self.assertEqual(use.public()['npc'], 3)
        self.assertEqual(use.public()['status'], 'pending')
        self.assertUnknownHidden(use.public())

    def test_marker_refreshes_actual_rx_floor_and_grants_only_once(self):
        use = intent(sent=False)
        with self.assertRaises(ValueError):
            use.mark_write_started(sequence=9)
        self.assertFalse(use.public()['may_have_sent'])
        self.assertTrue(use.mark_write_started(sequence=20))
        self.assertEqual(use.public()['initial_sequence'], 10)
        self.assertEqual(use.public()['write_sequence'], 20)
        before = use.public()
        for seq in (0, 20, 21, CAP):
            self.assertIs(use.mark_write_started(sequence=seq), False)
            self.assertEqual(use.public(), before)
        for seq in (0, 10, 19, 20):
            self.assertIsNone(use.observe(REPLY, sequence=seq))
        self.assertEqual(use.observe(REPLY, sequence=21), 'reply_observed')

    def test_prewrite_packet_cannot_later_be_replayed_at_same_sequence(self):
        use = intent(sent=False)
        self.assertIsNone(use.observe(REPLY, sequence=20))
        self.assertIsNone(use.public()['observed'])
        self.assertFalse(use.public()['may_have_sent'])
        with self.assertRaises(ValueError):
            use.mark_write_started(sequence=19)
        self.assertTrue(use.mark_write_started(sequence=20))
        self.assertIsNone(use.observe(REPLY, sequence=20))
        self.assertEqual(use.observe(REPLY, sequence=21), 'reply_observed')

    def test_exact_reply_only_observed_never_hidden_or_save_confirmation(self):
        use = intent()
        self.assertEqual(use.observe(REPLY, sequence=11), 'reply_observed')
        self.assertEqual(use.public()['observed'], dict(sequence=11, texts=[HANDOFF_TEXT]))
        self.assertTrue(use.public()['may_have_sent'])
        self.assertUnknownHidden(use.public())

    def test_wrong_npc_and_its_old_sequence_cannot_supply_evidence(self):
        use = intent()
        self.assertIsNone(use.observe(dialog(npc=4), sequence=12))
        self.assertIsNone(use.public()['observed'])
        self.assertIsNone(use.observe(REPLY, sequence=11))
        self.assertIsNone(use.observe(REPLY, sequence=12))
        self.assertEqual(use.observe(REPLY, sequence=13), 'reply_observed')

    def test_other_messages_and_recovery_snapshots_cannot_supply_evidence(self):
        use = intent()
        for seq, wire in enumerate((bytes.fromhex('42020002'), bytes.fromhex('430100020002'),
                                    b'\x66', b'\x68', b'\x85', b'\xf3', b'\x99\x01'), 11):
            self.assertIsNone(use.observe(wire, sequence=seq))
            self.assertIsNone(use.public()['observed'])
            self.assertUnknownHidden(use.public())
        use.finish()
        self.assertEqual(use.observe(REPLY, sequence=18), 'unconfirmed')

    def test_empty_and_other_legal_menus_are_text_only_terminal(self):
        samples = ([], [(0, '其它正文')], [(0, '初始正文'), (2, '继续')],
                   [(0, '后期正文'), (12, '选项'), (13, '选项')],
                   [(0, '正文'), (12, '重复ID'), (12, '重复ID')], [(65535, '')])
        for rows in samples:
            with self.subTest(rows=rows):
                use = intent()
                self.assertEqual(use.observe(dialog(rows), sequence=11), 'unexpected_reply')
                self.assertEqual(use.public()['observed'], dict(sequence=11,
                                                               texts=[text for _, text in rows]))
                self.assertNotIn('options', use.public()['observed'])
                self.assertNotIn('items', use.public()['observed'])
                self.assertUnknownHidden(use.public())
                self.assertEqual(use.observe(REPLY, sequence=12), 'unexpected_reply')

    def test_complete_body_and_structure_not_substring_or_first_item(self):
        rows = ([(0, '阿娜斯')], [(0, HANDOFF_TEXT + ' ')], [(0, ' ' + HANDOFF_TEXT)],
                [(0, HANDOFF_TEXT.replace('X:100', 'X: 100'))], [(1, HANDOFF_TEXT)],
                [(0, HANDOFF_TEXT), (2, '继续')], [(0, HANDOFF_TEXT), (0, HANDOFF_TEXT)],
                [(0, '别的正文'), (0, HANDOFF_TEXT)])
        for items in rows:
            with self.subTest(items=items):
                use = intent()
                self.assertEqual(use.observe(dialog(items), sequence=11), 'unexpected_reply')
                self.assertUnknownHidden(use.public())

    def test_all_truncated_reply_lengths_raise_atomically(self):
        for end in range(len(REPLY)):
            with self.subTest(end=end):
                use = intent()
                before = use.public()
                with self.assertRaises(ValueError):
                    use.observe(REPLY[:end], sequence=11)
                self.assertEqual(use.public(), before)
                self.assertEqual(use.observe(REPLY, sequence=11), 'reply_observed')

    def test_malformed_fresh_packet_shapes_raise_atomically(self):
        packets = (None, True, 1, 'a7', [], {}, memoryview(REPLY),
                   REPLY + b'\0', b'\xa7\x40\x00\x00',
                   b'\xa7\x03\x00\x00\x00', dialog([(0, 'x' * 994)]),
                   b'\xa7\x03\x00\x02\x00\x00a\x00')
        for wire in packets:
            with self.subTest(wire=wire):
                use = intent()
                before = use.public()
                with self.assertRaises(ValueError):
                    use.observe(wire, sequence=11)
                self.assertEqual(use.public(), before)
                self.assertEqual(use.finish(), 'unconfirmed')
                self.assertEqual(use.observe(REPLY, sequence=12), 'unconfirmed')

    def test_parser_length_upper_boundary_preserved(self):
        wire = dialog([(0, 'x' * 993)])
        self.assertEqual(len(wire), 1000)
        use = intent()
        self.assertEqual(use.observe(wire, sequence=11), 'unexpected_reply')

    def test_invalid_encoding_any_item_is_not_a_legal_reply(self):
        for rows in ([(0, b'\xff')], [(0, HANDOFF_TEXT), (12, b'\x81')],
                     [(0, b'\x81\x30\x81')]):
            with self.subTest(rows=rows):
                use = intent()
                before = use.public()
                with self.assertRaises(ValueError):
                    use.observe(dialog(rows), sequence=11)
                self.assertEqual(use.public(), before)
                self.assertEqual(use.finish(), 'unconfirmed')

    def test_valid_literal_replacement_character_is_not_bad_encoding(self):
        use = intent()
        self.assertEqual(use.observe(dialog([(0, '\ufffd')]), sequence=11), 'unexpected_reply')
        self.assertEqual(use.public()['observed']['texts'], ['\ufffd'])

    def test_old_sequence_ignores_even_malformed_packets(self):
        use = intent()
        for seq in (0, 9, 10):
            self.assertIsNone(use.observe(None, sequence=seq))
        self.assertEqual(use.observe(REPLY, sequence=11), 'reply_observed')

    def test_cancel_is_local_prewrite_only(self):
        use = intent(sent=False)
        self.assertEqual(use.cancel(), 'cancelled')
        self.assertFalse(use.public()['may_have_sent'])
        self.assertFalse(use.mark_write_started(sequence=11))
        self.assertEqual(use.observe(REPLY, sequence=12), 'cancelled')
        self.assertEqual(use.finish(), 'cancelled')
        self.assertIsNone(use.public()['observed'])
        self.assertUnknownHidden(use.public())
        sent = intent()
        before = sent.public()
        with self.assertRaises(ValueError):
            sent.cancel()
        self.assertEqual(sent.public(), before)
        self.assertEqual(sent.finish(), 'unconfirmed')
        self.assertEqual(sent.cancel(), 'unconfirmed')
        self.assertTrue(sent.public()['may_have_sent'])

    def test_unknown_before_or_after_write_preserves_may_have_sent(self):
        for sent in (False, True):
            with self.subTest(sent=sent):
                use = intent(sent=sent)
                self.assertEqual(use.finish(), 'unconfirmed')
                self.assertIs(use.public()['may_have_sent'], sent)
                self.assertIsNone(use.public()['observed'])
                self.assertFalse(use.mark_write_started(sequence=11))
                self.assertEqual(use.observe(REPLY, sequence=12), 'unconfirmed')
                self.assertUnknownHidden(use.public())

    def test_finish_cannot_manufacture_observation_or_other_status(self):
        for status in ('confirmed', 'reply_observed', 'unexpected_reply', 'cancelled',
                       'rejected', 'conflict', '', None, True, [], StrSubclass('unconfirmed')):
            with self.subTest(status=status):
                use = intent()
                before = use.public()
                with self.assertRaises(ValueError):
                    use.finish(status)
                self.assertEqual(use.public(), before)

    def test_all_terminal_states_latch_against_duplicates_and_late_errors(self):
        for status in ('reply_observed', 'unexpected_reply', 'unconfirmed', 'cancelled'):
            with self.subTest(status=status):
                use = intent(sent=status != 'cancelled')
                if status == 'reply_observed':
                    use.observe(REPLY, sequence=11)
                elif status == 'unexpected_reply':
                    use.observe(dialog([(0, '另一个分支')]), sequence=11)
                elif status == 'cancelled':
                    use.cancel()
                else:
                    use.finish()
                before = use.public()
                for wire, seq in ((REPLY, 11), (REPLY, 12), (None, None),
                                  (dialog([(0, '晚到菜单')]), 13)):
                    self.assertEqual(use.observe(wire, sequence=seq), status)
                self.assertEqual(use.finish(), status)
                self.assertEqual(use.cancel(), status)
                self.assertFalse(use.mark_write_started(sequence=14))
                self.assertEqual(use.public(), before)

    def test_bytearray_and_nested_public_mutation_cannot_change_receipt(self):
        wire = bytearray(REPLY)
        use = intent()
        self.assertEqual(use.observe(wire, sequence=11), 'reply_observed')
        wire[:] = b'\0'
        before = use.public()
        exposed = use.public()
        exposed['observed']['texts'].clear()
        exposed['observed']['sequence'] = 0
        exposed['hidden_count'] = 1
        self.assertEqual(use.public(), before)


if __name__ == '__main__':
    unittest.main()
