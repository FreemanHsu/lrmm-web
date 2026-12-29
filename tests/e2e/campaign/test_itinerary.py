import unittest
from types import SimpleNamespace

from tests.e2e.campaign.campaign import field_supplies, PRICE, reserve_hunt


class FieldSupplies(unittest.TestCase):
    def test_bank_and_revive_reserve(self):
        for gold, expected in [(740,640), (560,280), (380,280), (379,160), (260,160)]:
            basket = field_supplies(gold)
            cost = sum(PRICE[slot]*q for slot, q in basket.items())
            self.assertEqual(cost, expected)
            self.assertGreaterEqual(gold-cost,100)
        with self.assertRaises(ValueError):
            field_supplies(259)


class CampaignScope(unittest.TestCase):
    def test_hunt_limits_survive_a_resume_and_remain_distinct(self):
        g=SimpleNamespace()
        for _ in range(60):reserve_hunt(g,197,60)
        for _ in range(25):reserve_hunt(g,197,25)
        for limit in (60,25):
            with self.assertRaises(AssertionError):
                reserve_hunt(g,197,limit)
        reserve_hunt(g,193,25)
        self.assertEqual(g.hunts,{(197,60):60,(197,25):25,(193,25):1})

    def test_campaign_patrol_waypoints_are_walkable(self):
        from tests.e2e.campaign.adventure import TRAINING
        from tests.e2e.campaign.campaign import PATROLS
        from tests.e2e.campaign.maps import walk
        zones={'003':(149,201,252,2,85),'017':(53,),'023':(197,193),
               '014':(203,),'025':(101,),'002':(214,)}
        for zone,kinds in zones.items():
            for kind in kinds:
                route=PATROLS[kind]
                self.assertGreater(len(set(route)),2)
                for x,y in route:
                    self.assertEqual(walk(zone,x,y),('move',zone,x,y))
        for x,y in TRAINING:
            self.assertEqual(walk('017',x,y),('move','017',x,y))

    def test_s6_circuit_and_expanded_atlas_are_distinct(self):
        from tests.e2e.campaign.explore import circuit, ROUTES, ZONES, MAPS, GATES
        from tests.e2e.campaign.itinerary import validate
        self.assertEqual(len(ZONES),81)
        self.assertEqual(sum(len(z['portals'] or []) for z in ZONES.values()),106)
        self.assertEqual({(z,i) for s in ('057','111') for z,i,_ in circuit(s)},GATES)
        self.assertEqual(len(MAPS),37)
        with self.assertRaises(AssertionError):
            validate(ZONES,dict(ROUTES,starter=[]))
        changed=dict(ZONES)
        changed['057']=dict(changed['057'],portals=[*ZONES['057']['portals'],{'to':'999'}])
        with self.assertRaises(AssertionError):
            validate(changed,ROUTES)
