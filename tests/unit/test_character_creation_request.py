"""Pure request tests with synthetic rows and an explicit name-validator seam.

The seam tests forwarding and rejection; it is not original-resource policy
acceptance. The unpatched entry is separately checked to reject bogus policy.
"""
import _paths
from copy import deepcopy
import itertools
import random
import unittest
from unittest.mock import patch

from character_creation_draft import HEAD_OPTIONS, STATS
from character_creation_intent import CharacterCreationIntent
from character_creation_request import build_creation_intent
from character_name_policy import _validate_ascii_name


class IntSubclass(int):
    pass


class DictSubclass(dict):
    pass


class StrSubclass(str):
    pass


def synthetic_rows():
    return [dict(slot=0, name='Existing0', type=1, level=12,
                 stats=[11, 22, 33], status=0, status_time=0,
                 pets=[dict(slot=0, resource=123)])]


def synthetic_templates():
    return [dict(type=i, str=11+i, dex=21+i, aim=31+i, luck=41+i,
                 points=10+i) for i in range(4)]


class CreationRequestTests(unittest.TestCase):
    def setUp(self):
        self.rows = synthetic_rows()
        self.templates = synthetic_templates()
        # Deliberately not a CharacterNamePolicy. Only the explicit seam below
        # accepts this sentinel, making the test's trust boundary visible.
        self.policy = {'synthetic_test_seam': [b'Blocked']}
        self.body = dict(epoch=8, selection_id=9, slot=1, type=0,
                         head=8569, attributes=dict(str=12, dex=23, aim=34, luck=45),
                         name='AbC123', request_id='8c827b10-3711-449c-91ac-7112b44ed49a')

    def build(self, body=None, **overrides):
        arguments = dict(epoch=8, selection_id=9, characters=self.rows,
                         templates=self.templates, policy=self.policy)
        arguments.update(overrides)
        return build_creation_intent(self.body if body is None else body, **arguments)

    def name_seam(self, name, policy):
        self.assertIs(policy, self.policy)
        return _validate_ascii_name(name, tuple(policy['synthetic_test_seam']))

    def assert_rejected_unchanged(self, body=None, **overrides):
        body = self.body if body is None else body
        before = deepcopy((body, self.rows, self.templates, self.policy, overrides))
        with patch('character_creation_intent.validate_creation_name',
                   side_effect=self.name_seam):
            with self.assertRaises(ValueError):
                self.build(body, **overrides)
        self.assertEqual((body, self.rows, self.templates, self.policy, overrides), before)

    def test_all_twelve_original_heads_and_each_empty_slot_encode_final_values(self):
        for kind, heads in enumerate(HEAD_OPTIONS):
            for head, slot in itertools.product(heads, (1, 2)):
                with self.subTest(kind=kind, head=head, slot=slot):
                    body = deepcopy(self.body)
                    row = self.templates[kind]
                    body.update(type=kind, head=head, slot=slot)
                    values = [row[stat]+delta for stat, delta in zip(STATS, (1, 2, 3, 4+kind))]
                    body['attributes'] = dict(zip(STATS, values))
                    before = deepcopy((body, self.rows, self.templates, self.policy))
                    with patch('character_creation_intent.validate_creation_name',
                               side_effect=self.name_seam) as validator:
                        intent = self.build(body)
                    validator.assert_called_once_with('AbC123', self.policy)
                    self.assertIs(type(intent), CharacterCreationIntent)
                    expected = (bytes([5, kind])
                                + b''.join(value.to_bytes(2, 'little') for value in (*values, 0, head))
                                + bytes([slot]) + b'AbC123' + bytes(6))
                    self.assertEqual(intent.payload, expected)
                    self.assertEqual(len(intent.payload), 27)
                    self.assertEqual(intent.public(), dict(epoch=8, selection_id=9,
                        request_id=body['request_id'], slot=slot, type=kind, head=head,
                        name='AbC123', status='prepared', listed=False))
                    self.assertEqual((body, self.rows, self.templates, self.policy), before)

    def test_exact_request_fields_reject_authority_injection_and_missing_keys(self):
        for extra in ('base', 'remaining', 'points', 'allocated', 'characters',
                      'templates', 'policy', 'client', 'uid', 'status', 'payload'):
            self.assert_rejected_unchanged(dict(self.body, **{extra: 0}))
        for key in self.body:
            body = deepcopy(self.body)
            del body[key]
            self.assert_rejected_unchanged(body)
        for value in ([], (), 'request', 1, True, DictSubclass(self.body)):
            self.assert_rejected_unchanged(value)
        with self.assertRaises(ValueError):
            build_creation_intent(None, epoch=8, selection_id=9,
                characters=self.rows, templates=self.templates, policy=self.policy)

    def test_exact_four_attribute_fields_and_no_nested_coercion(self):
        for stat in STATS:
            body = deepcopy(self.body)
            del body['attributes'][stat]
            self.assert_rejected_unchanged(body)
        for attributes in ([], None, DictSubclass(self.body['attributes']),
                           dict(self.body['attributes'], remaining=0),
                           dict(self.body['attributes'], base={})):
            self.assert_rejected_unchanged(dict(self.body, attributes=attributes))

    def test_every_numeric_body_field_rejects_bool_float_string_and_subclasses(self):
        for field in ('epoch', 'selection_id', 'slot', 'type', 'head'):
            for value in (True, False, float(self.body[field]), str(self.body[field]),
                          IntSubclass(self.body[field]), None):
                self.assert_rejected_unchanged(dict(self.body, **{field: value}))
        for stat in STATS:
            for value in (True, False, 12.0, '12', IntSubclass(12), None, -1, 65536, 2**80):
                body = deepcopy(self.body)
                body['attributes'][stat] = value
                self.assert_rejected_unchanged(body)

    def test_current_identity_is_strict_for_caller_and_request(self):
        for field, minimum, current in (('epoch', 0, 8), ('selection_id', 1, 9)):
            for value in (current-1, current+1, minimum-1):
                self.assert_rejected_unchanged(dict(self.body, **{field: value}))
            for value in (True, False, float(current), str(current), IntSubclass(current), None, minimum-1):
                self.assert_rejected_unchanged(**{field: value})
        with patch('character_creation_intent.validate_creation_name', side_effect=self.name_seam):
            intent = self.build(dict(self.body, epoch=0, selection_id=1), epoch=0, selection_id=1)
        self.assertEqual((intent.public()['epoch'], intent.public()['selection_id']), (0, 1))

    def test_slots_types_and_heads_cannot_cross_original_domains(self):
        for field, values in (('slot', (-1, 0, 3, 256)), ('type', (-1, 4, 255, 65536)),
                              ('head', (-1, 0, 1, 2, 10719, 65536, 8569+65536))):
            for value in values:
                self.assert_rejected_unchanged(dict(self.body, **{field: value}))
        for kind in range(4):
            for other in range(4):
                if kind != other:
                    self.assert_rejected_unchanged(dict(self.body, type=kind, head=HEAD_OPTIONS[other][0]))

    def test_whole_current02_is_required_even_for_unrelated_bad_rows(self):
        bad_rows = [None, (), [dict(slot=0)], self.rows*2,
                    [dict(self.rows[0], slot=1)],
                    [dict(self.rows[0], stats=[1, 2, True])],
                    [dict(self.rows[0], pets=[dict(slot=0, resource=65536)])],
                    [dict(self.rows[0], name='TooLongName123')],
                    self.rows+[dict(self.rows[0], slot=2, status_time=-1)]]
        for rows in bad_rows:
            self.assert_rejected_unchanged(characters=rows)
        with patch('character_creation_intent.validate_creation_name', side_effect=self.name_seam):
            intent = self.build(dict(self.body, slot=0), characters=[])
        self.assertEqual(intent.public()['slot'], 0)

    def test_complete_current03_order_and_every_template_are_validated(self):
        for order in itertools.permutations(range(4)):
            if order != (0, 1, 2, 3):
                self.assert_rejected_unchanged(templates=[self.templates[i] for i in order])
        for rows in (None, tuple(self.templates), self.templates[:3],
                     self.templates+[self.templates[0]], self.templates[:3]+[self.templates[0]]):
            self.assert_rejected_unchanged(templates=rows)
        for field in ('str', 'dex', 'aim', 'luck', 'points', 'type'):
            for value in (True, 1.0, '1', IntSubclass(1), -1, 65536):
                rows = deepcopy(self.templates)
                rows[3][field] = value
                self.assert_rejected_unchanged(templates=rows)
        for field in ('head', 'remaining', 'raw'):
            rows = deepcopy(self.templates)
            rows[3][field] = 0
            self.assert_rejected_unchanged(templates=rows)

    def test_under_base_cannot_fund_other_attributes_and_budget_must_be_exact(self):
        for stat in STATS:
            for delta in (-1, 1, 65536):
                body = deepcopy(self.body)
                body['attributes'][stat] += delta
                self.assert_rejected_unchanged(body)
        body = deepcopy(self.body)
        body['attributes'].update(str=10, dex=25)
        self.assertEqual(sum(body['attributes'][s]-self.templates[0][s] for s in STATS), 10)
        self.assert_rejected_unchanged(body)

    def test_zero_and_maximum_u16_budget_without_wraparound(self):
        rows = deepcopy(self.templates)
        rows[0].update(points=0, **dict.fromkeys(STATS, 65535))
        body = dict(self.body, attributes=dict.fromkeys(STATS, 65535))
        with patch('character_creation_intent.validate_creation_name', side_effect=self.name_seam):
            self.assertEqual(self.build(body, templates=rows).payload[2:10], b'\xff'*8)
        rows[0].update(points=65535, **dict.fromkeys(STATS, 0))
        body['attributes'] = dict(str=65535, dex=0, aim=0, luck=0)
        with patch('character_creation_intent.validate_creation_name', side_effect=self.name_seam):
            self.assertEqual(self.build(body, templates=rows).payload[2:12], b'\xff\xff'+bytes(8))
        body['attributes']['dex'] = 1
        self.assert_rejected_unchanged(body, templates=rows)
        rows[0].update(**dict.fromkeys(STATS, 65535))
        self.assert_rejected_unchanged(dict(self.body, attributes=dict.fromkeys(STATS, 65535)), templates=rows)

    def test_random_final_attributes_match_independent_budget_oracle(self):
        rng = random.Random(178)
        with patch('character_creation_intent.validate_creation_name', side_effect=self.name_seam):
            for _ in range(300):
                kind = rng.randrange(4)
                row = self.templates[kind]
                deltas = [rng.randint(-2, 8) for _ in STATS]
                body = dict(self.body, type=kind, head=HEAD_OPTIONS[kind][rng.randrange(3)],
                            attributes={s: row[s]+d for s, d in zip(STATS, deltas)})
                allowed = min(deltas) >= 0 and sum(deltas) == row['points']
                if allowed:
                    self.assertIs(type(self.build(body)), CharacterCreationIntent)
                else:
                    with self.assertRaises(ValueError):
                        self.build(body)

    def test_existing_request_id_contract_is_preserved(self):
        for value in ('', 'x'*81, 'bad space', 'newline\n', None, True, 1, StrSubclass('valid')):
            self.assert_rejected_unchanged(dict(self.body, request_id=value))
        with patch('character_creation_intent.validate_creation_name', side_effect=self.name_seam):
            for value in ('a', 'Z_09-'*16):
                self.assertEqual(self.build(dict(self.body, request_id=value)).public()['request_id'], value)

    def test_name_and_exact_policy_forwarding_rejection_preserve_all_inputs(self):
        for name in ('Blocked', 'xBlocked1', '', 'a', 'a'*13, '中文', ' AbC', 'AbC ',
                     'AbC\n', 'Ab_C', None, True, 123, StrSubclass('AbC')):
            self.assert_rejected_unchanged(dict(self.body, name=name))
        for name in ('12', 'aBc123456789'):
            with patch('character_creation_intent.validate_creation_name', side_effect=self.name_seam) as validator:
                result = self.build(dict(self.body, name=name))
            validator.assert_called_once_with(name, self.policy)
            self.assertEqual(result.payload[-12:], name.encode('ascii').ljust(12, b'\0'))

    def test_unpatched_production_validator_rejects_bogus_policy(self):
        before = deepcopy((self.body, self.rows, self.templates, self.policy))
        for policy in (None, {}, self.policy, object()):
            with self.assertRaises(ValueError):
                self.build(policy=policy)
        self.assertEqual((self.body, self.rows, self.templates, self.policy), before)

    def test_result_is_independent_from_later_input_mutations(self):
        with patch('character_creation_intent.validate_creation_name', side_effect=self.name_seam):
            intent = self.build()
        expected = (intent.payload, intent.public())
        self.body['attributes']['str'] = 65535
        self.body['name'] = 'Changed'
        self.rows[0]['pets'][0]['resource'] = 0
        self.templates[0]['points'] = 0
        self.policy['synthetic_test_seam'].append(b'AbC')
        self.assertEqual((intent.payload, intent.public()), expected)


if __name__ == '__main__':
    unittest.main()
