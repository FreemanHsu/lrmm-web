import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import audit


def sample():
    _,schema=audit.parse()
    d={'format':audit.FORMAT,'hashes':{k:'ab'*32 for k in [*audit.TABLES,'rules']}}
    for k,s in schema.items():
        d[k]=dict.fromkeys(s,0)
    d['stats'].update(characters=2,operations=4,trade=1,revival=1,simultaneous=1,combat_gp=20,revival_gp=20)
    return d


class Evidence(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(dir=audit.ROOT)
        self.addCleanup(t.cleanup)
        self.a,self.b=(Path(t.name)/s for s in ('before','after'))
        self.d=sample()
        self.a.write_text(json.dumps(self.d))

    def cli(self,*args):
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            status=audit.main(list(map(str,args)))
        return status,json.loads(out.getvalue())

    def test_roundtrip_and_required_activity(self):
        self.b.write_text(json.dumps(self.d,sort_keys=True,indent=2))
        self.assertEqual(self.cli('compare',self.a,self.b,'--require','simultaneous')[0],0)
        status,info=self.cli('verify',self.a,'--require','craft')
        self.assertEqual((status,info['failures']),(1,['missing.craft']))

    def test_restored_drift_each_table(self):
        for field in self.d['hashes']:
            d=copy.deepcopy(self.d)
            d['hashes'][field]='fe'*32
            self.b.write_text(json.dumps(d))
            status,info=self.cli('compare',self.a,self.b)
            self.assertEqual((status,info['failures']),(1,['changed.'+field]))

    def test_restored_totals_drift(self):
        self.d['stats']['revival_gp']+=1
        self.b.write_text(json.dumps(self.d))
        self.assertEqual(self.cli('compare',self.a,self.b)[1]['failures'],['changed.revival_gp'])

    def test_same_bad_snapshot_is_not_success(self):
        for field in self.d['checks']:
            d=copy.deepcopy(self.d)
            d['checks'][field]=1
            self.b.write_text(json.dumps(d))
            self.assertEqual(self.cli('compare',self.b,self.b)[0],1)

    def test_fresh_db_requires_complete_history(self):
        self.d['stats']['mix_without_history']=1
        self.b.write_text(json.dumps(self.d))
        self.assertEqual(self.cli('verify',self.b)[0],0)
        self.assertEqual(self.cli('compare',self.b,self.b,'--fresh')[0],1)

    def test_empty_rejected(self):
        self.d['stats']['operations']=0
        self.b.write_text(json.dumps(self.d))
        self.assertEqual(self.cli('verify',self.b)[0],1)

    def test_raw_snapshot_and_invalid_schema(self):
        for field,k,v in [('stats','account','sensitive'),('checks','raw_state',{}),('stats','trade',True),
                          ('checks','grant_state',-1),('hashes','progress','sensitive'),('stats','operations',0.5)]:
            d=copy.deepcopy(self.d)
            d[field][k]=v
            self.b.write_text(json.dumps(d))
            with self.assertRaises(ValueError):
                audit.read(self.b)
        self.b.write_text(self.a.read_text().replace('"operations":','"operations": 1, "operations":'))
        with self.assertRaises(ValueError):
            audit.read(self.b)
        del self.d['checks']['paid_actions']
        self.b.write_text(json.dumps(self.d))
        with self.assertRaises(ValueError):
            audit.read(self.b)

    def test_numeric_sql_only(self):
        for v in ('1); DROP TABLE x',True,-1,2**31):
            with self.assertRaises(ValueError):
                audit.values([(v,)])

    def test_read_only_sql(self):
        with mock.patch.object(audit,'config',return_value={key:'VALUES (1)' for key in ('CRAFT','ENHANCE','CORES','RECIPES','SPECIES','QUESTS')}):
            sql=audit.render(self.a,self.a)
        self.assertIn('REPEATABLE READ READ ONLY',sql)
        self.assertIn('VERBOSITY sqlstate',sql)
        self.assertNotRegex(sql,r'(?i)\b(insert|update|delete|truncate|copy|drop|alter|create|accounts|login_leases|password_hash|social_messages)\b')
        self.assertNotRegex(sql,r"to_jsonb\('[0-9a-f]{64}'\)")
        self.assertNotRegex(sql,r'@[A-Z]+@')
        self.assertTrue(sql.rstrip().endswith('COMMIT;'))


if __name__=='__main__':
    unittest.main()
