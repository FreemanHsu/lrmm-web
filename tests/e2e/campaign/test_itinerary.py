import unittest

from tests.e2e.campaign.campaign import field_supplies, PRICE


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
