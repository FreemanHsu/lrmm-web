"""Offline counterexamples. Requires neither test credentials nor generated Web assets."""
import unittest

from tests.e2e.core_story import ledger, rules


class CoreStory(unittest.TestCase):
    def test_source_and_safe_gates(self):
        self.assertEqual(len(rules.GATES), 21)
        self.assertEqual(rules.gate('025', '015')['cell'], [164, 205])
        for a, b in rules.GATES:
            self.assertEqual(rules.gate(a, b)['map'], b)
        self.assertNotIn(('006', '002'), rules.GATES)
        self.assertNotIn(('063', '015'), rules.GATES)
        self.assertEqual(sum(s[1] for s in rules.FIELDS.values()), 102)

    def test_all_ordinary_route_bounds(self):
        self.assertEqual(rules.level(8000), 12)
        self.assertEqual(rules.gain(101, 12), 80)
        self.assertEqual(rules.gain(61, 13), 17)
        self.assertEqual(rules.gain(497, 19), 33)
        for hides in (10, 50):
            for bat in (1, 25):
                xp = 9200 + 80*hides + 17*bat
                self.assertLess(rules.level(xp), 15)
                n = 0
                while xp < rules.TARGET:
                    xp += rules.gain(29, rules.level(xp))
                    n += 1
                self.assertTrue(218 <= n <= 236)
                self.assertEqual(rules.level(xp), 19)
                self.assertEqual(rules.level(xp+8000), 20)
                self.assertEqual(rules.level(xp+8000+8100+5*33), 20)

    def test_personal_limits(self):
        rules.ensure_limit(61, 25, 0, True)
        rules.ensure_limit(101, 50, 45, True)
        rules.ensure_limit(497, 5, 0, True)
        for args in [(61, 25, 0, False), (101, 10, 4, True), (497, 5, 0, False), (497, 6, 0, True)]:
            with self.assertRaises(AssertionError):
                rules.ensure_limit(*args)

    def test_wait_for_a_new_live_instance_at_the_sample_camp(self):
        camp = dict(action='story camp', cid='1', zone='015', layer=103, kind=497, n=1,
                    enemy='a', anchor=[164, 180], cell=[164, 180], roam=[169, 188],
                    wait_ms=0, hp=1, version=90, t=14)
        fight = dict(action='story hunt', kind=497, zone='015', cid='1', n=1,
                     kill='a', seconds=15, t=29, order=91, version=94)
        again = dict(camp, enemy='b', version=94, n=2, wait_ms=75000, t=105)
        next_fight = dict(fight, n=2, kill='b', seconds=95, t=125, order=97, version=102)
        ledger.sample_visits([camp, fight, again, next_fight])
        for bad in [dict(roam=[173, 180]), dict(enemy='a'), dict(layer=102), dict(wait_ms=95002),
                    dict(hp=0), dict(version=93), dict(cid='2'), dict(cell=[164, 181])]:
            with self.assertRaises(AssertionError):
                ledger.sample_visits([camp, fight, dict(again, **bad), next_fight])
        with self.assertRaises(AssertionError):
            ledger.sample_visits([camp, fight, again, next_fight, next_fight])

    def test_one_shared_state_and_only_five_outcomes(self):
        state = ({}, {}, {})
        for q, mode in rules.STEPS:
            state = rules.advance(*state, q, mode)
            with self.assertRaises(AssertionError):
                rules.advance(*state, q, mode)
        self.assertEqual(state[0], {str(k): 2 for k in rules.AWARDS})
        self.assertEqual(len(state[1]), 12)
        self.assertEqual(len(state[2]), 6)
        self.assertEqual({224, 241, 212, 210, 251}, rules.awarded(109, 'finish'))
        with self.assertRaises(AssertionError):
            rules.advance({}, {}, {}, 144, 'start')

    def test_individual_cannot_be_substituted_or_reused(self):
        v = dict(id='blue', kind=29, slot=1, place='pocket', origin='核心', bound=True,
                 petrified=True, gear={})
        ledger.core(v, 'blue', 29, 1)
        for change in [dict(id='other'), dict(slot=0), dict(petrified=False), dict(bound=False),
                       dict(origin='合成'), dict(protected=True), dict(gear={'id': 'belt'})]:
            with self.assertRaises(AssertionError):
                ledger.core(dict(v, **change), 'blue', 29, 1)

    def test_a_dropped_dragon_can_never_be_picked(self):
        row, share = dict(id='1'), dict(settled_at=1000)
        drop = dict(kind=100029, drop_id='ground', kill_id='enemy', owner_id=1, qty=1, x=220, y=84,
                    zone='002', expires=121000, protected_until=121000, picked=None)
        ground = dict(owner='1', kind=100029, qty=1, cell=[220, 84], protected=121000, expires=121000)
        fight = dict(kind=29, zone='002', kill='enemy', ground={'ground': ground})
        ledger.audit_drop(row, share, drop, fight, None)
        for bad in [dict(picked={'picked_by': 1}), dict(kind=100061),
                    dict(protected_until=31000), dict(zone='015'), dict(owner_id=2)]:
            with self.assertRaises(AssertionError):
                ledger.audit_drop(row, share, dict(drop, **bad), fight, None)

    def test_other_wild_cores_are_ground_only_even_alongside_materials(self):
        for kind in (101, 497):
            zone, material = rules.FIELDS[kind][0], rules.GOODS[kind]
            k = 100000 + kind
            drop = dict(kind=k, drop_id='core', kill_id='foe', owner_id=1, qty=1, x=164, y=180,
                        zone=zone, expires=121000, protected_until=121000, picked=None)
            core = dict(owner='1', kind=k, qty=1, cell=[164, 180], protected=121000, expires=121000)
            fight = dict(kind=kind, zone=zone, kill='foe', ground={'core': core, 'item': dict(core, kind=material)})
            row, share = dict(id='1'), dict(settled_at=1000)
            ledger.audit_drop(row, share, drop, fight, None)
            tampered = dict(fight, ground=dict(fight['ground'], core=dict(core, kind=100061)))
            with self.assertRaises(AssertionError):
                ledger.audit_drop(row, share, dict(drop, kind=100061), tampered, None)
            for sample, claim in [(dict(drop, picked=True), None), (drop, {'kind': k}),
                                  (dict(drop, protected_until=31000), None)]:
                with self.subTest(kind=kind, drop=sample, claim=claim):
                    with self.assertRaises(AssertionError):
                        ledger.audit_drop(row, share, sample, fight, claim)

    def test_core_pity_is_per_species_and_resets_on_spawn_not_pickup(self):
        for kind, limit in [(29, 25), (61, 25), (101, 25), (497, 30)]:
            misses = {}
            other = 497 if kind != 497 else 101
            ledger.track_core(misses, other, set())
            for _ in range(limit-1):
                ledger.track_core(misses, kind, set())
            self.assertEqual(misses, {str(kind): limit-1, str(other): 1})
            with self.assertRaises(AssertionError):
                ledger.track_core(misses, kind, set())
            ledger.track_core(misses, kind, {100000 + kind})
            self.assertEqual(misses, {str(other): 1})

    def test_delivery_must_consume_the_only_sample_and_issue_one_bound_dragon(self):
        sample = dict(id='sample', kind=4436, qty=1, place='bag', bound=True)
        dragon = dict(id='dragon', kind=29, origin='核心', place='pocket', slot=1,
                      bound=True, petrified=True, gear={})
        out = dict(version=10, item_id='sample', prior=sample, current_state=None)
        incoming = dict(version=10, pet_id='dragon', prior=None, current_state=dragon)
        row = dict(items=[out], pets=[incoming])
        e = dict(number=144, mode='finish', version=10, spent=None, item='sample',
                 received='dragon', kind=29, slot=1)
        ledger.goods(row, e)
        for bad in [dict(items=[]), dict(items=[out, out]), dict(pets=[]), dict(pets=[incoming, incoming]),
                    dict(items=[dict(out, prior=dict(sample, kind=4418))]),
                    dict(pets=[dict(incoming, current_state=dict(dragon, bound=False))])]:
            with self.assertRaises(AssertionError):
                ledger.goods(dict(row, **bad), e)

    def test_lottery_must_not_recycle_the_input_id(self):
        spent = dict(id='dragon', kind=29, place='pocket', slot=1, origin='核心',
                     bound=True, petrified=True, gear={})
        out = dict(version=14, pet_id='dragon', prior=spent, current_state=None)
        for kind in rules.RANDOM:
            v = dict(spent, id='award', kind=kind)
            incoming = dict(version=14, pet_id='award', prior=None, current_state=v)
            e = dict(number=109, mode='finish', version=14, spent='dragon', label='story-confirm',
                     item=None, received='award', kind=kind, slot=1)
            ledger.goods(dict(items=[], pets=[out, incoming]), e)
            recycled = dict(incoming, pet_id='dragon', current_state=dict(v, id='dragon'))
            with self.assertRaises(AssertionError):
                ledger.goods(dict(items=[], pets=[out, recycled]), dict(e, received='dragon'))


if __name__ == '__main__':
    unittest.main()
