"""Check route decisions independently from live crossing and fare receipts."""
import unittest

from tests.e2e.campaign.safe_walk import (danger, distance, edges, field, patrols, plan,
                                         waypoint)


class PatrolWalk(unittest.TestCase):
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
