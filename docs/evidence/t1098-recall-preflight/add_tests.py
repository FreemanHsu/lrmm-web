from pathlib import Path
import difflib
p=Path('/Users/jun/Repos/lrmm-web/tests/unit/test_pet_positive_self_live_driver.py');old=p.read_text()
add='''
    def test_cross_entry_other_pet_packet_fields_opt_in_keeps_original_evidence(self):
        s,_=fixture(True)
        for offset in (96,99):
            with self.subTest(offset=offset):
                current=deepcopy(s);current['epoch']+=1;current['bridge_ms']+=1
                pet=current['world']['pets']['1:1'];raw=bytearray(d.origin_bytes(pet));raw[offset]^=1
                pet['origin']['record_hex']=raw.hex();pet['origin']['raw_hash']=hashlib.sha256(raw).hexdigest()
                original=deepcopy((s,current));x=old.session()
                d.positive_compare(x,s,current,'packet_local',before_key='0:0',after_key='0:0',
                                   self_pet=True,allow_cross_entry_packet_fields=True)
                self.assertEqual((s,current),original)
                record=x.report['positive_asset_observations']['packet_local']
                self.assertEqual(record['protected_differences'],[])
                self.assertEqual(record['pet_wire_changes'][0]['offsets'],[offset])
                self.assertEqual(record['pet_wire_changes'][0]['after'],raw.hex())
                self.assertEqual(record['pet_wire_changes'][0]['after_sha256'],hashlib.sha256(raw).hexdigest())

    def test_packet_field_opt_in_does_not_relax_default_same_entry_address_or_decoded(self):
        s,_=fixture(True)
        for name,offset,same,flag,mp in (('default',96,False,False,False),('same',96,True,True,False),
                ('address',1,False,True,False),('protected92',92,False,True,False),
                ('other100',100,False,True,False),('decoded_mp',96,False,True,True)):
            with self.subTest(name=name):
                current=deepcopy(s);current['epoch']+=not same;current['bridge_ms']+=1
                pet=current['world']['pets']['1:1'];raw=bytearray(d.origin_bytes(pet));raw[offset]^=1
                pet['origin']['record_hex']=raw.hex();pet['origin']['raw_hash']=hashlib.sha256(raw).hexdigest()
                if mp:pet['stats'][11]-=1
                original=deepcopy((s,current));x=old.session()
                with self.assertRaises((AssertionError,ValueError)):
                    d.positive_compare(x,s,current,name,before_key='0:0',after_key='0:0',
                                       self_pet=True,allow_cross_entry_packet_fields=flag)
                self.assertEqual((s,current),original)
                self.assertEqual(x.report['positive_asset_observations'][name]['pet_wire_changes'][0]['offsets'],[offset])
'''
new=old.replace("\n\nif __name__=='__main__':unittest.main()",'\n'+add+"\n\nif __name__=='__main__':unittest.main()")
Path('/private/tmp/t1098-recall-preparation/patched_tests.py').write_text(new)
with Path('/private/tmp/t1098-recall-preparation/positive_compare.patch').open('a') as f:f.write(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/tests/unit/test_pet_positive_self_live_driver.py',tofile='b/tests/unit/test_pet_positive_self_live_driver.py')))
