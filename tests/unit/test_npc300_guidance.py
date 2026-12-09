"""T1054 offline vectors from pinned T817 originals; no live sends or world writes."""
import _paths
from copy import deepcopy
import hashlib
import itertools
import json
from pathlib import Path
import struct
import unittest

from npc import npc_dialog
from npc300_guidance import GuidanceIntent, NPC_RESOURCE, SOURCE_SHA256, expected_quests, request
from research_npc_dialog import Lua51Reader, LUA_OPS


CAP = 2 ** 53 - 1
ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'docs/evidence/t817-npc300-entry'
# Independently read original constants; product never reads evidence files.
ARCHIVE = json.loads((SOURCE / 'quest54.json').read_text())
CONSTANTS = ARCHIVE['functions'][1]['constants']
ITEMS = {'pass': [(0, CONSTANTS[20]), (22, CONSTANTS[22])],
         'no_pass': [(0, CONSTANTS[23]), (12, CONSTANTS[25])],
         'guidance': [(0, CONSTANTS[33])]}


def item(resource=68, slot=0):
    return dict(slot=slot, item=resource, count=1, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)


def expected(quests=None, **changes):
    return dict(quests={} if quests is None else quests, gold=1234,
                inventory={'pocket': {}, 'equipment': {}}) | changes


def intent(action='check_passage', *, sent=True, **changes):
    use = GuidanceIntent(**(dict(request_id='npc300-1', action=action,
                                expected=expected(), npc=3, sequence=10) | changes))
    if sent:
        assert use.mark_write_started(sequence=changes.get('sequence', 10))
    return use


def dialog(branch='pass', npc=3, items=None):
    rows = ITEMS[branch] if items is None else items
    return struct.pack('<BHB', 0xa7, npc, len(rows)) + b''.join(
        struct.pack('<H', key) + (text.encode('gb18030') if isinstance(text, str)
                                  else text) + b'\0' for key, text in rows)


def update(quest=165, state=2):
    return struct.pack('<BHB', 0x42, quest, state)


def snapshot(quests):
    return struct.pack('<BH', 0x43, len(quests)) + b''.join(
        struct.pack('<HB', int(q), s) for q, s in quests.items())


class IntSubclass(int):
    pass


class StrSubclass(str):
    pass


