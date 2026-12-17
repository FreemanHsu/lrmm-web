import unittest

import equipment as e


class Equipment(unittest.TestCase):
    def setUp(self):
        self.inputs=e.inputs()
        self.pack=e.make(*self.inputs)
        self.first=self.pack['gear'][0]

    def verify(self):
        return e.verify(self.pack,*self.inputs)

    def test_valid(self):
        report=self.verify()
        self.assertEqual([b['count'] for b in report['bands']],[36,60,94,84,36])
        self.assertEqual(report['sets'],22)
        self.assertEqual(report['parts']['weapon'],97)

    def test_duplicate_key(self):
        self.pack['gear'].append(self.first)
        with self.assertRaisesRegex(ValueError,'duplicate'):
            self.verify()

    def test_wrong_class(self):
        self.first['template']=3
        with self.assertRaisesRegex(ValueError,'class'):
            self.verify()

    def test_mismatched_sprite(self):
        self.first['appearance']=5914
        with self.assertRaisesRegex(ValueError,'appearance'):
            self.verify()

    def test_no_ordinary_drop(self):
        material=self.first['needs'][0][0]
        for s in self.inputs[1]['spawns']:
            if any(m==material for m,_ in s['drops']):
                s['boss']=True
        with self.assertRaisesRegex(ValueError,'ordinary ingredient'):
            self.verify()

    def test_no_binding_subsidy(self):
        material=self.first['needs'][0][0]
        for s in self.inputs[1]['spawns']:
            if any(m==material for m,_ in s['drops']):
                s['bound']=True
        with self.assertRaisesRegex(ValueError,'ordinary ingredient'):
            self.verify()

    def test_unreachable_set(self):
        for r in self.pack['gear']:
            if r['set']=='dragon' and r['part']=='gloves':
                r['set']=''
        with self.assertRaisesRegex(ValueError,'set unreachable'):
            self.verify()

    def test_recycling(self):
        self.first['sell']=self.first['fee']
        with self.assertRaisesRegex(ValueError,'recycle'):
            self.verify()


if __name__=='__main__':
    unittest.main()
