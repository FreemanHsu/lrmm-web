"""T383 OFFLINE synthetic post-sale rows, never new SQL or live evidence."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import _paths
import shop_sale_save_model as model

ROOT = Path(__file__).resolve().parents[2]


def fixture():
    raw = (ROOT/'docs/evidence/t370-pet-management-save-01.json').read_bytes()
    prior = json.loads(raw)
    before = copy.deepcopy(prior['current_public']); before['epoch'] = 45
    after = copy.deepcopy(before)
    del after['inventory']['pocket']['3']; after['player']['gold'] = 275
    stored = copy.deepcopy(prior['comparison']['stored'])
    stored['u_hero'][0]['gold'] = 275
    stored['u_item'] = [r for r in stored['u_item'] if r['socket_num'] != 3]
    rows = {t:[[model.MARKERS[t]]+([1] if t == 'u_hero' else [])+
        [int(r[c]) for c in model.COLUMNS[t]] for r in stored[t]] for t in model.TABLES}
    counts = copy.deepcopy(prior['counts_before']); counts[1][1] = 11
    return before,after,dict(prior_sql_report_bytes=raw,
        table_rows=[dict(ordinal=1,name=t) for t in model.TABLES], metadata=prior['metadata'],
        rows=rows,counts_before=counts,counts_after=copy.deepcopy(counts))


class SaleSaveModelTests(unittest.TestCase):
    def test_fixed_selected_delta_and_no_reentry_claim(self):
        before,after,data = fixture(); frozen = copy.deepcopy((before,after,data))
        with patch('socket.socket',side_effect=AssertionError('network')), \
             patch('subprocess.Popen',side_effect=AssertionError('process')), \
             patch('pathlib.Path.open',side_effect=AssertionError('I/O')):
            result = model.compare_sale_save(before,after,**data)
        self.assertEqual(result['state'],'compared_fields_match')
        self.assertEqual(result['persistence'],'partial_field_observation')
        self.assertFalse(result['browser_reentry_verified'])
        self.assertFalse(result['historical_sources']['prior_sql_is_new_observation'])
        old = json.loads(data['prior_sql_report_bytes'])['comparison']['stored']; differences=[]
        model.pocket._differences('sql',model.pocket._indexed(old),model.pocket._indexed(result['stored']),differences)
        self.assertEqual({r['path'] for r in differences},{'sql.u_hero.7716319698333339649.gold','sql.u_item.0:3'})
        self.assertEqual((before,after,data),frozen)

    def assert_bad(self,before,after,data):
        try: result = model.compare_sale_save(before,after,**data)
        except (ValueError,AssertionError): return
        self.assertEqual(result['state'],'mismatch')

    def test_every_selected_cell_is_protected(self):
        before,after,data = fixture()
        for table,rows in data['rows'].items():
            for ri,row in enumerate(rows):
                for ci in range(len(row)):
                    changed = copy.deepcopy(data); changed['rows'][table][ri][ci] += 1
                    with self.subTest(table=table,row=ri,column=ci): self.assert_bad(before,after,changed)

    def test_wrong_sale_other_slots_gold_and_same_entry_pets_refused(self):
        before,after,data = fixture()
        for change in (lambda a:a['player'].update(gold=274),
                       lambda a:a['inventory']['pocket'].update({'3':copy.deepcopy(before['inventory']['pocket']['3'])}),
                       lambda a:a['inventory']['pocket']['4'].update(slot=3),
                       lambda a:a['pets']['1:0'].update(generation=100),
                       lambda a:a.update(epoch=46)):
            value=copy.deepcopy(after);change(value);self.assert_bad(before,value,data)
        changed=copy.deepcopy(data);changed['prior_sql_report_bytes']+=b'\n';self.assert_bad(before,after,changed)
        changed=copy.deepcopy(data);changed['counts_after'][1][1]=12;self.assert_bad(before,after,changed)
        changed=copy.deepcopy(data);changed['metadata']['u_item'][0]['name']='wrong';self.assert_bad(before,after,changed)


if __name__ == '__main__': unittest.main()