class Npc300GuidanceTests(unittest.TestCase):
    def test_original_bytecode_json_and_native_pins(self):
        raw = (SOURCE / 'quest54.lua').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), SOURCE_SHA256)
        self.assertEqual(SOURCE_SHA256, '7fed2cb0489a892a40750abb753dbc08caec9cab853f7c8520cb470b70bb5da7')
        for name, sha in (
                ('quest54.json', '2942bb9234057eccf872e1747030b6981f471451b9e6be955df2a6955257c679'),
                ('native-excerpts.txt', '2475b820a7239d4673ee4caaa6491f4e9477486caf78b7982f65cc282b53f11a')):
            self.assertEqual(hashlib.sha256((SOURCE / name).read_bytes()).hexdigest(), sha)
        reader = Lua51Reader(raw)
        top = reader.prototype()
        self.assertEqual(reader.pos, len(raw))
        self.assertEqual(top['constants'][0], 'NPC_QUEST_300')
        function = top['children'][0]
        self.assertEqual((function['offset'], function['first'], function['last'],
                          len(function['code'])), (0xa3, 1, 54, 90))
        for proto, frozen in zip((top, function, function['children'][0]), ARCHIVE['functions']):
            self.assertEqual(proto['constants'], frozen['constants'])
            self.assertEqual(len(proto['code']), len(frozen['code']))
            for word, row in zip(proto['code'], frozen['code']):
                self.assertEqual((LUA_OPS[word & 63], (word >> 6) & 255,
                                  word >> 23, (word >> 14) & 511),
                                 (row['op'], row['a'], row['b'], row['c']))
        for rows in ITEMS.values():
            for _, text in rows:
                self.assertIn(text.encode('gb18030') + b'\0', raw)
        code = ARCHIVE['functions'][1]['code']
        self.assertEqual([code[pc-1]['constant'] for pc in (35, 37, 39, 41, 79, 81)],
                         ['EndQuest', 165, 'EndQuest', 167, 'StartQuest', 165])
        self.assertEqual(NPC_RESOURCE, 300)

    def test_only_fixed_requests(self):
        for npc in range(64):
            for action, choice in (('check_passage', 2), ('ask_guidance', 32)):
                self.assertEqual(request(npc, action), struct.pack('<BHH', 0xa6, npc, choice))
        for action in ('open', 'pass', '22', 22, 2, '', None, [], True, StrSubclass('ask_guidance')):
            with self.subTest(action=action), self.assertRaises(ValueError):
                request(3, action)
        for field in ('choice', 'quest', 'resource', 'map'):
            with self.subTest(field=field), self.assertRaises(TypeError):
                intent(**{field: 22})

    def test_strict_ids_npc_and_sequences(self):
        for rid in ('', 'x'*81, 'a\n', '中文', 'has space', None, 1, [], StrSubclass('a')):
            with self.subTest(rid=rid), self.assertRaises(ValueError):
                intent(request_id=rid)
        for npc in (-1, 64, 300, True, 3.0, '3', None, [], IntSubclass(3)):
            with self.subTest(npc=npc), self.assertRaises(ValueError):
                intent(npc=npc)
        for seq in (-1, CAP+1, True, False, 1.0, '1', None, [], IntSubclass(1)):
            with self.subTest(seq=seq):
                with self.assertRaises(ValueError):
                    intent(sequence=seq)
                use = intent(sent=False)
                before = use.public()
                with self.assertRaises(ValueError):
                    use.mark_write_started(sequence=seq)
                with self.assertRaises(ValueError):
                    use.observe(dialog(), sequence=seq)
                self.assertEqual(use.public(), before)
        for npc in (0, 63):
            use = intent(npc=npc, sequence=0, request_id='_-AZaz09' * 10)
            self.assertEqual(use.observe(dialog(npc=npc), sequence=CAP), 'reply_observed')

    def test_complete_expected_validation(self):
        bad = [None, {}, expected() | {'extra': 1}, expected(quests=[]),
               expected(quests={'01': 1}), expected(quests={'65536': 1}),
               expected(quests={165: 1}), expected(quests={'-1': 1}),
               expected(quests={'1\n': 1}), expected(quests={StrSubclass('1'): 1}),
               expected(quests={str(i): 1 for i in range(1866)}),
               expected(inventory={'pocket': {}})]
        for value in (-1, True, 1.0, 2**32, '1'):
            bad.append(expected(gold=value))
        for value in (-1, True, 1.0, 256, '1'):
            bad.append(expected(quests={'165': value}))
        for key, value in (('slot', 80), ('item', 65536), ('count', True), ('duration', -1)):
            bad.append(expected(inventory={'pocket': {'0': item() | {key: value}}, 'equipment': {}}))
        bad.extend([expected(inventory={'pocket': {'00': item()}, 'equipment': {}}),
                    expected(inventory={'pocket': {}, 'equipment': {'15': item(slot=15)}}),
                    expected(inventory={'pocket': {'0': item() | {'extra': 0}}, 'equipment': {}})])
        for value in bad:
            with self.subTest(value=value), self.assertRaises(ValueError):
                intent(expected=value)
        self.assertEqual(intent(expected=expected({'0': 0, '65535': 255}, gold=0xffffffff))
                         .public()['expected']['quests'], {'0': 0, '65535': 255})

    def test_exact_public_shape_and_deep_copies(self):
        baseline = expected({'165': 1}, inventory={'pocket': {'0': item()}, 'equipment': {}})
        use = intent(expected=baseline, sent=False)
        self.assertEqual(use.public(), dict(kind='npc300_guidance', request_id='npc300-1',
                         action='check_passage', npc=3, resource=300, choice=2,
                         expected=baseline, status='pending', may_have_sent=False,
                         initial_sequence=10, write_sequence=None, observed=None,
                         branch=None, result=None, persistence_verified=False))
        baseline['quests']['165'] = 2
        baseline['inventory']['pocket']['0']['count'] = 9
        exposed = use.public()
        exposed['expected']['quests'].clear()
        self.assertEqual(use.public()['expected']['quests'], {'165': 1})
        self.assertEqual(use.public()['expected']['inventory']['pocket']['0']['count'], 1)
        use.mark_write_started(sequence=10)
        use.observe(dialog(), sequence=11)
        exposed = use.public()
        exposed['observed']['dialog']['items'][0]['text'] = 'changed'
        exposed['observed']['quests']['165'] = 2
        self.assertEqual(use.public()['observed']['dialog'], npc_dialog(dialog()))
        self.assertEqual(use.public()['observed']['quests'], {})

    def test_all_independent_passage_states_all_packet_orders(self):
        for a, b in itertools.product((None, 0, 1, 2, 255), repeat=2):
            quests = {'77': 213} | {q: s for q, s in (('165', a), ('167', b)) if s is not None}
            targets = {q: 2 for q in ('165', '167') if quests.get(q) == 1}
            packets = [update(int(q), s) for q, s in targets.items()] + [dialog()]
            for order in itertools.permutations(packets):
                with self.subTest(a=a, b=b, order=order):
                    use = intent(expected=expected(quests))
                    for seq, body in enumerate(order, 11):
                        outcome = use.observe(body, sequence=seq)
                        if seq < 10 + len(order):
                            self.assertIsNone(outcome)
                    self.assertEqual(outcome, 'confirmed' if targets else 'reply_observed')
                    self.assertEqual(use.public()['observed']['quests'], targets)
                    self.assertEqual(use.public()['branch'], 'pass')
                    self.assertEqual(use.public()['result'], 'quests_completed' if targets else 'passage_approved')
                    self.assertFalse(use.public()['persistence_verified'])
                    self.assertEqual(use.public()['expected']['quests'], quests)

    def test_no_pass_does_not_update_even_active_quests(self):
        for a, b in itertools.product((None, 0, 1, 2, 255), repeat=2):
            quests = {q: s for q, s in (('165', a), ('167', b)) if s is not None}
            use = intent(expected=expected(quests))
            self.assertEqual(use.observe(dialog('no_pass'), sequence=11), 'reply_observed')
            self.assertEqual((use.public()['branch'], use.public()['result']), ('no_pass', 'no_pass'))
            self.assertEqual(use.public()['observed']['quests'], {})

    def test_eleven_items_never_predict_server_branch(self):
        passes = [68, 69, 95, 96, 940, 1316, 3711, 8178, 8226, 8499, 4363]
        self.assertEqual(CONSTANTS[:11], passes)
        for resource in passes + [None]:
            for branch in ('pass', 'no_pass'):
                with self.subTest(resource=resource, branch=branch):
                    bag = {} if resource is None else {'0': item(resource)}
                    use = intent(expected=expected(inventory={'pocket': bag, 'equipment': {}}))
                    self.assertIsNone(use.public()['branch'])
                    self.assertEqual(use.observe(dialog(branch), sequence=11), 'reply_observed')
                    self.assertEqual(use.public()['branch'], branch)

    def test_guidance_missing_restarts_every_raw_state_and_both_orders(self):
        for state in [None] + list(range(256)):
            if state == 1:
                continue
            quests = {'167': 1, '99': 255} | ({} if state is None else {'165': state})
            for packets in itertools.permutations((update(165, 1), dialog('guidance'))):
                with self.subTest(state=state, packets=packets):
                    use = intent('ask_guidance', expected=expected(quests))
                    self.assertIsNone(use.observe(packets[0], sequence=11))
                    self.assertEqual(use.observe(packets[1], sequence=12), 'confirmed')
                    self.assertEqual(use.public()['result'], 'started' if state is None else 'restarted')
                    self.assertEqual(use.public()['branch'], 'guidance')
                    self.assertEqual(use.public()['observed']['quests'], {'165': 1})
        use = intent('ask_guidance', expected=expected({'165': 1}))
        self.assertEqual(use.observe(dialog('guidance'), sequence=11), 'reply_observed')
        self.assertEqual(use.public()['result'], 'already_active')
        use = intent('ask_guidance', expected=expected({'165': 1}))
        self.assertEqual(use.observe(update(165, 1), sequence=11), 'conflict')

    def test_log_capacity_is_explicit_web_limit_including_existing_rows(self):
        for count in (199, 200, 201):
            for state in (None, 1, 2, 255):
                quests = {str(1000+i): 2 for i in range(count - (state is not None))}
                if state is not None:
                    quests['165'] = state
                with self.subTest(count=count, state=state):
                    if count >= 200:
                        with self.assertRaisesRegex(ValueError, 'web limit'):
                            intent('ask_guidance', expected=expected(quests))
                    else:
                        use = intent('ask_guidance', expected=expected(quests))
                        if state != 1:
                            use.observe(update(165, 1), sequence=11)
                        self.assertEqual(use.observe(dialog('guidance'), sequence=12),
                                         'reply_observed' if state == 1 else 'confirmed')
                    use = intent(expected=expected(quests))
                    self.assertEqual(use.observe(dialog('no_pass'), sequence=11), 'reply_observed')

    def test_single_receipts_and_43_never_complete_missing_evidence(self):
        cases = [('check_passage', {'165': 1, '167': 1},
                  [update(165), update(167), dialog()], {'165': 2, '167': 2}),
                 ('ask_guidance', {}, [update(165, 1), dialog('guidance')], {'165': 1})]
        for action, quests, packets, after in cases:
            for count in range(len(packets)):
                for subset in itertools.combinations(packets, count):
                    for order in itertools.permutations(subset):
                        use = intent(action, expected=expected(quests))
                        for seq, body in enumerate(order, 11):
                            self.assertIsNone(use.observe(body, sequence=seq))
                        self.assertEqual(use.observe(snapshot(after), sequence=20), 'unconfirmed')
                        before = use.public()
                        for seq, body in enumerate(packets, 21):
                            self.assertEqual(use.observe(body, sequence=seq), 'unconfirmed')
                        self.assertEqual(use.public(), before)
                        self.assertIsNone(use.public()['result'])

    def test_matching_duplicates_do_not_replace_other_quest_or_dialog(self):
        use = intent(expected=expected({'165': 1, '167': 1}))
        for seq in (11, 12, 13):
            self.assertIsNone(use.observe(update(165), sequence=seq))
        for seq in (14, 15):
            self.assertIsNone(use.observe(dialog(), sequence=seq))
        self.assertEqual(use.public()['observed']['quests'], {'165': 2})
        self.assertEqual(use.observe(update(167), sequence=16), 'confirmed')
        use = intent('ask_guidance')
        for seq in (11, 12):
            self.assertIsNone(use.observe(update(165, 1), sequence=seq))
        self.assertEqual(use.observe(dialog('guidance'), sequence=13), 'confirmed')

    def test_conflicting_updates_no_pass_after_update_and_other_quest(self):
        for action, quests, bad in (
                ('check_passage', {'165': 1}, update(165, 1)),
                ('check_passage', {'165': 1}, update(167, 2)),
                ('check_passage', {'165': 2}, update(165, 2)),
                ('check_passage', {}, update(165, 2)),
                ('ask_guidance', {}, update(165, 2)),
                ('ask_guidance', {}, update(167, 1)),
                ('ask_guidance', {'99': 1}, update(99, 1))):
            use = intent(action, expected=expected(quests))
            self.assertEqual(use.observe(bad, sequence=11), 'conflict')
            self.assertIsNone(use.public()['result'])
        use = intent(expected=expected({'165': 1}))
        use.observe(update(), sequence=11)
        self.assertEqual(use.observe(dialog('no_pass'), sequence=12), 'conflict')
        use = intent(expected=expected({'165': 1, '167': 1}))
        use.observe(dialog(), sequence=11)
        self.assertEqual(use.observe(dialog('no_pass'), sequence=12), 'conflict')
        use = intent(expected=expected({'165': 1, '167': 1}))
        use.observe(update(), sequence=11)
        self.assertEqual(use.observe(update(165, 1), sequence=12), 'conflict')

    def test_unknown_text_and_every_option_deviation_conflict(self):
        for branch, action in (('pass', 'check_passage'), ('no_pass', 'check_passage'),
                               ('guidance', 'ask_guidance')):
            rows = ITEMS[branch]
            variants = [[], [(0, rows[0][1]+' ')], [(1, rows[0][1])],
                        rows + [(12, '友谊的信物？')], [(0, '<b>未知</b>')]]
            if len(rows) > 1:
                variants += [rows[:1], list(reversed(rows)), rows + [rows[1]],
                             [rows[0], (32, rows[1][1])], [rows[0], (rows[1][0], '改文')]]
            for rows2 in variants:
                use = intent(action)
                self.assertEqual(use.observe(dialog(items=rows2), sequence=11), 'conflict')
            other = 'guidance' if action == 'check_passage' else 'pass'
            self.assertEqual(intent(action).observe(dialog(other), sequence=11), 'conflict')

    def test_wrong_npc_unrelated_and_stale_packets_never_count(self):
        use = intent(expected=expected({'165': 1}))
        for seq, body in ((11, dialog(npc=4)), (12, b'\xf3'), (13, b'\xff')):
            self.assertIsNone(use.observe(body, sequence=seq))
            self.assertIsNone(use.public()['observed'])
        self.assertIsNone(use.observe(update(), sequence=12))
        self.assertIsNone(use.observe(None, sequence=13))
        self.assertIsNone(use.observe(dialog(), sequence=14))
        self.assertEqual(use.observe(update(), sequence=15), 'confirmed')

    def test_actual_write_floor_once_and_prewrite_never_evidence(self):
        use = intent(sent=False, expected=expected({'165': 1}))
        for seq, body in ((11, update()), (12, dialog()), (13, None)):
            self.assertIsNone(use.observe(body, sequence=seq))
        self.assertIsNone(use.public()['observed'])
        with self.assertRaises(ValueError):
            use.mark_write_started(sequence=12)
        self.assertTrue(use.mark_write_started(sequence=20))
        before = use.public()
        self.assertFalse(use.mark_write_started(sequence=21))
        self.assertEqual(use.public(), before)
        self.assertTrue(before['may_have_sent'])
        self.assertEqual(before['write_sequence'], 20)
        for seq, body in ((19, update()), (20, dialog())):
            self.assertIsNone(use.observe(body, sequence=seq))
        self.assertIsNone(use.observe(dialog(), sequence=21))
        self.assertEqual(use.observe(update(), sequence=22), 'confirmed')
        self.assertFalse(use.mark_write_started(sequence=30))
        unsent = intent(sent=False)
        unsent.finish()
        self.assertFalse(unsent.mark_write_started(sequence=20))
        self.assertFalse(unsent.public()['may_have_sent'])

    def test_fresh_malformed_related_packets_raise_atomically(self):
        bad = [None, b'', 'text', [], b'\x42', update()+b'\0', b'\x43',
               b'\x43\x01\0', snapshot({'165': 2})+b'\0',
               b'\x43\x02\0\xa5\0\x02\xa5\0\x02',
               b'\xa7', dialog()[:-1], dialog()+b'\0',
               dialog(npc=64), dialog(items=[(0, b'\xff')]),
               dialog(items=[ITEMS['pass'][0], (22, b'\xff')])]
        for body in bad:
            with self.subTest(body=body):
                use = intent(expected=expected({'165': 1}))
                use.observe(update(), sequence=11)
                before = use.public()
                with self.assertRaises(ValueError):
                    use.observe(body, sequence=12)
                self.assertEqual(use.public(), before)
                # The caller must normally seal/recover; same-sequence valid
                # test proves failed parsing did not consume the RX floor.
                self.assertEqual(use.observe(dialog(), sequence=12), 'confirmed')

    def test_terminal_states_are_stable_host_must_monitor_late_contradictions(self):
        for status in ('confirmed', 'reply_observed', 'conflict', 'unconfirmed'):
            use = intent(expected=expected({'165': 1}))
            if status == 'confirmed':
                use.observe(update(), sequence=11)
                use.observe(dialog(), sequence=12)
            elif status == 'reply_observed':
                use.observe(dialog('no_pass'), sequence=11)
            else:
                use.finish(status)
            before = use.public()
            for seq, body in enumerate((update(), dialog(), update(165, 1), snapshot({})), 20):
                self.assertEqual(use.observe(body, sequence=seq), status)
            self.assertEqual(use.finish(), status)
            self.assertEqual(use.public(), before)
        for status in ('confirmed', 'reply_observed', 'pending', None, True, 'rejected'):
            with self.assertRaises(ValueError):
                intent().finish(status)

    def test_expected_quests_detached_full_table_and_no_branch_guess(self):
        baseline = expected({'165': 1, '167': 255, '99': 111})
        before = deepcopy(baseline)
        for branch, target in ((None, baseline['quests']), ('no_pass', baseline['quests']),
                               ('pass', {'165': 2, '167': 255, '99': 111})):
            projected = expected_quests('check_passage', baseline, branch)
            self.assertEqual(projected, target)
            projected.clear()
            self.assertEqual(baseline, before)
        self.assertEqual(expected_quests('ask_guidance', expected({'165': 255, '167': 1}), 'guidance'),
                         {'165': 1, '167': 1})
        self.assertEqual(expected_quests('ask_guidance', expected(), 'guidance'), {'165': 1})
        for action, branch in (('ask_guidance', 'pass'), ('check_passage', 'guidance'),
                               ('check_passage', []), ('ask_guidance', True), ('22', None)):
            with self.assertRaises(ValueError):
                expected_quests(action, baseline, branch)
        with self.assertRaisesRegex(ValueError, 'web limit'):
            expected_quests('ask_guidance', expected({str(i): 2 for i in range(200)}), 'guidance')


if __name__ == '__main__':
    unittest.main()
