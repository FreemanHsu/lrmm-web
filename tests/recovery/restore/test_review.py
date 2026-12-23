import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from tests.recovery.restore.review import process_evidence, standard, ROOT


class Checks(unittest.TestCase):
    def test_standard(self):
        original = dict(schema=13,manifest=json.loads((ROOT/'server/content/v07.json').read_bytes())['id'],
                        rules_digest='d96708cccdb45001b8be98d3110dc352a0a3ea7641c391af4c75751104ad63ec')
        standard(original)
        for key in original:
            with self.assertRaises(AssertionError):
                standard(dict(original, **{key:0}))

    def test_restart(self):
        ids = ['4','5','7']
        event = dict(before=[5,6],after=[10,11])
        before = [dict(hero=dict(id=i)) for i in ids]
        record = dict(event, aggregate=dict(active=3),released=3,started_ms=20,ready_ms=50)
        process_evidence(record,event,before,ids)
        for change in [dict(before=[]),dict(after=[5,6]),dict(after=[10,10]),dict(ready_ms=10),dict(released=2)]:
            with self.assertRaises(AssertionError):
                process_evidence(dict(record,**change),dict(event,**change),before,ids)
        with self.assertRaises(AssertionError):
            process_evidence(record,event,[],ids)


if __name__=='__main__':
    unittest.main()
