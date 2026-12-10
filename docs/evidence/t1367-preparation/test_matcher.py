"""Pure synthetic row failures and archived-source checks; zero SQL execution."""
import ast,copy,json,unittest
from pathlib import Path
from matcher import FIELDS,EXPECTED,QUERY,ALLOWED_QUERIES,expected_rows,classify_rows

class Fixed807(unittest.TestCase):
    def test_exact_and_copy(self):
        rows=expected_rows();self.assertTrue(classify_rows(rows));rows[0][0]=806
        self.assertFalse(classify_rows(rows));self.assertEqual(expected_rows()[0][0],807)
    def test_all_columns_matter(self):
        self.assertEqual(len(FIELDS),27)
        for i in range(27):
            with self.subTest(column=FIELDS[i]):
                rows=expected_rows();rows[0][i]+=1;self.assertFalse(classify_rows(rows))
    def test_missing_duplicate_overlimit(self):
        for rows in ([],expected_rows()*2,expected_rows()*3,None,{},tuple(expected_rows())):
            self.assertFalse(classify_rows(rows))
    def test_exact_types_and_width(self):
        for value in (True,False,None,1.0,'1',-1,2**64):
            for index in (0,1,21,22,23,24,25,26):
                rows=expected_rows();rows[0][index]=value;self.assertFalse(classify_rows(rows))
        self.assertFalse(classify_rows([list(EXPECTED[:-1])]))
        self.assertFalse(classify_rows([list(EXPECTED)+( [0] )]))
        self.assertFalse(classify_rows([EXPECTED]))
    def test_absent_or_duplicate_effect_projection(self):
        for item_count,effect_count in ((0,1),(2,1),(9,1),(1,0),(1,2),(1,99)):
            rows=expected_rows();rows[0][22:24]=[item_count,effect_count];self.assertFalse(classify_rows(rows))
        rows=expected_rows();rows[0][23:]=[0,-1,-1,-1];self.assertFalse(classify_rows(rows))
        rows=expected_rows();rows[0][24:]=[5,201,23017];self.assertFalse(classify_rows(rows))
    def test_fixed_query_interface(self):
        self.assertEqual(ALLOWED_QUERIES,(QUERY,))
        self.assertEqual((Path(__file__).parent/'query.sql').read_text(),QUERY+'\n')
        self.assertEqual(QUERY.count('COALESCE('),25)
        self.assertIn('LEFT JOIN S_Data.s_ItemEffectiveData e ON e.item_idx=i.idx',QUERY)
        self.assertIn('(SELECT COUNT(*) FROM S_Data.s_ItemEffectiveData ec WHERE ec.item_idx=807)',QUERY)
        self.assertIn('(SELECT COUNT(*) FROM S_Data.s_item ic WHERE ic.idx=807)',QUERY)
        self.assertTrue(QUERY.endswith('WHERE i.idx=807 LIMIT 2;'))
        self.assertNotIn('gamedata',QUERY);self.assertNotIn('\n',QUERY)
        self.assertEqual(QUERY.count(';'),1);self.assertLess(len(QUERY.encode()),12000)
        tree=ast.parse((Path(__file__).parent/'matcher.py').read_text())
        self.assertFalse(any(isinstance(n,(ast.Import,ast.ImportFrom)) for n in ast.walk(tree)))
        self.assertTrue(all(isinstance(n,(ast.Assign,ast.FunctionDef,ast.Expr)) for n in tree.body))
        for n in tree.body:
            if isinstance(n,ast.Assign):self.assertFalse(any(isinstance(q,ast.Call) for q in ast.walk(n)))
    def test_original22_and_historical_effect(self):
        root=Path('/Users/jun/Repos/lrmm-web')
        src=json.loads((root/'docs/evidence/t783-dye-item-source.json').read_text())
        row=next(x for x in src['rows'] if x['item']==807)
        self.assertEqual(list(EXPECTED[:22]),[int(row['item_row'][f]) for f in FIELDS[:22]])
        historical=json.loads((root/'docs/evidence/t784-dye-config-01.json').read_text())
        self.assertEqual(next(r for r in historical['rows'] if r[0]==807)[11:],[807,5,200,23017,1,1])
        self.assertEqual(list(EXPECTED[22:]),[1,1,5,200,23017])

if __name__=='__main__':unittest.main(verbosity=2)
