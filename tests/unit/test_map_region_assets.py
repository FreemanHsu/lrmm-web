"""T322 finite resource contract, entirely offline; synthetic full sources are explicit."""
import _paths
import copy
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch

from build_world import MAPS, build, parse_map
import map_region_assets as region

REPO = Path(__file__).resolve().parents[2]


class RegionAssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = json.loads((REPO/'tests/fixtures/map-tail-1707/evidence.json').read_text())
        cls.source = next(m for m in fixture['maps'] if m['file'] == '176.xmp')
        cls.tail = bytes.fromhex(cls.source['tail_hex'])
        # Synthetic prefix is never accepted as the original XMP without a test-only pin.
        cls.xmp = (struct.pack('<B4I2H', 0, 0, 0, 256, 256, 8, 0) + bytes(256*256*5)
                   + struct.pack('<I', 1) + b'mo353.XSR' + bytes(7)
                   + struct.pack('<I', 180) + bytes(180*34) + cls.tail)
        cls.plain = b'x\r\n'*144 + b'x'*(4317-144*3-2) + b'\r\n' + region.SCT_ROW
        cls.plain += b'x'*(6238-len(cls.plain))
        table = bytes(json.loads((REPO/'gateway/cipher-table.json').read_bytes()))
        cls.encrypt = staticmethod(lambda b: bytes(v ^ table[511-2*(i&255)] ^ table[247] ^ table[500] for i,v in enumerate(b)))
        cls.sct = cls.encrypt(cls.plain)

    def prepare_synthetic(self, data=None, parsed=None, sct=None):
        data = self.xmp if data is None else data
        sct = self.sct if sct is None else sct
        with patch.multiple(region, MAP_SHA256=region.sha(data), SCT_SHA256=region.sha(sct),
                            SCT_PLAIN_SHA256=region.sha(self.encrypt(sct))):
            reads = []
            def read(path):
                reads.append(path)
                self.assertEqual(path, 'script/map.sct')
                return sct
            result = region.prepare('176', data, parse_map(data) if parsed is None else parsed,
                                    read, profile=region.PROFILE)
            self.assertEqual(reads, ['script/map.sct'])
            return result

    def test_original_tail_order_exact_fields_and_provenance(self):
        result = self.prepare_synthetic()
        expected = [{k:r[k] for k in region.REGION_FIELDS} for r in self.source['inspection']['tail']['regions']]
        self.assertEqual(result['ordered_regions'], expected)
        self.assertEqual(len(expected), 41)
        self.assertEqual(result['static_label'], 0)
        self.assertEqual(result['scope'], 'region_geometry_and_static_label_only')
        self.assertEqual(result['tail'], dict(offset=333845,bytes=412,sha256=region.TAIL_SHA256,
            region_count=41,background_byte=0,background_offset=334256,suffix_bytes=0))
        self.assertEqual(result['decoder_provenance']['cipher_table_sha256'], region.CIPHER_SHA256)
        self.assertEqual(set(result['source_sha256']), {'map/176.xmp', 'script/map.sct'})
        self.assertGreater(len(expected),len({r['label'] for r in expected}))
        result['ordered_regions'][0]['label'] = 0
        self.assertEqual(self.prepare_synthetic()['ordered_regions'],expected)

    def test_fixed_complete_source_pins_match_reviewed_fixtures(self):
        fixture = json.loads((REPO/'tests/fixtures/map-region-1707/evidence.json').read_text())['map_sct']
        self.assertEqual(region.MAP_SHA256,self.source['inspection']['sha256'])
        self.assertEqual(region.SCT_SHA256,fixture['sha256'])
        self.assertEqual(region.SCT_PLAIN_SHA256,fixture['plain_sha256'])
        self.assertEqual(region.CIPHER_SHA256,fixture['cipher_table_sha256'])
        self.assertEqual(region.SCT_ROW.hex(),fixture['rows'][0]['plain_hex'])
        for data in (self.xmp, self.xmp[:-1], b'', bytearray(self.xmp)):
            with self.assertRaisesRegex(ValueError,'map source identity'):
                region.prepare('176',data,{},lambda _: self.fail('unexpected read'),profile=region.PROFILE)
        for data in (self.sct, self.sct[:-1], b'', bytearray(self.sct)):
            with self.assertRaisesRegex(ValueError,'SCT source identity'):region.static_label(data)

    def test_off_and_profiles_reject_before_io_or_outputs(self):
        self.assertIsNone(region.prepare('176',b'',{},lambda _: self.fail('unexpected read')))
        for profile in (True,False,0,1,[],{},'unknown'):
            with self.assertRaisesRegex(ValueError,'unknown profile'):build(region_profile=profile)
        for mid in ('057','025','177',176,True):
            with self.assertRaisesRegex(ValueError,'requires map 176'):build(mid,region_profile=region.PROFILE)
        for kwargs in ({'ina_profile':'any'},{'reference_profile':'any'}, {'ina_profile':False}):
            with self.assertRaisesRegex(ValueError,'mixed profiles'):build('176',region_profile=region.PROFILE,**kwargs)
        with self.assertRaisesRegex(ValueError,'explicit preview'):build('176',region_profile=region.PROFILE)
        self.assertEqual(set(MAPS),{'057','111','112','113','114','130','002','003','006','014','017','023','025','059','063'})

    def test_every_tail_truncation_suffix_background_and_count_rejected(self):
        for data in [self.tail[:i] for i in range(412)] + [self.tail+b'\0', b'\x28'+self.tail[1:], self.tail[:-1]+b'\1']:
            with self.assertRaises(ValueError):region.parse_tail(data,256,256,offset=333845)
        for values in ((True,256,333845),(256,False,333845),(256,256,True),(256,256,333844)):
            with self.assertRaises(ValueError):region.parse_tail(self.tail,*values[:2],offset=values[2])

    def test_invalid_geometry_and_valid_but_different_original_rejected(self):
        for field,value in ((0,-1),(0,256),(1,-1),(1,223),(2,256),(3,-1),(3,59),(4,256),(0,253)):
            data=bytearray(self.tail);struct.pack_into('<h',data,1+field*2,value)
            with self.assertRaises(ValueError):region.parse_tail(bytes(data),256,256,offset=333845)

    def test_parsed_dimensions_and_boundaries_strict_and_inputs_unchanged(self):
        parsed=parse_map(self.xmp);before=copy.deepcopy(parsed)
        self.prepare_synthetic(parsed=parsed);self.assertEqual(parsed,before)
        for field,value in [('width',True),('height',255),('tail_offset',333844),('second_set',False),
                            ('objects',[]),('tail',self.tail[:-1]),('tile_set',9)]:
            changed=copy.deepcopy(parsed);changed[field]=value
            with self.assertRaisesRegex(ValueError,'parsed map'):self.prepare_synthetic(parsed=changed)
        for offset,value in [(1,1),(327701,2),(327721,179)]:
            data=bytearray(self.xmp);struct.pack_into('<I',data,offset,value)
            with self.assertRaises(ValueError):self.prepare_synthetic(data=bytes(data),parsed=parsed)

    def test_sct_field_count_label_seventh_column_position_and_duplicates_rejected(self):
        for row in (region.SCT_ROW.replace(b'\t0\t1\t6',b'\t1\t0\t6'),
                    region.SCT_ROW.replace(b'\t6\r\n',b'\t6\t7\r\n'),
                    region.SCT_ROW.replace(b'\t3\t',b'\t4\t')):
            plain=self.plain[:4317]+row+self.plain[4343:]
            plain=plain[:6238].ljust(6238,b'x')
            with self.assertRaises(ValueError):self.prepare_synthetic(sct=self.encrypt(plain))
        plain=region.SCT_ROW+self.plain[len(region.SCT_ROW):]
        with self.assertRaises(ValueError):self.prepare_synthetic(sct=self.encrypt(plain))
        with patch.object(region,'CIPHER_SHA256','0'*64),self.assertRaisesRegex(ValueError,'cipher table identity'):
            self.prepare_synthetic()

    def test_import_is_resource_and_config_free(self):
        script="""import sys
from pathlib import Path
sys.path.insert(0, 'tools')
Path.read_bytes=lambda *a,**k: (_ for _ in ()).throw(AssertionError('import read'))
Path.read_text=Path.read_bytes
import map_region_assets
assert not any(m in sys.modules for m in ('decode','PIL','settings','research_xmp_tail','research_map_region_updates'))
"""
        subprocess.run([sys.executable,'-B','-c',script],cwd=REPO,check=True,capture_output=True)


if __name__=='__main__':unittest.main()
