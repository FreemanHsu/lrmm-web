"""T871 offline fixtures: source pins, sparse writes, INA drift and safe output.

No local client/config required. Real originals are separately built once and
audited in var/t871; these synthetic fixtures never claim original playback.
"""
import _paths
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import area_heal_effect as effect
import build_area_heal_assets as builder
from ina import FormatError, parse_ina_bytes


def marked():
    # A skipped pixel, an overflowing keep30 contribution, a written black pixel,
    # then EOL: skip is absence; black and keep30 remain explicit sparse writes.
    records = struct.pack('<HHH', 0, 1, 2) + struct.pack('<BHBH', 30, 0x400, 0, 0)
    records += struct.pack('<HHHH', 0, 1, 0xffff, 4)
    body = struct.pack('<H', 2) + records
    return struct.pack('<IHhhHHI', 1, 0x7531, -2, -3, 4, 1, len(body)) + body


def ina_bytes():
    names = b'ef120'.ljust(50, b'\0') + bytes(350)
    header = struct.pack('<I', 0x10000001) + bytes([1] + [0] * 7) + names
    header += struct.pack('<8I', 1, *([0] * 7)) + struct.pack('<II', 1, 1) + bytes(32)
    layers = b''.join(struct.pack('<bhbbbbB', i, 0 if i == 0 else -1, 0, 0, 0, 0,
                                  32 if i == 0 else 0) for i in range(8))
    return header + struct.pack('<IIi', 0, 1, 0) + struct.pack('<5h', *([-1] * 5)) + layers


def reference():
    raw = marked()
    pixels = [[1, 0, 30, 0x400], [2, 0, 0, 0]]
    digest = hashlib.sha256(b''.join(struct.pack('<HHBH', *p) for p in pixels)).hexdigest()
    frame = dict(index=0, x=-2, y=-3, width=4, height=1, records=2, source_offset=4,
                 next_offset=len(raw), payload_bytes=len(raw) - 18,
                 payload_sha256=builder.sha(raw[18:]), decoded_xy_keep_rgb555_sha256=digest)
    return dict(ina=parse_ina_bytes(ina_bytes()), frames=[frame], pixels=2,
                keep_counts={'30': 1, '0': 1}, overflow_pixels_on_white=1, bounds=[-2, -3, 2, -2])


