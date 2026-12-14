import copy
import unittest

import audit


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = audit.source_tables()
        cls.c, _, _ = audit.baseline(cls.tables)
        cls.mobs = {r['key']:r for r in cls.tables['monsters']}

    def test_unreachable_return(self):
        c = copy.deepcopy(self.c)
        c['travel']['130'] = []
        with self.assertRaisesRegex(ValueError, 'missing path'):
            audit.old.routes(c)

    def test_quarantine_even_if_status_wrong(self):
        rows = [dict(r,status='verified') for r in self.tables['mix']
                if r['key'] in audit.old.BLOCKED or r['key']=='193+197']
        with self.assertRaisesRegex(ValueError,'too few recipes'):
            audit.recipes(rows,self.mobs,set(map(int,self.mobs)),set(),200,2,1)

    def test_material_gap(self):
        plans = audit.read(audit.HERE/'batches.json')
        for z in plans[0]['zones']:
            z['spawns'] = [s for s in z['spawns'] if s[0]!=217]
        with self.assertRaisesRegex(ValueError,'supply'):
            audit.check_supply(self.c,self.mobs,plans)

    def test_unreachable_grade(self):
        plans = audit.read(audit.HERE/'batches.json')
        plans[-1]['recipes'][0][3] = 100
        with self.assertRaisesRegex(ValueError,'supply'):
            audit.check_supply(self.c,self.mobs,plans)


if __name__=='__main__':
    unittest.main()
