"""T326 finite prefix contract. Complete XMP inputs below are synthetic."""
import _paths
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch

import map_registered_regions as regions
from build_world import build

REPO = Path(__file__).resolve().parents[2]


class RegisteredRegionsTest(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(regions.MANIFEST.read_bytes())
        self.evidence = json.loads((REPO/'tests/fixtures/registered-map-regions/evidence.json').read_text())

    def synthetic(self, mid='057', *, mutate=None):
        spec = self.manifest['maps'][mid]
        tail = bytes.fromhex(self.evidence['maps'][mid]['tail_hex'])
        data = (struct.pack('<B4I2H', spec['header_flag'], 0, 0, 256, 256,
                            spec['tile_set'], spec['second_set']) + bytes(256*256*5) +
                struct.pack('<I', spec['name_count']) + bytes(spec['name_count']*16) +
                struct.pack('<I', spec['object_count']) + bytes(spec['object_count']*34) + tail)
        parsed = {k:spec[k] for k in ('header_flag','width','height','tile_set','second_set','tail_offset')}
        parsed.update(objects=[{} for _ in range(spec['object_count'])], tail=tail)
        row = spec['sct_row']; row_bytes = bytes.fromhex(row['hex'])
        prefix = b'x\n'*(row['line']-2)
        plain = prefix + b'x'*(row['offset']-len(prefix)-1) + b'\n' + row_bytes
        # Only this test enables synthetic full XMP bytes. Production pins stay fixed.
        self.manifest['maps'][mid]['sha256'] = regions.sha(data)
        if mutate:
            data, parsed, plain = mutate(data, parsed, plain)
        raw = json.dumps(self.manifest).encode()
        calls=[]
        def read(path):
            calls.append(path)
            self.assertEqual(path, 'script/map.sct')
            return b'explicit synthetic SCT sentinel'
        with patch.object(Path,'read_bytes',return_value=raw), \
             patch.object(regions,'MANIFEST_SHA256',regions.sha(raw)), \
             patch.object(regions,'decode_static_sct',return_value=plain) as decode:
            result=regions.prepare(mid,data,parsed,read,profile=regions.PROFILE)
        self.assertEqual(calls,['script/map.sct'])
        decode.assert_called_once_with(b'explicit synthetic SCT sentinel')
        return result

    def test_all_four_order_fields_static_label_and_opaque_retention(self):
        for mid in ('057', '111', '112', '130'):
            with self.subTest(mid=mid):
                result=self.synthetic(mid)
                source=self.evidence['maps'][mid]['inspection']['tail']
                self.assertEqual(result['ordered_regions'],[
                    {k:r[k] for k in regions.REGION_FIELDS} for r in source['regions']])
                self.assertEqual(result['static_label'],0)
                self.assertEqual(result['tail']['suffix_hex'],source['opaque_suffix']['hex'])
                self.assertEqual(result['tail']['suffix_sha256'],source['opaque_suffix']['sha256'])
                self.assertEqual(result['tail']['background_byte'],source['background_byte']['value'])
        self.assertEqual(self.synthetic()['tail']['suffix_bytes'],108)
        self.assertEqual(self.synthetic()['tail']['background_byte'],9)

    def test_manifest_full_source_pins_match_original_inspection(self):
        self.assertEqual(regions.sha(regions.MANIFEST.read_bytes()),regions.MANIFEST_SHA256)
        for mid in ('057', '111', '112', '130'):
            spec = self.manifest['maps'][mid]
            m=self.evidence['maps'][mid]['inspection']
            self.assertEqual(spec['sha256'],m['sha256'])
            self.assertEqual(spec['tail_sha256'],m['tail']['sha256'])
            self.assertEqual(spec['sct_row']['hex'],self.evidence['maps'][mid]['sct_row']['hex'])
            with self.assertRaisesRegex(ValueError,'source identity'):
                regions.prepare(mid,b'',{},lambda _: self.fail('read'),profile=regions.PROFILE)

    def test_profile_rejects_other_maps_unknown_mixed_and_bool(self):
        for mid in ('176','58','57',57,True,None,[]):
            with self.assertRaisesRegex(ValueError,'registered map'):
                build(mid,region_profile=regions.PROFILE)
        for profile in ('unknown',True,False,0,[],{}):
            with self.assertRaises(ValueError):build(region_profile=profile)
        for kw in ({'ina_profile':'x'},{'reference_profile':False}):
            with self.assertRaisesRegex(ValueError,'mixed profiles'):
                build('057',region_profile=regions.PROFILE,**kw)

    def test_source_and_parsed_drift_reject_without_partial_results(self):
        def altered_source(data,parsed,plain):return data[:-1]+bytes([data[-1]^1]),parsed,plain
        with self.assertRaisesRegex(ValueError,'source identity'):self.synthetic(mutate=altered_source)
        for key,value in (('width',True),('tail_offset',0),('objects',[]),('tail',b'')):
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'parsed registered'):
                self.synthetic(mutate=lambda d,p,s:(d,{**p,key:value},s))

    def test_config_row_drift_and_duplicate_rejected(self):
        for mid in ('057', '111', '112', '130'):
            original=bytes.fromhex(self.manifest['maps'][mid]['sct_row']['hex'])
            fields=original.rstrip(b'\r\n').split(b'\t');fields[5]=b'1'
            changed=b'\t'.join(fields)+b'\r\n'
            for transform in (lambda s:s.replace(original,changed),lambda s:s+original):
                with self.assertRaisesRegex(ValueError,'SCT row'):
                    self.synthetic(mid,mutate=lambda d,p,s:(d,p,transform(s)))

    def test_manifest_drift_rejected_before_sources(self):
        with patch.object(Path,'read_bytes',return_value=b'{}'),self.assertRaisesRegex(ValueError,'manifest identity'):
            regions.prepare('057',b'',{},lambda _:self.fail('read'),profile=regions.PROFILE)

    def test_import_reads_nothing(self):
        subprocess.run([sys.executable,'-B','-c',
            "import sys;sys.path.insert(0,'tools');from pathlib import Path;"
            "Path.read_bytes=lambda *a,**k:(_ for _ in ()).throw(AssertionError('read'));"
            "Path.read_text=Path.read_bytes;import map_registered_regions"],cwd=REPO,check=True,capture_output=True)


if __name__=='__main__':unittest.main()