class AreaHealEffectTests(unittest.TestCase):
    def test_fixed_profiles_pins_and_caps(self):
        raw = marked()
        for resource in (*effect.AN_SHA256, 'ef411', None):
            with self.subTest(resource=resource), self.assertRaisesRegex(FormatError, 'resource or SHA256'):
                effect.decode_area_heal_an(raw, resource=resource)
        with self.assertRaises(TypeError):
            effect.decode_area_heal_an(bytearray(raw), resource='ef120')
        with self.assertRaisesRegex(FormatError, 'profile'):
            effect.decode_area_heal_an(raw, resource='ef120', profile='other')
        with patch.dict(effect.AN_SHA256, {'ef120': builder.sha(raw)}):
            frame = effect.decode_area_heal_an(raw, resource='ef120')['frames'][0]
        self.assertEqual(frame['pixels'], [[1, 0, 30, 0x400], [2, 0, 0, 0]])
        self.assertEqual(frame['decoded_xy_keep_rgb555_sha256'],
                         reference()['frames'][0]['decoded_xy_keep_rgb555_sha256'])
        with patch('area_heal_effect.decode_marked_an', return_value={}) as decode:
            for resource, caps in effect.LIMITS.items():
                with patch.dict(effect.AN_SHA256, {resource: builder.sha(raw)}):
                    effect.decode_area_heal_an(raw, resource=resource)
                decode.assert_called_with(raw, max_frames=caps[0], max_pixels=caps[1])

    def test_original_word_overflow_not_saturation_or_alpha(self):
        self.assertEqual(effect.blend_rgb565(0x400, 30, 0xffff), 0x07df)
        self.assertEqual(effect.blend_rgb565(0, 0, 0xffff), 0)
        self.assertEqual(effect.blend_rgb565(0, 30, 0xffff), 0xffdf)
        for source, keep, dst in ((0x7fff, 30, 0xffff), (31, 30, 0xffff),
                                  (31 << 5, 30, 0xffff), (0x421, 7, 0x8ace)):
            r = ((source >> 10) & 31) + ((dst >> 11) & 31) * keep // 30
            g = ((source >> 5) & 31) + ((dst >> 6) & 31) * keep // 30
            b = (source & 31) + (dst & 31) * keep // 30
            self.assertEqual(effect.blend_rgb565(source, keep, dst), ((((r << 5) | g) << 6) | b) & 0xffff)
        for values in ((0x8000, 0, 0), (0, 31, 0), (0, 0, 0x10000), (0, True, 0)):
            with self.assertRaises(FormatError):
                effect.blend_rgb565(*values)
        with self.assertRaisesRegex(FormatError, 'profile'):
            effect.blend_rgb565(0, 0, 0, profile='other')

    def test_marked_corruption_rejected_after_test_pin(self):
        raw = marked()
        bads = [raw[:n] for n in range(len(raw))] + [raw + b'\0']
        for offset, fmt, value in ((10, '<H', 512), (18, '<H', 1), (20, '<H', 1),
                                   (22, '<H', 5), (24, '<H', 4), (26, '<B', 31),
                                   (27, '<H', 0x8000), (38, '<H', 3)):
            bad = bytearray(raw)
            struct.pack_into(fmt, bad, offset, value)
            bads.append(bytes(bad))
        for raw in bads:
            with patch.dict(effect.AN_SHA256, {'ef120': builder.sha(raw)}), self.assertRaises(FormatError):
                effect.decode_area_heal_an(raw, resource='ef120')

    def test_complete_ina_and_frame_reference_validation(self):
        sources = {'data/sprite/ef120.an': marked(), 'data/sprite/ef120.ina': ina_bytes()}
        ref = reference()
        with patch.dict(effect.AN_SHA256, {'ef120': builder.sha(marked())}):
            pack = builder.effect_pack('ef120', sources, ref)
            self.assertEqual(pack['steps'], [dict(frame=0, flags=32, visible=True, events=[-1] * 5)])
            self.assertEqual(pack['frames'][0]['pixels'], [[1, 0, 30, 0x400], [2, 0, 0, 0]])
            for offset, fmt, value in ((4, '<B', 0), (12, '<B', ord('x')), (412, '<I', 2),
                                       (452, '<I', 1), (484, '<I', 1), (492, '<i', 1),
                                       (496, '<h', 95), (506, '<b', 1), (507, '<h', 1),
                                       (509, '<b', 1), (510, '<b', 1), (513, '<B', 0)):
                bad = bytearray(ina_bytes())
                struct.pack_into(fmt, bad, offset, value)
                with self.subTest(offset=offset), self.assertRaisesRegex(FormatError, 'INA differs'):
                    builder.effect_pack('ef120', dict(sources, **{'data/sprite/ef120.ina': bytes(bad)}), ref)
            for key, value in (('x', 0), ('records', 1), ('payload_sha256', 'bad'),
                               ('decoded_xy_keep_rgb555_sha256', 'bad')):
                badref = deepcopy(ref)
                badref['frames'][0][key] = value
                with self.assertRaisesRegex(FormatError, 'AN frame'):
                    builder.effect_pack('ef120', sources, badref)
            for key, value in (('pixels', 3), ('keep_counts', {'30': 2}),
                               ('overflow_pixels_on_white', 0), ('bounds', [0, 0, 0, 0])):
                with self.assertRaises(FormatError):
                    builder.effect_pack('ef120', sources, dict(ref, **{key: value}))

    def test_evidence_pin_and_all_twelve_input_pins(self):
        ref = builder.evidence()
        self.assertEqual(len(ref['source_sha256']), 12)
        with patch.object(Path, 'read_bytes', return_value=b'{}'), self.assertRaisesRegex(FormatError, 'evidence SHA'):
            builder.evidence()
        # Simulate each corrupt file; all twelve sources must be checked before
        # any resource decoding or output writes. No original files are opened.
        fake = {name: name.encode() for name in builder.INPUTS}
        ref['source_sha256'] = {name: builder.sha(raw) for name, raw in fake.items()}
        for name in builder.INPUTS:
            def read(path):
                key = path.relative_to('/synthetic-client').as_posix()
                return fake[key] + (b'bad' if key == name else b'')
            with self.subTest(source=name), patch.object(builder, 'evidence', return_value=ref), \
                    patch.object(Path, 'read_bytes', read), patch.object(builder, 'effect_pack') as decode:
                with self.assertRaisesRegex(FormatError, 'SHA256 differs'):
                    builder.build_pack('/synthetic-client')
                decode.assert_not_called()


