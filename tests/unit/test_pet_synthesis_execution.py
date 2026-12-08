"""Synthetic ordinary synthesis sequences; no live random/payment/save claim.

Edited helper pets, BE and A3 are synthetic. The explicitly named actual269
replay uses archived T668 server packets and does not execute a new live action.
"""
import _paths
import copy
import hashlib
import json
from pathlib import Path
import struct
import unittest

from pet_lifecycle import PetLifecycle
from pet_synthesis_execution import (PetSynthesisIntent, synthesis_execute_request,
                                     parse_synthesis_execution_result)

FIXTURE = Path(__file__).resolve().parents[1] / 'fixtures/t287-pet-pocket-move/starter-records.json'


def pet(slot, *, resource=208, level=20, sex=0, dead=False, equipment=0):
    raw = FIXTURE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == 'b265c024de3b66c9ea844c9e6926876bbaf90fc04ccb71a48566e8ae368a60b9'
    record = bytearray.fromhex(json.loads(raw)['records'][0])
    record[0:2] = bytes((1, slot))
    struct.pack_into('<H', record, 2, resource)
    record[29:31] = bytes((sex, int(dead)))
    struct.pack_into('<H', record, 35, level)
    struct.pack_into('<HH', record, 82, 0 if dead else 100, 0 if dead else 30)
    record[101:120] = bytes((equipment,)) + bytes(18)
    return b'\x67' + record


def be(value):
    return struct.pack('<BI', 0xbe, value)


def a3(result=300, slot=0, skill=2, experience=15):
    return struct.pack('<BHBBH', 0xa3, result, slot, skill, experience)


