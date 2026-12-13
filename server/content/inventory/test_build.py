"""The runtime does not need the historical checkout or any Web cache."""
import csv
import io
import json
import unittest

import build


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = build.generate()
        cls.index = json.loads(cls.files['index.json'])

    def rows(self, name):
        return list(csv.DictReader(io.StringIO(self.files[name+'.tsv'].decode()), delimiter='\t'))

    def test_clean_rebuild(self):
        for name, data in self.files.items():
            self.assertEqual((build.HERE/name).read_bytes(), data, name)
        totals = json.loads(self.files['summary.json'])
        for key, expected in dict(maps=(201,37), extra_maps=(27,0), gates=(140,88),
                                  monsters=(1418,14), items=(4608,20), mix=(720,2),
                                  quests=(241,7), skills=(31,0), skill_levels=(140,0),
                                  remake_skills=(8,8), npc=(1052,10)).items():
            self.assertEqual((totals[key]['rows'], totals[key]['playable']), expected, key)
        for key in totals:
            for row in self.rows(key):
                self.assertLessEqual(row['playable'],row['reachable'])
                if row['playable']=='0':
                    self.assertNotIn(row['reason'], ('','-'), row['source'])

    def test_collision_and_reference_fail_closed(self):
        source = build.table(build.S0+'c/mix.csv')
        actors = build.indexed(build.table(build.S0+'c/monster.csv'),'type')
        unique = build.recipes(source,actors)
        self.assertFalse(unique.keys() & build.BLOCK.keys())
        self.assertEqual(unique[193,197],235)
        self.assertEqual(unique[197,193],137)
        self.assertNotIn((85,2),unique)
        self.assertEqual(len([r for r in self.rows('mix') if r['batch']=='quarantine']),6)
        for change in [source+[source[0]], [r for r in source if r['id']!='mix:8904'],
                       [dict(source[0],result='-1')]+source[1:]]:
            with self.assertRaises(ValueError):
                build.recipes(change,actors)

    def test_asset_aliases_and_unresolved(self):
        actors = {m['id']:m for m in self.index['monsters']}
        self.assertFalse({49,69,206,213,332} & actors.keys())
        for key,target in build.ALIASES.items():
            self.assertEqual(actors[int(key)]['atlas'], 'gameplay/'+target+'.png')
        self.assertTrue(all({r['main'],r['sub'],r['result']} <= actors.keys()
                            for r in self.index['recipes']))
        group = next(r for r in self.rows('drops') if r['key']=='403')
        self.assertEqual(group['reason'],'slot-hole')
        self.assertIn('3:4365',group['items'])
        self.assertEqual({i for r in self.rows('drops') for i in r['missing'].split(',') if i != '-'},
                         {'9999','4369','4371'})

    def test_unpublished_edges_are_not_routes(self):
        frontier = json.loads(self.files['frontier.json'])
        keys = {(g['origin'],g['attr'],g['destination'],g['layer']) for g in frontier['gates']}
        self.assertEqual(len(keys),18)
        self.assertEqual(keys,{(j,b,i,a) for i,a,j,b in keys})
        self.assertTrue({m['id'] for m in frontier['maps']}.isdisjoint(m['id'] for m in self.index['maps']))
        atlas = json.loads(build.load('server/internal/maps/atlas.json'))['zones']
        gates = build.table(build.S0+'c/gates.csv')
        atlas['003']['portals'][0]['arrival']['cell'] = [0,0]
        with self.assertRaises(ValueError):
            build.map_proof(atlas,gates)

    def test_plan_is_proposal_only(self):
        plan = self.index['stages']
        self.assertEqual([(s['min'],s['max']) for s in plan],[(1,20),(21,50),(51,100),(101,150),(151,200)])
        encounters = [e for s in plan for e in s['encounters']]
        self.assertEqual(len({e['kind'] for e in encounters}),80)
        self.assertEqual(sum(e['boss'] for e in encounters),5)
        self.assertEqual(sum(len(s['recipes']) for s in plan),22)
        self.assertTrue(all(e['relocated'] for e in plan[-1]['encounters']))
        self.assertTrue(all(e['map'] not in s['services'] for s in plan for e in s['encounters']))
        self.assertEqual([r['key'] for r in self.rows('mix') if r['playable']=='1'],['2+85','197+193'])


if __name__ == '__main__':
    unittest.main()
