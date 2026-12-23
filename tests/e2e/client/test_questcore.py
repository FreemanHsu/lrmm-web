"""Regression tests for the offline 139 grant reconciliation."""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from .questcore import trace


class Grant(unittest.TestCase):
    def setUp(self):
        self.pet = dict(id='one', kind=101, level=18, hp=0, bound=True, place='pocket')
        self.saved = dict(self.pet, place='vault')
        self.tables = dict(
            reward_grants=[dict(reward='quest:139', version='2')],
            receipts=[dict(kind='game', version='2', request_id='test')],
            pet_ledger=[dict(version='2', pet_id='one', prior=r'\N', current_state=json.dumps(self.pet)),
                        dict(version='3', pet_id='one', prior=json.dumps(self.pet), current_state=json.dumps(self.saved))],
            character_assets=[dict(state=json.dumps(dict(version=4, grants={'quest:139': True}, pets=[self.saved])))])
        self.key = sha256(b'test').hexdigest()

    def test_trace(self):
        self.assertEqual(trace(self.tables, 2, 4, 'vault', self.key)[-1], self.saved)

    def test_mismatch(self):
        for table, index, fields in [
            ('receipts', 0, dict(request_id='other')),
            ('reward_grants', 0, dict(version='3')),
            ('pet_ledger', 0, dict(prior='{}')),
            ('pet_ledger', 0, dict(current_state=json.dumps(dict(self.pet, bound=False)))),
            ('pet_ledger', 1, dict(prior='{}')),
            ('pet_ledger', 1, dict(version='5')),
            ('pet_ledger', 1, dict(current_state=json.dumps(self.pet))),
        ]:
            tables = deepcopy(self.tables)
            tables[table][index].update(fields)
            with self.subTest(table=table, index=index, fields=fields), self.assertRaises((AssertionError, ValueError)):
                trace(tables, 2, 4, 'vault', self.key)

    def test_duplicate(self):
        for table in self.tables:
            tables = deepcopy(self.tables)
            tables[table].append(tables[table][0])
            with self.subTest(table=table), self.assertRaises(ValueError):
                trace(tables, 2, 4, 'vault', self.key)
