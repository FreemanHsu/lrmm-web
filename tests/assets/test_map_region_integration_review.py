"""T325: original 176 resources + synthetic EE, never a live navigation test."""
import _paths
from _map_catalog import REGISTERED_MAPS
import base64
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import types
import unittest
from unittest.mock import patch

import build_world
import map_region_assets
from map_regions import RegionGrid, parse_region_update

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / 'var/t325'
PROFILE = 'xmp176-regions-static-label-v1'
# Independently transcribed original signed16 records, in file order.
REGIONS = (
    (254,210,222,44,58),(4,208,216,209,216),(4,128,139,191,198),
    (4,144,153,128,135),(4,139,147,60,67),(2,213,226,86,103),
    (3,169,179,105,114),(3,190,198,143,152),(2,220,233,179,190),
    (8,145,152,90,97),(8,167,176,30,38),(8,160,168,146,153),
    (8,36,44,219,228),(251,63,73,32,45),(7,72,85,216,230),
    (7,110,123,163,179),(6,74,89,145,160),(6,127,134,92,98),
    (6,101,110,114,121),(5,83,94,85,97),(5,138,147,34,44),
    (254,184,192,79,86),(254,206,212,111,118),(254,124,130,123,129),
    (254,111,114,136,139),(254,132,138,204,209),(254,213,219,195,201),
    (254,228,234,216,222),(254,200,208,62,70),(254,221,225,27,30),
    (251,156,162,29,35),(251,103,110,72,80),(251,37,43,90,96),
    (251,40,48,123,130),(251,96,104,167,173),(251,54,62,219,226),
    (251,118,124,225,232),(1,226,230,201,206),(1,193,198,125,130),
    (1,228,232,34,38),(1,157,161,115,119))
KEYS = ('label', 'xmin', 'xmax', 'ymin', 'ymax')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def synthetic_body(mode, records):
    return bytes((238, mode)) + len(records).to_bytes(2, 'little') + b''.join(bytes(r) for r in records)


def from_world(world):
    """Explicit integration adapter: retain raw u16 and x-major order."""
    raw = base64.b64decode(world['metadata_b64'], validate=True)
    attrs = tuple(int.from_bytes(raw[i:i+2], 'little') for i in range(0, len(raw), 2))
    meta = world['region_metadata']
    return RegionGrid(world['width'], world['height'],
                      base64.b64decode(world['flags_b64'], validate=True), attrs,
                      meta['ordered_regions'], meta['static_label'])


def literal_apply(state, height, regions, raw):
    """Literal ordered record/rectangle/cell interpreter; no production helpers."""
    for at in range(4, len(raw), 4):
        label, operation, value, opaque = raw[at:at+4]
        for tag, x0, x1, y0, y1 in regions:
            if label != tag:
                continue
            for x in range(x0, x1+1):
                for y in range(y0, y1+1):
                    c = state[x*height+y]
                    if operation == 1:
                        c[4] = value if raw[1] in (0, 1) else 0
                        if c[4] >= 101:
                            c[3] = (c[3]+1) % 256
                    elif operation == 2:
                        for slot, mask in ((1, 1), (2, 2), (3, 4)):
                            if value & mask:
                                c[slot] = (c[slot]+1) % 256 if raw[1] in (0, 1) else max(0, c[slot]-1)


def snapshot_cells(snapshot):
    return list(map(list, zip(snapshot.channel0, snapshot.primary_1,
                             snapshot.primary_2, snapshot.primary_4, snapshot.attributes)))


class RegionIntegrationReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.environ.get('LRMM_CLIENT_ROOT'):
            raise RuntimeError('T325 requires explicit LRMM_CLIENT_ROOT; no configuration fallback')
        cls.data = Path(os.environ['LRMM_CLIENT_ROOT']).resolve() / 'data'
        OUT.mkdir(parents=True, exist_ok=True)
        sentinel = OUT / 'config-must-not-exist.json'
        if sentinel.exists():
            raise RuntimeError('T325 configuration sentinel exists')
        os.environ['LRMM_CONFIG'] = str(sentinel)
        cls.sources = {}
        cls.report = {'scope': 'offline_original_resources_synthetic_EE_partial_state', 'checks': {}}
        original_read = Path.read_bytes

        def guarded_read(path):
            raw = original_read(path)
            if path.is_relative_to(cls.data):
                rel = str(path.relative_to(cls.data))
                sha = digest(raw)
                if rel in cls.sources and cls.sources[rel] != sha:
                    raise AssertionError('original input changed: ' + rel)
                cls.sources[rel] = sha
            return raw

        cls.reader = patch.object(Path, 'read_bytes', guarded_read)
        cls.reader.start()
        cls.addClassCleanup(cls.reader.stop)
        cls.xmp = (cls.data / 'map/176.xmp').read_bytes()
        cls.sct = (cls.data / 'script/map.sct').read_bytes()
        cls.raw_cells = [tuple(struct.unpack_from('<BHH', cls.xmp, 21+5*i)) for i in range(65536)]
        spec = {'label': 'T325 offline source 176', 'preview': dict(build_world.MAPS['130']['preview'])}
        with patch.dict(build_world.MAPS, {'176': spec}), contextlib.redirect_stdout(io.StringIO()):
            cls.strict = build_world.build('176', output_dir=OUT/'strict')
            cls.world = build_world.build('176', output_dir=OUT/'preview', region_profile=PROFILE)

    @classmethod
    def tearDownClass(cls):
        after = {p: digest((cls.data/p).read_bytes()) for p in cls.sources}
        cls.report['source_sha256'] = cls.sources
        cls.report['sources_unchanged'] = after == cls.sources
        cls.report['output_sha256'] = {
            str(p.relative_to(OUT)): digest(p.read_bytes())
            for folder in ('preview', 'strict', 'registered', 'baseline')
            for p in sorted((OUT/folder).rglob('*')) if p.is_file()}
        (OUT/'integration-report.json').write_text(json.dumps(cls.report, sort_keys=True, indent=2)+'\n')
        if after != cls.sources:
            raise AssertionError('original source changed')

    def test_original_identity_order_static_column_and_raw_grid(self):
        self.assertEqual(digest(self.xmp), 'dded784ebdfed2ad09f612cbb83df5ca430d137eca163bea7bf4fc901e4d1428')
        self.assertEqual(digest(self.sct), '2b120932f2d623a2e87e5df7ab197e6abb9e707e53dcb85e2540e7e1ed3e2e87')
        self.assertEqual(tuple(struct.iter_unpack('<5h', self.xmp[333846:334256])), REGIONS)
        self.assertEqual(self.xmp[333845], 41)
        self.assertEqual(self.xmp[334256:], b'\0')
        meta = self.world['region_metadata']
        self.assertEqual(meta['ordered_regions'], [dict(zip(KEYS, r)) for r in REGIONS])
        # Verify only the original row, with absolute decoder position, independently.
        table_raw = (REPO/'gateway/cipher-table.json').read_bytes()
        self.assertEqual(digest(table_raw), '6518eedc5346ad3f3bd07fe051a7235e63a5a18888cec212fb1b2fb071927792')
        table = json.loads(table_raw)
        row = bytes(self.sct[i] ^ table[511-(i % 256)*2] ^ table[247] ^ table[500] for i in range(4317, 4343))
        self.assertEqual(row, bytes.fromhex('31373609b0c2ccd8c5e5cbb90930093009330930093109360d0a'))
        self.assertEqual(row.rstrip(b'\r\n').split(b'\t')[5:7], [b'0', b'1'])
        self.assertEqual(meta['static_label'], 0)
        self.assertEqual(meta['source_sha256'], {p: self.sources[p] for p in ('map/176.xmp', 'script/map.sct')})
        self.assertEqual(base64.b64decode(self.world['flags_b64']), bytes(c[0] for c in self.raw_cells))
        self.assertEqual(base64.b64decode(self.world['metadata_b64']),
                         b''.join(self.xmp[22+5*i:24+5*i] for i in range(65536)))
        for index, (label,x0,x1,y0,y1) in enumerate(REGIONS):
            for other,xx0,xx1,yy0,yy1 in REGIONS[index+1:]:
                if label == other:
                    self.assertFalse(max(x0,xx0) <= min(x1,xx1) and max(y0,yy0) <= min(y1,yy1))
        state = from_world(self.world).snapshot()
        expected = [[0, int(bool(f&1)), int(bool(f&2)), int(bool(f&4)) + int(101 <= a <= 32767), a]
                    for f, a, tile in self.raw_cells]
        self.assertEqual(snapshot_cells(state), expected)
        self.assertEqual(state.scope, 'shared_primary_channel0_secondary_attributes_partial')
        self.assertEqual(state.secondary_0, bytes(65536))
        self.assertIn('complete_collision', state.unimplemented)
        self.assertFalse(hasattr(state, 'flags'))
        # The original map has only attr0; nonzero signed/u16 boundaries need synthetic coverage.
        self.assertEqual(set(state.attributes), {0})
        self.report['checks']['original_grid'] = {'cells': 65536, 'regions': 41, 'static_label': 0, 'original_attributes': [0]}

    def test_original_grid_synthetic_EE_order_unknowns_maximum_and_atomic_rejection(self):
        grid = from_world(self.world)
        expected = [[0, int(bool(f&1)), int(bool(f&2)), int(bool(f&4)), a] for f,a,t in self.raw_cells]
        packets = [
            synthetic_body(0, ((254,2,7,255),(1,1,255,3),(251,9,255,1))),
            synthetic_body(0, ((254,2,7,255),(1,1,255,3),(251,9,255,1))),
            synthetic_body(1, ((1,1,101,0),(1,1,100,0),(0,2,7,0))),
            synthetic_body(255, ((254,2,249,7),(1,1,255,8),(251,0,255,9))),
            synthetic_body(1, tuple((r[0],2,7,128) for r in REGIONS)*34 + ((1,1,101,9),)*4),
            synthetic_body(2, tuple((r[0],2,7,0) for r in REGIONS)*34 + ((1,1,101,0),)*4),
        ]
        self.assertEqual(len(packets[-1]), 5596)
        for raw in packets:
            literal_apply(expected, 256, REGIONS, raw)
            packet = grid.apply(raw)
            self.assertEqual(packet.body, raw)
            self.assertEqual(snapshot_cells(grid.snapshot()), expected)
        unknown = parse_region_update(packets[3])
        self.assertFalse(unknown.mode_reviewed)
        self.assertEqual(unknown.unknown_operation_indices, (2,))
        self.assertEqual(unknown.nonzero_opaque_indices, (0,1,2))
        before = grid.snapshot()
        for bad in (packets[-1]+b'xx', synthetic_body(1, ((1,2,7,0),)*1399), packets[0][:-1]):
            with self.assertRaises(ValueError):
                grid.apply(bad)
            self.assertEqual(grid.snapshot(), before)
        self.report['checks']['synthetic_EE'] = {'packets': len(packets), 'max_body_bytes': 5596,
            'state_sha256': digest(json.dumps(expected, separators=(',', ':')).encode())}

    def test_synthetic_u16_xmajor_overlap_and_record_order_adapter(self):
        # Original 176 has neither nonzero attrs nor same-label overlapping rectangles.
        world = {'width': 2, 'height': 3, 'flags_b64': base64.b64encode(bytes((0,1,2,4,7,248))).decode(),
            'metadata_b64': base64.b64encode(bytes.fromhex('000064006500ff7f0080ffff')).decode(),
            'region_metadata': {'static_label': 1, 'ordered_regions': [
                dict(zip(KEYS, (1,0,1,1,2))), dict(zip(KEYS, (1,1,1,2,2)))]}}
        saved = copy.deepcopy(world)
        grid = from_world(world)
        expected = [[0,0,0,0,0],[1,1,0,0,100],[1,0,1,1,101],
                    [0,0,0,2,32767],[1,1,1,1,32768],[1,0,0,0,65535]]
        self.assertEqual(snapshot_cells(grid.snapshot()), expected)
        for raw in (synthetic_body(1, ((1,1,101,7),(1,1,100,3))),
                    synthetic_body(1, ((1,2,7,0),)*255),
                    synthetic_body(2, ((1,1,101,0),(1,2,7,0)))):
            literal_apply(expected, 3, ((1,0,1,1,2),(1,1,1,2,2)), raw)
            grid.apply(raw)
            self.assertEqual(snapshot_cells(grid.snapshot()), expected)
        self.assertEqual(world, saved)

    def test_default_no_region_reads_or_output_changes_and_profile_rejection(self):
        plain = copy.deepcopy(self.world)
        plain.pop('region_metadata')
        self.assertEqual(plain, self.strict)
        for name in ('ground-atlas.png', 'objects-atlas.png'):
            self.assertEqual((OUT/'preview/maps/176'/name).read_bytes(), (OUT/'strict/maps/176'/name).read_bytes())
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('unexpected IO')), \
             patch.object(Path, 'mkdir', side_effect=AssertionError('unexpected output')):
            self.assertIsNone(map_region_assets.prepare('176', b'', {}, lambda _: self.fail('SCT read')))
            for kw in ({'ina_profile': False}, {'reference_profile': 'any'}, {'region_profile': 'unknown'}):
                args = {'region_profile': PROFILE, **kw}
                with self.assertRaises(ValueError):
                    build_world.build('176', output_dir=OUT/'rejected', **args)
        # Compare all five default outputs with the pre-T322 builder, not a copied expected function.
        baseline = types.ModuleType('_t325_pre_region_builder')
        source = subprocess.run(['git', 'show', '6b0f2e132cb4a53a8b49282a66161a64aef0cc4a:tools/build_world.py'], cwd=REPO,
                                check=True, capture_output=True, text=True).stdout
        exec(compile(source, 'baseline_build_world.py', 'exec'), baseline.__dict__)
        original_read = Path.read_bytes
        def no_region_read(path):
            if path.name in ('map.sct', 'cipher-table.json'):
                raise AssertionError('default build read optional region source')
            return original_read(path)
        with patch.object(Path, 'read_bytes', no_region_read), contextlib.redirect_stdout(io.StringIO()):
            for mid in ('057','111','112','130'):
                build_world.build(mid, output_dir=OUT/'registered')
                baseline.build(mid, output_dir=OUT/'baseline')
                suffix = Path('.') if mid == '057' else Path('maps')/mid
                for name in ('world.json','world-data.js','world-validation.json','ground-atlas.png','objects-atlas.png'):
                    self.assertEqual((OUT/'registered'/suffix/name).read_bytes(), (OUT/'baseline'/suffix/name).read_bytes())
        self.assertEqual(set(build_world.MAPS), REGISTERED_MAPS)
        self.report['checks']['default_unchanged'] = {'maps': 4, 'byte_identical_outputs': 20,
                                                     'baseline_commit': '6b0f2e1'}


if __name__ == '__main__':
    unittest.main()
