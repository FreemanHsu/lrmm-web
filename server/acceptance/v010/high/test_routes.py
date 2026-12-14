"""Offline routing tests. No characters, browser, DB or gameplay evidence."""
import base64
import unittest
from unittest.mock import patch
from server.acceptance.v010.high import routes
from server.acceptance.v010.high.check import reachable


class RouteTests(unittest.TestCase):
    def test_separation(self):
        tasks = routes.routes()
        self.assertEqual(set(routes.SAMPLES), {3,4,5})
        self.assertEqual(len(set(routes.SAMPLES.values())), 3)
        self.assertEqual({tasks[q]['zone'] for q in (301,303,305)}, {'035','085','114'})
        self.assertEqual(sum(q['count'] for q in tasks.values()), 35)
        self.assertEqual([n for n,q in tasks.items() if q['repeat']], [802])

    def test_linked_chain(self):
        table = routes.table
        def broken(path):
            rows = table(path)
            for row in rows:
                if row.get('id')=='810':
                    row['previous']='809'
            return rows
        with patch.object(routes,'table',side_effect=broken), self.assertRaises(AssertionError):
            routes.routes()

    def test_target_quantity(self):
        table = routes.table
        def broken(path):
            rows = table(path)
            for row in rows:
                if row.get('id')=='403':
                    row['target']='K125*4'
            return rows
        with patch.object(routes,'table',side_effect=broken), self.assertRaises(AssertionError):
            routes.routes()

    def test_walled_station(self):
        cells = bytearray(8192)
        def area():
            return {'ground':base64.b64encode(cells)}
        cells[32] = 10
        self.assertFalse(reachable(area(),(1,1),(1,3)))
        cells[32] |= 4
        self.assertTrue(reachable(area(),(1,1),(1,3)))
        with self.assertRaises(AssertionError):
            reachable(area(),(1,1),(1,4))


if __name__=='__main__':
    unittest.main()
