"""Finite synthetic rows only; no SQL or transport import/execution."""
import ast,hashlib,unittest
from copy import deepcopy
from pathlib import Path
import matcher as m
HERE=Path(__file__).parent


def expected(slot=37,gold=123456789):
    # Synthetic GP and variable pocket address; neither is an actual expectation.
    records=[(1,8593,93,0,0,0,0,0),(15,876,9,0,0,0,0,0),
             (19,201,1,2,1,0,0,0),(20,201,1,4,1,0,0,0),
             (21,201,1,8,1,0,0,0),(22,201,1,16,1,0,0,0),
             (23,201,1,32,1,0,0,0),(slot,201,1,64,1,0,0,0)]
    return dict(final_gold=gold,expected_by_socket={f'0:{v[0]}':dict(zip(('slot',*m.FIELDS),v))for v in records})


def rows(e):
    return [[1,0,0,e['final_gold'],1,8,0,0,1,0,r['slot']]+[r[k]for k in m.FIELDS]+[0]
            for r in e['expected_by_socket'].values()]


class MatcherTests(unittest.TestCase):
    def test_only_fixed_query_exact_extension_and_pure_import(self):
        old=ast.parse((HERE.parent/'t1322/matcher.py').read_text())
        query=next(ast.literal_eval(n.value)for n in old.body if isinstance(n,ast.Assign)and isinstance(n.targets[0],ast.Name)and n.targets[0].id=='QUERY')
        self.assertEqual(m.QUERY,query.replace('(201,876,878,879,880,8593)','(201,876,878,879,880,881,8593)').replace('(878,879,880)','(878,879,880,881)').replace('LIMIT 8;','LIMIT 9;'))
        self.assertEqual(m.QUERY.count('j.item_idx IN (878,879,880,881)'),2)
        self.assertEqual(m.QUERY.count('item_idx IN (201,876,878,879,880,881,8593)'),2)
        self.assertEqual(m.QUERY.encode(),(HERE/'query.sql').read_bytes())
        self.assertEqual(hashlib.sha256(m.QUERY.encode()).hexdigest(),hashlib.sha256((HERE/'query.sql').read_bytes()).hexdigest())
        self.assertEqual(m.ALLOWED_QUERIES,(m.QUERY,));self.assertEqual(len(m.COLUMNS),19)
        self.assertTrue(m.QUERY.startswith('SELECT '));self.assertEqual(m.QUERY.count(';'),1);self.assertTrue(m.QUERY.endswith('LIMIT 9;'))
        tree=ast.parse((HERE/'matcher.py').read_text());self.assertFalse(any(isinstance(n,(ast.Import,ast.ImportFrom))for n in ast.walk(tree)))
        for n in tree.body:
            if not isinstance(n,ast.FunctionDef):self.assertFalse(any(isinstance(v,ast.Call)for v in ast.walk(n)))

    def test_dynamic_slot_and_root_gold_order_immutability(self):
        for slot in (0,37,79):
            for gold in (0,123456789,0xffffffff):
                e=expected(slot,gold);r=rows(e);original=deepcopy((r,e))
                self.assertTrue(m.matching_rows(r,e));self.assertTrue(m.matching_rows(r[::-1],e))
                self.assertEqual((r,e),original)

    def test_row_count_duplicate_owner_socket_residual_and_fields(self):
        e=expected();r=rows(e)
        for bad in ([],r[:7],r+[r[0]],[r[0]]*8):self.assertFalse(m.matching_rows(bad,e))
        for pos in (0,7):
            for col in range(18):
                bad=deepcopy(r);bad[pos][col]+=1
                self.assertFalse(m.matching_rows(bad,e),(pos,col))
        # Aggregates cover all sockets, including count-zero ghost materials.
        for count,total in ((1,0),(1,1),(0,1)):
            bad=deepcopy(r)
            for row in bad:row[6:8]=[count,total]
            self.assertFalse(m.matching_rows(bad,e))
        bad=deepcopy(r);bad[-1][9]=2;self.assertFalse(m.matching_rows(bad,e))

    def test_strict_numeric_and_19_column_shape(self):
        e=expected();r=rows(e)
        for col in range(19):
            for value in (True,float(r[0][col]),str(r[0][col]),None):
                bad=deepcopy(r);bad[0][col]=value
                self.assertFalse(m.matching_rows(bad,e),(col,value))
        for bad in (tuple(r),[tuple(v)for v in r],[r[0][:-1]]+r[1:],[r[0]+[0]]+r[1:]):
            self.assertFalse(m.matching_rows(bad,e))

    def test_seven_old_complete_records_cannot_be_redefined(self):
        e=expected()
        for key in m._FIXED:
            for field in ('slot',*m.FIELDS):
                bad=deepcopy(e);bad['expected_by_socket'][key][field]+=1
                self.assertFalse(m.matching_rows(rows(bad),bad),(key,field))
        for value in (True,1.0,None,-1,1<<32):
            bad=deepcopy(e);bad['final_gold']=value;self.assertFalse(m.matching_rows(rows(bad),bad))

    def test_new_target_strict_slot_complete_fields_and_no_overlap(self):
        e=expected()
        for slot in (-1,80,True,37.0,'37',None,1,15,19,20,21,22,23):
            bad=deepcopy(e);record=bad['expected_by_socket'].pop('0:37');record['slot']=slot;bad['expected_by_socket'][f'0:{slot}']=record
            self.assertFalse(m.matching_rows(rows(bad),bad),slot)
        for field in m.FIELDS:
            for value in (True,float(e['expected_by_socket']['0:37'][field]),None,e['expected_by_socket']['0:37'][field]+1):
                bad=deepcopy(e);bad['expected_by_socket']['0:37'][field]=value
                self.assertFalse(m.matching_rows(rows(bad),bad),(field,value))
        for key in ('0:037','2:37',37):
            bad=deepcopy(e);bad['expected_by_socket'][key]=bad['expected_by_socket'].pop('0:37')
            self.assertFalse(m.matching_rows(rows(bad),bad))
        for record in (None,{},dict(e['expected_by_socket']['0:37'],extra=0)):
            bad=deepcopy(e);bad['expected_by_socket']['0:37']=record;self.assertFalse(m.matching_rows(rows(e),bad))
        bad=deepcopy(e);bad['extra']=0;self.assertFalse(m.matching_rows(rows(e),bad))
        bad=deepcopy(e);bad['expected_by_socket'].pop('0:37');self.assertFalse(m.matching_rows(rows(e),bad))
        bad=deepcopy(e);bad['expected_by_socket']['0:38']=dict(bad['expected_by_socket']['0:37'],slot=38);self.assertFalse(m.matching_rows(rows(bad),bad))

    def test_new_serial_uint64_only_no_continuity_or_uniqueness(self):
        e=expected();r=rows(e)
        for serial in (0,1,(1<<64)-1):
            bad=deepcopy(r)
            for row in bad:row[18]=serial
            self.assertTrue(m.matching_rows(bad,e))
            observation=m.serial_observations(bad,e)
            self.assertTrue(all(x['serial_decimal']==str(serial)and x['provenance']=='newly_observed_no_wire_preimage'for x in observation))
        for serial in (-1,1<<64,True,1.0,None):
            bad=deepcopy(r);bad[-1][18]=serial;self.assertFalse(m.matching_rows(bad,e))
            with self.assertRaises(ValueError):m.serial_observations(bad,e)


if __name__=='__main__':unittest.main()
