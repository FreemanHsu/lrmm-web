"""Pure matching synthetic result rows only; no database or transport."""
import ast,hashlib,json,unittest
from copy import deepcopy
from pathlib import Path
import matcher_design as m
ROOT=Path(__file__).resolve().parents[2]


class ConfigurationTests(unittest.TestCase):
    def setUp(self):self.rows=[list(r)for r in m.EXPECTED_ROWS]

    def test_exact_original_fields_not_current_query(self):
        a=json.loads((ROOT/'docs/evidence/t1233-next1027-source/source-index.json').read_text())
        b=json.loads((ROOT/'var/t1240/evidence.json').read_text())
        fields=m.BRANCH_COLUMNS[str(m.MARKERS[0])][1:50]
        self.assertEqual(self.rows[0][1:50],[int(a['item_row']['fields'][k])for k in fields])
        self.assertEqual(self.rows[0][50:],[1,len(a['item_row']['effects'])])
        fields=m.BRANCH_COLUMNS[str(m.MARKERS[1])][1:19]
        self.assertEqual(self.rows[1][1:19],[int(b['item9003']['fields'][k])for k in fields])
        self.assertEqual(self.rows[2][1:4],[0,b['checks']['hero_mask'],1])
        self.assertTrue(m.matches(self.rows))

    def test_unordered_and_no_mutation(self):
        before=deepcopy(self.rows);self.assertTrue(m.matches(list(reversed(self.rows))))
        self.assertEqual(self.rows,before)

    def test_missing_duplicate_extra_unknown_marker(self):
        for bad in ([],self.rows[:2],self.rows[:2]+[self.rows[1]],self.rows+[self.rows[0]],self.rows*2):
            self.assertFalse(m.matches(bad))
        bad=deepcopy(self.rows);bad[0][0]=1018;self.assertFalse(m.matches(bad))

    def test_all_cells_true_integer_and_null_sentinel(self):
        for r in range(3):
            for c in range(m.WIDTH):
                for value in (True,False,float(self.rows[r][c]),str(self.rows[r][c]),None,-1,1<<32):
                    with self.subTest(row=r,column=c,value=repr(value)):
                        bad=deepcopy(self.rows);bad[r][c]=value;self.assertFalse(m.matches(bad))

    def test_every_field_including_padding_must_match(self):
        for r in range(3):
            for c in range(m.WIDTH):
                bad=deepcopy(self.rows);bad[r][c]+=1;self.assertFalse(m.matches(bad))

    def test_hidden_duplicate_count_and_effect_count(self):
        for r,c in ((0,50),(1,19),(2,3)):
            bad=deepcopy(self.rows);bad[r][c]=2;self.assertFalse(m.matches(bad))
        bad=deepcopy(self.rows);bad[0][51]=1;self.assertFalse(m.matches(bad))

    def test_wrong_width_and_containers(self):
        for bad in (None,{},tuple(self.rows),[tuple(self.rows[0]),*self.rows[1:]],
                    [self.rows[0][:-1],*self.rows[1:]],[self.rows[0]+[0],*self.rows[1:]]):
            self.assertFalse(m.matches(bad))

    def test_query_transport_shape_and_fixed_scope(self):
        query=(ROOT/'var/t1241/query.sql').read_text().removesuffix('\n')
        self.assertEqual(query,m.QUERY);self.assertEqual(m.ALLOWED_QUERIES,(query,))
        self.assertTrue(query.startswith('SELECT '));self.assertTrue(query.endswith('LIMIT 4;'))
        self.assertLess(len(query.encode()),12000);self.assertEqual(query.count(';'),1)
        self.assertFalse(any(ch in query for ch in '\n\r\0'))
        self.assertEqual(query.count(' UNION ALL '),2);self.assertEqual(query.count('LIMIT 2'),6)
        for text in ('gamedata','u_hero','u_item','information_schema','9004','1018'):
            self.assertNotIn(text,query)
        for text in ('WHERE i.idx=1027','WHERE i.idx=9003','WHERE h.type=0','WHERE item_idx=1027'):
            self.assertIn(text,query)
        design=json.loads((ROOT/'var/t1241/query-design.json').read_text())
        self.assertEqual(hashlib.sha256(query.encode()).hexdigest(),design['query_sha256'])
        self.assertIsNone(design['actual_rows']);self.assertIs(design['query_executed'],False)

    def test_module_import_has_no_transport_or_io(self):
        tree=ast.parse((ROOT/'var/t1241/matcher_design.py').read_text())
        self.assertTrue(all(isinstance(n,(ast.Expr,ast.Assign,ast.FunctionDef))for n in tree.body))
        self.assertFalse(any(isinstance(n,(ast.Import,ast.ImportFrom))for n in ast.walk(tree)))
        for n in tree.body:
            if isinstance(n,ast.Assign):self.assertFalse(any(isinstance(x,ast.Call)for x in ast.walk(n)))


if __name__=='__main__':unittest.main(verbosity=2)
