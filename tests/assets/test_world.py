import _paths
"""Independent checks against the raw XMP and native loader's write order."""
import hashlib,json,struct,unittest
from collections import Counter
from build_world import MAPS, parse_map, preview_positions
from decode import ROOT, an, tiles
from ina import parse_ina, resolve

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

class Map130SourceTest(unittest.TestCase):
    """Exact T189 source set; decode in memory without creating map caches."""
    RESOURCES = ('005,006,007,008,009,016,017,019,021,026,028,034,035,036,037,038,'
                 '041,042,044,045,046,049,066,086,087,088,141,145,149,154,303,304').split(',')

    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT/'map/130.xmp').read_bytes()
        cls.m = parse_map(cls.raw)

    def test_source_layout_and_ground_write_order(self):
        m = self.m
        self.assertEqual((m['header_flag'], m['width'], m['height'], m['tile_set'], m['second_set']),
                         (0, 256, 256, 6, 0))
        self.assertEqual(Counter(c[0] for c in m['cells']), {7: 57495, 0: 7962, 4: 79})
        self.assertEqual((len(m['objects']), m['tail_offset'], len(m['tail'])), (466, 344081, 62))
        self.assertEqual(m['tail'], self.raw[m['tail_offset']:])
        slots = [None] * 16384
        for x in range(256):
            for y in range(256):
                slots[(x//2)*128+y//2] = struct.unpack_from('<H', self.raw, 21+(x*256+y)*5+3)[0]
        self.assertEqual(slots, m['ground'])

    def test_exact_source_dependencies_and_fingerprint(self):
        resources = {'ob'+number for number in self.RESOURCES}
        self.assertEqual({obj['resource'] for obj in self.m['objects']}, resources)
        paths = ['map/130.xmp', 'tile/6.tile'] + [
            f'objects/{resource}.{suffix}' for resource in sorted(resources) for suffix in ('ina', 'an')]
        self.assertEqual(len(paths), 66)
        hashes = {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in paths}
        canonical = json.dumps(hashes, sort_keys=True, separators=(',', ':')).encode()
        self.assertEqual(hashlib.sha256(canonical).hexdigest(),
                         '44c7f7093e7741b21827ac127337cbae9d1f63afc6e4d864af9c5624ac6c15b9')

    def test_preview_points_clear_all_channels_and_nearby_cells(self):
        positions = preview_positions(self.m, MAPS['130'])
        self.assertEqual(positions['spawn'], [127, 128])
        x, y = positions['spawn']
        self.assertEqual(positions['pet_spawn'], [x-1, y])
        self.assertTrue(0 < x < 255 and 0 < y < 255)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                self.assertEqual(self.m['cells'][(x+dx)*256+y+dy][0] & 7, 0)
        self.assertEqual(positions['preview']['purpose'], 'offline preview only, not server spawn')

    def test_ground_and_all_object_frame_dependencies_decode(self):
        ground = tiles('6.tile')
        self.assertEqual(len(ground), 272)
        self.assertTrue(all(im.width <= 128 and im.height <= 64 for im in ground))
        self.assertTrue(all(0 <= ref < len(ground) for ref in self.m['ground']))
        cache = {f'ob{number}': (parse_ina(ROOT/f'objects/ob{number}.ina'),
                                 an(f'objects/ob{number}.an')) for number in self.RESOURCES}
        references = set()
        for obj in self.m['objects']:
            ina, images = cache[obj['resource']]
            self.assertEqual(ina['enabled'], [1, 0, 0, 0, 0, 0, 0, 0])
            action = next(a for a in ina['actions'] if a['id'] == obj['action'])
            self.assertLess(obj['step'], len(action['steps']))
            self.assertLess(obj['direction'], ina['directions'])
            idx, flip = resolve(ina, action, action['steps'][obj['step']], 0, obj['direction'])
            self.assertTrue(0 <= idx < len(images))
            self.assertEqual(obj['category'], 0)
            references.add((obj['resource'], idx, flip))
        self.assertEqual(len(references), 120)


if __name__=='__main__':unittest.main()
