"""T890 pure driver checks. No browser, network, configuration or credentials."""
import _paths
from copy import deepcopy
from pathlib import Path
import struct
import sys
import unittest
import io
from contextlib import redirect_stderr
from unittest.mock import patch
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'browser'))
import test_equipment_enchant_live as d


def player():
    return dict(name='1707120702', type=0, level=15, entity_id=7, gold=123456,
                stats=[15, 3, 4, 5, 6, 7, 8, 9, 10, 11, 59, 15, 59, 15],
                hp=59, max_hp=59, free_points=12, budget=0, appearance=4, status=0)


def row(body, epoch=9):
    return dict(epoch=epoch, data=body.hex())


def encoded(item):
    return struct.pack('<HHBBIBB', *(item[k] for k in ('item', 'count', *d.FIELDS)))


def packets(kind='equip', pocket_slot=22):
    item = dict(d.ordinary(pocket_slot if kind == 'equip' else 6, 5910), option=1, option_level=1)
    stats = player()['stats']; stats[5] += 1; stats[7] += 3; stats[8] += 6
    inv = bytes((0x85, pocket_slot, 0)) if kind == 'equip' else bytes((0x85, pocket_slot, 1)) + encoded(item)
    bc = b'\xbc\x03' + struct.pack('<14HHB', *stats, 12, 0)
    equip = b'\x8a\x07\x00\x06' + encoded(item) + b'\x09\x00' if kind == 'equip' else b'\x8b\x07\x00\x04\x00\x06\x00'
    return item, [row(b) for b in (inv, bc, equip)]


def protected():
    p = player(); del p['budget']; del p['entity_id']
    return dict(player=p, inventory=dict(pocket={'22': dict(d.ordinary(22, 5910), option=1, option_level=1),
                '7': dict(d.ordinary(7, 88), count=3, duration=900)}, equipment={}),
                pets={'1:0': dict(record91='full record', stats=[1] * 14, equipment_items=[0, 0, 0])},
                skills=[dict(skill=1, level=1)], quests=[1], skill_points=2, initial_44={'opaque': 8},
                synthesis_techniques=[1])