class AreaHealOutputTests(unittest.TestCase):
    def setUp(self):
        parent = builder.ROOT / 'var/t871'
        parent.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='unit-', dir=parent)
        self.root = Path(self.temp.name)
        self.source = self.root / 'client'
        self.source.mkdir()
        (self.source / 'sentinel').write_bytes(b'original unchanged')
        self.pack = dict(profile=effect.PROFILE, source_sha256={'fixture': 'digest'},
                         metadata={'text': '</script>&'})
        self.fake = patch.object(builder, 'build_pack', return_value=(self.pack, {'0095.wav': b'synthetic PCM'}))
        self.build = self.fake.start()
        self.root_patch = patch.object(builder, 'ROOT', self.root)
        self.root_patch.start()

    def tearDown(self):
        self.root_patch.stop()
        self.fake.stop()
        self.temp.cleanup()

    def test_deterministic_manifest_and_source_unchanged(self):
        before = (self.source / 'sentinel').stat()
        for name in ('one', 'two'):
            builder.build_area_heal_assets(self.source, self.root / 'var' / name)
        one, two = self.root / 'var/one', self.root / 'var/two'
        self.assertEqual(sorted(p.name for p in one.iterdir()), sorted(builder.FILES))
        for name in builder.FILES:
            self.assertEqual((one / name).read_bytes(), (two / name).read_bytes())
        manifest = json.loads((one / 'manifest.json').read_bytes())
        for name, digest in manifest['output_sha256'].items():
            self.assertEqual(builder.sha((one / name).read_bytes()), digest)
        js = (one / 'area-heal-assets.js').read_text()
        self.assertIn('root.LRMM_AREA_HEAL_ASSETS=pack;', js)
        self.assertNotIn('</script>', js)
        self.assertIn('\\u003c/script\\u003e\\u0026', js)
        self.assertEqual((self.source / 'sentinel').read_bytes(), b'original unchanged')
        self.assertEqual((self.source / 'sentinel').stat().st_mtime_ns, before.st_mtime_ns)
        self.assertEqual(list(self.source.iterdir()), [self.source / 'sentinel'])

    def test_overlap_unsafe_paths_existing_isolation_and_symlinks(self):
        existing = self.root / 'var/existing'
        existing.mkdir(parents=True)
        link = self.root / 'var/link'
        link.symlink_to(self.source, target_is_directory=True)
        for out in (self.root / 'web/other', self.root / 'var', self.source / 'output', existing, link):
            with self.subTest(output=out), self.assertRaises(FormatError):
                builder.build_area_heal_assets(self.source, out)
        with self.assertRaisesRegex(FormatError, 'overlap'):
            builder.build_area_heal_assets(self.root, self.root / 'var/new')
        self.build.assert_not_called()
        out = self.root / 'web/area-heal'
        out.mkdir(parents=True)
        (out / '0095.wav').symlink_to(self.source / 'sentinel')
        with self.assertRaisesRegex(FormatError, 'symlink'):
            builder.build_area_heal_assets(self.source, out)

    def test_failure_writes_nothing_and_publish_replaces_last_marker(self):
        output = self.root / 'var/failed'
        self.build.side_effect = FormatError('bad source')
        with self.assertRaises(FormatError):
            builder.build_area_heal_assets(self.source, output)
        self.assertFalse(output.parent.exists())
        self.build.side_effect = None
        output = self.root / 'web/area-heal'
        output.mkdir(parents=True)
        (output / 'area-heal-assets.js').write_text('old')
        original_replace = Path.replace
        order = []
        def replace(path, target):
            order.append(path.name)
            return original_replace(path, target)
        with patch.object(Path, 'replace', replace):
            builder.build_area_heal_assets(self.source, output)
        self.assertEqual(order, list(builder.FILES))
        self.assertEqual(list(output.parent.glob('.area-heal-*')), [])


if __name__ == '__main__':
    unittest.main()
