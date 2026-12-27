"""11C02. The restore only sees the pending state of its own backup."""
import json
from pathlib import Path
import tempfile
import unittest
from .recovery import match_archive, extra_sql, audit_sql
from .source_catalog import prior_edition, source_catalog


class CheckArchive(unittest.TestCase):
    def setUp(self):
        self.old = [dict(seq=1,claim='old')]
        done = dict(seq=2,claim='two',local=True,action='backup',at=12,end=18,
                    status='success',archive='file',dest='')
        self.source = self.old+[done,dict(done,seq=3,claim='three',action='restore',dest='folder')]
        self.recovered = self.old+[dict(done,status='pending',end=0,archive='')]

    def check(self):
        match_archive(self.old,self.source,self.recovered,'file','folder')

    def test_exact(self):
        self.check()

    def test_missing_receipt(self):
        self.source.pop()
        with self.assertRaises(ValueError):
            self.check()

    def test_unknown_side_effect(self):
        self.recovered.append(self.source[-1])
        with self.assertRaises(ValueError):
            self.check()

    def test_old_changes(self):
        self.recovered[0] = dict(seq=1,claim='other')
        with self.assertRaises(AssertionError):
            self.check()

    def test_new_changes(self):
        for field,value in [('status','success'), ('end',25), ('claim','other'), ('local',False)]:
            with self.subTest(field=field):
                original = self.recovered[-1]
                self.recovered[-1] = dict(original,**{field:value})
                with self.assertRaises(AssertionError):
                    self.check()
                self.recovered[-1] = original

    def test_projections(self):
        self.assertNotIn('operator_requests',extra_sql())
        self.assertIn('login_leases',extra_sql())
        with self.assertRaises(AssertionError):
            audit_sql()  # A field publication cannot authorize a client-11 audit.
        prior = prior_edition(source_catalog())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'v010.json'
            path.write_bytes((json.dumps(prior, ensure_ascii=False, indent=2)+'\n').encode())
            sql = audit_sql(path)
            self.assertNotIn('COMMIT;',sql)
            self.assertIn('trade_orders',sql)
            prior['catalog']['companions']['pets']['2'][1] += 1
            path.write_bytes((json.dumps(prior, ensure_ascii=False, indent=2)+'\n').encode())
            with self.assertRaises(AssertionError):
                audit_sql(path)