class PetSynthesisExecutionTests(unittest.TestCase):
    def setUp(self):
        self.life = PetLifecycle(7)
        for slot in range(4):
            self.life.apply(pet(slot, sex=slot % 2), 7, slot + 1)
        self.sequence, self.gold = 4, 5000
        self.service = dict(service='pet_synthesis', npc=3, mode=1, tax_ratio_raw=100,
                            resource=28, request_id='open_1', revision=2)
        self.profile = dict(result_resource=300, main_base_level=10, sub_base_level=10,
                            min_loss=3, loss_span=4)
        self.intent = self.prepare()

    def prepare(self, **overrides):
        rows = self.life.snapshot()['records']
        args = dict(request_id='mix_1', main_slot=0, sub_slot=1, lifecycle=self.life,
                    expected_main=rows.get('1:0'), expected_sub=rows.get('1:1'),
                    service=self.service, expected_service=copy.deepcopy(self.service),
                    profile=self.profile, fee=4000, gold=self.gold, sequence=self.sequence)
        args.update(overrides)
        return PetSynthesisIntent(**args)

    def observe(self, body, sequence=None):
        before, gold = copy.copy(self.life), self.gold
        self.sequence = self.sequence + 1 if sequence is None else sequence
        if body[0] == 0xbe:
            self.gold = struct.unpack('<I', body[1:])[0]
        elif body[0] != 0xa3:
            self.life.apply(body, 7, self.sequence)
        pre, post, public = before.snapshot(), self.life.snapshot(), self.intent.public()
        result = self.intent.observe(body, before, self.life, 7, self.sequence,
                                     gold_before=gold, gold_after=self.gold)
        self.assertEqual(before.snapshot(), pre)
        self.assertEqual(self.life.snapshot(), post)
        self.assertEqual(self.intent.public(), public)
        return result

    def success_assets(self, slot=0):
        self.assertIsNone(self.observe(b'\x91\0'))
        self.assertIsNone(self.observe(b'\x91\1'))
        self.assertIsNone(self.observe(pet(slot, resource=300, level=25)))

    def failure_assets(self, loss=3):
        self.assertIsNone(self.observe(pet(0, level=20-loss, dead=True)))
        self.assertIsNone(self.observe(pet(1, level=20-loss, sex=1, dead=True)))

    def test_success_actual_two_removals_new_record_debit_result(self):
        initial = self.life.snapshot()['records']
        self.success_assets()
        self.assertIsNone(self.observe(be(1000)))
        self.assertEqual(self.observe(a3()), 'confirmed')
        evidence = self.intent.evidence()
        self.assertEqual(evidence['result']['outcome'], 'success')
        self.assertEqual(evidence['new_pet'], self.life.snapshot()['records']['1:0'])
        self.assertEqual(evidence['result']['skill_experience'], 15)
        rows = self.life.snapshot()['records']
        self.assertNotIn('1:1', rows)
        for key in ('1:2', '1:3'):
            self.assertEqual(rows[key], initial[key])
        self.assertEqual(self.intent.finish_unconfirmed(), 'confirmed')

    def test_open_equipment_capacity_is_not_an_equipped_item(self):
        for capacity in range(4):
            self.setUp()
            self.life.apply(pet(0, equipment=capacity), 7, 5)
            self.sequence = 5
            self.intent = self.prepare()
            self.assertIsNone(self.observe(b'\x91\0'))
            self.assertIsNone(self.observe(b'\x91\1'))
            self.assertIsNone(self.observe(pet(0, resource=300, equipment=capacity)))
            self.assertIsNone(self.observe(be(1000)))
            self.assertEqual(self.observe(a3()), 'confirmed')
        for offset,fmt in ((103,'<H'),(105,'<I')):
            self.setUp();record=bytearray(pet(0,equipment=1))
            struct.pack_into(fmt,record,offset,1)
            self.life.apply(record,7,5);self.sequence=5
            with self.assertRaises(ValueError):self.prepare()
            self.setUp();self.observe(b'\x91\0');self.observe(b'\x91\1')
            record=bytearray(pet(0,resource=300,equipment=1));struct.pack_into(fmt,record,offset,1)
            self.assertEqual(self.observe(record),'conflict')

    def test_actual_269_result_with_one_empty_equipment_slot_replay(self):
        fixture=json.loads((Path(__file__).resolve().parents[1]/'fixtures/synthesis-269-success.json').read_text())
        self.life=PetLifecycle(7)
        for i,packet in enumerate(fixture['initial_records'],1):self.life.apply(bytes.fromhex(packet),7,i)
        self.sequence=len(fixture['initial_records']);self.gold=fixture['gold_before'];self.service=fixture['service'];self.profile=fixture['profile']
        self.intent=self.prepare(fee=fixture['fee'])
        for packet in fixture['result_packets'][:-1]:self.assertIsNone(self.observe(bytes.fromhex(packet)))
        self.assertEqual(self.observe(bytes.fromhex(fixture['result_packets'][-1])),'confirmed')
        self.assertEqual(self.gold,2825212)
        view=self.life.snapshot()['records']['1:0']['projection']['view']
        self.assertEqual((view['resource'],view['level'],view['equipment_slots']),(269,16,1))
        self.assertEqual(view['equipment_items'],[0,0,0]);self.assertEqual(len(self.life.snapshot()['records']),6)
        self.assertEqual(self.intent.evidence()['result']['skill_experience'],2)

    def test_server_selected_success_slot_is_not_assumed_to_be_main(self):
        self.success_assets(slot=1)
        self.observe(be(1000))
        self.assertEqual(self.observe(a3(slot=1)), 'confirmed')

    def test_failure_two_surviving_dead_lower_level_records(self):
        for loss in range(3, 7):
            self.setUp()
            self.failure_assets(loss)
            self.observe(be(1000))
            self.assertEqual(self.observe(a3(result=0)), 'confirmed')
            self.assertIsNone(self.intent.evidence()['new_pet'])
            self.assertEqual(self.intent.evidence()['result']['outcome'], 'random_failure')

    def test_failure_mixed_deletion_and_two_deletions_same_loss(self):
        for main_base, sub_base in ((19, 10), (10, 19), (19, 19)):
            self.setUp()
            self.profile.update(main_base_level=main_base, sub_base_level=sub_base)
            self.intent = self.prepare()
            for slot, base in enumerate((main_base, sub_base)):
                self.assertIsNone(self.observe(bytes((0x91, slot)) if base > 17 else
                    pet(slot, level=17, sex=slot, dead=True)))
            self.observe(be(1000))
            self.assertEqual(self.observe(a3(result=0)), 'confirmed')

    def test_failure_at_base_survives_below_base_deletes(self):
        self.profile.update(main_base_level=17, sub_base_level=18)
        self.intent = self.prepare()
        self.assertIsNone(self.observe(pet(0, level=17, dead=True)))
        self.assertIsNone(self.observe(b'\x91\1'))
        self.observe(be(1000))
        self.assertEqual(self.observe(a3(result=0)), 'confirmed')

    def test_invalid_deletion_and_different_failure_losses_conflict(self):
        self.observe(b'\x91\0')
        self.observe(b'\x91\1')
        self.assertEqual(self.observe(be(1000)), 'conflict')
        self.setUp()
        self.observe(pet(0, level=17, dead=True))
        self.assertEqual(self.observe(pet(1, level=16, sex=1, dead=True)), 'conflict')
        self.setUp()
        self.observe(b'\x91\0')
        self.assertEqual(self.observe(pet(1, level=17, sex=1, dead=True)), 'conflict')

    def test_failure_wrong_resource_sex_alive_hp_and_loss_rejected(self):
        for kwargs in (dict(resource=209), dict(sex=1), dict(dead=False), dict(level=19), dict(level=13)):
            self.setUp()
            values = dict(level=17, dead=True)
            values.update(kwargs)
            self.assertEqual(self.observe(pet(0, **values)), 'conflict')
        self.setUp()
        body = bytearray(pet(0, level=17, dead=True))
        struct.pack_into('<H', body, 85, 1)  # MP remains nonzero.
        self.assertEqual(self.observe(body), 'conflict')

    def test_tax_short_rejection_is_not_random_failure(self):
        self.assertEqual(self.observe(b'\xa3\0\0'), 'rejected')
        self.assertEqual(self.intent.evidence()['result'], dict(outcome='tax_rejected'))
        self.assertFalse(self.intent.evidence()['gold_observed'])
        self.assertEqual(self.intent.finish_unconfirmed(), 'rejected')
        self.setUp()
        self.observe(b'\x91\0')
        self.assertEqual(self.observe(b'\xa3\0\0'), 'conflict')

    def test_full_zero_result_needs_both_assets_and_gold(self):
        self.assertEqual(self.observe(a3(result=0)), 'conflict')
        self.setUp()
        self.failure_assets()
        self.assertEqual(self.observe(a3(result=0)), 'conflict')

    def test_a3_wrong_slot_resource_and_mismatched_outcome(self):
        for result, slot in ((300, 1), (301, 0), (0, 0), (300, 255)):
            self.setUp()
            self.success_assets()
            self.observe(be(1000))
            self.assertEqual(self.observe(a3(result=result, slot=slot)), 'conflict')
        self.setUp()
        self.failure_assets()
        self.observe(be(1000))
        self.assertEqual(self.observe(a3(result=0, slot=1)), 'conflict')

    def test_wrong_order_extra_source_or_non_target_mutation_conflicts(self):
        for body in (b'\x91\1', b'\x91\2', pet(2), pet(0, resource=300), be(1000), b'\x90\0'):
            self.setUp()
            self.assertEqual(self.observe(body), 'conflict')
        self.setUp()
        self.success_assets()
        self.assertEqual(self.observe(pet(2)), 'conflict')
        self.setUp()
        self.failure_assets()
        self.observe(be(1000))
        self.assertEqual(self.observe(pet(0, level=17, dead=True)), 'conflict')

    def test_wrong_new_resource_occupied_slot_and_missing_removal(self):
        for body in (pet(0, resource=301), pet(2, resource=300), pet(0, resource=300, dead=True)):
            self.setUp()
            self.observe(b'\x91\0')
            self.observe(b'\x91\1')
            self.assertEqual(self.observe(body), 'conflict')
        self.setUp()
        self.observe(b'\x91\0')
        self.assertEqual(self.observe(pet(0, resource=300)), 'conflict')

    def test_gold_absolute_repeats_initial_noop_and_unexpected_debit(self):
        self.assertIsNone(self.observe(be(5000)))
        self.success_assets()
        for _ in range(2):
            self.assertIsNone(self.observe(be(1000)))
        self.assertEqual(self.observe(a3()), 'confirmed')
        for value in (999, 1001, 0, 5001):
            self.setUp()
            self.success_assets()
            self.assertEqual(self.observe(be(value)), 'conflict')
        self.setUp()
        self.success_assets()
        self.observe(be(1000))
        self.assertEqual(self.observe(be(5000)), 'conflict')

    def test_zero_fee_still_needs_actual_be_and_maximum_balance(self):
        self.gold = 0xffffffff
        self.intent = self.prepare(fee=0)
        self.success_assets()
        self.observe(be(self.gold))
        self.assertEqual(self.observe(a3()), 'confirmed')
        self.setUp()
        self.intent = self.prepare(fee=0)
        self.failure_assets()
        self.assertEqual(self.observe(a3(result=0)), 'conflict')

    def test_each_partial_cut_stays_unconfirmed_after_late_result_or_new_epoch(self):
        packets = [b'\x91\0', b'\x91\1', pet(0, resource=300), be(1000), a3()]
        for count in range(5):
            self.setUp()
            for body in packets[:count]:
                self.observe(body)
            self.assertEqual(self.intent.finish_unconfirmed(), 'unconfirmed')
            for body in packets[count:]:
                self.assertEqual(self.observe(body), 'unconfirmed')
            self.assertEqual(self.intent.observe(None, None, None, 8, 1,
                gold_before=None, gold_after=None), 'unconfirmed')

    def test_receive_epoch_and_sequence_floor_ignore_before_parsing(self):
        for epoch, sequence in ((6, 5), (8, 5), (7, 4), (7, 3)):
            self.assertIsNone(self.intent.observe(None, None, None, epoch, sequence,
                                                  gold_before=None, gold_after=None))
        self.observe(b'\x91\0', sequence=50)
        self.assertIsNone(self.intent.observe(None, None, None, 7, 50,
                                             gold_before=None, gold_after=None))
        self.observe(b'\x91\1', sequence=100)
        self.observe(pet(0, resource=300), sequence=150)
        self.observe(be(1000), sequence=200)
        self.assertEqual(self.observe(a3(), sequence=250), 'confirmed')

    def test_hidden_lifecycle_or_gold_gap_cannot_be_repaired(self):
        self.life.apply(pet(2), 7, 5)
        self.sequence = 5
        self.assertEqual(self.observe(b'\x91\0'), 'conflict')
        self.setUp()
        self.gold = 4999
        self.assertEqual(self.observe(b'\x91\0'), 'conflict')

    def test_malformed_or_forged_observation_is_atomic(self):
        before = copy.copy(self.life)
        baseline = self.intent.evidence()
        for body in (None, b'', b'\xa3', b'\xa3\1\0', b'\xbe\0', b'\x67', b'\x91', [0xa3]):
            with self.assertRaises(ValueError):
                self.intent.observe(body, before, self.life, 7, 5, gold_before=5000, gold_after=5000)
            self.assertEqual(self.intent.evidence(), baseline)
        after = copy.copy(before)
        after.apply(b'\x91\1', 7, 5)
        for body in (b'\x91\0', be(1000), a3()):
            with self.assertRaises(ValueError):
                self.intent.observe(body, before, after, 7, 5, gold_before=5000, gold_after=1000)
        self.assertEqual(self.intent.evidence(), baseline)
        self.success_assets()
        self.observe(be(1000))
        self.assertEqual(self.observe(a3()), 'confirmed')

    def test_unknown_experience_and_changed_failure_name_conflict(self):
        self.success_assets()
        self.observe(be(1000))
        self.assertEqual(self.observe(a3(experience=10000)), 'conflict')
        self.setUp()
        body = bytearray(pet(0, level=17, dead=True))
        body[5:10] = b'wrong'
        self.assertEqual(self.observe(body), 'conflict')

    def test_non_be_gold_change_conflict_and_lifecycle_context_rejected(self):
        before = copy.copy(self.life)
        after = copy.copy(before)
        after.apply(b'\x91\0', 7, 5)
        self.assertEqual(self.intent.observe(b'\x91\0', before, after, 7, 5,
            gold_before=5000, gold_after=1000), 'conflict')
        self.setUp()
        for pre, post in ((before.snapshot(), after), (before, before), (after, after)):
            with self.assertRaises(ValueError):
                self.intent.observe(b'\x91\0', pre, post, 7, 5, gold_before=5000, gold_after=5000)

    def test_payload_and_public_are_frozen(self):
        self.assertEqual(self.intent.payload.hex(), 'a0036400015050')
        baseline = self.intent.public()
        self.service['npc'] = 4
        self.profile['result_resource'] = 301
        self.intent.public()['profile'].clear()
        self.intent.evidence().clear()
        self.assertEqual(self.intent.public(), baseline)
        self.assertEqual(self.intent.payload.hex(), 'a0036400015050')

    def test_complete_preimages_and_service_binding(self):
        for field in ('expected_main', 'expected_sub'):
            value = copy.deepcopy(self.life.snapshot()['records']['1:0' if field == 'expected_main' else '1:1'])
            value['projection']['view']['hp'] += 1
            with self.assertRaises(ValueError): self.prepare(**{field: value})
        for field, value in (('npc', 4), ('tax_ratio_raw', 99), ('revision', 3), ('request_id', 'x'),
                              ('mode', 0), ('resource', 16), ('service', 'pet_revive')):
            with self.assertRaises(ValueError):
                self.prepare(expected_service={**self.service, field: value})

    def test_source_eligibility_and_profile_ranges(self):
        for body in (pet(0, dead=True), pet(0, sex=1), pet(0, level=9), pet(0, equipment=4)):
            self.setUp()
            self.life.apply(body, 7, 5)
            self.sequence = 5
            with self.assertRaises(ValueError): self.prepare()
        self.setUp()
        for key in self.profile:
            maximum = 255 if key in ('min_loss', 'loss_span') else 65535
            for value in (True, 0, -1, maximum+1, '1', 1.0, None):
                with self.assertRaises(ValueError): self.prepare(profile={**self.profile, key: value})
        with self.assertRaises(ValueError): self.prepare(profile={**self.profile, 'verified': True})
        with self.assertRaises(ValueError): self.prepare(profile={})

    def test_strict_request_integer_and_observation_types(self):
        for field, maximum in (('main_slot', 19), ('sub_slot', 19), ('fee', 0xffffffff),
                               ('gold', 0xffffffff), ('sequence', 2**53-1)):
            for value in (True, -1, maximum+1, '1', 1.0, None):
                with self.assertRaises(ValueError): self.prepare(**{field: value})
        for value in ('', 'a/b', 'a b', '中', 'a\n', 'a'*81, None):
            with self.assertRaises(ValueError): self.prepare(request_id=value)
        for values in (dict(fee=5001), dict(sequence=3), dict(main_slot=1), dict(lifecycle={})):
            with self.assertRaises(ValueError): self.prepare(**values)
        args = dict(epoch=7, sequence=5, gold_before=5000, gold_after=5000)
        for field in args:
            with self.assertRaises(ValueError):
                self.intent.observe(be(5000), self.life, self.life, **{**args, field: True})

    def test_wire_codecs_and_dedicated_short_reply(self):
        self.assertEqual(synthesis_execute_request(63, 255, 19, 18), bytes.fromhex('a03fff13125050'))
        for args in ((64, 0, 0, 1), (0, 256, 0, 1), (0, 0, 0, 0), (0, 0, 20, 1), (True, 0, 0, 1)):
            with self.assertRaises(ValueError): synthesis_execute_request(*args)
        self.assertEqual(parse_synthesis_execution_result(a3(65535, 255, 255, 65535)),
            dict(outcome='success', result_resource=65535, slot=255, skill=255, skill_experience=65535))
        self.assertEqual(parse_synthesis_execution_result(b'\xa3\0\0'), dict(outcome='tax_rejected'))
        for body in (b'', b'\xa3\1\0', a3()+b'\0', a3()[:-1], b'\xc2'+a3()[1:], [0xa3]):
            with self.assertRaises(ValueError): parse_synthesis_execution_result(body)


if __name__ == '__main__':
    unittest.main()
