from pathlib import Path
import difflib
p=Path('/Users/jun/Repos/lrmm-web/tests/browser/test_pet_target_live.py');old=p.read_text();new=old.replace('revived=False, self_pet=False, exact_origin=False):','revived=False, self_pet=False, exact_origin=False, allow_cross_entry_packet_fields=False):',1)
needle="    record['protected_differences'] = differences(a,b); x.save()\n    require(not record['protected_differences'], 'Protected grown-owner/208/other asset difference; root review required')"
replacement="""    if allow_cross_entry_packet_fields:
        require(self_pet and reference['epoch'] != current['epoch'], 'Packet-local exception requires explicit cross-entry self comparator')
        from storage_pet import matches_transfer_record
        require(a['other_pet_origins'].keys() == b['other_pet_origins'].keys(), 'Other pet raw addresses changed')
        for key, raw in a['other_pet_origins'].items():
            require(matches_transfer_record(raw, b['other_pet_origins'][key]), 'Other pet raw changed outside96..99')
            b['other_pet_origins'][key] = raw
    record['protected_differences'] = differences(a,b); x.save()
    require(not record['protected_differences'], 'Protected grown-owner/208/other asset difference; root review required')"""
assert new.count(needle)==1;new=new.replace(needle,replacement)
Path('/private/tmp/t1098-recall-preparation/positive_compare.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/tests/browser/test_pet_target_live.py',tofile='b/tests/browser/test_pet_target_live.py')))
Path('/private/tmp/t1098-recall-preparation/patched_driver.py').write_text(new)
p=Path('/private/tmp/t1098-recall-preparation/t1098_recall_continuation.py');s=p.read_text()
s=s.replace("'fresh_continuation',before_key='0:0',after_key='0:0',self_pet=True)","'fresh_continuation',before_key='0:0',after_key='0:0',self_pet=True,allow_cross_entry_packet_fields=True)")
s=s.replace("    # Deliberately retain old comparator's strict other_pet_origins. A cross-entry\n    #96..99 difference is recorded then stops; no blanket origin normalization.","    # Only fresh_continuation opts into the separately reviewed96..99 helper;\n    # same-entry and exact selected recovery comparisons retain their old guards.")
s=s.replace("d.require(self.report.get('fresh_continuation_assets_verified') is True", "d.require(pet['stats'][11]==pet['stats'][13] and pet['hp']>=self.report['continuation_fresh']['world']['pets']['0:0']['hp'], 'Full MP and non-regressed source HP before recall')\n                d.require(self.report.get('fresh_continuation_assets_verified') is True")
s=s.replace("return q['epoch']==start['epoch'] and pet['stats'][11]==pet['stats'][13]", "d.require(pet['stats'][10]>=start['world']['pets']['0:0']['stats'][10] and pet['stats'][11]>=start['world']['pets']['0:0']['stats'][11], 'No vital regression during read-only settle')\n        return q['epoch']==start['epoch'] and pet['stats'][11]==pet['stats'][13]")
s=s.replace("d.require(all(lease[k]==v for k,v", "d.require(all(type(lease[k]) is int and lease[k]==v for k,v")
p.write_text(s)
