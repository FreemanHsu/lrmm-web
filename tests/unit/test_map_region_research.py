"""T319 offline source-backed branches; synthetic vectors are never sent."""
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import research_map_region_updates as r


def packet(mode,records):
    return bytes((0xee,mode))+struct.pack('<H',len(records))+b''.join(bytes(v) for v in records)


def region(label=1,x0=0,x1=0,y0=0,y1=0):
    return dict(label=label,xmin=x0,xmax=x1,ymin=y0,ymax=y1)


class RegionResearchTests(unittest.TestCase):
    def test_pinned_evidence_dispatch_and_176(self):
        result=r.evidence()
        self.assertEqual(result['opcode'],238)
        self.assertEqual(result['initial_static_label_176'],0)
        self.assertTrue(result['initial_ee_after_client69'])
        self.assertFalse(any(result['originals_checked'].values()))

    def test_packet_layout_and_opaque_byte(self):
        p=r.parse_packet(packet(0,[(251,2,7,199),(254,1,101,0)]))
        self.assertEqual(p['count'],2)
        self.assertEqual(p['records'][0],dict(label=251,operation=2,value=7,opaque=199,native_effect='primary_counters'))
        self.assertTrue(p['native_apply'])

    def test_all_truncations_and_trailing_junk(self):
        b=packet(0,[(1,1,99,0),(2,2,7,0)])
        for i in range(len(b)):
            with self.subTest(i=i),self.assertRaises(ValueError):r.parse_packet(b[:i])
        for bad in (b+b'\0',b'\xef'+b[1:],b'\xee\0\xff\xff',bytearray(b)):
            with self.assertRaises(ValueError):r.parse_packet(bad)

    def test_empty_structural_packet_not_claimed_server_transmission(self):
        self.assertEqual(r.parse_packet(bytes.fromhex('ee000000'))['records'],[])
        self.assertTrue(r.evidence()['empty_initial_ee_omitted'])

    def test_all_mode_branch_values(self):
        for mode in range(256):
            p=r.parse_packet(packet(mode,[]))
            self.assertEqual(p['native_apply'],mode in (0,1))
            self.assertEqual(p['mode_reviewed'],mode in (0,1,2))

    def test_static_label_zero_and_nonzero(self):
        rs=[region(0),region(1,1,1)]
        zero=r.initial_cells([1,4],[0,101],2,1,rs,0)
        self.assertEqual(zero,((0,1,0,0,0),(0,0,0,2,101)))
        nonzero=r.initial_cells([0,0],[0,0],2,1,rs,1)
        self.assertEqual([c[0] for c in nonzero],[0,1])

    def test_static_attribute_threshold_uses_signed_word(self):
        self.assertEqual([c[3] for c in r.initial_cells([0]*5,[100,101,32767,32768,65535],5,1,[])],[0,1,1,0,0])

    def test_initial_is_additive_not_reset_and_repeated_payload_not_deduped(self):
        rs=[region()];base=r.initial_cells([0],[0],1,1,rs)
        b=packet(0,[(1,2,5,0)])
        first=r.native_apply(base,1,1,rs,b)
        second=r.native_apply(first,1,1,rs,b)
        self.assertEqual(first,((0,1,0,1,0),))
        self.assertEqual(second,((0,2,0,2,0),))
        self.assertEqual(base,((0,0,0,0,0),))

    def test_overlap_visits_each_region_and_includes_boundaries(self):
        rs=[region(1,0,1,0,1),region(1,1,1,1,1)]
        base=r.initial_cells([0]*4,[0]*4,2,2,rs)
        got=r.native_apply(base,2,2,rs,packet(1,[(1,2,1,0)]))
        self.assertEqual([c[1] for c in got],[1,1,1,2])

    def test_disable_saturates_zero_and_preserves_unselected_channels(self):
        got=r.native_apply(((1,0,2,1,99),),1,1,[region()],packet(2,[(1,2,5,255)]))
        self.assertEqual(got,((1,0,2,0,99),))

    def test_enable_primary_uint8_wrap(self):
        got=r.native_apply(((0,255,255,255,0),),1,1,[region()],packet(1,[(1,2,7,0)]))
        self.assertEqual(got,((0,0,0,0,0),))

    def test_attribute_disable_clears_instead_of_restoring_and_does_not_decrement(self):
        rs=[region()];base=r.initial_cells([4],[101],1,1,rs)
        enabled=r.native_apply(base,1,1,rs,packet(1,[(1,1,110,0)]))
        disabled=r.native_apply(enabled,1,1,rs,packet(2,[(1,1,110,0)]))
        self.assertEqual(enabled,((0,0,0,3,110),))
        self.assertEqual(disabled,((0,0,0,3,0),))

    def test_attribute_threshold_and_packet_record_order(self):
        rs=[region()];base=r.initial_cells([0],[0],1,1,rs)
        got=r.native_apply(base,1,1,rs,packet(0,[(1,1,100,0),(1,1,101,0),(1,1,9,0)]))
        self.assertEqual(got,((0,0,0,1,9),))

    def test_unknown_mode_native_disable_and_unknown_operations_noop(self):
        base=((0,2,2,2,101),);rs=[region()]
        got=r.native_apply(base,1,1,rs,packet(255,[(1,2,1,0),(1,1,120,0)]))
        self.assertEqual(got,((0,1,2,2,0),))
        for op in (0,3,255):self.assertEqual(r.native_apply(base,1,1,rs,packet(1,[(1,op,7,0)])),base)

    def test_absent_label_and_high_mask_bits_noop(self):
        base=((0,2,2,2,101),);rs=[region()]
        self.assertEqual(r.native_apply(base,1,1,rs,packet(1,[(2,2,7,0),(1,2,248,0)])),base)

    def test_invalid_geometry_and_grid_rejected_without_mutation(self):
        base=((0,0,0,0,0),)
        for rs in ([region(x1=1)],[region(x0=-1)],[region(label=256)],[region(x0=1,x1=0)]):
            with self.assertRaises(ValueError):r.native_apply(base,1,1,rs,packet(1,[(1,2,1,0)]))
        with self.assertRaises(ValueError):r.native_apply(((0,256,0,0,0),),1,1,[region()],packet(1,[]))
        self.assertEqual(base,((0,0,0,0,0),))

    def test_sct_slice_requires_absolute_offset(self):
        f=json.loads(r.FIXTURE.read_bytes());row=f['map_sct']['rows'][0]
        table=bytes(json.loads((ROOT/'gateway/cipher-table.json').read_bytes()))
        encrypted=bytes.fromhex(row['encrypted_hex'])
        self.assertEqual(r.decode_sct_slice(encrypted,row['offset'],table).hex(),row['plain_hex'])
        self.assertNotEqual(r.decode_sct_slice(encrypted,0,table).hex(),row['plain_hex'])
        self.assertEqual(row['fields'],['176','奥特佩斯','0','0','3','0','1','6'])

    def test_import_has_no_io_or_graphics_configuration_import(self):
        code='''import sys, pathlib, importlib.util
spec=importlib.util.spec_from_file_location('isolated',sys.argv[1])
m=importlib.util.module_from_spec(spec)
def denied(*a,**k):raise AssertionError('unexpected read')
pathlib.Path.read_bytes=denied
pathlib.Path.read_text=denied
spec.loader.exec_module(m)
assert not any(n in sys.modules for n in ('settings','PIL','decode','protocol','socket'))
'''
        subprocess.run([sys.executable,'-B','-c',code,str(ROOT/'tools/research_map_region_updates.py')],check=True,capture_output=True)


if __name__=='__main__':unittest.main()
