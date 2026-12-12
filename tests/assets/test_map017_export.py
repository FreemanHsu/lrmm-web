"""017 only: original references/pixels/grids/tail; preserve five existing map specifications.

Read LRMM_MAP017_EXPORT_ROOT when verifying an isolated build, otherwise web.
No builds, shared-cache writes, game actions or source mutations in this test.
"""
import _paths
import base64
import json
import os
from pathlib import Path
import struct
import unittest
from PIL import Image

from an_container import parse_an_container
from build_world import MAPS, parse_map, preview_positions
from decode import ROOT, OUT, tiles
from ina import parse_ina, resolve
import map_registered_regions as regions
from verify_ob138_projection import reference_rgba

REPO = Path(__file__).resolve().parents[2]


class Map017ExportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output = Path(os.environ.get('LRMM_MAP017_EXPORT_ROOT', str(OUT)))
        cls.folder = cls.output/'maps/017'
        cls.world = json.loads((cls.folder/'world.json').read_text())
        cls.report = json.loads((cls.folder/'world-validation.json').read_text())
        cls.evidence = json.loads((REPO/'docs/evidence/t599-map017-source.json').read_text())
        cls.raw = (ROOT/'map/017.xmp').read_bytes()
        cls.original = parse_map(cls.raw)

    def test_source_identity_grid_and_native_ground_write_order(self):
        w, raw, spec = self.world, self.raw, self.evidence['source']
        self.assertEqual((len(raw), regions.sha(raw)), (spec['bytes'], spec['sha256']))
        self.assertEqual((w['map'], w['label'], w['width'], w['height'], w['tile_set']),
                         ('017', '米格瑞塔东海岸', 256, 256, 8))
        cells = list(struct.iter_unpack('<BHH', raw[21:327701]))
        self.assertEqual(base64.b64decode(w['flags_b64']), bytes(c[0] for c in cells))
        self.assertEqual(base64.b64decode(w['metadata_b64']),
                         b''.join(c[1].to_bytes(2, 'little') for c in cells))
        ground = [None]*16384
        for x in range(256):
            for y in range(256):
                ground[(x//2)*128+y//2] = cells[x*256+y][2]
        self.assertEqual(w['ground'], ground)
        self.assertEqual(self.report['flags'], {'0':40491, '7':20427, '4':4618})
        self.assertEqual(self.report['object_refs_validated'], 1238)
        self.assertEqual(self.report['unparsed_tail_bytes'], 0)
        self.assertEqual(self.report['source_sha256'], self.evidence['source_sha256'])
        self.assertEqual(len(self.report['source_sha256']), 15)

        for relative, digest in self.report['source_sha256'].items():
            self.assertEqual(regions.sha((ROOT/relative).read_bytes()), digest, relative)
        self.assertEqual(preview_positions(self.original, MAPS['017']), self.evidence['preview'])
        for k, value in self.evidence['preview'].items():
            self.assertEqual(w[k], value)
        x, y = w['spawn']
        self.assertTrue(all(not cells[(x+dx)*256+y+dy][0]&7
                            for dx in (-1,0,1) for dy in (-1,0,1)))
        self.assertEqual(w['ground_atlas'], 'maps/017/ground-atlas.png')
        self.assertEqual(w['objects_atlas'], 'maps/017/objects-atlas.png')
        js = (self.folder/'world-data.js').read_text()
        prefix = 'window.MAP_WORLDS = window.MAP_WORLDS || {}; window.MAP_WORLDS["017"] = '
        self.assertTrue(js.startswith(prefix))
        self.assertEqual(json.loads(js[len(prefix):-2]), w)

    def test_all_1238_placements_resolve_to_original_initial_frames(self):
        self.assertEqual(len(self.world['objects']), 1238)
        self.assertEqual(len(self.world['textures']), 71)
        decoded = {}
        names_at = 327705
        names = [self.raw[names_at+i*16:names_at+(i+1)*16].split(b'\0')[0]
                 for i in range(6)]
        self.assertEqual(struct.unpack_from('<I', self.raw, names_at+96)[0], 1238)
        for i, obj in enumerate(self.world['objects']):
            raw = self.raw[327805+i*34:327805+(i+1)*34]
            self.assertEqual(obj['raw'], list(raw))
            name = names[int.from_bytes(raw[5:9], 'little')]
            resource = 'ob'+str(int(name[2:name.index(b'.')])).zfill(3)
            self.assertEqual(obj['resource'], resource)
            self.assertEqual((obj['x'], obj['y']), struct.unpack_from('<ii', raw, 11))
            self.assertEqual((obj['action'], obj['step'], obj['speed']), struct.unpack_from('<3H', raw, 19))
            self.assertEqual((obj['direction'], obj['visible'], obj['file_visible'], obj['category'], obj['fade_enabled']),
                             (0, True, bool(raw[28]), raw[30], bool(raw[33])))
            if resource not in decoded:
                ina = parse_ina(ROOT/f'objects/{resource}.ina')
                container = parse_an_container((ROOT/f'objects/{resource}.an').read_bytes())
                self.assertFalse(container['marked_seen'])
                self.assertEqual(ina['enabled'], [1,0,0,0,0,0,0,0])
                decoded[resource] = ina, container
            ina, container = decoded[resource]
            action = next(a for a in ina['actions'] if a['id'] == obj['action'])
            index, mirror = resolve(ina, action, action['steps'][obj['step']], 0, 0)
            self.assertTrue(0 <= index < container['frame_count'])
            t = self.world['textures'][obj['texture']]
            self.assertEqual((t['source'], t['frame'], t['mirror']), (resource+'.an', index, mirror))
            self.assertNotIn('render_kind', t)
        self.assertEqual(sorted(decoded), self.evidence['actual_resources'])
        self.assertNotIn('ina_projections', self.world)
        self.assertNotIn('initial_reference_projection', self.world)

    def test_all_ground_atlas_pixels(self):
        originals = tiles('8.tile')
        self.assertEqual(len(originals), self.evidence['ground_frame_count'])
        with Image.open(self.output/self.world['ground_atlas']) as atlas:
            for i, frame in enumerate(originals):
                expected = Image.new('RGBA', (128, 64))
                expected.alpha_composite(frame, (0, 0))
                x, y = i%16*128, i//16*64
                self.assertEqual(atlas.crop((x,y,x+128,y+64)).tobytes(), expected.tobytes(), f'tile {i}')
        self.assertTrue(all(0 <= i < len(originals) for i in self.world['ground']))

    def test_all_71_object_texture_pixels_and_anchors(self):
        decoded = {}
        with Image.open(self.output/self.world['objects_atlas']) as atlas:
            for t in self.world['textures']:
                source = t['source']
                if source not in decoded:
                    data = (ROOT/'objects'/source).read_bytes()
                    decoded[source] = data, parse_an_container(data)
                data, container = decoded[source]
                frame = container['frames'][t['frame']]
                if frame['kind'] == 'empty_marker':
                    dx = dy = 0
                    pixels = Image.new('RGBA', (1,1))
                else:
                    dx, dy = frame['anchor']
                    pixels = Image.frombytes('RGBA', tuple(frame['dimensions']),
                        reference_rgba(data[frame['payload_offset']:frame['next_offset']], *frame['dimensions']))
                    if t['mirror']:
                        dx = -dx-pixels.width
                        pixels = pixels.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                self.assertEqual((t['dx'], t['dy'], t['w'], t['h']), (dx,dy,*pixels.size))
                x,y = t['sx'],t['sy']
                self.assertLessEqual(x+pixels.width, atlas.width)
                self.assertLessEqual(y+pixels.height, atlas.height)
                self.assertEqual(atlas.crop((x,y,x+pixels.width,y+pixels.height)).tobytes(),
                                 pixels.tobytes(), f'{source}/{t["frame"]}')

    def test_original_regions_static_label_and_no_unparsed_suffix(self):
        # Sequential original table boundaries, independent of parse_map/manifest.
        at = 21+256*256*5
        names = int.from_bytes(self.raw[at:at+4], 'little')
        at += 4+names*16
        objects = int.from_bytes(self.raw[at:at+4], 'little')
        at += 4+objects*34
        count = self.raw[at]
        end = at+1+10*count
        oracle = dict(offset=at, background_offset=end, background=self.raw[end],
            suffix=self.raw[end+1:], regions=[dict(zip(('label','xmin','xmax','ymin','ymax'),
                struct.unpack_from('<5h', self.raw, p))) for p in range(at+1,end,10)])
        metadata = regions.prepare('017', self.raw, self.original,
                                   lambda relative: (ROOT/relative).read_bytes(), profile=regions.PROFILE)
        self.assertEqual(self.world['region_metadata'], metadata)
        self.assertEqual(self.report['region_metadata'], metadata)
        self.assertEqual(metadata['ordered_regions'], oracle['regions'])
        self.assertEqual(metadata['ordered_regions'], self.evidence['ordered_regions'])
        self.assertEqual((oracle['offset'], oracle['background_offset'], oracle['background'], oracle['suffix']),
                         (369897, 370028, 0, b''))
        self.assertEqual(self.raw[oracle['offset']:].hex(), self.evidence['tail_hex'])
        self.assertEqual(metadata['static_label'], 0)
        self.assertEqual(metadata['tail']['suffix_bytes'], 0)

    def test_old_five_map_specs_and_original_gate_cells(self):
        current = json.loads(regions.MANIFEST.read_text())['maps']
        self.assertEqual(set(current), {'002', '003', '006', '014', '017', '023', '025', '057', '059', '063', '111', '112', '113', '114', '130'})
        for mid, expected in self.evidence['old_map_specs'].items():
            self.assertEqual(current[mid], expected, mid)
        for key, expected in self.evidence['gates'].items():
            mid, attr = key.split(':')
            raw = (ROOT/f'map/{mid}.xmp').read_bytes()
            self.assertEqual(regions.sha(raw), expected['source_sha256'])
            cells = list(struct.iter_unpack('<BHH', raw[21:327701]))
            points = [(x,y) for x in range(256) for y in range(256) if cells[x*256+y][1] == int(attr)]
            self.assertEqual(len(points), expected['count'])
            self.assertEqual([min(x for x,y in points),max(x for x,y in points),min(y for x,y in points),max(y for x,y in points)], expected['bounds'])
            self.assertEqual(sum(not cells[x*256+y][0]&1 for x,y in points), expected['channel0_walkable'])
            self.assertEqual(regions.sha(b''.join(struct.pack('<2H',*p) for p in points)),expected['cells_sha256'])
        arrival = [r for r in self.world['region_metadata']['ordered_regions'] if r['label']==102]
        self.assertEqual(arrival,[dict(label=102,xmin=32,xmax=37,ymin=132,ymax=141)])


if __name__ == '__main__':
    unittest.main()