class EnchantedEquipmentDriverTests(unittest.TestCase):
    def test_cli_mode_exclusivity_and_execute_opt_in_stop_before_any_io(self):
        for mode in ('--material311', '--material319'):
            with patch.object(sys, 'argv', ['driver', '--wear5910', mode]), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as stopped: d.main()
                self.assertEqual(stopped.exception.code, 2)
        with patch.object(sys, 'argv', ['driver', '--wear5910']):
            with self.assertRaisesRegex(AssertionError, 'Explicit root-owned'): d.main()

    def test_fresh_selection_ignores_historical_slots_and_balance(self):
        pocket = {'22': d.ordinary(22, 5910), '4': d.ordinary(4, 311), '12': d.ordinary(12, 201)}
        target, material = d.wear_choose(pocket)
        self.assertEqual((target['slot'], material['slot']), (22, 4))
        target['item'] = 1
        self.assertEqual(pocket['22']['item'], 5910)
        # Former special slot12 is legal for this fresh5910 mode.
        self.assertTrue(object.__new__(d.WearFlow).target_slot_allowed(12))
        self.assertFalse(object.__new__(d.RandomFlow).target_slot_allowed(12))
        self.assertFalse(object.__new__(d.OptionFlow).target_slot_allowed(13))

    def test_already_enchanted_never_requires_or_consumes_material(self):
        target = dict(d.ordinary(1, 5910), option=1, option_level=1)
        for pocket in ({'1': target}, {'1': target, '7': dict(d.ordinary(7, 311), count=99)}):
            self.assertEqual(d.wear_choose(pocket), (target, None))

    def test_ambiguous_or_nonordinary_inputs_stop_without_substitution(self):
        pocket = {'22': d.ordinary(22, 5910), '4': d.ordinary(4, 311)}
        mutations = [lambda q: q.pop('4'), lambda q: q.update({'3': d.ordinary(3, 5910)}),
                     lambda q: q.update({'8': d.ordinary(8, 311)}),
                     lambda q: q['22'].update(option=1), lambda q: q['22'].update(option_level=2),
                     lambda q: q['4'].update(count=2), lambda q: q['22'].update(duration=1),
                     lambda q: q['4'].update(synergy=1), lambda q: q['22'].update(slot=23),
                     lambda q: q['4'].update(count=True), lambda q: q['22'].update(extra=1)]
        for mutate in mutations:
            q = deepcopy(pocket); mutate(q)
            with self.subTest(q=q), self.assertRaises(AssertionError): d.wear_choose(q)

    def test_rank0_retained_failure_never_turns_into_destruction_or_more_trials(self):
        flow = object.__new__(d.WearFlow); target = d.ordinary(0, 5910)
        self.assertEqual(flow.postimage(target, 1), dict(target, option=1, option_level=1))
        self.assertEqual(flow.postimage(target, 2), target)
        for branch in (0, 3, 4, True, None, '1'):
            with self.assertRaises(AssertionError): flow.postimage(target, branch)

    def test_rank0_preview_uses_real_retained_failure_copy_not_201_destruction(self):
        flow = object.__new__(d.WearFlow)
        retained = '原规则随机成功或失败；失败时装备保持原样，材料仍消耗。'
        destructive = '原规则随机成功或失败；失败时可能保留或永久销毁这件装备，无论结果均消耗材料。'
        flow.check_random_preview(retained)
        object.__new__(d.RandomFlow).check_random_preview(destructive)
        for bad in (destructive, retained.replace('材料仍消耗', ''), retained.replace('失败时装备保持原样', '')):
            with self.assertRaises(AssertionError): flow.check_random_preview(bad)

    def test_rank0_actual_receipts_require_material_and_unchanged_target85(self):
        from equipment_enchant import EquipmentEnchant
        target, material = d.ordinary(22, 5910), d.ordinary(4, 311)
        op = EquipmentEnchant('t890-offline-retained', 4, material, 22, target)
        pocket = {'22': target}
        self.assertIsNone(op.observe(pocket, slot=4))
        self.assertIsNone(op.observe_result(pocket, dict(result=2, target_slot=None)))
        self.assertEqual(op.observe(pocket, slot=22), 'confirmed')
        self.assertEqual(op.public()['expected_after'], dict(material=None, target=target))
        rows = [row(b'\x85\x04\x00'), row(b'\xc4\x02\x00'), row(b'\x85\x16\x01' + encoded(target))]
        self.assertTrue(all(d.raw_proofs(rows, slots={4: None, 22: target}, target=22, branch=2).values()))
        self.assertFalse(d.raw_proofs(rows[:2], slots={22: target})['slot85_22'])

    def test_run_dispatches_success_skip_and_failure_as_three_bounded_paths(self):
        for branch in (None, 1, 2):
            target = d.ordinary(22, 5910)
            pocket = {'22': target, '4': d.ordinary(4, 311)}
            if branch is None: pocket['22'] = dict(target, option=1, option_level=1)
            state = dict(epoch=9, packet_counts={'zone:send:100': 1, 'zone:send:105': 1},
                         equipment_capabilities={'items': {'5910': d.WEAR_CAPABILITY}},
                         world={'inventory': {'pocket': pocket, 'equipment': {}}})
            report = dict(requests=[], errors=[])
            def append(path): report['requests'].append(dict(path=path))
            page = SimpleNamespace(goto=lambda *a, **kw: None, wait_for_function=lambda *a: None)
            session = SimpleNamespace(page=page, report=report, source={}, extra_sources=(),
                select_owned_character=lambda *a: [append(p) for p in ('/api/login', '/api/characters/select')],
                wait=lambda *a: state, snapshot=lambda *a: None, save=lambda: None,
                close=lambda: append('/api/logout'))
            flow = d.WearFlow(session, None)
            flow.check = lambda s: s
            flow.snap = lambda *a: None
            def enchant(*args): append('/api/inventory/enchant'); return None, branch
            flow.enchant_random = enchant
            flow.equipment = lambda kind: append('/api/equipment/' + kind)
            flow.recover = lambda: [append(p) for p in ('/api/resync', '/api/logout', '/api/login', '/api/characters/select')]
            with patch.object(d, 'assets', return_value=protected()), patch.object(d, 'source_hashes', return_value={}):
                flow.run()
            self.assertEqual(report['enchant_branch'], branch)
            self.assertEqual(report['wear_completed'], branch != 2)
            self.assertEqual(report['action_budget'].get('/api/inventory/enchant', 0), int(branch is not None))
            self.assertEqual(report['action_budget'].get('/api/equipment/equip', 0), int(branch != 2))
            self.assertFalse(report['fully_accepted'])

    def test_raw_success_keeps_actual_14_stats_and_exact_full_record(self):
        item, rows = packets()
        proof = d.wear_raw(rows, 9, 'equip', 7, item, 22, player())
        self.assertEqual(len(proof['ownerBC'][0]['stats']), 14)
        self.assertEqual([r['index'] for r in proof['all14_differences']], [5, 7, 8])
        self.assertEqual(proof['player_after_raw']['appearance'], 9)
        self.assertEqual(proof['equipment'][0]['parsed']['item'], dict(item, slot=6))
        self.assertTrue(proof['root_stat_review_required'])
        self.assertEqual(rows, packets()[1])

    def test_missing_stale_malformed_ordered_or_wrong_identity_proofs_fail(self):
        item, rows = packets()
        bads = [rows[:2], rows[1:], rows[::2], rows[::-1],
                [dict(r, epoch=8) for r in rows],
                [rows[0], dict(rows[1], data=rows[1]['data'][:-2]), rows[2]],
                [rows[0], rows[1], dict(rows[2], data=rows[2]['data'].replace('8a0700', '8a0800'))],
                rows + [rows[0]], rows + [row(b'\x68')], rows + [row(b'\x8f')],
                [rows[0], rows[1], row(b'\x86')]]
        for bad in bads:
            with self.subTest(bad=bad), self.assertRaises((AssertionError, ValueError)):
                d.wear_raw(bad, 9, 'equip', 7, item, 22, player())

    def test_unequip_first_empty_and_reason_zero_preserve_all_eight_fields(self):
        item, rows = packets('unequip', 0)
        proof = d.wear_raw(rows, 9, 'unequip', 7, item, 0, player())
        self.assertEqual(proof['equipment'][0]['parsed']['reason'], 0)
        for bad in ([dict(rows[0], data=rows[0]['data'].replace('850001', '850101')), *rows[1:]],
                    [*rows[:2], dict(rows[2], data=rows[2]['data'][:-2] + '02')],
                    [dict(rows[0], data=(b'\x85\x00\x01' + encoded(dict(item, option=0))).hex()), *rows[1:]]):
            with self.assertRaises(AssertionError): d.wear_raw(bad, 9, 'unequip', 7, item, 0, player())

    def test_bc_allows_real_equipment_attribute_changes_but_free_points_are_protected(self):
        item, rows = packets()
        for offset in (30,):
            b = bytearray.fromhex(rows[1]['data']); b[offset] += 1
            with self.assertRaises(AssertionError):
                d.wear_raw([rows[0], row(b), rows[2]], 9, 'equip', 7, item, 22, player())
        # Actual5910 modifies accuracy3 by6, option5 by1 and derived maxHP.
        p = player(); p['stats'] = [0,17,5,15,5,3,3,1,5,0,59,15,59,15]
        expected = [0,17,5,21,5,4,3,1,5,0,59,15,66,15]
        bc = b'\xbc\x03' + struct.pack('<14HHB', *expected, 12, 0)
        proof = d.wear_raw([rows[0], row(bc), rows[2]], 9, 'equip', 7, item, 22, p)
        self.assertEqual(proof['player_after_raw']['stats'], expected)
        self.assertEqual([r['index'] for r in proof['all14_differences']], [3,5,12])
        # Same-value BC is still a valid server receipt, not locally forced +1.
        bc = b'\xbc\x03' + struct.pack('<14HHB', *player()['stats'], 12, 0)
        proof = d.wear_raw([rows[0], row(bc), rows[2]], 9, 'equip', 7, item, 22, player())
        self.assertEqual(proof['all14_differences'], [])

    def test_finish_worn_budget_never_replays_enchant_or_equip(self):
        flow = d.FinishWornFlow(SimpleNamespace(page=None), None)
        for opcode in (195,136):
            with self.assertRaises(AssertionError): flow.claim(opcode)
        flow.claim(137)
        with self.assertRaises(AssertionError): flow.claim(137)

    def test_whole_asset_comparison_rejects_unrelated_economic_and_pet_changes(self):
        before = protected()
        mutations = [lambda q: q['player'].update(gold=1), lambda q: q['player']['stats'].__setitem__(5, 99),
                     lambda q: q['inventory']['pocket']['7'].update(count=2),
                     lambda q: q['inventory']['pocket']['22'].update(synergy=2),
                     lambda q: q['pets']['1:0'].update(record91='changed'),
                     lambda q: q['pets']['1:0']['stats'].__setitem__(10, 4),
                     lambda q: q['initial_44'].update(opaque=9), lambda q: q['skills'].clear(),
                     lambda q: q['quests'].clear(), lambda q: q['synthesis_techniques'].clear()]
        for mutate in mutations:
            q = deepcopy(before); mutate(q)
            with self.subTest(q=q), self.assertRaises(AssertionError): d.wear_assets(before, q, 10)

    def test_only_bounded_natural_owner_vitals_and_nonexpiring_timers_allowed(self):
        before = protected(); before['player']['hp'] = before['player']['stats'][10] = 50
        before['player']['stats'][11] = 10
        after = deepcopy(before); after['player']['hp'] = after['player']['stats'][10] = 52
        after['player']['stats'][11] = 11; after['inventory']['pocket']['7']['duration'] = 895
        d.wear_assets(before, after, 5)
        self.assertEqual(after['player']['hp'], 52)
        for mutate in (lambda q: q['player']['stats'].__setitem__(11, 9),
                       lambda q: q['inventory']['pocket']['7'].update(duration=800),
                       lambda q: q['inventory']['pocket']['7'].update(duration=0),
                       lambda q: q['inventory']['pocket']['7'].update(duration=901),
                       lambda q: q['inventory']['pocket']['22'].update(duration=1)):
            q = deepcopy(after); mutate(q)
            with self.assertRaises(AssertionError): d.wear_assets(before, q, 5)

    def test_exact_opcode_count_and_pre_dispatch_budget_reserve(self):
        before = dict(epoch=9, packet_counts={'zone:send:100': 1, 'zone:send:105': 1})
        after = deepcopy(before); after['packet_counts']['zone:send:136'] = 1
        d.one_command(before, after, 136)
        for changed in (dict(after, epoch=10), dict(after, packet_counts=dict(after['packet_counts'], **{'zone:send:137': 1}))):
            with self.assertRaises(AssertionError): d.one_command(before, changed, 136)
        flow = d.WearFlow(SimpleNamespace(page=None), None)
        for opcode in (195, 136, 137):
            flow.claim(opcode)
            with self.assertRaises(AssertionError): flow.claim(opcode)
        with self.assertRaises(AssertionError): flow.claim(157)
        flow.deadline = 0
        with self.assertRaises(AssertionError): flow.claim(195)

    def test_top_level_equipment_receipt_used_in_shared_result(self):
        op = dict(request_id='fresh', status='confirmed')
        before = dict(epoch=9, packet_counts={})
        after = dict(epoch=9, packet_counts={'zone:send:136': 1}, equipment_operation=op, world={})
        x = SimpleNamespace(report={'requests': [dict(body={'request_id': 'fresh'})]},
                            snapshot=lambda *args: None, save=lambda: None, shot=lambda *args: None)
        flow = object.__new__(d.WearFlow); flow.x = x
        def wait(predicate):
            self.assertTrue(predicate(after)); return after
        flow.wait = wait
        self.assertEqual(flow.result('equipment_operation', before, 136, 'equip_result'), (after, op))


if __name__ == '__main__': unittest.main()
