import unittest
from types import SimpleNamespace
from unittest.mock import Mock,patch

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
    def test_paid_owl_attempt_resumes_verification_before_another_charge(self):
        from tests.e2e.campaign import practice
        p=Mock()
        g=SimpleNamespace(a=p,owl_pair=('m','s'),owl_turn=1,mark=Mock(),
                          cmd=Mock(return_value={'result':'roll'}))
        prior=[dict(id='m',kind='197'),dict(id='s',kind='193')]
        product=dict(id='new',kind='137',place='pocket')
        p.locator.return_value.inner_text.side_effect=[
            '技艺 2 本次 200 GP','本次扣除 200 GP','技艺 2 本次 50 GP','本次扣除 50 GP']
        with patch.object(practice.market,'gold',side_effect=[800,799,600,600,550]), \
                patch.object(practice.pets,'roster',side_effect=[prior,prior,prior,[product]]):
            with self.assertRaises(AssertionError):practice.mix_owls(g)
            self.assertEqual(g.owl_turn,1)
            practice.mix_owls(g)
            self.assertEqual(g.owl_turn,2)
            g.cmd.assert_called_once_with('pet-confirm')
            practice.mix_owls(g)
            self.assertEqual(g.owl_product,product)
            self.assertEqual(g.cmd.call_count,2)

    def test_owl_storage_retry_does_not_repurchase_or_overwrite(self):
        from tests.e2e.campaign import practice
        g=SimpleNamespace(a=Mock(),owl_pair=('m','s'),owl_direction=True,mark=Mock(),
                          owl_product=dict(id='new',kind='137'))
        stored=dict(id='new',kind='137',place='vault',slot='17')
        with patch.object(practice.pets,'byid',return_value=stored),patch.object(practice.ui,'shot'), \
                patch.object(practice.pets,'pet') as transfer,patch.object(practice,'mix_owls') as charge:
            practice.owls(g)
            self.assertTrue(g.owl_stored)
            stored['slot']='18'
            with self.assertRaises(AssertionError):practice.owls(g)
            transfer.assert_not_called()
            charge.assert_not_called()

    def test_practice_walk_crosses_individual_gates_and_avoids_the_north_shortcut(self):
        from tests.e2e.campaign import practice
        for origin,dest in [('025','057'),('002','057'),('057','023'),('059','063')]:
            stages=[]
            p=object()
            g=SimpleNamespace(a=p,pages=[p],mark=Mock())
            def current(p):return stages[-1] if stages else origin
            def approach(g,p,src,gate):
                self.assertEqual(src,current(p))
                self.assertNotEqual({src,gate['to']},{'006','002'})
            def arrive(g,p,src,target,cell):
                self.assertEqual(current(p),target)
                self.assertEqual(g.practice_leg[2]['arrival']['cell'],cell)
                return {'layer':str(g.practice_leg[2]['arrival']['layer'])}
            with patch.object(practice,'zone',side_effect=current),patch.object(practice,'rejoin'), \
                    patch.object(practice,'approach_gate',side_effect=approach) as guard, \
                    patch.object(practice.world,'nav',side_effect=lambda page,z:stages.append(z)), \
                    patch.object(practice,'arrival',side_effect=arrive):
                practice.walk(g,dest)
            self.assertEqual(stages[-1],dest)
            self.assertEqual(len(stages),guard.call_count)
            self.assertGreater(guard.call_count,1)
            self.assertIsNone(g.practice_leg)

    def test_practice_leg_rechecks_the_landing_without_replaying_travel(self):
        from tests.e2e.campaign import practice
        p=object()
        src,gate=practice.retrace('003','057')[0]
        g=SimpleNamespace(a=p,pages=[p],mark=Mock(),practice_leg=(p,src,gate))
        with patch.object(practice,'zone',return_value='057'),patch.object(practice,'rejoin') as recover, \
                patch.object(practice.world,'nav') as nav,patch.object(practice,'arrival',
                side_effect=[{'layer':254},{'layer':gate['arrival']['layer']}]):
            with self.assertRaises(AssertionError):practice.walk(g,'057')
            self.assertEqual(g.practice_leg,(p,src,gate))
            practice.walk(g,'057')
            self.assertIsNone(g.practice_leg)
            nav.assert_not_called()
            recover.assert_called_with(g,[p],'003','057')

    def test_real_gates_and_station_returns_are_not_revivals(self):
        from tests.e2e.campaign import explore
        p=Mock()
        g=SimpleNamespace(arrive=Mock(),pages=[p])
        arrivals=[(z,gate['arrival']) for z in explore.MAPS for gate in explore.ZONES[z]['portals'] or []
                  if gate['to']=='057']
        self.assertEqual({z for z,_ in arrivals},{'003','160'})
        station=dict(map='057',cell='91,110',layer='254')
        for origin,gate in arrivals:
            cell=gate['cell']
            legal=dict(map='057',cell=','.join(map(str,cell)),layer=str(gate['layer']))
            with patch.object(explore.world,'state',return_value=legal):
                explore.rejoin(g,[p],origin,'057')
                explore.arrival(g,p,origin,'057',cell)
                g.arrive.assert_called_with(p,'057',cell)
            with patch.object(explore.world,'state',return_value=station):
                with self.assertRaisesRegex(AssertionError,'field revival'):
                    explore.arrival(g,p,origin,'057',cell)
        for origin in ('111','130'):
            with patch.object(explore.world,'state',return_value=station):
                explore.arrival(g,p,origin,'057',(91,110))
        self.assertEqual(g.arrive.call_count,4)

    def test_restore_uses_walkable_links_without_inventing_an_island_gate(self):
        from tests.e2e.campaign.explore import MAPS, ZONES, retrace
        for zone in MAPS:
            start=ZONES[zone]['walk']
            for origin,gate in retrace(start,zone):
                self.assertEqual(start,origin)
                self.assertNotEqual({origin,gate['to']},{'006','002'})
                self.assertIn(gate,ZONES[origin]['portals'])
                self.assertEqual(gate['arrival']['map'],gate['to'])
                start=gate['to']
            self.assertEqual(start,zone)
        with self.assertRaises(AssertionError):retrace('057','113')

    def test_revival_during_recovery_preserves_both_locations(self):
        from tests.e2e.campaign import explore
        p=object()
        row=dict(origin='006',resume='031',dest='031',version=24,seat=0,xp=1)
        g=SimpleNamespace(pages=[p],pending_routes={p:row},restoring={p:'006'})
        self.assertEqual(explore.recovery_location(g,p,0),'006')
        with patch.object(explore,'at_home',return_value=False),patch.object(explore,'zone',return_value='031'), \
                patch.object(explore.battle,'xp',return_value=1):
            explore.rejoin(g,[p],'031','031')
        self.assertFalse(g.restoring or g.pending_routes)

    def test_interrupt_after_paid_reentry_does_not_pay_again(self):
        from tests.e2e.campaign import explore
        p=object()
        g=SimpleNamespace(pages=[p],travel=Mock(),arrive=Mock(),mark=Mock(),clock=SimpleNamespace(pause=False,prev={}))
        before=dict(seat=0,version=15,origin='113',dest='114',gold=890,xp=0)
        def inspect(*args):
            self.assertTrue(g.clock.pause)
            return before
        with patch.object(explore.world,'state',return_value=dict(map='057',cell='91,110',layer='254')), \
                patch.object(explore,'zone',side_effect=['057','111','111']), \
                patch.object(explore,'record_revival',side_effect=inspect), \
                patch.object(explore,'version',side_effect=[15,16,16,16]), \
                patch.object(explore.market,'gold',return_value=850), \
                patch.object(explore,'approach_gate',side_effect=AssertionError('interrupted')):
            with self.assertRaisesRegex(AssertionError,'interrupted'):
                explore.rejoin(g,[p],'113','114')
        self.assertFalse(g.clock.pause)
        with patch.object(explore,'at_home',return_value=False),patch.object(explore,'zone',side_effect=['111','113']), \
                patch.object(explore,'approach_gate'),patch.object(explore.world,'nav'), \
                patch.object(explore,'arrival',return_value={'layer':'151'}), \
                patch.object(explore.battle,'xp',return_value=0):
            explore.rejoin(g,[p],'113','114')
        g.travel.assert_called_once_with('111',p)
        self.assertEqual(g.pending_routes,{})

    def test_trip_accepted_before_wait_failure_is_recognized(self):
        from tests.e2e.campaign import explore
        p=object()
        recovery=dict(seat=0,version=12,origin='111',dest='113',gold=890,xp=0)
        g=SimpleNamespace(pages=[p],travel=Mock(),arrive=Mock(),mark=Mock(),pending_routes={p:recovery})
        with patch.object(explore,'at_home',return_value=False),patch.object(explore,'zone',return_value='111'), \
                patch.object(explore,'version',return_value=13), \
                patch.object(explore.market,'gold',return_value=850),patch.object(explore.battle,'xp',return_value=0):
            explore.rejoin(g,[p],'111','113')
        g.travel.assert_not_called()
        g.arrive.assert_called_once_with(p,'111',[131,114])
        self.assertEqual(recovery['fare_version'],13)
        self.assertEqual(g.pending_routes,{})

    def test_reentry_receipts_ordered_per_passenger(self):
        from tests.e2e.campaign.travel_audit import verify_reentry_events
        events=[dict(event='island reentry',seat=i,revival=v,version=v+1,cost=40)
                for i,v in [(0,9),(0,14),(1,9)]]
        observed=[dict(seat=i,version=v,fare_version=v+1) for i,v in [(0,9),(1,9),(0,14)]]
        verify_reentry_events(observed,events)
        for wrong in (events[::-1],events[:-1],events+[events[0]]):
            with self.assertRaises(AssertionError):verify_reentry_events(observed,wrong)

    def test_landing_meets_before_pair_retreats(self):
        from tests.e2e.campaign import explore
        steps=[('move','031',58,122),('move','031',38,150),('navigate','067',31,175)]
        g=SimpleNamespace(pages=['A','B'],a='A',b='B',toured={('test',0)},mark=Mock())
        driver=Mock()
        with patch.dict(explore.ROUTES,test=steps),patch.object(explore,'zone',return_value='031'), \
                patch.object(explore,'approach_gate'),patch.object(explore,'arrival') as arrive, \
                patch.object(explore.world,'wait'),patch.object(explore.world,'nav'),patch.object(explore.ui,'shot'), \
                patch.object(explore.world,'state',return_value=dict(map='031',cell='58,122')), \
                patch.object(explore,'navigation',return_value=driver):
            explore.tour(g,'test')
        driver.simultaneous.assert_called_once_with(g,['A','B'],'031',(38,150))
        driver.leave_landing.assert_called_once_with(g,['A','B'])
        self.assertEqual(arrive.call_count,4)
        self.assertEqual(len(g.toured),3)

    def test_approach_and_cross_before_the_next_player_follows(self):
        from tests.e2e.campaign import explore
        calls=[]
        g=SimpleNamespace(pages=('A','B'),a='A',b='B',toured=set(),mark=Mock())
        steps=[('move','113',123,226),('navigate','114',31,200)]
        g.toured.add(('test',0))
        def approach(g,p,src,gate):calls.append((p,src,gate['exit']))
        def nav(p,dest):calls.append((p,dest))
        with patch.dict(explore.ROUTES,test=steps),patch.object(explore,'zone',return_value='113'), \
                patch.object(explore,'at_home',return_value=False), \
                patch.object(explore,'approach_gate',side_effect=approach),patch.object(explore,'arrival'), \
                patch.object(explore.world,'wait'),patch.object(explore.world,'nav',side_effect=nav):
            explore.tour(g,'test')
        self.assertEqual(calls,[('A','113',[226,62]),('A','114'),('B','113',[226,62]),('B','114')])

    def test_island_reentry_needs_a_matching_revival_receipt_and_exact_fares(self):
        from tests.e2e.campaign.travel_audit import verify_travel
        msg='已在马吉利塔复活，支付 30 GP，经验、物品与宠物保留'
        journey=['057','130','057','111','057','111','057']
        route=[dict(reason='travel',version=i,origin=a,destination=b)
               for i,(a,b) in enumerate(zip(journey,journey[1:]),1)]
        for row in route[3:]:row['version']+=2
        route.insert(3,dict(reason='travel',version=5,origin='057',destination='111'))
        fees=[dict(version=4,reason='revival',balance_before=920,balance_after=890,delta=-30),
              dict(version=5,reason='travel',balance_before=890,balance_after=850,delta=-40)]
        rows=dict(adventure=route,operations=[(4,msg)],gp=fees)
        death=dict(version=4,origin='113',result=msg,gold=890,fee=30,fare_version=5)
        verify_travel(rows,False,[death])
        with self.assertRaises(AssertionError):verify_travel(rows,False)
        with self.assertRaises(AssertionError):verify_travel(rows,False,[death,death])
        with self.assertRaises(AssertionError):verify_travel(rows,False,[dict(death,result='')])
        fees[1]['delta']=-80
        with self.assertRaises(AssertionError):verify_travel(rows,False,[death])

    def test_partial_island_return_never_pays_again(self):
        from tests.e2e.campaign import explore
        lead,peer=object(),object()
        g=SimpleNamespace(return_from_island=True,pages=(lead,peer),travel=Mock(),arrive=Mock())
        with patch.object(explore,'zone',side_effect=['057','111']),patch.object(explore,'normal') as gates:
            explore.island_crossings(g)
        gates.assert_not_called()
        g.travel.assert_called_once_with('057',peer)
        self.assertEqual(g.arrive.call_count,2)
        self.assertTrue(g.island_gates)

    def test_duplicate_charge_after_fare_diagnosis_is_detected(self):
        from tests.e2e.campaign import practice
        g=SimpleNamespace(a=object(),arrive=Mock(),travel=Mock(),fare_departure=850,fare_checked=True)
        with patch.object(practice,'zone',return_value='057'),patch.object(practice.market,'gold',return_value=770):
            with self.assertRaises(AssertionError):practice.stations(g)
        g.travel.assert_not_called()
        self.assertFalse(hasattr(g,'merchants'))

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
        from tests.e2e.campaign.travel_audit import verify_travel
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
        from tests.e2e.campaign.explore import FIELD_KINDS
        from tests.e2e.campaign.maps import walk
        zones={'003':(149,201,252,2,85),'017':(53,),'023':(197,193),
               '014':(203,),'025':(101,),'002':(214,)}
        self.assertEqual(set(FIELD_KINDS),set(zones))
        for zone,kind in FIELD_KINDS.items():self.assertIn(kind,zones[zone])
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
