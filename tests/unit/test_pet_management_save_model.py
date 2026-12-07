"""OFFLINE synthetic future public + SQL. Never writes live evidence."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest
from unittest import mock
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
import pet_management_save_model as model
from pet_view import PetView


def fixture():
    old=(ROOT/'docs/evidence/t310-pet-pocket-swap-save-01.json').read_bytes()
    live=(ROOT/'docs/evidence/t359-pet-management-live-01/report.json').read_bytes()
    prior=json.loads(old)
    public,stored=model.history(old,live)
    public['epoch']=43
    rows={t:[[model.MARKERS[t]]+([1] if t=='u_hero' else [])+
        [int(r[c]) for c in model.COLUMNS[t]] for r in stored[t]] for t in model.TABLES}
    return public,dict(prior_sql_report_bytes=old,management_report_bytes=live,
        table_rows=[dict(ordinal=1,name=t) for t in model.TABLES],metadata=prior['metadata'],
        rows=rows,counts_before=prior['counts_before'],counts_after=prior['counts_after'])


class ManagementSaveModelTests(unittest.TestCase):
    def assert_rejected(self,public,data):
        try: result=model.compare_management_save(public,**data)
        except ValueError: return
        self.assertEqual(result['state'],'mismatch')
        self.assertTrue(result['differences'])

    def test_synthetic_match_only_three_selected_changes(self):
        public,data=fixture()
        before=copy.deepcopy((public,data))
        result=model.compare_management_save(public,**data)
        self.assertEqual(result['state'],'compared_fields_match')
        self.assertEqual(result['persistence'],'partial_field_observation')
        self.assertFalse(result['permanent_pet_identity_inferred'])
        old=json.loads(data['prior_sql_report_bytes'])['comparison']['stored']
        differences=[]
        model.pocket._differences('sql',model.pocket._indexed(old),model.pocket._indexed(result['stored']),differences)
        self.assertEqual({d['path'] for d in differences},{'sql.u_item.0:2.count',
            'sql.u_hench_1.7716366045677772802.hench_order','sql.u_hench_1.7716366045677772802.state'})
        self.assertEqual((public,data),before)

    def test_every_selected_numeric_cell_and_marker_remains_checked(self):
        public,data=fixture()
        for table,rows in data['rows'].items():
            for ri,row in enumerate(rows):
                for ci in range(len(row)):
                    with self.subTest(table=table,row=ri,col=ci):
                        changed=copy.deepcopy(data);changed['rows'][table][ri][ci]+=1
                        self.assert_rejected(public,changed)

    def test_all_six_records_every_byte_including_duration(self):
        public,data=fixture()
        for address,row in public['pets'].items():
            for offset in range(120):
                with self.subTest(address=address,offset=offset):
                    raw=bytearray.fromhex(row['record_hex']);raw[offset]^=1
                    try: parsed=PetView.from_packet(b'\x67'+bytes(raw)).public()
                    except (ValueError,UnicodeError): continue
                    changed=copy.deepcopy(public)
                    changed['pets'][address]=dict(parsed['view'],generation=row['generation'],
                        origin=parsed['origin'],projection_revision=parsed['revision'],
                        provenance=parsed['provenance'],stats_current=parsed['stats_current'],
                        record_hex=raw.hex(),raw_hash=parsed['origin']['raw_hash'])
                    self.assert_rejected(changed,data)

    def test_public_assets_hp_mp_variant_slots_and_strict_types(self):
        public,data=fixture()
        for field,value in [('epoch',41),('epoch',True),('pets_snapshot_complete',False),('owner',{})]:
            changed=copy.deepcopy(public);changed[field]=value
            self.assert_rejected(changed,data)
        for field,value in [('hp',0),('variant',1),('generation',True),('stats_current',False),('record_hex','00'*119)]:
            changed=copy.deepcopy(public);changed['pets']['1:0'][field]=value
            self.assert_rejected(changed,data)
        for mutate in (lambda p:p['player'].update(gold=1),
                       lambda p:p['inventory']['pocket']['2'].update(count=10),
                       lambda p:p['pets'].pop('1:19')):
            changed=copy.deepcopy(public);mutate(changed);self.assert_rejected(changed,data)
        for value in (True,1.0,'1',None,-1,2**64):
            changed=copy.deepcopy(data);changed['rows']['u_item'][0][1]=value
            self.assert_rejected(public,changed)

    def test_pins_and_schema_counts_and_pure_io_boundary(self):
        public,data=fixture()
        for name in ('prior_sql_report_bytes','management_report_bytes'):
            changed=dict(data);changed[name]+=b'\n'
            self.assert_rejected(public,changed)
        changed=copy.deepcopy(data);changed['counts_after'][2][1]-=1
        self.assert_rejected(public,changed)
        changed=copy.deepcopy(data);changed['metadata']['u_item'][0]['name']='bad'
        self.assert_rejected(public,changed)
        with mock.patch('builtins.open',side_effect=AssertionError('I/O')),\
             mock.patch('pathlib.Path.open',side_effect=AssertionError('I/O')),\
             mock.patch('socket.socket',side_effect=AssertionError('network')),\
             mock.patch('subprocess.Popen',side_effect=AssertionError('process')):
            self.assertEqual(model.compare_management_save(public,**data)['state'],'compared_fields_match')


class FixedFailureBridgeModelTests(unittest.TestCase):
    def fixture(self):
        _,data=fixture()
        raw=(ROOT/'docs/evidence/t369-pet-management-reentry-live-01/report.json').read_bytes()
        public=json.loads(raw)['last_public']
        data['reentry_report_bytes']=raw
        return public,data

    def test_actual_public_preserved_with_synthetic_sql_selected_match(self):
        public,data=self.fixture();before=copy.deepcopy((public,data))
        result=model.compare_management_save(public,**data)
        self.assertEqual(result['state'],'compared_fields_match')
        self.assertEqual((public,data),before)
        self.assertEqual(result['reentry_bridge']['before_hex'],'20912e00')
        self.assertEqual(result['reentry_bridge']['after_hex'],'00000000')
        self.assertFalse(result['reentry_bridge']['database_last_check_time_inferred'])
        self.assertEqual(result['reentry_bridge']['original_status'],'failed')

    def test_wrong_raw_values_slots_and_every_other_record_byte_refused(self):
        public,data=self.fixture()
        for address,row in public['pets'].items():
            for offset in range(120):
                with self.subTest(address=address,offset=offset):
                    raw=bytearray.fromhex(row['record_hex']);raw[offset]^=1
                    try: parsed=PetView.from_packet(b'\x67'+bytes(raw)).public()
                    except (ValueError,UnicodeError): continue
                    current=copy.deepcopy(public)
                    current['pets'][address]=dict(parsed['view'],generation=row['generation'],
                        origin=parsed['origin'],projection_revision=parsed['revision'],
                        provenance=parsed['provenance'],stats_current=parsed['stats_current'],
                        record_hex=raw.hex(),raw_hash=parsed['origin']['raw_hash'])
                    report=json.loads(data['reentry_report_bytes']);report['last_public']=current
                    altered=json.dumps(report).encode();values=dict(data,reentry_report_bytes=altered)
                    with mock.patch.object(model,'REENTRY_SHA256',hashlib.sha256(altered).hexdigest()), \
                         self.assertRaises(ValueError):
                        model.compare_management_save(current,**values)

    def test_actual_bridge_keeps_sql_duration_hp_mp_and_all_cells_strict(self):
        public,data=self.fixture()
        for table,rows in data['rows'].items():
            for ri,row in enumerate(rows):
                for ci in range(len(row)):
                    changed=copy.deepcopy(data);changed['rows'][table][ri][ci]+=1
                    with self.subTest(table=table,row=ri,column=ci):
                        try: result=model.compare_management_save(public,**changed)
                        except ValueError: continue
                        self.assertEqual(result['state'],'mismatch')
        altered=dict(data,reentry_report_bytes=data['reentry_report_bytes']+b'\n')
        with self.assertRaises(ValueError):model.compare_management_save(public,**altered)


if __name__=='__main__':unittest.main()
