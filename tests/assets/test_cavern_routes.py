"""Rehearse every configured landing on the seven floors with the real planner."""
import json
import unittest

import _paths
import client_terrain_audit as audit
from check_travel_art import table


class CavernRoutes(unittest.TestCase):
    def test_landings_routes_and_obstructed_starts(self):
        rows = audit.audit(audit.CAVERN)
        self.assertEqual(len(rows), 58)
        expected = {('085', 102): [[148,234],[149,234]],
                    ('086', 102): [[204,174],[205,174],[206,174]]}
        indexed = {(r['map'], r['layer'], r['mode'], r['to']): r for r in rows}
        self.assertEqual(len(indexed), len(rows))
        self.assertEqual(sum(r['starts'] for r in rows), 884)
        for zone, (layers, exits) in audit.CAVERN.items():
            for layer in layers:
                count = 18 if zone=='086' else 15
                for dest, attr in exits.items():
                    for mode in ('base','npc'):
                        row = indexed[zone,layer,mode,dest]
                        blocked = expected.get((zone,layer),[]) if mode=='npc' else []
                        self.assertEqual(row['blocked'], blocked)
                        self.assertEqual(row['starts'], count-len(blocked))
                        self.assertEqual(row['attr'], attr)
                        self.assertTrue(row['ends'])
                        self.assertLessEqual(row['segments'][1], 30)
        for zone, dest, steps, segments in [
                ('085','086',[225,229],[29,30]),('085','084',[223,225],[29,30]),
                ('086','087',[191,193],[25,25]),('086','085',[192,194],[25,25])]:
            row = indexed[zone,101 if dest>zone else 102,'npc',dest]
            self.assertEqual((row['steps'],row['segments']), (steps,segments))

    def test_spawn_groups_and_base_levels(self):
        species = {r['type']: r for r in table('research/s0/c/monster.csv') if r['status']=='verified'}
        seen = {i:[] for i in range(85,88)}
        for r in table('research/s0/c/mob.csv'):
            for slot, zone, layer, rate, *_ in json.loads(r['spawns']):
                if zone in seen and rate>0:
                    self.assertEqual((r['status'],layer,r['agressive'],r['sight_range']), ('verified',1,'1','5'))
                    monster = species[r['monster_type']]
                    seen[zone].append((r['idx'],monster['name'],int(monster['start_base_level'])))
        self.assertEqual(seen, {
            85:[('178','暗恶灵',49),('179','暗恶灵',49)],
            86:[('189','变异肥肥',58),('190','变异肥肥',58)],
            87:[('207','巨灵恶魔',65),('208','巨灵恶魔',65)]})

    def test_static_footprints_near_return_landings(self):
        places = {r['idx']:(int(r['birth_zone_idx']),int(r['birth_zone_x']),int(r['birth_zone_y']))
                  for r in table('research/s0/c/npc.csv') if r['status']=='verified' and r['type']=='1'}
        self.assertEqual(places['919'], (85,149,233))
        self.assertEqual(places['904'], (86,205,173))
