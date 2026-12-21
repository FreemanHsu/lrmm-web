import json
from unittest import TestCase
from .heap_profile import totals


class Categories(TestCase):
    def setUp(self):
        self.data = dict(snapshot=dict(node_count=5,meta=dict(
            node_fields=['name','type','self_size','id'],
            node_types=['string',['object','string','code','custom-kind'],'number','number'])),
            nodes=[0,0,40,11, 1,1,10,12, 2,2,17,13, 3,3,5,14, 3,0,6,15],
            strings=['Map','sample-value','private-script','unlisted-class'])

    def test_no_raw_strings_or_ids(self):
        result = totals(self.data)
        self.assertEqual(result['shallow_bytes'],
            {'object.Map':40,'string':10,'code':17,'other':5,'object':6})
        self.assertEqual(sum(result['counts'].values()), 5)
        for token in self.data['strings'][1:]+['custom-kind']:
            self.assertNotIn(token, json.dumps(result))

    def test_reject_incomplete_or_negative(self):
        self.data['nodes'][2] = -1
        with self.assertRaises(AssertionError):
            totals(self.data)
        self.data['nodes'][2] = 40
        self.data['nodes'].pop()
        with self.assertRaises(AssertionError):
            totals(self.data)
