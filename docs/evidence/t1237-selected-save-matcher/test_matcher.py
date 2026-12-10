"""Synthetic SQL rows, using selected expected values from audited actual815."""
import hashlib,json,unittest
from copy import deepcopy
from pathlib import Path
import selected_save_matcher as m
ROOT=Path(__file__).resolve().parents[2]


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def expected_actual():
    report_path=ROOT/'var/t1227-actual01/report.json'
    report=json.loads(report_path.read_text());audit=json.loads((report_path.parent/'root-audit.json').read_text())
    assert report['status']=='failed' and audit['original_status']=='failed'
    assert audit['status']=='root_synergy_upgrade_verified' and audit['report_sha256']==sha(report_path)
    assert audit['raw_sha256']==report['raw_sha256']==sha(report_path.parent/'packets.ndjson')
    assert audit['normal_close_verified'] is True
    states=[q['state'] for q in report['steps'] if q['step']=='root_failed_current']
    assert len(states)==1 and states[0]['epoch']==815
    world=states[0]['world'];expected=dict(final_gold=world['player']['gold'],
        material=deepcopy(world['inventory']['pocket']['14']),target=deepcopy(world['inventory']['equipment']['6']))
    assert expected['final_gold']==4164079835 and expected['material']['count']==93 and expected['target']['synergy_level']==25
    return expected


def synthetic_rows(expected):
    material=expected['material'];n=1+int(material is not None)
    prefix=[1,0,0,expected['final_gold'],1,n,int(material is not None),material['count'] if material else 0,1]
    records=[(2,expected['target'],(1<<64)-1)]
    if material:records.insert(0,(0,material,0))
    return [prefix+[storage,record['slot']]+[record[k]for k in m.FIELDS]+[serial]for storage,record,serial in records]


class MatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.actual=expected_actual()

    def setUp(self):self.expected=deepcopy(self.actual);self.rows=synthetic_rows(self.expected)

    def test_fixed_query_and_columns(self):
        design=json.loads((ROOT/'docs/evidence/t1232-selected-save-design/query-design.json').read_text())
        self.assertEqual(m.QUERY,design['query']);self.assertEqual(list(m.COLUMNS),design['columns'])
        self.assertEqual(hashlib.sha256(m.QUERY.encode()).hexdigest(),design['query_sha256'])
        self.assertEqual(m.ALLOWED_QUERIES,(m.QUERY,));self.assertTrue(m.QUERY.endswith('LIMIT 3;'))
        self.assertEqual(len(m.COLUMNS),19);self.assertFalse(any(c in m.QUERY for c in '\n\r\0'))

    def test_actual_expected_synthetic_sql_and_nonmutation(self):
        before=deepcopy((self.rows,self.expected));self.assertTrue(m.matching_rows(self.rows,self.expected))
        self.assertTrue(m.matching_rows(list(reversed(self.rows)),self.expected))
        self.assertEqual((self.rows,self.expected),before)

    def test_last_material_consumed(self):
        self.expected['material']=None;rows=synthetic_rows(self.expected)
        self.assertTrue(m.matching_rows(rows,self.expected))
        for column in (5,6,7):
            bad=deepcopy(rows);bad[0][column]+=1;self.assertFalse(m.matching_rows(bad,self.expected))
        self.assertFalse(m.matching_rows(self.rows,self.expected))

    def test_dynamic_material_slot(self):
        self.expected['material']['slot']=79
        self.assertTrue(m.matching_rows(synthetic_rows(self.expected),self.expected))
        self.assertFalse(m.matching_rows(self.rows,self.expected))

    def test_missing_duplicate_third_and_truncated_rows(self):
        for rows in ([],self.rows[:1],[self.rows[0],self.rows[0]],self.rows+[self.rows[0]],self.rows*2,
                     [self.rows[0][:-1],self.rows[1]],tuple(self.rows),[tuple(self.rows[0]),self.rows[1]]):
            self.assertFalse(m.matching_rows(rows,self.expected))

    def test_every_sql_column_strict_integer(self):
        for ri in range(2):
            for column in range(19):
                for value in (True,False,float(self.rows[ri][column]),str(self.rows[ri][column]),None):
                    with self.subTest(row=ri,column=column,value=repr(value)):
                        bad=deepcopy(self.rows);bad[ri][column]=value;self.assertFalse(m.matching_rows(bad,self.expected))

    def test_every_nonserial_sql_field_mismatch(self):
        for ri in range(2):
            for column in range(18):
                with self.subTest(row=ri,column=column):
                    bad=deepcopy(self.rows);bad[ri][column]+=1;self.assertFalse(m.matching_rows(bad,self.expected))

    def test_expected_shape_types_bounds_and_seven_fields(self):
        for key in ('material','target'):
            for field,value in self.expected[key].items():
                for wrong in (True,float(value),str(value),-1,1<<65):
                    bad=deepcopy(self.expected);bad[key][field]=wrong
                    self.assertFalse(m.matching_rows(self.rows,bad))
            for field in self.expected[key]:
                bad=deepcopy(self.expected);del bad[key][field];self.assertFalse(m.matching_rows(self.rows,bad))
            bad=deepcopy(self.expected);bad[key]['serial']=0;self.assertFalse(m.matching_rows(self.rows,bad))
        for value in (True,4164079835.0,-1,1<<32,None):
            bad=deepcopy(self.expected);bad['final_gold']=value;self.assertFalse(m.matching_rows(self.rows,bad))
        for bad in (None,[],{},dict(self.expected,extra=1)):
            self.assertFalse(m.matching_rows(self.rows,bad))

    def test_serial_uint64_exact_decimal_no_uniqueness_assumption(self):
        for value in (0,(1<<53)+1,(1<<63),(1<<64)-1):
            rows=deepcopy(self.rows)
            for row in rows:row[-1]=value
            self.assertTrue(m.matching_rows(rows,self.expected))
            observed=m.serial_observations(rows,self.expected)
            self.assertTrue(all(v['serial_decimal']==str(value)for v in observed))
            self.assertTrue(all(v['provenance']=='newly_observed_no_wire_preimage'for v in observed))
        for value in (-1,1<<64,True,float(1<<63)):
            bad=deepcopy(self.rows);bad[0][-1]=value;self.assertFalse(m.matching_rows(bad,self.expected))
            with self.assertRaises(ValueError):m.serial_observations(bad,self.expected)

    def test_wrong_socket_owner_hero_and_aggregates(self):
        for row_index,column,value in ((0,9,1),(0,10,15),(1,9,0),(1,10,5),(0,0,2),(1,1,1),
                                      (0,2,1),(0,4,2),(1,5,3),(1,6,2),(0,7,94),(1,8,2)):
            bad=deepcopy(self.rows);bad[row_index][column]=value
            self.assertFalse(m.matching_rows(bad,self.expected))


if __name__=='__main__':unittest.main(verbosity=2)
