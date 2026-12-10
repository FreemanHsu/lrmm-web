"""Synthetic pure selected-data checks; no actual808 or SQL."""
import ast,copy,json,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
T=ast.parse((HERE/'selected_save_draft.py').read_text())
assert all(isinstance(n,(ast.Assign,ast.FunctionDef,ast.Expr)) for n in T.body)
assert not any(isinstance(n,(ast.Import,ast.ImportFrom)) for n in ast.walk(T))
M={};exec(compile(T,'selected_save_draft.py','exec'),M)
def expectation():
    return dict(final_gold=543210,source_slot=17,protected8326=dict(slot=4,item=8326,count=1,option=0,option_level=0,duration=10800,synergy=0,synergy_level=0))
class DraftTests(unittest.TestCase):
    def test_unbound_fixed_query_and_minimal_807_delta(self):
        self.assertIsNone(M['EXPECTED']);self.assertEqual(M['BINDING_STATUS'],'unbound_no_actual808_result')
        self.assertIsNone(json.loads((HERE/'expected-rows.json').read_text()))
        template=json.loads((HERE/'expected-template.json').read_text())
        self.assertFalse(M['matching_rows']([],template))
        q=M['QUERY_TEMPLATE'];self.assertEqual(q,(HERE/'query.sql').read_text().strip())
        self.assertEqual(q.count('{ACTUAL_SOURCE_SLOT}'),2)
        self.assertTrue(q.endswith("WHERE h.id_idx=1 AND h.hero_order=2 AND h.hero_type=0 AND BINARY h.name=BINARY '1707120702' LIMIT 2;"))
        self.assertEqual(q.count('x.item_idx=808'),2);self.assertEqual(q.count('x.item_idx=807'),2)
        # Exact old query + closed 808 material + two 807 absence columns.
        old=ast.parse((HERE.parent/'t1382/selected_save_draft.py').read_text())
        oldq=next(ast.literal_eval(n.value) for n in old.body if isinstance(n,ast.Assign) and n.targets[0].id=='QUERY_TEMPLATE')
        extra=",(SELECT COUNT(*) FROM gamedata.u_item x WHERE x.id_idx=1 AND x.hero_order=2 AND x.item_idx=807),(SELECT COALESCE(SUM(x.`count`),0) FROM gamedata.u_item x WHERE x.id_idx=1 AND x.hero_order=2 AND x.item_idx=807)"
        self.assertEqual(q,oldq.replace('x.item_idx=807','x.item_idx=808').replace(' FROM gamedata.u_hero h LEFT JOIN',extra+' FROM gamedata.u_hero h LEFT JOIN'))
    def test_full_row_and_absence_fields(self):
        e=expectation();rows=M['expected_rows'](e)
        self.assertEqual(rows,[[1,2,0,22176,543210,1,0,4,8326,1,0,0,10800,0,0,1,1,1,0,0,17,0,0,0]])
        self.assertTrue(M['matching_rows'](rows,e))
        for i in range(24):
            bad=copy.deepcopy(rows);bad[0][i]+=1
            with self.subTest(column=i):self.assertFalse(M['matching_rows'](bad,e))
        # Zero-count residual rows for either dye still fail by COUNT.
        for idx in (18,22):
            bad=copy.deepcopy(rows);bad[0][idx]=1
            self.assertFalse(M['matching_rows'](bad,e))
        changed=expectation();changed['source_slot']=29;changed['final_gold']=789
        self.assertTrue(M['matching_rows'](M['expected_rows'](changed),changed))
        self.assertFalse(M['matching_rows'](rows,changed))
    def test_shape_and_true_int_rejections(self):
        e=expectation();rows=M['expected_rows'](e)
        for bad in (None,[],rows*2,[rows[0][:-1]],tuple(rows),[tuple(rows[0])]):
            self.assertFalse(M['matching_rows'](bad,e))
        for value in (None,True,543210.0,'543210'):
            bad=copy.deepcopy(rows);bad[0][4]=value
            self.assertFalse(M['matching_rows'](bad,e))
    def test_unbound_or_invalid_expected_and_isolation(self):
        e=expectation()
        cases=[dict(e,source_slot=v) for v in (-1,80,True,'17',17.0,4)]
        cases += [dict(e,final_gold=v) for v in (-1,4294967296,True,None)]
        cases += [dict(e,extra=1),dict(e,protected8326=e['protected8326']|{'item':807}),dict(e,protected8326=e['protected8326']|{'duration':-1}),dict(e,protected8326=e['protected8326']|{'count':0}),dict(e,protected8326=e['protected8326']|{'option':256})]
        for bad in cases:
            with self.assertRaises(ValueError):M['expected_rows'](bad)
            self.assertFalse(M['matching_rows']([],bad))
        before=copy.deepcopy(e);out=M['expected_rows'](e);out[0][12]=0
        self.assertEqual(e,before);self.assertEqual(M['expected_rows'](e)[0][12],10800)
if __name__=='__main__':unittest.main(verbosity=2)
