"""T038 offline source-pixel, full-catalog and failure-contract verification."""
import _paths
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
import build_core_icons as core
import research_core_icons as reference

CLIENT = Path(os.environ.get('LRMM_CORE_CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))
CLIENT_ASM = Path(os.environ.get('LRMM_CORE_CLIENT_ASM', '/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt'))
SERVER = Path(os.environ.get('LRMM_CORE_SERVER', '/private/tmp/lrmm-growth.eTFN7n/ZoneServer'))
SERVER_ASM = Path(os.environ.get('LRMM_CORE_SERVER_ASM', '/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm'))


class CoreIconContractTests(unittest.TestCase):
    def test_opaque_black_zero_intensity_and_transparent_are_distinct(self):
        payload = struct.pack('<10H', 3, 2, 0, 0x7c00, 0, 1, 1, 0x1234, 65535, 4)
        frame = {'payload': payload, 'w': 4, 'h': 1}
        self.assertEqual(core.decode_words(frame), [0, 0x7c00, None, 0x1234])
        for payload in (payload[:-1], payload + b'\0\0', struct.pack('<5H', 1, 0, 5, 65535, 4)):
            with self.assertRaises(core.BuildError):
                core.decode_words(dict(frame, payload=payload))

    def test_tint_reference_bit15_and_no_sentinel(self):
        # Hand-calculated native uint16 stores; high red bits wrap only at store.
        expected555 = [0x0000, 0x0821, 0x38e7, 0x8210, 0xffff]
        expected565 = [0x0000, 0x1041, 0x71c7, 0x0410, 0xffdf]
        for intensity, rgb555, rgb565 in zip((0, 1, 7, 16, 31), expected555, expected565):
            self.assertEqual(core.tint_word(intensity, 65535, 'RGB555'), rgb555)
            self.assertEqual(core.tint_word(intensity, 65535, 'RGB565'), rgb565)
        self.assertEqual(core.tint_word(16, 0x8000, 'RGB555'), 0x4000)
        self.assertEqual(core.tint_word(16, 0x8000, 'RGB565'), 0x8000)
        self.assertEqual(core.tint_word(31, 0x7fff, 'RGB565'), 0xffdf)
        for intensity in range(32):
            for tint in (0, 31, 0x73c0, 0x7c00, 0x8000, 0xffff):
                self.assertEqual(core.tint_word(intensity, tint), reference.tint_rgb555(intensity, tint))
        for value in (-1, 65536, True):
            with self.assertRaises(core.BuildError):
                core.tint_word(16, value)

    def test_all_color_branches_match_archived_reference_without_sex(self):
        monsters = {key: {'race': int(row[4]), 'portrait': int(row[3]), 'effect': int(row[8])}
                    for key, row in reference.ARCHIVE['monster_rows'].items()}
        for resource in reference.IDS:
            for variant in (0, 1):
                for aux in (0, 1, 255):
                    expected = reference.mapping(resource, variant, aux)
                    for usage, archived in [('ground', 'ground'), ('pocket', 'pocket_grid'), ('portrait', 'portrait')]:
                        actual = core.select_icon(monsters, resource, variant, usage, aux)
                        ref = expected[archived]
                        self.assertEqual({k: actual[k] for k in ('source', 'action', 'step', 'frame')},
                                         {k: ref[k] for k in ('source', 'action', 'step', 'frame')})
                        tint = ref['tint']
                        tint = 'random16_mod65535' if tint == 'rand()%65535' else int(tint, 16) if tint else None
                        self.assertEqual(actual['tint'], tint)
                        self.assertEqual((actual['layer'], actual['direction']), (0, 0))
        for args in [(543, 2, 'ground', 0), (999999, 0, 'pocket', 0),
                     (543, 0, 'item', 0), (543, 0, 'pocket', 256), (543, True, 'ground', 0)]:
            with self.assertRaises(core.BuildError):
                core.select_icon(monsters, *args)

    def test_output_guard_and_failed_build_have_no_usable_manifest(self):
        with self.assertRaises(core.BuildError):
            core.checked_output(core.ROOT / 'web')
        core.OUTPUT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='failure-test-', dir=core.OUTPUT) as temporary:
            output = Path(temporary)
            (output / 'core-icons.json').write_text('{}')
            (output / 'core-icons.js').write_text('old')
            with self.assertRaises(core.BuildError):
                core.build_core_icons(output / 'missing', output,
                                      client_asm=CLIENT_ASM, server=SERVER, server_asm=SERVER_ASM)
            report = json.loads((output / 'build-report.json').read_text())
            self.assertEqual(report['status'], 'failed')
            self.assertIn('FileNotFoundError', report['error'])
            self.assertFalse((output / 'core-icons.json').exists())
            self.assertFalse((output / 'core-icons.js').exists())
            with patch.object(reference, 'capture', return_value={'changed': True}):
                with self.assertRaisesRegex(core.BuildError, 'anchors differ'):
                    core.build_core_icons(CLIENT, output, client_asm=CLIENT_ASM,
                                          server=SERVER, server_asm=SERVER_ASM)

    def test_invalid_catalog_references_and_duplicates_fail(self):
        for plaintext, message in [
                ('419\tname\t537\t567\t2\t0\t0\t0\t0', 'invalid portrait'),
                ('419\tname\t537\t279\t8\t0\t0\t0\t0', 'invalid race'),
                ('419\tname', 'Incomplete'),
                (('419\tname\t537\t279\t2\t0\t0\t0\t0\n') * 2, 'Duplicate')]:
            with patch.object(reference, 'crypt', return_value=plaintext.encode('gb18030')):
                with self.assertRaisesRegex(core.BuildError, message):
                    core.read_monsters(b'fixture')


class CoreIconSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths = [CLIENT / 'MixMaster.exe', CLIENT_ASM, SERVER, SERVER_ASM,
                 CLIENT / 'data/script/monster.sct'] + [
                     CLIENT / f'data/sprite/{name}.{ext}'
                     for name in ('it001', 'fi001') for ext in ('an', 'ina')]
        missing = [str(p) for p in paths if not p.is_file()]
        if missing:
            raise unittest.SkipTest('Original source verification unavailable; missing: ' + ', '.join(missing))
        cls.output = core.OUTPUT / 'tests'
        cls.manifest = core.build_core_icons(CLIENT, cls.output, client_asm=CLIENT_ASM,
                                             server=SERVER, server_asm=SERVER_ASM)

    def test_full_replay_and_public_manifest_contract(self):
        report = json.loads((self.output / 'build-report.json').read_text())
        self.assertEqual(report['verification'], 'T034 full-source byte-identical')
        self.assertEqual((report['code_blocks'], report['archived_references']), (20, 30))
        self.assertEqual(report['frame_counts'], {'it001': 24, 'fi001': 567})
        self.assertEqual((report['missing'], report['skipped']), ([], []))
        self.assertEqual(json.loads((self.output / 'core-icons.json').read_text()), self.manifest)
        script = (self.output / 'core-icons.js').read_text()
        self.assertEqual(json.loads(script.removeprefix('window.LRMM_CORE_ICONS=').removesuffix(';\n')), self.manifest)
        self.assertEqual(self.manifest['source_sha256'], reference.ARCHIVE['source_sha256'])
        self.assertEqual(self.manifest['placement']['ground_logical_offset'], [-20, -20])
        self.assertEqual(self.manifest['color_rules']['variant_supported'], [0, 1])
        self.assertIn('bit15', self.manifest['color_rules'])

    def test_resource_only_build_needs_no_research_tmp_files(self):
        output=core.OUTPUT/'resource-only-tests'
        with patch.object(reference,'capture',side_effect=AssertionError('Must not read server/asm')):
            manifest=core.build_core_icons(CLIENT,output)
        self.assertEqual(manifest['sources'],self.manifest['sources'])
        self.assertEqual(manifest['monsters'],self.manifest['monsters'])
        report=json.loads((output/'build-report.json').read_text())
        self.assertIn('server/asm not reread',report['verification'])
        self.assertNotIn('server',report['source_sha256'])

    def test_every_native_pixel_alpha_word_b5_and_anchor(self):
        for name, source in self.manifest['sources'].items():
            frames = reference.an_frames((CLIENT / f'data/sprite/{name}.an').read_bytes())
            raw = json.loads((self.output / source['pixels']).read_text())['frames']
            with Image.open(self.output / source['atlas']) as atlas, Image.open(self.output / source['intensity_atlas']) as b5:
                for index, (frame, texture) in enumerate(zip(frames, source['textures'])):
                    independent = {(x, y): v for x, y, v in reference.pixels(frame)}
                    expected_words, rgba, intensities = [], [], []
                    for y in range(frame['h']):
                        for x in range(frame['w']):
                            word = independent.get((x, y))
                            expected_words.append(word)
                            rgba.append((0, 0, 0, 0) if word is None else tuple(
                                (word >> shift & 31) * 255 // 31 for shift in (10, 5, 0)) + (255,))
                            intensities.append((0, 0, 0, 0) if word is None else (word & 31,) * 3 + (255,))
                    box = (texture['sx'], texture['sy'], texture['sx'] + texture['w'], texture['sy'] + texture['h'])
                    self.assertEqual(list(struct.iter_unpack('4B', atlas.crop(box).tobytes())), rgba, (name, index))
                    self.assertEqual(list(struct.iter_unpack('4B', b5.crop(box).tobytes())), intensities, (name, index))
                    self.assertEqual(raw[index]['words'], expected_words, (name, index))
                    self.assertEqual(texture['source_xy'], [frame['x'], frame['y']])
                    self.assertEqual(texture['anchor'], [-frame['x'], -frame['y']])
                    self.assertEqual((texture['w'], texture['h']), (frame['w'], frame['h']))
                    self.assertEqual(texture['payload_sha256'], reference.digest(frame['payload']))
                    self.assertEqual(texture['opaque_pixels'], len(independent))

    def test_24_core_directions_steps_and_all_567_portraits(self):
        for name, counts in [('it001', [8, 8, 8]), ('fi001', [567])]:
            source = self.manifest['sources'][name]
            self.assertEqual([len(c['steps']) for c in source['clips']], counts)
            for clip in source['clips']:
                self.assertEqual((clip['layer'], clip['direction']), (0, 0))
                for step in clip['steps']:
                    expected = clip['action'] * 8 + step['step'] if name == 'it001' else step['step']
                    self.assertEqual(step['frame'], expected)
        # A wrong stride/direction mapping must fail rather than quietly exporting.
        ina = bytearray((CLIENT / 'data/sprite/it001.ina').read_bytes())
        offset = reference.ARCHIVE['it001']['references'][0]['ina_offset'] + 11
        struct.pack_into('<h', ina, offset, 1)
        with self.assertRaisesRegex(core.BuildError, 'wrong mapping'):
            core.compile_source('it001', ina, (CLIENT / 'data/sprite/it001.an').read_bytes(), self.output)

    def test_all_monster_references_not_just_six_examples(self):
        plaintext = reference.crypt((CLIENT / 'data/script/monster.sct').read_bytes(),
                                   123, reference.TABLE[500]).decode('gb18030')
        rows = [line.split('\t') for line in plaintext.splitlines() if line.split('\t')[0].isdigit()]
        monsters = self.manifest['monsters']
        self.assertEqual(len(monsters), 1545)
        self.assertEqual(set(monsters), {row[0] for row in rows})
        for row in rows:
            monster = monsters[row[0]]
            self.assertEqual([monster[k] for k in ('sprite', 'portrait', 'race', 'effect')],
                             [int(row[i]) for i in (2, 3, 4, 8)])
            for variant in (0, 1):
                for usage in ('ground', 'pocket', 'portrait'):
                    ref = core.select_icon(monsters, int(row[0]), variant, usage)
                    texture = self.manifest['sources'][ref['source']]['textures'][ref['frame']]
                    self.assertEqual(texture['frame'], ref['frame'])
                    self.assertGreater(texture['opaque_pixels'], 0)
        self.assertEqual(monsters['419']['portrait'], 279)
        self.assertNotEqual(monsters['419']['portrait'], monsters['419']['sprite'])


if __name__ == '__main__':
    unittest.main()
