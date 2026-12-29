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
    def test_full_pocket_preserves_live_pets_owls_and_product_slot(self):
        from tests.e2e.campaign.cores import deposits
        roster=[dict(id=i,place='pocket',kind='101',state='石化') for i in range(20)]
        roster[0]['state']='正常'
        roster[1]['kind']='193'
        roster[2]['kind']='197'
        self.assertEqual(deposits(roster[:17],3),[])
        roster.extend(dict(place='vault',slot=str(i)) for i in range(16))
        self.assertEqual(deposits(roster,3),[(3,16),(4,18),(5,19)])
        roster.extend(dict(place='vault',slot=str(i)) for i in range(16,80))
        with self.assertRaises(AssertionError):deposits(roster,2)

    def test_travel_keeps_every_paid_and_free_leg_after_replay(self):
        from tests.e2e.campaign.reconcile import verify_travel
        rows=[dict(reason='travel',origin=a,destination=b) for dest in ['130','111','111','130']
              for a,b in [('057',dest),(dest,'057')]]
        verify_travel({'adventure':rows},True)
        verify_travel({'adventure':rows[:-2]},False)
        for broken in (rows[:-1],rows+[rows[-2]],rows[:-4]+rows[-2:]):
            with self.assertRaises(AssertionError):
                verify_travel({'adventure':broken},True)

    def test_tier_fees_and_rolls_are_independently_reconciled(self):
        from tests.e2e.campaign.reconcile import verify_mix
        def ledger(first,second):
            xp={}
            r=dict(gp=[],techniques=[],state={'mix_skill':2,'mix_xp':xp})
            for key,count,price in [('1',first,100),('2',second,200)]:
                for i in range(count):
                    v=3*(1+len(r['gp']))
                    prior=xp.copy()
                    xp[key]=xp.get(key,0)+(2 if i==count-1 else 1)
                    r['gp'].append(dict(version=v,reason='pet_mix',delta=-(price if not i else price//4)))
                    r['techniques'].append(dict(version=v,before=prior,after=xp.copy()))
            return r
        for a in (1,2,3):
            for b in (1,2,3):
                verify_mix(ledger(a,b))
        for bad in (ledger(4,1),ledger(1,4),ledger(1,0)):
            with self.assertRaises(AssertionError):verify_mix(bad)
        overpaid=ledger(1,2)
        overpaid['gp'][-1]['delta']=-200
        dropped=ledger(3,1)
        dropped['gp'].pop()
        swapped=ledger(2,2)
        swapped['techniques'][1]['after']['2']=1
        for bad in (overpaid,dropped,swapped):
            with self.assertRaises(AssertionError):verify_mix(bad)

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
