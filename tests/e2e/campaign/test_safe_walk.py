"""Check route decisions independently from live crossing and fare receipts."""
import unittest

from tests.e2e.campaign.safe_walk import (BEND, STOP, clear_bend, danger, distance, edges, escape, field, patrols, plan, read_view,
                                         waypoint)


class PatrolWalk(unittest.TestCase):
    def test_cornered_in_006_do_not_wait_under_attack(self):
        zone='006'
        pos=(68,38)
        area=danger(zone,[(208,65,38),(208,63,43)])
        for gate,target in [((47,31),(47,31)),((55,220),(74,57)),((230,187),(74,57))]:
            path=plan(zone,pos,gate,area)
            self.assertEqual(escape(zone,pos,gate,area,path,None),target)
            self.assertIn(target,field(zone)[0] | {gate})
        self.assertIsNone(escape(zone,(74,57),(47,31),area,[(73,56)],None))
        self.assertEqual(read_view(['057','91,110',[]]),('057',(91,110),[]))

    def test_escape_follows_a_legal_path_and_preserves_safe_waits(self):
        pos=(123,226)
        gate=(226,62)
        safe=danger('113',[])
        path=plan('113',pos,gate,safe)
        self.assertIsNone(escape('113',pos,gate,safe,path,None))
        threat=danger('113',[(421,124,226)])
        path=plan('113',pos,gate,threat)
        goal=escape('113',pos,gate,threat,path,None)
        self.assertIn(goal,path[:14])
        self.assertGreaterEqual(distance(pos,goal),8)

    def test_wait_at_the_visible_bend_for_a_clear_031_crossing(self):
        cells,risk=field('031')
        self.assertNotIn(BEND,risk)
        self.assertIn(STOP,cells)
        self.assertFalse(clear_bend([]))
        self.assertFalse(clear_bend([(267,43,154)]))
        self.assertFalse(clear_bend([(267,46,156)]))
        self.assertTrue(clear_bend([(267,41,157)]))
        points=[(x,y) for x in range(39,48) for y in range(150,159)]
        self.assertTrue(all(5<distance(BEND,p)<=16 for p in points))
        self.assertEqual(sum(clear_bend([(267,*p)]) for p in points),18)
        self.assertEqual(len(plan('031',BEND,STOP,{})),8)
        self.assertFalse(clear_bend([(267,41,157),(264,42,145)]))

    def test_route_avoids_visible_guards_in_both_directions(self):
        # First trip between 111 and 114. Freeze monsters at their origin
        # for this model only. Live browser tests read each new position.
        _,rows=patrols()
        roster=[(r['Kind'],*r['Cell']) for r in rows if r['Zone']=='113']
        cells,_=field('113')
        for pos,gate in [((123,226),(226,62)),((220,61),(123,230))]:
            for _ in range(80):
                visible=[m for m in roster if distance(m[1:],pos)<=16]
                area=danger('113',visible)
                path=plan('113',pos,gate,area)
                goal=waypoint('113',pos,path,area)
                self.assertIsNotNone(goal)
                self.assertLessEqual(distance(pos,goal),8)
                for p in path:
                    self.assertIn(p,dict(edges(cells,pos,gate)))
                    self.assertTrue(all(distance(p,m[1:])>5 for m in roster))
                    pos=p
                    if p==goal:break
                if goal==gate:break
            self.assertEqual(pos,gate)

    def test_wait_while_a_patrol_blocks_the_next_step(self):
        start=(123,226)
        path=[(124,226)]
        self.assertIsNone(waypoint('113',start,path,danger('113',[(421,129,226)])))
        self.assertEqual(waypoint('113',start,path,danger('113',[])),path[0])

    def test_no_corner_cut_or_unintended_gate(self):
        ground={(1,1),(2,1),(2,2)}
        self.assertNotIn((2,2),dict(edges(ground,(1,1),(3,1))))
        self.assertNotIn((3,2),dict(edges(ground,(2,2),(3,1))))
