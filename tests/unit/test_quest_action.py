"""T558 original-text-derived synthetic vectors; no live quest/asset actions."""
import _paths
import copy
import hashlib
import itertools
import json
from pathlib import Path
import re
import struct
import unittest

from npc import npc_dialog
from quest_action import EVIDENCE_SHA256, SOURCE_SHA256, QuestActionIntent


EVIDENCE_PATH = Path(__file__).resolve().parents[2] / 'docs/evidence/t558-quest-entry-source.json'
EVIDENCE_BYTES = EVIDENCE_PATH.read_bytes()
SOURCE = json.loads(EVIDENCE_BYTES)
SAMPLES = {sample['name']: sample for sample in SOURCE['samples']}
LINES = {line['line']: line['text'] for line in SOURCE['script']['lines']}
CAP = 2 ** 53 - 1


def item(slot=0, resource=354, count=1):
    return dict(slot=slot, item=resource, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def expected(action='accept', **changes):
    return dict(quests={} if action == 'accept' else {'1': 1}, gold=4100,
                inventory={'pocket': {str(i): item(i, 354 + i) for i in range(3)},
                           'equipment': {}}) | changes


def intent(action='accept', **changes):
    return QuestActionIntent(**(dict(request_id='quest-1', action=action,
                                    expected=expected(action), npc=3, sequence=10) | changes))


def sample(name):
    return bytes.fromhex(SAMPLES[name]['response_hex'])


def update(state, quest=1):
    return struct.pack('<BHB', 0x42, quest, state)


def dialog(text, npc=3, item_id=0):
    return struct.pack('<BHBH', 0xa7, npc, 1, item_id) + text.encode('gb18030') + b'\0'


def refusal(missing):
    # Derive variable values and concatenation punctuation from archived Lua.
    names = [re.search(r'="([^"]+)"', LINES[line]).group(1) for line in (9, 10, 11)]
    prefix = re.search(r'return 1, 0, "([^"]*)"', LINES[64]).group(1)
    separator = re.search(r'\.\."([^"]*)"\.\.name2', LINES[26]).group(1)
    return dialog(prefix + separator.join(names[i] for i in missing))


class QuestActionTests(unittest.TestCase):
    def test_profile_pins_original_source_and_sample_provenance(self):
        self.assertEqual(hashlib.sha256(EVIDENCE_BYTES).hexdigest(), EVIDENCE_SHA256)
        raw = bytes.fromhex(SOURCE['script']['raw_hex'])
        self.assertEqual(hashlib.sha256(raw).hexdigest(), SOURCE_SHA256)
        self.assertEqual(SOURCE['script']['sha256'], SOURCE_SHA256)
        for name, line in (('accept', 61), ('submit', 72)):
            original = re.fullmatch(r'\s*return 1, 0, "([^"]*)"', LINES[line]).group(1)
            self.assertTrue(SAMPLES[name]['synthetic'])
            self.assertEqual(sample(name), dialog(original))
        self.assertEqual(refusal((0, 1, 2)), sample('missing_three'))
        self.assertIn('--AddMoney(cnum, 3000)', LINES[69])

    def test_public_shape_and_no_request_payload(self):
        use = intent()
        self.assertEqual(use.public(), dict(kind='quest_action', request_id='quest-1',
                                           action='accept', quest=1, npc=3,
                                           expected=expected(), status='pending', observed=None))
        self.assertFalse(hasattr(use, 'payload'))
        self.assertFalse(hasattr(use, 'observe_world'))

    def test_both_actions_both_orders_need_exact_two_receipts(self):
        for action, state in (('accept', 1), ('submit', 2)):
            for packets in itertools.permutations((update(state), sample(action))):
                with self.subTest(action=action, packets=packets):
                    use = intent(action)
                    self.assertIsNone(use.observe(packets[0], sequence=11))
                    self.assertEqual(use.public()['status'], 'pending')
                    self.assertEqual(use.observe(packets[1], sequence=12), 'confirmed')
                    self.assertEqual(use.public()['observed'],
                                     dict(quest={'quest': 1, 'state': state},
                                          dialog=npc_dialog(sample(action))))
                    self.assertEqual(use.public()['expected'], expected(action))
        # Original NPC index is dynamic, never the resource number 210.
        use = intent(npc=63)
        use.observe(update(1), sequence=11)
        wire = bytearray(sample('accept'))
        wire[1:3] = (63).to_bytes(2, 'little')
        self.assertEqual(use.observe(wire, sequence=12), 'confirmed')

    def test_all_seven_original_missing_item_branches_reject_without_local_prediction(self):
        for size in range(1, 4):
            for missing in itertools.combinations(range(3), size):
                use = intent('submit', expected=expected('submit', inventory={'pocket': {}, 'equipment': {}}))
                self.assertEqual(use.observe(refusal(missing), sequence=11), 'rejected')
                self.assertIsNone(use.public()['observed']['quest'])
                # Full local bag does not attest GetItemCount's unproven scope.
                use = intent('submit')
                self.assertEqual(use.observe(refusal(missing), sequence=11), 'rejected')
        use = intent('accept')
        self.assertEqual(use.observe(sample('missing_three'), sequence=11), 'conflict')

    def test_refusal_after_partial_log_or_success_dialog_is_conflict(self):
        for partial in (update(2), sample('submit')):
            use = intent('submit')
            self.assertIsNone(use.observe(partial, sequence=11))
            self.assertEqual(use.observe(sample('missing_three'), sequence=12), 'conflict')
            self.assertEqual(use.public()['observed']['dialog'], npc_dialog(sample('missing_three')))
            if partial[0] == 0x42:
                self.assertEqual(use.public()['observed']['quest'], {'quest': 1, 'state': 2})

    def test_one_message_does_not_prove_success_or_hidden_switch(self):
        for action, state in (('accept', 1), ('submit', 2)):
            for packet in (update(state), sample(action)):
                use = intent(action)
                self.assertIsNone(use.observe(packet, sequence=11))
                self.assertEqual(use.finish(), 'unconfirmed')
                before = use.public()
                self.assertEqual(use.observe(sample(action), sequence=12), 'unconfirmed')
                self.assertEqual(use.observe(update(state), sequence=13), 'unconfirmed')
                self.assertEqual(use.public(), before)
        # The server's already-complete switch branch is no acceptance receipt.
        text = re.search(r'return 1, 0, "([^"]*)"', LINES[47]).group(1)
        self.assertEqual(intent('submit').observe(dialog(text), sequence=11), 'conflict')

    def test_full_43_never_repairs_old_ack_even_with_matching_state(self):
        for action, state in (('accept', 1), ('submit', 2)):
            for partial in (None, update(state), sample(action)):
                use = intent(action)
                if partial:
                    use.observe(partial, sequence=11)
                before = use.public()['observed']
                key = 'accepted43' if action == 'accept' else 'completed43'
                self.assertEqual(use.observe(bytes.fromhex(SOURCE['state_vectors'][key]), sequence=12),
                                 'unconfirmed')
                self.assertEqual(use.public()['observed'], before)
                self.assertEqual(use.observe(update(state), sequence=13), 'unconfirmed')
                self.assertEqual(use.observe(sample(action), sequence=14), 'unconfirmed')

    def test_wrong_quest_or_state_never_confirms_and_preserves_observation(self):
        for action, state in (('accept', 1), ('submit', 2)):
            for packet in (update(state, 2), update(state, 65535), update(0),
                           update(3), update(255), update(3 - state)):
                use = intent(action)
                use.observe(sample(action), sequence=11)
                self.assertEqual(use.observe(packet, sequence=12), 'conflict')
                self.assertEqual(use.public()['observed']['quest'],
                                 {'quest': int.from_bytes(packet[1:3], 'little'), 'state': packet[3]})

    def test_wrong_npc_shape_action_unknown_or_near_match_dialog_conflicts(self):
        text = SAMPLES['accept']['items'][0]['text']
        for packet in (dialog(text, npc=4), dialog(text, item_id=1), sample('submit'),
                       dialog(text + ' '), dialog(''), dialog('任务成功'), sample('menu_5_6'),
                       b'\xa7\x03\x00\x00', b'\xa7\x03\x00\x01\0\0\xff\0'):
            use = intent()
            use.observe(update(1), sequence=11)
            self.assertEqual(use.observe(packet, sequence=12), 'conflict')
        for text in ('你有没有物品 ', '你有没有物品 声音的起源,声音的起源',
                     '你有没有物品 声音的传播,声音的起源', '你有没有物品 声音的起源 '):
            self.assertEqual(intent('submit').observe(dialog(text), sequence=11), 'conflict')

    def test_duplicate_partial_is_safe_but_cannot_replace_second_receipt(self):
        for first, second in ((update(1), sample('accept')), (sample('accept'), update(1))):
            use = intent()
            use.observe(first, sequence=11)
            before = use.public()
            self.assertIsNone(use.observe(first, sequence=12))
            self.assertEqual(use.public(), before)
            self.assertEqual(use.observe(second, sequence=13), 'confirmed')

    def test_sequence_floor_and_relevant_monotonicity(self):
        use = intent()
        for seq in (0, 9, 10):
            self.assertIsNone(use.observe(None, sequence=seq))
        use.observe(update(1), sequence=12)
        for seq in (10, 11, 12):
            self.assertIsNone(use.observe(sample('accept'), sequence=seq))
            self.assertIsNone(use.observe(None, sequence=seq))
        self.assertEqual(use.public()['status'], 'pending')
        self.assertEqual(use.observe(sample('accept'), sequence=13), 'confirmed')
        use = intent()
        for packet in (b'\x99', b'\xbe', b'\x85'):
            # Asset packets belong to the caller's continuity checks, not ACKs.
            self.assertIsNone(use.observe(packet, sequence=20))
        self.assertEqual(use.public(), intent().public())
        self.assertIsNone(use.observe(update(1), sequence=11))

    def test_malformed_relevant_input_is_atomic_and_does_not_consume_floor(self):
        for packet in (None, [], True, '', b'', b'\x42', update(1) + b'\0', b'\x43',
                       b'\x43\x01\x00', b'\xa7', sample('accept')[:-1],
                       sample('accept') + b'\0'):
            use = intent()
            use.observe(update(1), sequence=11)
            before = copy.deepcopy(use.__dict__)
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                use.observe(packet, sequence=12)
            self.assertEqual(use.__dict__, before)
            self.assertEqual(use.observe(sample('accept'), sequence=12), 'confirmed')
        for seq in (None, True, False, -1, CAP + 1, 11.0, '11'):
            use = intent()
            before = copy.deepcopy(use.__dict__)
            with self.assertRaises(ValueError):
                use.observe(update(1), sequence=seq)
            self.assertEqual(use.__dict__, before)

    def test_full_expected_shapes_and_strict_values(self):
        valid = expected()
        cases = [None, [], {}, valid | {'extra': 1}]
        cases += [{k: v for k, v in valid.items() if k != omitted} for omitted in valid]
        cases += [valid | {'gold': value} for value in (None, True, False, -1, 2 ** 32, 1.0, '1')]
        cases += [valid | {'quests': value} for value in
                  (None, [], {1: 1}, {'01': 1}, {'-1': 1}, {'65536': 1}, {'1\n': 1},
                   {'2': True}, {'2': -1}, {'2': 256}, {'2': 1.0}, {'2': '1'},
                   {str(i): 0 for i in range(2, 1868)})]
        cases += [valid | {'inventory': value} for value in
                  (None, [], {}, {'pocket': {}}, {'pocket': {}, 'equipment': {}, 'x': 0},
                   {'pocket': {'0': item() | {'count': True}}, 'equipment': {}},
                   {'pocket': {'01': item()}, 'equipment': {}},
                   {'pocket': {}, 'equipment': {'15': item(15)}})]
        for bad in cases:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                intent(expected=bad)
        use = intent(expected=expected(quests={'0': 0, '65535': 255}, gold=2 ** 32 - 1))
        self.assertEqual(use.public()['expected']['quests'], {'0': 0, '65535': 255})

    def test_constructor_bounds_and_fixed_action_preconditions(self):
        for field, bads in (
                ('request_id', (None, True, '', 'a' * 81, 'a b', 'a\n', '中文')),
                ('action', (None, True, 6, 12, 'finish', 'Accept')),
                ('npc', (None, True, False, -1, 64, 210, 3.0, '3')),
                ('sequence', (None, True, False, -1, CAP + 1, 1.0, '1'))):
            for bad in bads:
                with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                    intent(**{field: bad})
        for action, quests in (('accept', {'1': 0}), ('accept', {'1': 1}), ('accept', {'1': 2}),
                               ('submit', {}), ('submit', {'1': 0}), ('submit', {'1': 2})):
            with self.assertRaises(ValueError):
                intent(action, expected=expected(action, quests=quests))
        use = intent(request_id='A' * 80, sequence=0, npc=0)
        use.observe(update(1), sequence=CAP - 1)
        self.assertEqual(use.observe(dialog(SAMPLES['accept']['items'][0]['text'], npc=0), sequence=CAP),
                         'confirmed')

    def test_caller_must_latch_asset_drift_before_final_receipt(self):
        for action, state in (('accept', 1), ('submit', 2)):
            use = intent(action)
            use.observe(update(state), sequence=11)
            # Simulates caller detecting any gold/item/non-target quest drift.
            # This is NOT proof that the pure model checks world continuity.
            self.assertEqual(use.finish('conflict'), 'conflict')
            self.assertEqual(use.observe(sample(action), sequence=12), 'conflict')
            self.assertEqual(use.public()['expected'], expected(action))
            self.assertIsNone(use.public()['observed']['dialog'])

    def test_finish_allowed_only_uncertainty_or_conflict_and_all_terminals_latch(self):
        for bad in ('confirmed', 'rejected', 'pending', 'cancelled', '', None, True, 1, []):
            use = intent()
            with self.assertRaises(ValueError):
                use.finish(bad)
            self.assertEqual(use.public(), intent().public())
        for status in ('confirmed', 'rejected', 'unconfirmed', 'conflict'):
            use = intent('submit')
            if status == 'confirmed':
                use.observe(update(2), sequence=11)
                use.observe(sample('submit'), sequence=12)
            elif status == 'rejected':
                use.observe(sample('missing_three'), sequence=11)
            else:
                use.finish(status)
            before = copy.deepcopy(use.__dict__)
            for call in (lambda: use.observe(None, sequence=None),
                         lambda: use.observe(update(2), sequence=13),
                         lambda: use.observe(sample('submit'), sequence=14),
                         lambda: use.observe(sample('missing_three'), sequence=15),
                         lambda: use.finish(), lambda: use.finish('conflict'),
                         lambda: use.finish('confirmed'), lambda: use.finish(None)):
                self.assertEqual(call(), status)
                self.assertEqual(use.__dict__, before)

    def test_input_and_public_mutation_cannot_change_receipts(self):
        baseline = expected('submit')
        use = intent('submit', expected=baseline)
        wire = bytearray(sample('submit'))
        use.observe(wire, sequence=11)
        before = use.public()
        baseline['quests'].clear()
        baseline['inventory']['pocket']['0']['count'] = 0
        baseline['gold'] += 3000
        wire.clear()
        exposed = use.public()
        exposed['expected']['inventory'].clear()
        exposed['expected']['quests']['1'] = 2
        exposed['expected']['gold'] = 0
        exposed['observed']['dialog']['items'].clear()
        exposed['observed']['dialog']['text'] = ''
        exposed['status'] = 'confirmed'
        self.assertEqual(use.public(), before)
        self.assertEqual(use.observe(update(2), sequence=12), 'confirmed')
        self.assertEqual(use.public()['expected'], expected('submit'))


if __name__ == '__main__':
    unittest.main()
