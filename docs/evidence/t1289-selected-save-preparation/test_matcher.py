"""Finite pure tests; SQL rows are explicitly synthetic, never queried."""
import ast,json,unittest
from copy import deepcopy
from pathlib import Path
import selected_save_matcher as m
HERE=Path(__file__).parent


def synthetic_rows(e):
    prefix=[1,0,0,e['final_gold'],1,5,0,0,1]
    return [prefix+[0,r['slot']]+[r[k] for k in m.FIELDS]+[serial]
            for r,serial in zip(e['expected_by_socket'].values(),(0,0,101,102,(1<<64)-1))]


class MatcherTests(unittest.TestCase):
    def setUp(self):
        self.expected=json.loads((HERE/'expected-candidate-from-actual824.json').read_text())
        self.rows=synthetic_rows(self.expected)

    def test_query_exact_evasion_substitution_and_pure_import(self):
        source=(HERE.parents[1]/'tools/check_enchant_result_save.py').read_text()
        tree=ast.parse(source)
        original=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='EVASION_QUERY')
        self.assertEqual(m.QUERY,original.replace('877','878').replace('LIMIT 5;','LIMIT 6;'))
        self.assertEqual(m.QUERY+'\n',(HERE/'query.sql').read_text())
        self.assertEqual(m.ALLOWED_QUERIES,(m.QUERY,));self.assertEqual(len(m.COLUMNS),19)
        self.assertTrue(m.QUERY.endswith('LIMIT 6;'));self.assertEqual(m.QUERY.count(';'),1)
        tree=ast.parse((HERE/'selected_save_matcher.py').read_text())
        self.assertFalse(any(isinstance(n,(ast.Import,ast.ImportFrom)) for n in ast.walk(tree)))
        for n in tree.body:
            if not isinstance(n,ast.FunctionDef):self.assertFalse(any(isinstance(x,ast.Call) for x in ast.walk(n)))

    def test_all_five_exact_records_order_and_immutability(self):
        frozen=deepcopy((self.rows,self.expected))
        self.assertTrue(m.matching_rows(self.rows,self.expected))
        self.assertTrue(m.matching_rows(self.rows[::-1],self.expected))
        self.assertEqual((self.rows,self.expected),frozen)

    def test_wrong_owner_gold_duplicates_cross_socket_residual_and_every_field(self):
        for pos in range(5):
            for column in range(18):
                rows=deepcopy(self.rows);rows[pos][column]+=1
                self.assertFalse(m.matching_rows(rows,self.expected),(pos,column))
        for rows in ([],self.rows[:4],self.rows+[self.rows[0]],[self.rows[0]]*5):
            self.assertFalse(m.matching_rows(rows,self.expected))
        # Even a count-zero878 ghost anywhere is rejected by row count; positive
        # hidden878 by total sum; unrelated item at a selected address by socket_rows.
        for rows_col,total_col in ((1,0),(1,1),(0,1)):
            rows=deepcopy(self.rows)
            for row in rows:row[6:8]=[rows_col,total_col]
            self.assertFalse(m.matching_rows(rows,self.expected))

    def test_true_integer_and_complete_row_shape(self):
        for col in range(19):
            for v in (True,float(self.rows[0][col]),str(self.rows[0][col]),None):
                rows=deepcopy(self.rows);rows[0][col]=v
                self.assertFalse(m.matching_rows(rows,self.expected),(col,v))
        for rows in (tuple(self.rows),[tuple(r) for r in self.rows],
                     [self.rows[0][:-1]]+self.rows[1:],[self.rows[0]+[0]]+self.rows[1:]):
            self.assertFalse(m.matching_rows(rows,self.expected))

    def test_expected_cannot_widen_fixed_item_slot_or_field_scope(self):
        for key,record in self.expected['expected_by_socket'].items():
            for field in record:
                e=deepcopy(self.expected);e['expected_by_socket'][key][field]+=1
                self.assertFalse(m.matching_rows(synthetic_rows(e),e),(key,field))
            for v in (None,{},dict(record,extra=0),dict(record,count=True)):
                e=deepcopy(self.expected);e['expected_by_socket'][key]=v
                self.assertFalse(m.matching_rows(self.rows,e))
        for v in (None,True,1<<32,-1):
            e=deepcopy(self.expected);e['final_gold']=v
            self.assertFalse(m.matching_rows(self.rows,e))
        e=deepcopy(self.expected);e['extra']=0;self.assertFalse(m.matching_rows(self.rows,e))

    def test_serial_uint64_new_observation_only(self):
        for serial in (0,1,(1<<64)-1):
            rows=deepcopy(self.rows);rows[4][18]=serial
            self.assertTrue(m.matching_rows(rows,self.expected))
            result=m.serial_observations(rows,self.expected)
            self.assertEqual(next(x for x in result if x['socket_num']==21)['serial_decimal'],str(serial))
            self.assertTrue(all(x['provenance']=='newly_observed_no_wire_preimage' for x in result))
        for serial in (-1,1<<64,True,1.0,None):
            rows=deepcopy(self.rows);rows[4][18]=serial
            self.assertFalse(m.matching_rows(rows,self.expected))
            with self.assertRaises(ValueError):m.serial_observations(rows,self.expected)


if __name__=='__main__':unittest.main()
