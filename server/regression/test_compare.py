"""All modified candidates below are synthetic. No network, no game process."""
from copy import deepcopy
import json
import unittest

if __package__:
    from .compare import ALLOWED, HERE, POLICY, compare, load, unique_fields
else:
    from compare import ALLOWED, HERE, POLICY, compare, load, unique_fields


def patch(candidate, path, value):
    node = candidate
    for part in path[:-1]:
        node = node[part]
    node[path[-1]] = value


class Check(unittest.TestCase):
    def setUp(self):
        self.data = load(HERE/'historical.json')

    def test_historical(self):
        self.assertEqual(compare(self.data)['status'],'match')
        self.assertEqual(len(self.data),5)

    def test_renamed_transient_identifiers(self):
        def rename(node):
            if isinstance(node,list):
                for row in node:
                    rename(row)
            if isinstance(node,dict):
                for key,value in node.items():
                    if key in ('actor_ref','target_ref'):
                        kind,number = value.split(':')
                        node[key] = f'{kind}:{int(number)+900}'
                    elif key in ('drop_ref','session_ref'):
                        node[key] += 200
                    else:
                        rename(value)
        rename(self.data)
        self.assertEqual(compare(self.data)['status'],'match')

    def test_bad_values(self):
        trials = [
            (('attack-003','events',0,'damage'),11),
            (('attack-003','events',0,'actor_ref'),'3:501'),
            (('attack-003','input','target_ref'),'3:211'),
            (('attack-003','events',4,'drop_ref'),15),
            (('attack-003','after','target','resource'),202),
            (('attack-003','before','experience'),'0'),
            (('attack-006','after','xp_change'),1701),
            (('attack-006','reentry','gold_change'),545195),
            (('pickup-355','input','drop_ref'),7),
            (('pickup-355','events',0,'item','count'),2),
            (('pickup-355','after','slot','count'),2),
            (('pickup-355','after','slot','count'),True),
            (('pickup-355','reentry','slot','item'),354),
            (('pickup-355','reentry','session_ref'),190),
            (('quest-1','after','beads','354'),0),
            (('quest-1','after','gold_change'),3000),
            (('quest-1','input','npc_resource'),251),
            (('quest-139','events',0,'consumed',0,'count'),9),
            (('quest-139','after','pet_slot','resource'),102),
            (('quest-139','after','xp_change'),16000),
            (('quest-139','reentry','state'),1),
            (('quest-139','reentry','pets'),19)]
        for path,value in trials:
            with self.subTest(path=path,value=value):
                sample = deepcopy(self.data)
                patch(sample,path,value)
                self.assertEqual(compare(sample,POLICY)['status'],'fail')

    def test_duplicate_or_missing_events(self):
        for key in self.data:
            for delta in (-1,1):
                with self.subTest(key=key,delta=delta):
                    sample = deepcopy(self.data)
                    events = sample[key]['events']
                    if delta==1:
                        events.append(deepcopy(events[0]))
                    else:
                        events.pop(0)
                    self.assertEqual(compare(sample,POLICY)['status'],'fail')

    def test_design_only_exact_path_and_value(self):
        patch(self.data,ALLOWED,0)
        self.assertEqual(compare(self.data)['status'],'fail')
        result = compare(self.data,POLICY)
        self.assertEqual(result['status'],'expected_difference')
        self.assertEqual(len(result['expected_differences']),1)
        self.data['quest-1']['after']['gold_change'] = 3000
        self.assertEqual(compare(self.data,POLICY)['status'],'fail')
        self.data['quest-1']['after']['gold_change'] = 0
        patch(self.data,ALLOWED,1)
        self.assertEqual(compare(self.data,POLICY)['status'],'fail')

    def test_schema_and_literal_keys(self):
        with self.assertRaises(ValueError):
            json.loads('{"count":1,"count":1}',object_pairs_hook=unique_fields)
        sample = deepcopy(self.data)
        sample['quest-139']['events'][0]['promised_gp'] = 0
        self.assertEqual(compare(sample,POLICY)['status'],'fail')
        self.data.pop('attack-003')
        self.assertEqual(compare(self.data)['status'],'fail')


if __name__=='__main__':
    unittest.main()
