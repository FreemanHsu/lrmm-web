"""Synthetic SQL rows only; actual expectation is extracted separately from raw receipts."""
from copy import deepcopy
from pathlib import Path
import ast,hashlib,json,unittest
import selected_save_matcher as m
HERE=Path(__file__).parent

def rows_for(e):
 prefix=[1,0,0,e['final_gold'],1,2,1,86,1]
 return [prefix+[storage,r['slot']]+[r[k]for k in m.FIELDS]+[serial]
         for storage,r,serial in ((0,e['material'],0),(2,e['target'],(1<<64)-1))]

class Tests(unittest.TestCase):
 def setUp(self):
  self.expected=json.loads((HERE/'expected-from-actual819.json').read_text());self.rows=rows_for(self.expected)
 def test_fixed_sql_and_purity(self):
  old=(HERE.parent/'t1237/selected_save_matcher.py').read_text()
  tree=ast.parse(old);query=next(ast.literal_eval(n.value)for n in tree.body if isinstance(n,ast.Assign)and n.targets[0].id=='QUERY')
  self.assertEqual(m.QUERY,query.replace('1018','1027').replace('9004','9003'))
  self.assertEqual(m.ALLOWED_QUERIES,(m.QUERY,));self.assertEqual(len(m.COLUMNS),19)
  self.assertEqual(m.QUERY+'\n',(HERE/'query.sql').read_text());self.assertTrue(m.QUERY.endswith('LIMIT 3;'))
  self.assertFalse(any(c in m.QUERY for c in '\n\r\0'));self.assertLess(len(m.QUERY.encode()),12000)
  tree=ast.parse((HERE/'selected_save_matcher.py').read_text())
  self.assertFalse(any(isinstance(n,(ast.Import,ast.ImportFrom))for n in ast.walk(tree)))
  for n in tree.body:
   if not isinstance(n,ast.FunctionDef):self.assertFalse(any(isinstance(x,ast.Call)for x in ast.walk(n)))
 def test_exact_rows_nonmutation_and_order_independence(self):
  original=deepcopy((self.rows,self.expected));self.assertTrue(m.matching_rows(self.rows,self.expected))
  self.assertTrue(m.matching_rows(self.rows[::-1],self.expected));self.assertEqual((self.rows,self.expected),original)
 def test_missing_duplicate_extra_socket_overflow_and_shape(self):
  for rows in ([],self.rows[:1],self.rows+[self.rows[0]],[self.rows[0]]*2,tuple(self.rows),[tuple(self.rows[0]),self.rows[1]],[self.rows[0][:-1],self.rows[1]]):
   self.assertFalse(m.matching_rows(rows,self.expected))
  for index in range(18):
   for pos in (0,1):
    bad=deepcopy(self.rows);bad[pos][index]+=1;self.assertFalse(m.matching_rows(bad,self.expected),(pos,index))
 def test_true_integer_all19_columns(self):
  for index in range(19):
   for badvalue in (True,float(self.rows[0][index]),str(self.rows[0][index]),None):
    bad=deepcopy(self.rows);bad[0][index]=badvalue;self.assertFalse(m.matching_rows(bad,self.expected),(index,badvalue))
 def test_expected_complete_fixed_actual_records(self):
  for group in ('material','target'):
   for key in self.expected[group]:
    for value in (True,float(self.expected[group][key]),None,-1):
     e=deepcopy(self.expected);e[group][key]=value;self.assertFalse(m.matching_rows(self.rows,e))
   e=deepcopy(self.expected);e[group].pop('option');self.assertFalse(m.matching_rows(self.rows,e))
   e=deepcopy(self.expected);e[group]['extra']=0;self.assertFalse(m.matching_rows(self.rows,e))
  for key,value in (('final_gold',True),('final_gold',1<<32),('material',None)):
   e=deepcopy(self.expected);e[key]=value;self.assertFalse(m.matching_rows(self.rows,e))
  for group,key,value in (('material','slot',79),('material','count',85),('target','slot',6),('target','synergy_level',24)):
   e=deepcopy(self.expected);e[group][key]=value;self.assertFalse(m.matching_rows(rows_for(e),e))
 def test_serial_is_only_new_exact_uint64(self):
  for serial in (0,1,9007199254740993,(1<<64)-1):
   rows=deepcopy(self.rows);rows[0][18]=rows[1][18]=serial
   self.assertTrue(m.matching_rows(rows,self.expected))
   self.assertEqual([x['serial_decimal']for x in m.serial_observations(rows,self.expected)],[str(serial)]*2)
   self.assertTrue(all(x['provenance']=='newly_observed_no_wire_preimage'for x in m.serial_observations(rows,self.expected)))
  for serial in (-1,1<<64,True,1.0,'1',None):
   rows=deepcopy(self.rows);rows[0][18]=serial;self.assertFalse(m.matching_rows(rows,self.expected))
   with self.assertRaises(ValueError):m.serial_observations(rows,self.expected)
 def test_preparation_does_not_claim_actual_acceptance(self):
  r=json.loads((HERE/'actual-references.json').read_text())
  self.assertEqual(r['status'],'prepared_pending_actual_audit');self.assertEqual(r['original_status'],'failed')
  self.assertFalse(r['sql_executed']);self.assertFalse(r['actual_acceptance']);self.assertFalse(r['selected_save_verified'])
  self.assertEqual([x['kind']for x in r['proofs']],['unequip','synergy_upgrade','equip'])
  self.assertTrue(all(x['original_source_replay']and not x['sse_floor_independently_verified']for x in r['proofs']))

if __name__=='__main__':unittest.main(verbosity=2)
