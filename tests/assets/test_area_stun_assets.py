"""T780 independent full original AN/INA oracle and isolated deterministic build."""
import _paths
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import build_area_stun_assets as builder
from protocol import crypt, TABLE
from area_stun_effect import decode_area_stun_an, blend_rgb565
from fireball_effect import decode_marked_an
from ina import FormatError, parse_ina_bytes

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))


def original_frames(raw):
    """Independent linear record reader; compare every pixel, EOL and source byte."""
    count = int.from_bytes(raw[:4], 'little')
    offset, frames = 4, []
    for index in range(count):
        start = offset
        marker, x, y, w, h, size = struct.unpack_from('<HhhHHI', raw, offset)
        assert marker == 0x7531
        offset += 14
        payload = raw[offset:offset + size]
        records = int.from_bytes(payload[:2], 'little')
        q, row, column, pixels, stream = 2, 0, 0, [], []
        for _ in range(records):
            begin = q
            high, skip, run = struct.unpack_from('<HHH', payload, q)
            assert high == 0 and row < h
            column += skip
            q += 6
            rec = dict(source_offset=offset + begin, skip=skip, run=run)
            if run == 65535:
                width = int.from_bytes(payload[q:q + 2], 'little')
                assert column == w == width
                rec['row_width'] = width
                q += 2
                row += 1
                column = 0
            else:
                assert run > 0 and column + run <= w
                values = list(struct.iter_unpack('<BH', payload[q:q + run * 3]))
                assert len(values) == run
                pixels.extend([column + i, row, keep, color] for i, (keep, color) in enumerate(values))
                column += run
                q += run * 3
            rec['next_offset'] = offset + q
            stream.append(rec)
        assert q == size and row == h and column == 0
        frames.append(dict(x=x, y=y, width=w, height=h, pixels=pixels, records=records,
                           source_offset=start, next_offset=offset + size, payload_bytes=size,
                           payload_sha256=builder.sha(payload), record_stream=stream,
                           decoded_xy_keep_rgb555_sha256=builder.sha(b''.join(struct.pack('<HHBH', *p) for p in pixels))))
        offset += size
    assert offset == len(raw)
    return frames


class AreaStunOriginalAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not CLIENT.is_dir():
            raise unittest.SkipTest('Original client unavailable; set LRMM_CLIENT_ROOT')
        parent = ROOT / 'var/t780-build/tests'
        parent.mkdir(parents=True, exist_ok=True)
        cls.tmp = tempfile.TemporaryDirectory(dir=parent)
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.base = Path(cls.tmp.name)
        cls.output = cls.base / 'pack'
        cls.pack = builder.build_area_stun_assets(CLIENT, cls.output)

    def test_resisted_script_shares_only_the_first_slot(self):
        def slots(number):
            raw = (CLIENT / f'data/script/spl{number}.sct').read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),
                             builder.evidence()['sources'][f'data/script/spl{number}.sct'])
            lines = crypt(raw, 123, TABLE[500]).decode('gb18030').splitlines()
            return [list(map(int, line.split())) for line in lines[1:13]]
        success, resisted = slots(210), slots(212)
        self.assertEqual([row[0] for row in resisted], [row[0] for row in success])
        self.assertEqual([row[0] for row in resisted], [1,1,2,0,1,0,2,0,1,0,92,150])
        self.assertTrue(all(len(row) >= 2 and not any(row[1:]) for row in resisted))
        self.assertEqual([row[1] for row in success][-2:], [93,161])

    def test_all_37_frames_669944_pixels_records_and_native_blend(self):
        count, total = 0, 0
        for effect, expected_count in zip(self.pack['effects'], (154213, 22188, 493543)):
            resource = effect['resource']
            raw = (CLIENT / f'data/sprite/{resource}.an').read_bytes()
            decoded = decode_area_stun_an(raw, resource=resource)
            oracle = original_frames(raw)
            self.assertEqual(len(decoded['frames']), len(oracle))
            self.assertEqual(effect['metadata']['recorded_pixels'], expected_count)
            keeps = Counter()
            for actual, reference, frame, digest in zip(decoded['frames'], oracle, effect['frames'], effect['metadata']['decoded_frame_sha256']):
                self.assertEqual({k: actual[k] for k in reference}, reference)
                self.assertEqual(frame, {k: reference[k] for k in frame})
                self.assertEqual(digest, reference['decoded_xy_keep_rgb555_sha256'])
                for x, y, keep, color in frame['pixels']:
                    self.assertTrue(0 <= x < frame['width'] and 0 <= y < frame['height'])
                    keeps[str(keep)] += 1
                    # Independent native contribution/OR/u16 on black and white.
                    for dst in (0, 65535):
                        channels = [((color >> s) & 31) + (((dst >> d) & 31) * keep // 30)
                                    for s, d in ((10, 11), (5, 6), (0, 0))]
                        expected = ((channels[0] * 32 | channels[1]) * 64 | channels[2]) % 65536
                        self.assertEqual(blend_rgb565(color, keep, dst), expected)
                total += len(frame['pixels'])
                count += 1
            self.assertEqual(effect['metadata']['keep_counts'], dict(keeps))
        self.assertEqual((count, total), (37, 669944))
        self.assertEqual(self.pack['effects'][2]['metadata']['bounds'], [-361, -238, 350, 279])

    def test_full_ina_steps_and_pinned_sources_and_pcm(self):
        self.assertEqual(len(self.pack['source_sha256']), 13)
        for name, digest in self.pack['source_sha256'].items():
            self.assertEqual(builder.sha((CLIENT / name).read_bytes()), digest)
        for e, slot, pass_, calls, end, sound in zip(self.pack['effects'], (0, 1, 0), (1, 1, 4), (1, 1, 2), (17, 78, 40), (92, 93, 0)):
            self.assertEqual([e[k] for k in ('slot','trigger','attach','pass','action','ticks_per_step','timer_calls_per_tick','completion_step','creation_sound')],
                             [slot, slot + 1, 2, pass_, slot, 2, calls, end, sound])
            raw = (CLIENT / f"data/sprite/{e['resource']}.ina").read_bytes()
            self.assertEqual(struct.unpack_from('<III', raw, 484), (slot, end + 1, 0))
            self.assertEqual(len(raw), 496 + (end + 1) * 74)
            for index, step in enumerate(e['steps']):
                offset = 496 + index * 74
                self.assertEqual(list(struct.unpack_from('<5h', raw, offset)), step['events'])
                for layer in range(8):
                    order, frame, rotation, a, b, c, flags = struct.unpack_from('<bhbbbbB', raw, offset + 10 + layer * 8)
                    self.assertEqual((order, rotation, a, b, c), (layer, 0, 0, 0, 0))
                    self.assertEqual((frame, flags), (step['frame'], step['flags']) if layer == 0 else (-1, 0))
        self.assertEqual([s['visible'] for s in self.pack['effects'][1]['steps']], [False] * 11 + [True] * 68)
        for sound in self.pack['sounds']:
            self.assertEqual((self.output / sound['file']).read_bytes(), (CLIENT / 'data/effect' / sound['file']).read_bytes())
            self.assertEqual(sound['sample_frames'], {92:15126,93:19784}[sound['id']])

    def test_wide_full_payload_truncation_tamper_and_old_limit(self):
        raw = (CLIENT / 'data/sprite/ef411.an').read_bytes()
        with self.assertRaisesRegex(FormatError, 'dimensions'):
            decode_marked_an(raw, max_frames=8, max_pixels=550000)
        for frame in self.pack['effects'][2]['metadata']['source_frames']:
            for bad in (raw[:frame['next_offset'] - 1], raw[:frame['source_offset'] + 13]):
                with self.assertRaises(FormatError):
                    decode_marked_an(bad, max_frames=8, max_pixels=550000, max_dimension=712)
        for resource in ('ef150', 'ef161', 'ef411'):
            original = (CLIENT / f'data/sprite/{resource}.an').read_bytes()
            for bad in (original[:-1], original + b'\0'):
                with self.assertRaisesRegex(FormatError, 'SHA256'):
                    decode_area_stun_an(bad, resource=resource)
        ina = parse_ina_bytes((CLIENT / 'data/sprite/ef150.ina').read_bytes())
        for edit in (lambda v:v.update(directions=2), lambda v:v['banks'].__setitem__(0,1),
                     lambda v:v['strides'].__setitem__(0,19), lambda v:v['actions'][0]['steps'].pop(),
                     lambda v:v['actions'][0]['steps'][0]['layers'][0].update(flags=0),
                     lambda v:v['actions'][0]['steps'][0]['events'].__setitem__(0,92)):
            bad = copy.deepcopy(ina)
            edit(bad)
            with mock.patch.object(builder,'parse_ina_bytes',return_value=bad), self.assertRaises(FormatError):
                builder.build_area_stun_assets(CLIENT,self.base/'bad-ina')
            self.assertFalse((self.base/'bad-ina').exists())

    def test_reproducible_cli_manifest_browser_and_commonjs(self):
        second = self.base / 'cli'
        subprocess.run([sys.executable, '-B', str(ROOT/'tools/build_area_stun_assets.py'), '--client-root',str(CLIENT), '--output-dir',str(second)], check=True, capture_output=True)
        for name in builder.FILES:
            self.assertEqual((self.output/name).read_bytes(),(second/name).read_bytes())
        manifest=json.loads((self.output/'manifest.json').read_text())
        for name,digest in manifest['output_sha256'].items():
            self.assertEqual(builder.sha((self.output/name).read_bytes()),digest)
        subprocess.run(['node','-e','const fs=require("fs"),vm=require("vm"),p=process.argv[1],c={window:{}};vm.runInNewContext(fs.readFileSync(p,"utf8"),c);if(JSON.stringify(c.window.LRMM_AREA_STUN_ASSETS)!==JSON.stringify(require(p)))throw Error("global");',str(self.output/'area-stun-assets.js')],check=True)

    def test_every_source_pin_fails_before_output(self):
        fake=self.base/'fake'
        for name in self.pack['source_sha256']:
            path=fake/name
            path.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(CLIENT/name,path)
        for name in self.pack['source_sha256']:
            path=fake/name
            raw=path.read_bytes()
            path.write_bytes(raw+b'\0')
            with self.assertRaisesRegex(FormatError,'SHA256'):
                builder.build_area_stun_assets(fake,self.base/'bad-source')
            self.assertFalse((self.base/'bad-source').exists())
            path.write_bytes(raw)
        with self.assertRaisesRegex(FormatError,'profile'):
            builder.build_area_stun_assets(CLIENT,self.base/'bad-source',profile='other')

    def test_output_scope_staging_and_root_publish_isolated(self):
        for path in (self.output,ROOT/'var/t780-build',ROOT/'web/area-stun/child',CLIENT/'data/area-stun'):
            with self.assertRaises(FormatError):
                builder.build_area_stun_assets(CLIENT,path)
        alias=self.base/'alias'
        alias.symlink_to(self.output,target_is_directory=True)
        with self.assertRaises(FormatError):
            builder.build_area_stun_assets(CLIENT,alias)
        project=self.base/'isolated-project'
        dest=project/'web/area-stun'
        with mock.patch.object(builder,'ROOT',project):
            builder.build_area_stun_assets(CLIENT,dest)
            before={name:(dest/name).read_bytes() for name in builder.FILES}
            (dest/'unrelated').write_text('preserve')
            builder.build_area_stun_assets(CLIENT,dest)
            self.assertEqual((dest/'unrelated').read_text(),'preserve')
            write=Path.write_bytes
            for failed in builder.FILES:
                def fail(path,raw):
                    if path.name==failed:
                        write(path,raw[:10])
                        raise OSError('injected staging failure')
                    return write(path,raw)
                with mock.patch.object(Path,'write_bytes',fail),self.assertRaises(OSError):
                    builder.build_area_stun_assets(CLIENT,dest)
                self.assertEqual(before,{n:(dest/n).read_bytes() for n in builder.FILES})
                self.assertFalse(list(dest.parent.glob('.area-stun-*')))
            for name in builder.FILES:
                path=dest/name
                path.unlink()
                path.symlink_to(CLIENT/'data/effect/0092.wav')
                with self.assertRaisesRegex(FormatError,'symlink'):
                    builder.build_area_stun_assets(CLIENT,dest)
                path.unlink()
                path.write_bytes(before[name])


if __name__=='__main__':
    unittest.main()
