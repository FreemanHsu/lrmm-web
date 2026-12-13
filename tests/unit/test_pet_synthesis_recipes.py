import _paths
import hashlib
import json
import unittest
import pet_synthesis_recipes as recipes
from pet_synthesis_recipes import synthesis_profile, CONFIG_REPORT_SHA256


class SynthesisRecipeTests(unittest.TestCase):
    def test_each_enabled_pair_matches_complete_actual_numeric_selection(self):
        raw = (_paths.ROOT / 'docs/evidence/t655-synthesis-partners-01.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), CONFIG_REPORT_SHA256)
        report = json.loads(raw)
        self.assertEqual(report['mode_counts'], [{'type': 2, 'count': 720}])
        self.assertEqual(len(report['recipes']), 9)
        species = {row['resource']: row for row in report['related_monsters']}
        self.assertTrue(all(row['forbid'] == 0 for row in species.values()))
        pairs = set()
        for row in report['recipes']:
            self.assertEqual((row['type'], row['main_mixnum'], row['sub_mixnum']), (2, 0, 0))
            pair = row['main'], row['sub'];self.assertNotIn(pair, pairs);pairs.add(pair)
            result = synthesis_profile({'resource': pair[0]}, {'resource': pair[1]}, {})
            self.assertEqual(result['result_resource'], row['result'])
            self.assertEqual(result['profile_id'], f"t655-type2-{pair[0]}-{pair[1]}-{row['result']}-v1")
            self.assertEqual(result['main_base_level'], species[pair[0]]['baselevel'])
            self.assertEqual(result['sub_base_level'], species[pair[1]]['baselevel'])
            self.assertIsNone(synthesis_profile({'resource': pair[1]}, {'resource': pair[0]}, {}))
        self.assertEqual(set(recipes._PAIRS), pairs)
        self.assertIsNone(synthesis_profile({'resource': 208}, {'resource': 208}, {}))
        self.assertIsNone(synthesis_profile({'resource': 208}, {'resource': 197}, {}))

    def test_route_report_replays_the_exact_bounded_selection_and_profiles(self):
        evidence = _paths.ROOT / 'docs/evidence'
        prior = (evidence / 't655-synthesis-partners-01.json').read_bytes()
        self.assertEqual(hashlib.sha256(prior).hexdigest(), CONFIG_REPORT_SHA256)
        old = json.loads(prior)
        raw = (evidence / 't1802-world/recipe-proof.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), recipes.ROUTE_REPORT_SHA256)
        proof = json.loads(raw)
        self.assertEqual(proof['reference'], CONFIG_REPORT_SHA256)
        self.assertEqual(proof['source'], 'S_Data.s_mix + S_Data.s_monster')
        self.assertIs(proof['read_only'], True)
        self.assertIs(proof['console_logout'], True)
        self.assertEqual(proof['checks'], ['tables', 'columns', 'mode_counts', 'directional_pairs', 'species', 'tables_after'])
        pairs = recipes._ROUTE_PAIRS
        self.assertEqual(len(pairs), 12)
        self.assertTrue(set(pairs).isdisjoint(recipes._PAIRS))
        ids = sorted({n for pair in pairs for n in pair} | set(pairs.values()))
        self.assertEqual(len(ids), 23)

        # Build text for digest comparison only, without a SQL client or execution.
        tables, columns, modes, mix, monsters, after = old['queries']
        selection = ','.join(f'({a},{b})' for a, b in pairs)
        directions = (mix.split(' AS m WHERE ')[0] + ' AS m WHERE (m.`main`,m.`sub`) IN ('
                      + selection + ') ORDER BY 1,2,3,4,5,6 LIMIT 13;')
        species = (monsters.split(' AS s WHERE ')[0] + ' AS s WHERE s.`resource` IN ('
                   + ','.join(map(str, ids)) + ') ORDER BY 1 LIMIT 24;')
        queries = [s.replace('ELSE NULL END', 'ELSE -1 END')
                   for s in (tables, columns, modes, directions, species, after)]
        self.assertEqual([hashlib.sha256(s.encode()).hexdigest() for s in queries], proof['query_sha256'])

        rows, meta = proof['rows'], old['step_observations']
        self.assertEqual(len(rows), 50)
        self.assertTrue(all(type(n) is int and 0 <= n <= 0xffffffff for row in rows for n in row))
        self.assertEqual(rows[:13], meta['tables']['rows'] + meta['columns']['rows'] + [[2, 720]])
        self.assertEqual(rows[-2:], rows[:2])
        self.assertEqual(rows[13:25], sorted([2, a, 0, b, 0, r] for (a, b), r in pairs.items()))
        self.assertEqual([row[0] for row in rows[25:-2]], ids)
        for resource, race, base, forbid in rows[25:-2]:
            self.assertIn(race, range(8))
            self.assertIn(base, range(1, 201))
            self.assertEqual((recipes._BASE_LEVELS[resource], forbid), (base, 0))
        for _, main, _, sub, _, result in rows[13:25]:
            expected = dict(profile_id=f't1802-type2-{main}-{sub}-{result}-v1', result_resource=result,
                            main_base_level=recipes._BASE_LEVELS[main], sub_base_level=recipes._BASE_LEVELS[sub])
            for query in ({}, {'result_resource': 999, 'main_base_level': 999}):
                self.assertEqual(synthesis_profile({'resource': main}, {'resource': sub}, query), expected)
            self.assertIsNone(synthesis_profile({'resource': sub}, {'resource': main}, {}))

    def test_unverified_and_reverse_directions_gain_no_authority_from_c2(self):
        # A C2 can describe a probability and loss range. It cannot authenticate
        # a result species, forbid bits or levels for an unreviewed recipe.
        query = dict(effective_rate=100, skill_level=1, base_rate=100, min_loss=1, loss_span=1)
        for main, sub in ((254, 215), (208, 254), (215, 216), (287, 299), (194, 257)):
            for left, right in ((main, sub), (sub, main)):
                with self.subTest(main=left, sub=right):
                    self.assertIsNone(synthesis_profile({'resource': left}, {'resource': right}, query))
                    forged = dict(query, result_resource=29, main_base_level=1, sub_base_level=1)
                    self.assertIsNone(synthesis_profile({'resource': left}, {'resource': right}, forged))

    def test_phase8_directional_recipes_match_deployment_and_static_tables(self):
        import csv
        evidence = _paths.ROOT / 'docs/evidence'
        base = (evidence / 't655-synthesis-partners-01.json').read_bytes()
        self.assertEqual(hashlib.sha256(base).hexdigest(), CONFIG_REPORT_SHA256)
        old = json.loads(base)
        raw = (evidence / 'client-phase-8/recipes.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), recipes.PHASE8_REPORT_SHA256)
        proof = json.loads(raw)
        self.assertEqual(proof['reference'], CONFIG_REPORT_SHA256)
        self.assertIs(proof['read_only'], True)
        self.assertIs(proof['console_logout'], True)
        pairs = recipes._PHASE8_PAIRS
        self.assertEqual(len(pairs), 14)
        self.assertTrue(set(pairs).isdisjoint(recipes._PAIRS | recipes._ROUTE_PAIRS))
        ids = sorted({i for pair in pairs for i in pair} | set(pairs.values()))
        self.assertEqual(len(ids), 20)
        # Reconstruct hashes only, never open a database or console.
        tables, columns, modes, mix, monsters, after = old['queries']
        selection = ','.join(f'({a},{b})' for a, b in pairs)
        directions = (mix.split(' AS m WHERE ')[0] + ' AS m WHERE (m.`main`,m.`sub`) IN ('
                      + selection + ') ORDER BY 1,2,3,4,5,6 LIMIT 15;')
        species = (monsters.split(' AS s WHERE ')[0] + ' AS s WHERE s.`resource` IN ('
                   + ','.join(map(str, ids)) + ') ORDER BY 1 LIMIT 21;')
        queries = [s.replace('ELSE NULL END', 'ELSE -1 END')
                   for s in (tables, columns, modes, directions, species, after)]
        self.assertEqual([hashlib.sha256(s.encode()).hexdigest() for s in queries], proof['query_sha256'])
        static = _paths.ROOT / 'research/s0/c'
        with (static / 'mix.csv').open(encoding='utf8') as f:
            steps = sorted([int(r[k]) for k in ('mode','mainnum','maingrade','subnum','subgrade','result')]
                           for r in csv.DictReader(f) if (int(r['mainnum']), int(r['subnum'])) in pairs)
        with (static / 'monster.csv').open(encoding='utf8') as f:
            species = sorted([int(r[k]) for k in ('type','race','start_base_level','mix_restrict')]
                             for r in csv.DictReader(f) if int(r['type']) in ids)
        self.assertEqual(steps, sorted([2, a, 0, b, 0, r] for (a, b), r in pairs.items()))
        self.assertEqual([r[0] for r in species], ids)
        meta = old['step_observations']
        self.assertEqual(proof['rows'], meta['tables']['rows'] + meta['columns']['rows'] +
                         [[2, 720]] + steps + species + meta['tables']['rows'])
        for resource, race, base, forbid in species:
            self.assertIn(race, range(8))
            self.assertEqual((recipes._BASE_LEVELS[resource], forbid), (base, 0))
        for (a, b), result in pairs.items():
            main, sub = {'resource': a}, {'resource': b}
            self.assertEqual(synthesis_profile(main, sub, {'result_resource': 999}),
                             dict(profile_id=f'phase8-type2-{a}-{b}-{result}-v1',
                                  result_resource=result, main_base_level=recipes._BASE_LEVELS[a],
                                  sub_base_level=recipes._BASE_LEVELS[b]))
            self.assertIsNone(synthesis_profile(sub, main, {}))

    def test_unknown_and_coerced_values_do_not_enable_a_recipe(self):
        for value in (True, False, '208', 208.0, None, [], -1, 65536):
            self.assertIsNone(synthesis_profile({'resource': value}, {'resource': 21}, {}))
        self.assertIsNone(synthesis_profile({'resource': 208}, None, {}))
        self.assertIsNone(synthesis_profile({'resource': 208}, {'resource': 21}, None))
        first = synthesis_profile({'resource': 208}, {'resource': 21}, {})
        first['result_resource'] = 0
        self.assertEqual(synthesis_profile({'resource': 208}, {'resource': 21}, {})['result_resource'], 269)


if __name__ == '__main__': unittest.main()
