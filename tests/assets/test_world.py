import _paths
"""Independent checks against the raw XMP and native loader's write order."""
import struct,unittest
from build_world import parse_map
from decode import ROOT

class WorldFormatTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(ROOT/'map/057.xmp').read_bytes();cls.m=parse_map(cls.raw)
    def test_loader_overwrites_all_four_subcells(self):
        slots=[None]*16384
        for x in range(256):
            for y in range(256):slots[(x//2)*128+y//2]=struct.unpack_from('<H',self.raw,21+(x*256+y)*5+3)[0]
        self.assertEqual(slots,self.m['ground'])
        old=[self.m['cells'][x*2*256+y*2][2] for x in range(128) for y in range(128)]
        self.assertNotEqual(old,slots)
    def test_speed_is_not_direction(self):
        obj=self.m['objects'][219]
        self.assertEqual((obj['resource'],obj['speed'],obj['direction']),('ob049',4,0))
        self.assertEqual(len(self.m['objects']),1116)
        self.assertEqual(sum(o['file_visible'] for o in self.m['objects']),849)
        self.assertTrue(all(o['visible'] for o in self.m['objects']))
    def test_runtime_constructor_preserves_default_visibility_on_coast(self):
        m=parse_map((ROOT/'map/112.xmp').read_bytes())
        self.assertEqual((m['tile_set'],len(m['objects'])),(12,1014))
        self.assertEqual(sum(o['file_visible'] for o in m['objects']),1)
        self.assertTrue(all(o['visible'] for o in m['objects']))
    def test_reject_unknown_header_and_truncated_cells(self):
        with self.assertRaises(ValueError):parse_map(bytes([2])+self.raw[1:])
        with self.assertRaises(struct.error):parse_map(self.raw[:100])
    def test_second_map_uses_same_layout(self):
        raw=(ROOT/'map/111.xmp').read_bytes();m=parse_map(raw)
        self.assertEqual((m['header_flag'],m['tile_set'],len(m['objects'])),(0,7,897))
        self.assertEqual(sum(c[0]==1 for c in m['cells']),4414)
        self.assertEqual(sum(o['category']==2 for o in m['objects']),1)
        self.assertEqual(len(m['tail']),32)
        slots=[None]*16384
        for x in range(256):
            for y in range(256):slots[x//2*128+y//2]=struct.unpack_from('<H',raw,21+(x*256+y)*5+3)[0]
        self.assertEqual(slots,m['ground'])
    def test_fade_flag_is_last_record_byte(self):
        self.assertTrue(self.m['objects'][506]['fade_enabled'])
        self.assertEqual(sum(o['fade_enabled'] for o in self.m['objects']),151)
        for o in self.m['objects']:
            self.assertEqual(o['fade_enabled'],bool(self.raw[o['offset']+33]))
        other=parse_map((ROOT/'map/111.xmp').read_bytes())
        self.assertFalse(any(o['fade_enabled'] for o in other['objects']))
    def test_unparsed_tail_is_preserved(self):
        self.assertEqual(self.m['tail'],self.raw[self.m['tail_offset']:])
        self.assertEqual(len(self.m['tail']),160)

if __name__=='__main__':unittest.main()
