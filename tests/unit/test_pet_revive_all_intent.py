"""Real lifecycle reducers on historical 67 fixtures, synthetic offline events.

No actual C7, current quote, charge, deployment or persistence is exercised.
"""
import _paths
import copy
import struct
import unittest
from unittest.mock import patch

from pet_lifecycle import PetLifecycle
from pet_revive import revive_all_request, revive_one_request
from pet_revive_all_intent import PetReviveAllIntent
from pet_revive_price import quote
from test_pet_revive_intent import synthetic_record, be


class PetReviveAllIntentTests(unittest.TestCase):
    def setUp(self):
        self.life = PetLifecycle(7)
        self.sequence, self.gold = 0, 10000
        for body in (synthetic_record(0), synthetic_record(19),
                     synthetic_record(1, variant=0), synthetic_record(0, variant=0, storage=0)):
            self.sequence += 1
            self.life.apply(body, 7, self.sequence)
        self.service = dict(service='pet_revive', npc=3, mode=0, tax_ratio_raw=100,
                            resource=28, request_id='open_1', revision=1)
        self.intent = self.prepare()

    def args(self):
        snap = self.life.snapshot()
        pockets = [snap['records'].get(f'1:{i}') for i in range(20)]
        quotes = []
        for i, r in enumerate(pockets):
            if r is not None and r['projection']['view']['variant'] == 1:
                level = r['projection']['view']['level']
                quotes.append(dict(pocket_slot=i, source_generation=r['generation'], level=level,
                    **quote(level, self.service['tax_ratio_raw']), maximum_fee=quote(level, 255)['fee']))
        return dict(request_id='all_1', lifecycle=self.life, expected_pockets=pockets,
                    service=self.service, expected_service=copy.deepcopy(self.service), quotes=quotes,
                    maximum_total_fee=sum(q['maximum_fee'] for q in quotes),
                    gold=self.gold, sequence=self.sequence)

    def prepare(self, **kwargs):
        args = self.args()
        args.update(kwargs)
        return PetReviveAllIntent(**args)

    def observe(self, body, *, sequence=None, duplicate=False, gold_before=None):
        before = copy.copy(self.life)
        old = self.gold
        self.sequence = self.sequence + 1 if sequence is None else sequence
        if body[0] == 0xbe:
            self.gold = struct.unpack('<I', body[1:])[0]
        elif not duplicate:
            self.life.apply(body, 7, self.sequence)
        pre, post = before.snapshot(), self.life.snapshot()
        result = self.intent.observe(body, before, self.life, 7, self.sequence,
            gold_before=old if gold_before is None else gold_before, gold_after=self.gold)
        self.assertEqual(before.snapshot(), pre)
        self.assertEqual(self.life.snapshot(), post)
        return result

    def pair(self, slot, fee=1024):
        self.assertIsNone(self.observe(be(self.gold-fee)))
        return self.observe(bytes((0xa4, slot)))

    def test_codec_exact_three_bytes_and_strict_domains_preserve_one(self):
        for npc, tax in ((0, 0), (63, 255), (3, 100)):
            self.assertEqual(revive_all_request(npc, tax), bytes((0xc7, npc, tax)))
        for args in ((True, 100), (1, False), (64, 100), (-1, 100),
                     (1, 256), (1, -1), (1.0, 100), (1, '100')):
            with self.assertRaises(ValueError):
                revive_all_request(*args)
        self.assertEqual(revive_one_request(3, 100, 19), b'\x9f\x03\x64\x13')

    def test_two_real_pairs_preserve_origins_other_assets_and_allow_natural_active_bd(self):
        initial = self.life.snapshot()
        with patch('pet_view.pet_entry', side_effect=AssertionError('invented 67')):
            self.assertIsNone(self.pair(0))
            partial = self.intent.public()
            self.assertTrue(partial['partial_observed'])
            self.assertEqual(partial['confirmed_total_fee'], 1024)
            self.assertEqual([r['status'] for r in partial['targets']], ['confirmed', 'not_observed'])
            self.assertIsNone(self.observe(struct.pack('<BBBH', 0xbd, 0, 11, 30), sequence=100))
            self.assertEqual(self.pair(19), 'confirmed')
        receipt = self.intent.public()
        self.assertFalse(receipt['partial_observed'])
        self.assertEqual(receipt['confirmed_total_fee'], 2048)
        self.assertEqual(receipt['observed_gold'], 7952)
        self.assertIsNone(receipt['pending_gold'])
        current = self.life.snapshot()['records']
        for slot in (0, 19):
            key = f'1:{slot}'; old, new = initial['records'][key], current[key]
            self.assertEqual(old['generation'], new['generation'])
            self.assertEqual(old['projection']['origin'], new['projection']['origin'])
            self.assertEqual(new['projection']['view']['variant'], 0)
            self.assertEqual(new['projection']['view']['stats'][10:12],
                             old['projection']['view']['stats'][12:14])
        self.assertEqual(current['1:1'], initial['records']['1:1'])
        self.assertEqual(current['0:0']['projection']['view']['stats'][11], 30)

    def test_zero_fee_needs_new_real_be_for_each_a4_and_equal_duplicate_is_not_two(self):
        self.service['tax_ratio_raw'] = 0
        self.intent = self.prepare()
        self.assertIsNone(self.observe(be(10000)))
        first = self.intent.public()['pending_gold']
        self.assertIsNone(self.observe(be(10000)))
        self.assertEqual(self.intent.public()['pending_gold'], first)
        self.assertIsNone(self.observe(b'\xa4\0'))
        self.assertEqual(self.observe(b'\xa4\x13'), 'conflict')
        row = self.intent.public()['targets'][1]
        self.assertIsNone(row['be_sequence'])
        self.assertIsNone(row['observed_debit'])
        self.assertEqual(row['a4_sequence'], self.sequence)
        self.setUp();self.service['tax_ratio_raw'] = 0;self.intent = self.prepare()
        self.assertIsNone(self.pair(0, 0))
        self.assertEqual(self.pair(19, 0), 'confirmed')
        self.assertEqual(self.intent.public()['confirmed_total_fee'], 0)

    def test_nonprefix_partial_timeout_and_late_events_never_fill_missing_ack(self):
        self.assertIsNone(self.pair(19))
        receipt = self.intent.public()
        self.assertEqual([r['status'] for r in receipt['targets']], ['not_observed', 'confirmed'])
        self.assertTrue(receipt['partial_observed'])
        self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')
        frozen = self.intent.public()
        self.assertEqual(self.observe(be(self.gold-1024)), 'unconfirmed')
        self.assertEqual(self.observe(b'\xa4\0'), 'unconfirmed')
        self.assertEqual(self.intent.public(), frozen)
        self.assertEqual(self.life.snapshot()['records']['1:0']['projection']['view']['variant'], 0)

    def test_fee_drift_and_single_total_be_retain_actual_a4_and_debit(self):
        for debit in (1023, 1025, 2048, 2612):
            self.setUp()
            self.assertIsNone(self.observe(be(10000-debit)))
            self.assertEqual(self.observe(b'\xa4\0'), 'conflict')
            r = self.intent.public(); row = r['targets'][0]
            self.assertEqual(row['observed_debit'], debit)
            self.assertEqual(row['fee'], 1024)
            self.assertEqual(row['status'], 'conflict')
            self.assertEqual(row['a4_sequence'], self.sequence)
            self.assertEqual(r['confirmed_total_fee'], 0)
            self.assertEqual(r['targets'][1]['status'], 'not_observed')
            self.assertTrue(r['partial_observed'])

    def test_no_be_a4_conflict_has_only_actual_a4_sequence(self):
        self.assertEqual(self.observe(b'\xa4\0'), 'conflict')
        row = self.intent.public()['targets'][0]
        self.assertEqual(row['a4_sequence'], self.sequence)
        for key in ('be_sequence', 'gold_before', 'gold_after', 'observed_debit'):
            self.assertIsNone(row[key])
        self.assertEqual(row['status'], 'conflict')

    def test_balance_increase_excess_budget_second_debit_and_hidden_gold_gap_conflict(self):
        for value in (10001, 10000-5223):
            self.setUp()
            self.assertEqual(self.observe(be(value)), 'conflict')
            self.assertEqual(self.intent.public()['observed_gold'], value)
        self.setUp();self.observe(be(8976))
        pending = self.intent.public()['pending_gold']
        self.assertEqual(self.observe(be(7952)), 'conflict')
        self.assertEqual(self.intent.public()['pending_gold'], pending)
        self.setUp()
        self.assertEqual(self.observe(be(8976), gold_before=9999), 'conflict')

    def test_repeated_and_descending_a4_conflict_without_destroying_prior_pair(self):
        self.assertIsNone(self.pair(0)); first = self.intent.public()['targets'][0]
        with self.assertRaises(ValueError):
            copy.copy(self.life).apply(b'\xa4\0', 7, self.sequence+1)
        self.assertEqual(self.observe(b'\xa4\0', duplicate=True), 'conflict')
        self.assertEqual(self.intent.public()['targets'][0], first)
        self.setUp();self.assertIsNone(self.pair(19))
        self.assertIsNone(self.observe(be(7952)))
        self.assertEqual(self.observe(b'\xa4\0'), 'conflict')
        self.assertEqual(self.intent.public()['targets'][0]['status'], 'conflict')

    def test_full_frozen_set_rejects_replacement_removal_and_unobserved_revision(self):
        for body in (synthetic_record(0), synthetic_record(1, variant=0),
                     synthetic_record(2), b'\x91\x01', b'\x53\0'):
            self.setUp()
            self.assertEqual(self.observe(body), 'conflict')
        self.setUp()
        self.sequence += 1
        self.life.apply(struct.pack('<BBBH', 0xbd, 0, 11, 30), 7, self.sequence)
        self.assertEqual(self.observe(be(8976)), 'conflict')

    def test_malformed_and_fabricated_transitions_raise_atomically(self):
        original = self.intent.public()
        changed = copy.copy(self.life);changed.apply(b'\xa4\0', 7, 5)
        for body, before, after, g in ((b'\xbe', self.life, self.life, 8976),
                (be(8976), self.life, self.life, 8975),
                (be(8976), self.life, changed, 8976),
                (b'\xa4\0', self.life, self.life, 10000),
                (b'\xa4\x13', self.life, changed, 10000),
                (be(8976), self.life.snapshot(), self.life, 8976)):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.intent.observe(body, before, after, 7, 5, gold_before=10000, gold_after=g)
            self.assertEqual(self.intent.public(), original)
        self.assertIsNone(self.pair(0))

    def test_old_epoch_rx_floor_and_confirmed_receipt_latch(self):
        for epoch, seq in ((6, 100), (8, 100), (7, 4), (7, 1)):
            self.assertIsNone(self.intent.observe(None, None, None, epoch, seq,
                                                gold_before=None, gold_after=None))
        self.pair(0);self.pair(19)
        frozen = self.intent.public()
        self.assertEqual(self.intent.finish_unconfirmed(), 'confirmed')
        self.assertEqual(self.intent.observe(None, None, None, None, None,
                         gold_before=None, gold_after=None), 'confirmed')
        self.assertEqual(self.intent.public(), frozen)

    def test_silence_and_be_only_keep_real_partial_evidence(self):
        self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')
        self.assertFalse(self.intent.public()['partial_observed'])
        self.setUp();self.observe(be(8976));pending=self.intent.public()['pending_gold']
        self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')
        self.assertEqual(self.intent.public()['pending_gold'], pending)
        self.assertTrue(all(r['status']=='not_observed' for r in self.intent.public()['targets']))

    def test_all_twenty_preimages_candidates_and_strict_quote_shape(self):
        changes = [lambda a:a['expected_pockets'].pop(),
                   lambda a:a['expected_pockets'].__setitem__(1, None),
                   lambda a:a['expected_pockets'].__setitem__(2, a['expected_pockets'][0]),
                   lambda a:a['expected_pockets'][0].update(generation=True),
                   lambda a:a['expected_pockets'][0].update(extra=1),
                   lambda a:a['quotes'].pop(), lambda a:a['quotes'].reverse(),
                   lambda a:a['quotes'][0].update(pocket_slot=True),
                   lambda a:a['quotes'][0].update(level=35),
                   lambda a:a['quotes'][0].update(source_generation=99),
                   lambda a:a['quotes'][0].update(fee=1024.0),
                   lambda a:a['quotes'][0].update(maximum_fee=True),
                   lambda a:a['quotes'][0].update(fee=2612),
                   lambda a:a['quotes'][0].update(verified=True),
                   lambda a:a['quotes'][0].update(price_profile=''),
                   lambda a:a['quotes'][1].update(price_profile='different'),
                   lambda a:a.update(maximum_total_fee=5223),
                   lambda a:a.update(maximum_total_fee=True),
                   lambda a:a.update(gold=5221), lambda a:a.update(sequence=3),
                   lambda a:a.update(request_id='bad/id'),
                   lambda a:a['expected_service'].update(revision=2),
                   lambda a:a['expected_service'].update(extra=1)]
        for change in changes:
            args=self.args();change(args)
            with self.subTest(change=change), self.assertRaises(ValueError):
                PetReviveAllIntent(**args)
        # All slots, including last slot19 and null slots, participate.
        self.assertEqual([r['pocket_slot'] for r in self.intent.public()['targets']], [0,19])
        for body in (synthetic_record(1, variant=2), synthetic_record(1, variant=0, count=4)):
            self.setUp();self.sequence+=1;self.life.apply(body,7,self.sequence)
            with self.assertRaises(ValueError):self.prepare()

    def test_non_candidate_and_missing_source_a4_conflict_without_fabrication(self):
        for slot in (1, 2):
            self.setUp()
            original = self.life.snapshot()
            self.assertEqual(self.observe(bytes((0xa4, slot)), duplicate=True), 'conflict')
            self.assertEqual(self.life.snapshot(), original)
            self.assertTrue(self.intent.public()['partial_observed'])
            self.assertTrue(all(r['status'] == 'not_observed' for r in self.intent.public()['targets']))

    def test_empty_retired_and_incomplete_sources_reject_and_u32_sum_does_not_wrap(self):
        life = PetLifecycle(7)
        life.apply(synthetic_record(variant=0), 7, 1)
        args=self.args();args.update(lifecycle=life, expected_pockets=[
            life.snapshot()['records'].get(f'1:{i}') for i in range(20)], quotes=[], maximum_total_fee=0)
        with self.assertRaises(ValueError):PetReviveAllIntent(**args)
        self.life.apply(b'\x53\0', 7, 5)
        with self.assertRaises(ValueError):self.prepare(sequence=5)
        self.life.apply(struct.pack('<BBB3I', 0x8e, 0, 2, 0, 0, 0), 7, 6)
        with self.assertRaises(ValueError):self.prepare(sequence=6)
        self.setUp();args=self.args()
        for row in args['quotes']:row.update(fee=0xffffffff, maximum_fee=0xffffffff)
        args.update(gold=0xffffffff, maximum_total_fee=0xfffffffe)
        with self.assertRaises(ValueError):PetReviveAllIntent(**args)

    def test_public_and_constructor_inputs_are_independent_no_private_snapshot(self):
        args=self.args();intent=PetReviveAllIntent(**args);expected=intent.public()
        args['expected_pockets'][0]['projection']['origin']['record_hex']='bad'
        args['quotes'][0]['fee']=999;args['service']['npc']=63
        out=intent.public();out['targets'][0]['fee']=1;out['targets'].clear()
        self.assertEqual(intent.public(),expected)
        self.assertNotIn('records',expected);self.assertNotIn('expected_pockets',expected)
        self.assertEqual(intent.payload,b'\xc7\x03\x64')
        with self.assertRaises(AttributeError):intent.payload=b'bad'


if __name__ == '__main__':
    unittest.main()
