"""Run directly, e.g. python3 -B test_coverage.py [catalog.json inventory/]."""
import copy
import csv
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location('s8c_coverage', HERE/'coverage.py')
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)
CATALOG = audit.CONTENT/'v07.json'
INVENTORY = audit.CONTENT/'inventory'


def rows(files,kind):
    return list(csv.DictReader(io.StringIO(files[kind+'.tsv'].decode()),delimiter='\t'))


class CoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build = json.loads(CATALOG.read_bytes(),object_pairs_hook=audit.unique)
        cls.inventory = audit.load_inventory(INVENTORY)

    def test_crosswalk(self):
        files = audit.report(self.build,INVENTORY)
        for name,count in audit.TOTALS.items():
            data = rows(files,name)
            self.assertEqual(len(data),count)
            self.assertTrue(all(r['tested']=='0' and r['playable']<=r['reachable'] for r in data))
            self.assertTrue(all(r['reason']!='-' for r in data if r['state']!='开放'))
        self.assertEqual(sum(int(r['walks_v03']) for r in rows(files,'maps')),37)
        self.assertEqual(sum(r['state']=='开放' for r in rows(files,'mix')),self.build['counts']['recipes'])
        self.assertEqual(sum(r['key'] in audit.BLOCKED and r['state']=='受限' for r in rows(files,'mix')),6)

    def test_tampered_release(self):
        b = copy.deepcopy(self.build)
        b['catalog']['skills'].pop()
        with self.assertRaisesRegex(ValueError,'digest'):
            audit.report(b,INVENTORY)
        with self.assertRaisesRegex(ValueError,'duplicate'):
            json.loads('{"maps":[],"maps":[]}',object_pairs_hook=audit.unique)

    def test_missing_route_and_resource(self):
        c = copy.deepcopy(self.build['catalog'])
        c['gates']['057'] = []
        c['travel']['057'] = []
        with self.assertRaisesRegex(ValueError,'path'):
            audit.routes(c)
        c['resources'].pop('world-data.js')
        with self.assertRaisesRegex(ValueError,'world-data'):
            audit.routes(c)

    def test_unavailable_materials_and_duplicate_keys(self):
        c = copy.deepcopy(self.build['catalog'])
        c['companions']['recipes'].append([310,558,365,3,3,100])
        with self.assertRaisesRegex(ValueError,'quarantined'):
            audit.analyze(c,self.inventory)
        c['companions']['recipes'].pop()
        c['companions']['recipes'][0][3] += 1
        with self.assertRaises(ValueError):
            audit.analyze(c,self.inventory)
        c = copy.deepcopy(self.build['catalog'])
        c['encounters'][0]['Drops'] = [[9999,100]]
        with self.assertRaisesRegex(ValueError,'origins'):
            audit.analyze(c,self.inventory)

    def test_evidence_is_explicit(self):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            path = Path(tmp)/'evidence.tsv'
            doc = Path(tmp)/'runs.md'
            header = 'kind\tkey\tsource\n'
            line = 'maps\t057\truns.md#walk\n'
            path.write_text(header+line)
            with self.assertRaisesRegex(ValueError,'runs'):
                audit.report(self.build,INVENTORY,path)
            doc.write_text('057')
            files = audit.report(self.build,INVENTORY,path)
            self.assertEqual([r['key'] for r in rows(files,'maps') if r['tested']=='1'],['057'])
            path.write_text(header+line+line)
            with self.assertRaisesRegex(ValueError,'duplicate'):
                audit.report(self.build,INVENTORY,path)
            path.write_text(header+'mix\t287+299\truns.md\n')
            with self.assertRaisesRegex(ValueError,'unpublished'):
                audit.report(self.build,INVENTORY,path)


if __name__=='__main__':
    if len(sys.argv)==3:
        CATALOG,INVENTORY = map(Path,sys.argv[1:])
        del sys.argv[1:]
    unittest.main()
