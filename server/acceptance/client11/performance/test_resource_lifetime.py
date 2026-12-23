from unittest import TestCase
import json
from .resource_lifetime import native_counts


class Buckets(TestCase):
    def test_fixed_labels_and_specific_first(self):
        data = dict(snapshot=dict(node_count=4,meta=dict(
            node_fields=['name','type','self_size'],
            node_types=['string',['native','string'],'number'])),
            nodes=[0,0,30, 1,0,22, 2,0,19, 0,1,40],
            strings=['PerformanceResourceTiming','UnlistedResourceX','unlisted-name'])
        report = native_counts(data)
        self.assertEqual(report['shallow'],{'performanceresourcetiming':30,'resource':22,'other':19})
        self.assertNotIn('unlisted',json.dumps(report).lower())
        data['nodes'].pop()
        with self.assertRaises(AssertionError):
            native_counts(data)
