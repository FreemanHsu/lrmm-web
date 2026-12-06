"""Synthetic offline drafts only; no account, live template or transport."""
import _paths
from copy import deepcopy
from itertools import permutations
import random
import struct
import unittest

from character_creation import parse_creation_templates
from character_creation_draft import CharacterCreationDraft, HEAD_OPTIONS, STATS
from entry import characters as parse_characters


def synthetic_templates():
    # Deliberately unlike the live four-by-four/5 sample: no baseline defaults.
    return [dict(type=i, str=i + 1, dex=i + 10, aim=i + 20,
                 luck=i + 30, points=i + 5) for i in range(4)]


def synthetic_character(slot=0, **changes):
    return dict(slot=slot, name='Synthetic', type=255, level=65535,
                stats=[0, 65535, 7], status=255, status_time=0xffffffff,
                pets=[{'slot': 255, 'resource': 65535}], **changes)


class IntegerSubclass(int):
    pass


class CharacterCreationDraftTests(unittest.TestCase):
    def draft(self, **changes):
        args = dict(epoch=7, selection_id=9, slot=1,
                    characters=[synthetic_character()],
                    templates=synthetic_templates())
        args.update(changes)
        return CharacterCreationDraft(**args)

    def assert_atomic_rejection(self, draft, method, *args):
        before = draft.public()
        with self.assertRaises(ValueError):
            getattr(draft, method)(*args)
        self.assertEqual(draft.public(), before)

    def assert_conserved(self, draft, budget):
        state = draft.public()
        self.assertEqual(sum(state['allocated'][key] - state['base'][key]
                             for key in STATS) + state['remaining'], budget)
        self.assertGreaterEqual(state['remaining'], 0)
        self.assertLessEqual(state['remaining'], budget)
        for key in STATS:
            self.assertGreaterEqual(state['allocated'][key], state['base'][key])
            self.assertLessEqual(state['allocated'][key], 65535)

    def test_initial_snapshot_is_exact_and_uses_supplied_values(self):
        self.assertEqual(self.draft().public(), {
            'epoch': 7, 'selection_id': 9, 'slot': 1,
            'type': 0, 'head': 8569, 'base': dict(str=1, dex=10, aim=20, luck=30),
            'allocated': dict(str=1, dex=10, aim=20, luck=30),
            'remaining': 5, 'valid': True,
        })

    def test_parser_outputs_are_accepted_without_unassigned_template_tail(self):
        packet = b'\x03\x04' + b''.join(
            struct.pack('<B5H', *(row[field] for field in
                                 ('type', *STATS, 'points'))) + b'\xff\xff'
            for row in synthetic_templates())
        templates = parse_creation_templates(packet)
        # 02 with no occupied slots is still a complete parsed list.
        draft = self.draft(characters=parse_characters(b'\x02\x00'),
                           templates=templates, slot=2)
        self.assertEqual(draft.public()['slot'], 2)
        self.assertEqual(draft.public()['head'], 8569)
        self.assertNotIn('raw', repr(draft.public()))

    def test_all_three_empty_slots_and_occupied_slot_rejection(self):
        for slot in range(3):
            self.assertEqual(self.draft(slot=slot, characters=[]).public()['slot'], slot)
            with self.assertRaises(ValueError):
                self.draft(slot=slot, characters=[synthetic_character(slot)])
        with self.assertRaises(ValueError):
            self.draft(characters=[synthetic_character(i) for i in range(3)])

    def test_context_and_slot_are_strict_builtin_integers(self):
        for field, valid in (('epoch', 7), ('selection_id', 9), ('slot', 1)):
            for value in (None, True, False, str(valid), float(valid),
                          IntegerSubclass(valid), [], {}):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.draft(**{field: value})
        for change in ({'epoch': -1}, {'selection_id': 0}, {'selection_id': -1},
                       {'slot': -1}, {'slot': 3}):
            with self.assertRaises(ValueError):
                self.draft(**change)
        self.assertEqual(self.draft(epoch=0).public()['epoch'], 0)

    def test_full_character_list_is_checked_before_slot_is_trusted(self):
        bad = (None, (), {}, [None], [{}], [synthetic_character()] * 2,
               [synthetic_character(i) for i in range(4)])
        for rows in bad:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.draft(characters=rows)
        changes = ({'slot': True}, {'slot': -1}, {'slot': 3}, {'type': True},
                   {'level': 65536}, {'status': -1}, {'status_time': 2**32},
                   {'stats': [1, 2]}, {'stats': [1, False, 3]}, {'pets': None},
                   {'pets': [{'slot': 0, 'resource': True}]}, {'name': ''},
                   {'name': 'a\0b'})
        for change in changes:
            row = synthetic_character()
            row.update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.draft(characters=[row])

    def test_character_field_omissions_are_rejected(self):
        for field in synthetic_character():
            row = synthetic_character()
            del row[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.draft(characters=[row])

    def test_only_observed_complete_template_order_is_supported(self):
        templates = synthetic_templates()
        for order in permutations(range(4)):
            if order == (0, 1, 2, 3):
                continue
            with self.subTest(order=order), self.assertRaises(ValueError):
                self.draft(templates=[templates[i] for i in order])
        for rows in (None, (), {}, [], templates[:1], templates[:3],
                     templates + [dict(templates[0], type=4)], [None] * 4):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.draft(templates=rows)
        for value in (-1, 4, 15, 16, 255, True, 0.0, '0', IntegerSubclass(0), None):
            rows = synthetic_templates()
            rows[0]['type'] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.draft(templates=rows)
        rows = synthetic_templates()
        rows[-1]['type'] = 2
        with self.assertRaises(ValueError):
            self.draft(templates=rows)

    def test_template_fields_are_exact_defined_parser_projection(self):
        for field in ('type', *STATS, 'points'):
            rows = synthetic_templates()
            del rows[-1][field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.draft(templates=rows)
        for extra in ('head', 'avatar_head', 'raw', 'tail', 'private'):
            rows = synthetic_templates()
            rows[-1][extra] = 0
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.draft(templates=rows)

    def test_all_template_numeric_fields_reject_coercion_and_overflow(self):
        for field in (*STATS, 'points'):
            for value in (-1, 65536, True, False, 0.0, '4', None, IntegerSubclass(4)):
                rows = synthetic_templates()
                rows[-1][field] = value
                original = deepcopy(rows)
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.draft(templates=rows)
                self.assertEqual(rows, original)

    def test_zero_and_maximum_u16_templates_are_not_replaced_by_defaults(self):
        for value in (0, 1, 255, 256, 32767, 32768, 65535):
            rows = [dict(type=i, **{key: value for key in (*STATS, 'points')})
                    for i in range(4)]
            draft = self.draft(templates=rows)
            for i in range(4):
                draft.select_type(i)
                self.assertEqual(draft.public()['base'], dict.fromkeys(STATS, value))
                self.assertEqual(draft.public()['remaining'], value)

    def test_every_type_switch_resets_all_attributes_points_and_head(self):
        draft = self.draft()
        for i in (1, 2, 3, 0, 0):
            draft.allocate('luck', 1)
            draft.select_head(HEAD_OPTIONS[draft.public()['type']][2])
            draft.select_type(i)
            row = synthetic_templates()[i]
            expected = {key: row[key] for key in STATS}
            self.assertEqual(draft.public()['base'], expected)
            self.assertEqual(draft.public()['allocated'], expected)
            self.assertEqual(draft.public()['remaining'], row['points'])
            self.assertEqual(draft.public()['head'], HEAD_OPTIONS[i][0])

    def test_all_original_candidates_use_u16_values_not_option_indices(self):
        expected = ((8569, 23017, 22176), (10719, 23938, 32736),
                    (5624, 19848, 19008), (605, 21928, 24288))
        self.assertEqual(HEAD_OPTIONS, expected)
        draft = self.draft()
        for i, heads in enumerate(expected):
            draft.select_type(i)
            for head in heads:
                draft.select_head(head)
                self.assertEqual(draft.public()['head'], head)
            for other in range(4):
                if other != i:
                    for head in expected[other]:
                        self.assert_atomic_rejection(draft, 'select_head', head)
            for head in (0, 1, 2, -1, 65536, True, float(heads[0]),
                         str(heads[0]), IntegerSubclass(heads[0]), None):
                self.assert_atomic_rejection(draft, 'select_head', head)

    def test_bad_type_is_atomic_after_allocating(self):
        draft = self.draft()
        draft.allocate('str', 2)
        for value in (-1, 4, 15, True, False, 0.0, '0', IntegerSubclass(0), None):
            self.assert_atomic_rejection(draft, 'select_type', value)

    def test_all_attributes_allocate_and_refund_with_exact_conservation(self):
        draft = self.draft()
        for stat in STATS:
            draft.allocate(stat, 1)
            self.assert_conserved(draft, 5)
        draft.allocate('str', 1)
        self.assertEqual(draft.public()['remaining'], 0)
        for stat in STATS:
            self.assert_atomic_rejection(draft, 'allocate', stat, 1)
        for stat in reversed(STATS):
            draft.allocate(stat, -1)
            self.assert_conserved(draft, 5)
        draft.allocate('str', -1)
        self.assertEqual(draft.public()['allocated'], draft.public()['base'])
        for stat in STATS:
            self.assert_atomic_rejection(draft, 'allocate', stat, -1)

    def test_delta_and_stat_types_are_strict_and_fail_atomically(self):
        draft = self.draft()
        class StringSubclass(str):
            pass
        for stat in ('strength', 'points', 'STR', '', None, True, 0, [],
                     StringSubclass('str')):
            self.assert_atomic_rejection(draft, 'allocate', stat, 1)
        for delta in (None, True, False, '1', 1.0, IntegerSubclass(1),
                      65536, -65536, 6, -1):
            self.assert_atomic_rejection(draft, 'allocate', 'str', delta)
        before = draft.public()
        draft.allocate('str', 0)
        self.assertEqual(draft.public(), before)

    def test_maximum_budget_no_wrap_and_refund_at_u16_boundary(self):
        rows = synthetic_templates()
        rows[0].update(str=0, dex=65534, points=65535)
        draft = self.draft(templates=rows)
        draft.allocate('str', 65535)
        self.assertEqual(draft.public()['allocated']['str'], 65535)
        self.assert_conserved(draft, 65535)
        draft.allocate('str', -65535)
        draft.allocate('dex', 1)
        self.assert_atomic_rejection(draft, 'allocate', 'dex', 1)
        self.assert_atomic_rejection(draft, 'allocate', 'str', 65535)
        draft.allocate('str', 65534)
        self.assert_conserved(draft, 65535)

    def test_zero_budget_and_saturated_attributes_remain_valid_but_cannot_grow(self):
        rows = synthetic_templates()
        rows[0].update(points=0)
        draft = self.draft(templates=rows)
        for stat in STATS:
            self.assert_atomic_rejection(draft, 'allocate', stat, 1)
            self.assert_atomic_rejection(draft, 'allocate', stat, -1)
        rows[0].update(points=65535, **dict.fromkeys(STATS, 65535))
        draft = self.draft(templates=rows)
        for stat in STATS:
            self.assert_atomic_rejection(draft, 'allocate', stat, 1)
        self.assertTrue(draft.public()['valid'])
        self.assertEqual(draft.public()['remaining'], 65535)

    def test_random_allocations_match_independent_budget_oracle(self):
        rng = random.Random(162)
        draft = self.draft()
        for _ in range(500):
            stat, delta = rng.choice(STATS), rng.randint(-8, 8)
            before = draft.public()
            used = before['allocated'][stat] - before['base'][stat]
            allowed = -used <= delta <= before['remaining']
            if allowed:
                draft.allocate(stat, delta)
            else:
                self.assert_atomic_rejection(draft, 'allocate', stat, delta)
            self.assert_conserved(draft, 5)

    def test_context_check_rejects_old_and_coerced_identity_without_mutation(self):
        draft = self.draft()
        draft.assert_context(7, 9)
        for pair in ((6, 9), (8, 9), (7, 8), (7, 10), (True, 9),
                     (7, False), (7.0, 9), (7, '9'), (7, IntegerSubclass(9))):
            self.assert_atomic_rejection(draft, 'assert_context', *pair)
        replacement = self.draft(epoch=8, selection_id=10)
        self.assert_atomic_rejection(replacement, 'assert_context', 7, 9)
        replacement.assert_context(8, 10)

    def test_invalidation_is_permanent_idempotent_and_does_not_touch_replacement(self):
        draft = self.draft()
        draft.allocate('aim', 2)
        old = draft.public()
        replacement = self.draft(selection_id=10)
        replacement_before = replacement.public()
        draft.invalidate()
        draft.invalidate()
        self.assertEqual(draft.public(), dict(old, valid=False))
        for method, args in (('assert_context', (7, 9)), ('select_type', (0,)),
                             ('select_head', (8569,)), ('allocate', ('str', 0))):
            self.assert_atomic_rejection(draft, method, *args)
        self.assertEqual(replacement.public(), replacement_before)
        self.assertTrue(old['valid'])

    def test_input_snapshots_and_separate_drafts_have_no_mutable_aliases(self):
        rows, templates = [synthetic_character()], synthetic_templates()
        original_rows, original_templates = deepcopy(rows), deepcopy(templates)
        draft = self.draft(characters=rows, templates=templates)
        other = self.draft(characters=rows, templates=templates)
        self.assertEqual(rows, original_rows)
        self.assertEqual(templates, original_templates)
        expected = draft.public()
        rows[0]['slot'] = 1
        rows[0]['stats'][0] = 1234
        rows[0]['pets'][0]['resource'] = 1234
        templates[0]['str'] = 65535
        templates[1]['points'] = 65535
        templates.reverse()
        self.assertEqual(draft.public(), expected)
        snapshot = draft.public()
        snapshot['base']['str'] = 999
        snapshot['allocated']['str'] = 999
        snapshot['remaining'] = 999
        snapshot['valid'] = False
        self.assertEqual(draft.public(), expected)
        draft.allocate('str', 1)
        self.assertEqual(draft.public()['base']['str'], 1)
        self.assertEqual(other.public(), expected)
        draft.select_type(1)
        self.assertEqual(draft.public()['remaining'], 6)
        self.assertEqual(draft.public()['base']['str'], 2)


if __name__ == '__main__':
    unittest.main()
