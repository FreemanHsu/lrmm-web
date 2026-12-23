"""Control flow only. No service, character generation, clocks or credit."""
import unittest
from unittest.mock import Mock, patch

from server.acceptance.s6.maps import walk
from server.acceptance.v010.play import route


class Decisions(unittest.TestCase):
    def setUp(self):
        self.q = {n:2 for n in route.QUESTS}
        self.items = {4338:30,434:2}
        self.g = Mock()
        self.g.level = 40
        self.g.state.side_effect = self.q.get
        self.g.team.return_value = [{'hp':'1'}]*3
        self.g.serviced = set(route.EQUIPMENT)
        self.g.zone.return_value = '033'
        self.g.hunt.side_effect = lambda z,x,y,*k: (walk(z,x,y)[1],*k)
        self.g.submit.side_effect = lambda n:n

    def step(self):
        with patch.object(route.market,'count', side_effect=lambda p,k:self.items.get(k,0)), \
             patch.object(route.battle,'meter', return_value=[6,80]):
            return route.Game.step(self.g)

    def test_optional_career_button(self):
        page = Mock()
        key = page.locator.return_value
        key.count.return_value = 0
        self.assertFalse(route.cleave_ready(page))
        key.is_enabled.assert_not_called()
        key.count.return_value = 1
        for enabled in (True, False):
            key.is_enabled.return_value = enabled
            self.assertEqual(route.cleave_ready(page), enabled)
        page.locator.assert_called_with('#quick-cleave')

    def test_account_for_revival(self):
        lines=['获得 15 经验，宠物合计 6，10 GP · 已在马吉利塔复活，支付 30 GP']
        self.assertEqual(route.settlement(lines,15,-20,50),dict(gross_gp=10,pet_xp=6,revive_fee=30))
        self.assertFalse(route.settlement(lines,15,-20,10))

    def test_new_material_and_pearls(self):
        self.g.level = 1
        self.q[401] = self.q[1] = 1
        for material, mob in ((376,5),(354,149),(355,201),(356,252)):
            self.assertEqual(self.step(), ('003',mob))
            self.items[material] = 1
        self.assertEqual(self.step(),1)
        self.q[1] = 2
        self.assertEqual(self.step(),401)

    def test_red_crystals(self):
        self.q[201] = self.q[202] = 0
        self.g.level = 21
        self.assertEqual(self.step(),201)
        self.q[201] = 1
        self.items[8624] = 2
        self.assertEqual(self.step(),('052',259,33))
        self.items[8624] = 3
        self.assertEqual(self.step(),201)
        self.q[201] = 2
        self.g.level = 39
        self.assertEqual(self.step()[0],'021')
        self.g.level = 40
        self.assertEqual(self.step(),202)
        self.q[202] = 1
        self.items[8624] = 4
        self.assertEqual(self.step(),('033',109,145))
        self.items[8624] = 5
        self.assertEqual(self.step(),202)

    def test_farm_routes(self):
        for lv, zone in ((9,'017'),(10,'014'),(15,'025'),(21,'052'),(27,'015'),
                         (32,'021'),(40,'033'),(50,'033'),(59,'031'),(66,'036'),(75,'035')):
            self.g.level = lv
            self.assertEqual(self.step()[0], zone)

    def test_complete_requires_all_three_pets_and_turn_ins(self):
        self.assertFalse(route.Game.complete(self.g))
        self.g.level = 50
        self.assertTrue(route.Game.complete(self.g))
        self.q[202] = 1
        self.assertFalse(route.Game.complete(self.g))
        self.q[202] = 2
        self.g.team.return_value = [{'hp':'1'}]*2
        self.assertFalse(route.Game.complete(self.g))


if __name__ == '__main__':
    unittest.main()
