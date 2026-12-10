"""Synthetic SQL rows only; no database or genuine807 result claim."""
import unittest
from copy import deepcopy
import selected_save_draft as m

def selected():
    return dict(final_gold=123456,source_slot=13,protected8326=dict(slot=0,item=8326,count=1,option=0,option_level=0,duration=10800,synergy=0,synergy_level=0))

class SelectedSaveDraftTests(unittest.TestCase):
    def test_unbound_and_template_scope(self):
        self.assertIsNone(m.EXPECTED);self.assertEqual(m.BINDING_STATUS,'unbound_no_actual807_result')
        q=m.QUERY_TEMPLATE;self.assertEqual(q.count('{ACTUAL_SOURCE_SLOT}'),2)
        self.assertTrue(q.startswith('SELECT '));self.assertTrue(q.endswith(' LIMIT 2;'))
        for s in ('h.id_idx=1','h.hero_order=2','h.hero_type=0',"BINARY h.name=BINARY '1707120702'",'i.item_idx=8326','x.item_idx=807'):
            self.assertIn(s,q)
        for s in ('u_store','u_account','password','UPDATE ','DELETE ','INSERT '):self.assertNotIn(s,q)

    def test_synthetic_exact_and_all_columns_required(self):
        e=selected();copy=deepcopy(e);rows=m.expected_rows(e)
        self.assertEqual(len(rows[0]),22);self.assertTrue(m.matching_rows(rows,e));self.assertEqual(e,copy)
        for i in range(22):
            changed=deepcopy(rows);changed[0][i]+=1
            with self.subTest(column=m.COLUMNS[i]):self.assertFalse(m.matching_rows(changed,e))

    def test_duplicate_missing_null_aliases_and_shape(self):
        e=selected();rows=m.expected_rows(e)
        for bad in ([],rows*2,[rows[0][:-1]],[rows[0]+[0]],tuple(rows),[tuple(rows[0])]):
            self.assertFalse(m.matching_rows(bad,e))
        for value in (True,False,1.0,'1',None,-1):
            bad=deepcopy(rows);bad[0][5]=value;self.assertFalse(m.matching_rows(bad,e))

    def test_exact_source_and8326_fields_not_historical_assumptions(self):
        e=selected();other=deepcopy(e);other['source_slot']=14
        self.assertFalse(m.matching_rows(m.expected_rows(e),other))
        for key,value in (('final_gold',True),('final_gold',2**32),('source_slot',0),('source_slot',80),('source_slot','13')):
            bad=deepcopy(e);bad[key]=value;self.assertFalse(m.matching_rows(m.expected_rows(e),bad))
        for key,value in (('item',807),('slot',True),('count',0),('duration',-1),('option',256)):
            bad=deepcopy(e);bad['protected8326'][key]=value;self.assertFalse(m.matching_rows(m.expected_rows(e),bad))
        self.assertFalse(m.matching_rows(m.expected_rows(e),None))

if __name__=='__main__':unittest.main()
