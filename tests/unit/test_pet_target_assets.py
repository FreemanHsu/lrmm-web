"""T906 offline pack guards; optional originals via LRMM_PET_TARGET_CLIENT only."""
import _paths
from copy import deepcopy
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import build_pet_target_assets as builder
from ina import FormatError


def ordinary():
    # Empty first frame plus skip/black/high-bit-color/EOL in the second frame.
    payload = struct.pack('<8H', 0, 0, 1, 2, 0, 0xffff, 0xffff, 3)
    return (struct.pack('<IhhHHIH', 2, -30, -100, 0, 0, 2, 0)
            + struct.pack('<hhHHI', -29, -26, 3, 1, len(payload)) + payload)


class PetTargetAssetsTests(unittest.TestCase):
    def test_ordinary_empty_frame_and_full_color_words(self):
        frames = builder.decode_ordinary_an(ordinary())
        self.assertEqual([frames[0][k] for k in ('x', 'y', 'width', 'height', 'pixels')], [-30, -100, 0, 0, []])
        self.assertEqual(frames[1]['pixels'], [[1, 0, 0], [2, 0, 65535]])
        self.assertEqual(frames[1]['decoded_xy_rgb555_sha256'], builder.sha(struct.pack('<6H', 1, 0, 0, 2, 0, 65535)))
        for bad in [ordinary()[:n] for n in range(len(ordinary()))] + [ordinary() + b'\0']:
            with self.subTest(size=len(bad)), self.assertRaises(FormatError):
                builder.decode_ordinary_an(bad)
        bad = bytearray(ordinary())
        struct.pack_into('<H', bad, len(bad) - 2, 4)
        with self.assertRaisesRegex(FormatError, 'EOL'):
            builder.decode_ordinary_an(bytes(bad))

    def test_evidence_inventory_and_each_input_pin_before_decoding(self):
        ref = builder.evidence()
        self.assertEqual(len(ref['source_sha256']), 20)
        with patch.object(Path, 'read_bytes', return_value=b'{}'), self.assertRaisesRegex(FormatError, 'evidence SHA'):
            builder.evidence()
        fake = {name: name.encode() for name in builder.INPUTS}
        ref['source_sha256'] = {name: builder.sha(raw) for name, raw in fake.items()}
        for name in builder.INPUTS:
            def read(path):
                key = path.relative_to('/synthetic-client').as_posix()
                return fake[key] + (b'changed' if key == name else b'')
            with self.subTest(source=name), patch.object(builder, 'evidence', return_value=ref), \
                    patch.object(Path, 'read_bytes', read), patch.object(builder, 'validate_scripts') as decode:
                with self.assertRaisesRegex(FormatError, 'SHA256 differs'):
                    builder.build_pack('/synthetic-client')
                decode.assert_not_called()
        del ref['source_sha256']['MixMaster.exe']
        with patch.object(builder, 'evidence', return_value=ref), self.assertRaisesRegex(FormatError, 'inventory'):
            builder.build_pack('/synthetic-client')
        with patch.object(builder, 'evidence') as read, self.assertRaisesRegex(FormatError, 'profile'):
            builder.build_pack('/synthetic-client', profile='other')
        read.assert_not_called()
        with self.assertRaises(FileNotFoundError):
            builder.build_pack('/nonexistent-t906-originals')

    def test_all_effect_references_and_original_unused_placeholders(self):
        ref = builder.evidence()
        for name, effect in ref['effects'].items():
            builder.validate_references(effect['ina'], len(effect['frames']), 0)
            for action in effect['ina']['actions']:
                bad = deepcopy(effect['ina'])
                next(a for a in bad['actions'] if a['id'] == action['id'])['steps'][-1]['layers'][0]['frame'] = 10000
                with self.subTest(effect=name, action=action['id']), self.assertRaisesRegex(FormatError, 'outside AN'):
                    builder.validate_references(bad, len(effect['frames']), 0)
        # Complete INA equality protects hidden steps and inactive layer metadata too.
        for name, effect in ref['effects'].items():
            bad = deepcopy(effect['ina'])
            bad['actions'][0]['steps'][0]['layers'][7]['flags'] = 1
            with patch.object(builder, 'parse_ina_bytes', return_value=bad), self.assertRaisesRegex(FormatError, 'Complete effect INA'):
                builder.effect_pack({f'data/sprite/{name}.ina': b''}, name, effect)

    def test_actors_use_exact_layer_all_eight_directions_and_sound_events(self):
        for resource, layer, count, sound_steps, sound in ((269, 0, 8, [5], 190), (208, 1, 12, [2, 6, 10], 148)):
            ref = builder.evidence()['actors'][str(resource)]
            ina = dict(ref['ina_header'], actions=[ref['action3']])
            sources = {f'data/sprite/{ref["resource"]}.ina': b'', f'data/sprite/{ref["resource"]}.an': struct.pack('<I', 1000)}
            with patch.object(builder, 'parse_ina_bytes', return_value=ina):
                actor = builder.actor_pack(sources, resource, ref)
            self.assertEqual(actor['layer'], layer)
            self.assertEqual(actor['step_count'], count)
            self.assertEqual(actor['direction_frames'], ref['resolved'])
            self.assertTrue(all(type(mirror) is bool for d in actor['direction_frames'] for _, mirror in d))
            self.assertEqual(actor['sound_events'], [dict(step=s, id=sound) for s in sound_steps])
            bad = deepcopy(ina)
            bad['actions'][0]['steps'][-1]['events'][0] = 97
            with patch.object(builder, 'parse_ina_bytes', return_value=bad), self.assertRaisesRegex(FormatError, 'action3'):
                builder.actor_pack(sources, resource, ref)

    def test_scripts_validate_full_slots_actor_skill_and_sound_rows(self):
        ref = builder.evidence()
        sources = {f'data/script/{name}.sct': v['plaintext'].encode('gb18030') for name, v in ref['scripts'].items()}
        sources['data/script/skillinfo.sct'] = ref['skill20_row'].encode('gb18030')
        sources['data/script/monster.sct'] = '\n'.join(ref['monster_rows']).encode('gb18030')
        sources['data/script/Sound.sct'] = '\n'.join(' '.join(map(str, r)) for r in ref['sound_rows']).encode()
        with patch.object(builder, 'crypt', side_effect=lambda raw, *_: raw):
            builder.validate_scripts(sources, ref)
            for name, raw in sources.items():
                bad = raw.replace(b'\t', b' ', 1) if name.endswith(('skillinfo.sct', 'monster.sct')) else raw + b'\n999 999'
                if 'spl' in name:
                    bad = raw.replace(b'1', b'9', 1)
                with self.subTest(source=name), self.assertRaises((FormatError, ValueError)):
                    builder.validate_scripts(dict(sources, **{name: bad}), ref)

    def test_atomic_deterministic_output_and_failure_leaves_source_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            client = root / 'client'
            client.mkdir()
            sentinel = client / 'sentinel'
            sentinel.write_bytes(b'original')
            before = sentinel.stat().st_mtime_ns
            pack = dict(source_sha256={'fixture': 'digest'}, text='</script>&')
            files = {f'{n:04}.wav': bytes([n]) for n in (97, 148, 190)}
            with patch.object(builder, 'ROOT', root), patch.object(builder, 'build_pack', return_value=(pack, files)) as build:
                for name in ('one', 'two'):
                    builder.build_pet_target_assets(client, root / 'var' / name)
                for name in builder.FILES:
                    self.assertEqual((root / 'var/one' / name).read_bytes(), (root / 'var/two' / name).read_bytes())
                manifest = json.loads((root / 'var/one/manifest.json').read_bytes())
                self.assertEqual(set(manifest['output_sha256']), set(builder.FILES) - {'manifest.json'})
                for name, digest in manifest['output_sha256'].items():
                    self.assertEqual(builder.sha((root / 'var/one' / name).read_bytes()), digest)
                js = (root / 'var/one/pet-target-assets.js').read_text()
                self.assertIn('root.PET_TARGET_ASSETS=pack;', js)
                self.assertNotIn('</script>', js)
                build.side_effect = FormatError('bad source')
                with self.assertRaises(FormatError):
                    builder.build_pet_target_assets(client, root / 'var/failed')
                self.assertFalse((root / 'var/failed').exists())
                self.assertFalse(list((root / 'var').glob('.pet-target-*')))
            self.assertEqual(sentinel.read_bytes(), b'original')
            self.assertEqual(sentinel.stat().st_mtime_ns, before)

    def test_cache_rebuild_validates_before_replace_and_rejects_foreign_entries(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve();client = root / 'client';client.mkdir()
            pack = dict(source_sha256={'fixture': 'digest'})
            files = {f'{n:04}.wav': bytes([n]) for n in (97, 148, 190)}
            with patch.object(builder, 'ROOT', root), patch.object(builder, 'build_pack', return_value=(pack, files)) as build:
                builder.build_pet_target_cache(client)
                cache = root / 'web/pet-target';before = {p.name: p.read_bytes() for p in cache.iterdir()}
                builder.build_pet_target_cache(client)
                self.assertEqual(before, {p.name: p.read_bytes() for p in cache.iterdir()})
                build.side_effect = FormatError('bad source')
                with self.assertRaises(FormatError):builder.build_pet_target_cache(client)
                self.assertEqual(before, {p.name: p.read_bytes() for p in cache.iterdir()})
                self.assertEqual(list((root / 'var').iterdir()), [])
                (cache / 'foreign').write_bytes(b'keep')
                build.reset_mock()
                with self.assertRaisesRegex(FormatError, 'Unexpected cache'):builder.build_pet_target_cache(client)
                build.assert_not_called();self.assertEqual((cache / 'foreign').read_bytes(), b'keep')

    def test_unsafe_output_paths_fail_before_source_read(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / 'var').mkdir()
            (root / 'var/link').symlink_to(root / 'outside')
            (root / 'var/existing').mkdir()
            with patch.object(builder, 'ROOT', root), patch.object(builder, 'build_pack') as build:
                for out in (root / 'web/pet-target', root / 'var', root / 'var/link', root / 'var/existing'):
                    with self.subTest(output=out), self.assertRaises(FormatError):
                        builder.build_pet_target_assets(root / 'client', out)
                with self.assertRaisesRegex(FormatError, 'overlap'):
                    builder.build_pet_target_assets(root, root / 'var/new')
                build.assert_not_called()

    def test_gameplay208_registration_uses_layer1_and_exports_all_actions(self):
        # Synthetic decode provider avoids the general exporter's config import.
        import importlib.util
        import types
        from PIL import Image
        import sys
        ref = builder.evidence()['actors']['208']
        ina = dict(ref['ina_header'], actions=[dict(deepcopy(ref['action3']), id=a) for a in range(6)])
        images = [(0, -1, Image.new('RGBA', (1, 1), (1, 2, 3, 255))) for _ in range(135)]
        decode = types.SimpleNamespace(ROOT=Path('/synthetic'), OUT=Path('/synthetic/output'), an=lambda name: images)
        spec = importlib.util.spec_from_file_location('t906_gameplay_fixture', builder.ROOT / 'tools/build_gameplay_assets.py')
        game = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {'decode': decode}):
            spec.loader.exec_module(game)
        self.assertIn(208, game.DEFAULT_ACTORS)
        self.assertEqual(game.PET_TARGET_VERIFIED[208][0], 67)
        pins = builder.evidence()['source_sha256']
        self.assertEqual(game.PET_TARGET_VERIFIED[208][1:], (pins['data/sprite/mh067.ina'], pins['data/sprite/mh067.an']))
        with patch.object(game, 'parse_ina', return_value=ina), patch.object(game, 'sha256', side_effect=lambda p: pins['data/' + str(p.relative_to('/synthetic'))]):
            loaded = game.load_actor(208, {'sprite': 67})
        self.assertEqual(loaded[3], 1)
        with tempfile.TemporaryDirectory() as tmp:
            pack, coverage = game.export_actor(208, loaded, Path(tmp))
        self.assertEqual(set(pack['clips']), {f'{a}:{d}' for a in range(6) for d in range(8)})
        self.assertEqual(coverage['missing_actions'], [])
        for d in range(8):
            clip = pack['clips'][f'3:{d}']
            self.assertEqual(clip['duration'], 600)
            self.assertEqual([[pack['textures'][s['texture']]['source_frame'], pack['textures'][s['texture']]['flip']] for s in clip['steps']], ref['resolved'][d])

    @unittest.skipUnless(os.environ.get('LRMM_PET_TARGET_CLIENT'), 'explicit original client not requested')
    def test_explicit_original_pack_pixels_hidden_steps_audio_and_determinism(self):
        client = Path(os.environ['LRMM_PET_TARGET_CLIENT'])
        parent = builder.ROOT / 'var/t906'
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='original-check-', dir=parent) as tmp:
            root = Path(tmp)
            pack = builder.build_pet_target_assets(client, root / 'one')
            builder.build_pet_target_assets(client, root / 'two')
            for name in builder.FILES:
                self.assertEqual((root / 'one' / name).read_bytes(), (root / 'two' / name).read_bytes())
            self.assertEqual(set(pack), {'schema_version', 'profile', 'tick_ms', 'evidence_sha256', 'source_sha256', 'effects', 'actors', 'sounds'})
            self.assertEqual([s['visible'] for s in pack['effects']['ef091']['steps']], [False] * 10 + [True] * 28)
            empty = pack['effects']['ef308']['frames'][0]
            self.assertEqual(empty, dict(x=-30, y=-100, width=0, height=0, pixels=[]))
            self.assertEqual([s['frame'] for s in pack['effects']['ef308']['steps'][:17]], [0] * 17)
            self.assertEqual(pack['effects']['ef308']['steps'][17]['frame'], 1)
            self.assertEqual(sum(len(f['pixels']) for e in pack['effects'].values() for f in e['frames']), 57221)
            for effect in pack['effects'].values():
                for frame in effect['frames']:
                    self.assertEqual(frame['pixels'], sorted(frame['pixels'], key=lambda p: (p[1], p[0])))
            for sound in pack['sounds'].values():
                self.assertEqual((root / 'one' / sound['file']).read_bytes(), (client / 'data/effect' / sound['file']).read_bytes())


if __name__ == '__main__':
    unittest.main()
