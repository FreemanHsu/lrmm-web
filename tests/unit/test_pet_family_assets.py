"""T921 bounded builder checks; optional original verification is explicitly opt-in."""
import _paths
from copy import deepcopy
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import build_pet_family_assets as builder
from ina import FormatError


class PetFamilyAssetsTests(unittest.TestCase):
    def test_fixed_evidence_and_all_53_source_pins_before_decoding(self):
        ref = builder.evidence()
        self.assertEqual(len(ref['source_sha256']), 53)
        self.assertEqual(set(ref['source_sha256']), set(builder.INPUTS))
        with patch.object(Path, 'read_bytes', return_value=b'{}'), self.assertRaisesRegex(FormatError, 'evidence SHA256'):
            builder.evidence()
        fake = {name: name.encode() for name in builder.INPUTS}
        ref['source_sha256'] = {name: builder.sha(raw) for name, raw in fake.items()}
        for changed in builder.INPUTS:
            def read(path):
                key = path.relative_to('/synthetic-client').as_posix()
                return fake[key] + (b'changed' if key == changed else b'')
            with self.subTest(source=changed), patch.object(builder, 'evidence', return_value=ref), \
                    patch.object(Path, 'read_bytes', read), patch.object(builder, 'validate_scripts') as decode:
                with self.assertRaisesRegex(FormatError, 'SHA256 differs'):
                    builder.build_pack('/synthetic-client')
                decode.assert_not_called()
        del ref['source_sha256']['MixMaster.exe']
        with patch.object(builder, 'evidence', return_value=ref), self.assertRaisesRegex(FormatError, 'inventory'):
            builder.build_pack('/synthetic-client')
        with self.assertRaises(FileNotFoundError):
            builder.build_pack('/nonexistent-t921-originals')

    def test_family_slots_keep_15_successors_and_exact_21_random_order(self):
        ref = builder.evidence()
        resources = {}
        for name, r in ref['effects'].items():
            action = 1 if name in ('ef161', 'ef171') else 0
            steps = next(a for a in r['ina']['actions'] if a['id'] == action)['steps']
            resources[name] = dict(action=action, completion_step=len(steps) - 1)
        families = builder.family_pack({n: s['slots'] for n, s in ref['scripts'].items()}, resources)
        self.assertEqual(set(families), {'15:3', '15:7', '21:3', '21:7'})
        for key, first, follow, step in [('15:3', 'ef160', 'ef161', 17), ('15:7', 'ef170', 'ef171', 25)]:
            f = families[key]
            self.assertEqual((f['base']['resource'], f['base']['completion_step'], f['base']['successor_trigger']), (first, step, 2))
            self.assertEqual((f['successor']['resource'], f['successor']['slot'], f['successor']['action'],
                              f['successor']['trigger'], f['successor']['completion_step'], f['successor']['successor_trigger']),
                             (follow, 1, 1, 2, 78, None))
            self.assertEqual([f['base']['creation_sound'], f['successor']['creation_sound']], [92, 93])
            self.assertEqual(f['random_extras'], [])
        for key, base, scripts, extra in [('21:3', 'ef070', ['spl203', 'spl204', 'spl205'], ['ef071', 'ef072', 'ef073']),
                                          ('21:7', 'ef080', ['spl200', 'spl201', 'spl202'], ['ef061', 'ef062', 'ef063'])]:
            f = families[key]
            self.assertEqual(f['base']['resource'], base)
            self.assertIsNone(f['successor'])
            self.assertEqual([s['script'] for s in f['random_extras']], scripts)
            self.assertEqual([s['resource'] for s in f['random_extras']], extra)
            for s in [f['base'], *f['random_extras']]:
                self.assertEqual(s['creation_sound'], 98)
                self.assertIsNone(s['successor_trigger'])
        for f in families.values():
            r = f['resisted_extra']
            self.assertEqual((r['resource'], r['script'], r['creation_sound'], r['successor_trigger']), ('ef308', 'etcspl007', 0, None))
            for s in [f['base'], r, *f['random_extras'], *([f['successor']] if f['successor'] else [])]:
                self.assertEqual({k: s[k] for k in ('active', 'attach', 'pass', 'motion', 'posture', 'direction', 'offset', 'ticks_per_step')},
                                 dict(active=1, attach=2, **{'pass': 1}, motion=0, posture=1, direction=0, offset=[0, 0], ticks_per_step=2))

    def test_complete_ina_hidden_metadata_and_all_references_are_checked(self):
        ref = builder.evidence()
        for name, effect in ref['effects'].items():
            builder.validate_references(effect['ina'], len(effect['frames']), 0)
            bad = deepcopy(effect['ina'])
            bad['actions'][0]['steps'][0]['layers'][7]['flags'] = 1
            with self.subTest(resource=name), patch.object(builder, 'parse_ina_bytes', return_value=bad), \
                    self.assertRaisesRegex(FormatError, 'Complete effect INA'):
                builder.resource_pack({f'data/sprite/{name}.ina': b'x'}, name, effect)
            for action in effect['ina']['actions']:
                bad = deepcopy(effect['ina'])
                next(a for a in bad['actions'] if a['id'] == action['id'])['steps'][-1]['layers'][0]['frame'] = 100000
                with self.subTest(resource=name, action=action['id']), self.assertRaisesRegex(FormatError, 'outside AN'):
                    builder.validate_references(bad, len(effect['frames']), 0)

    def test_fresh_output_only_and_no_source_overlap(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            (root / 'var/existing').mkdir(parents=True)
            (root / 'var/link').symlink_to(root / 'outside')
            (root / 'var/internal-link').symlink_to(root / 'var/existing')
            with patch.object(builder, 'ROOT', root), patch.object(builder, 'build_pack') as build:
                for output in (root / 'web/pet-family', root / 'var', root / 'var/existing',
                               root / 'var/link/new', root / 'var/internal-link/new'):
                    with self.subTest(output=output), self.assertRaises(FormatError):
                        builder.build_pet_family_assets(root / 'client', output)
                with self.assertRaisesRegex(FormatError, 'overlap'):
                    builder.build_pet_family_assets(root, root / 'var/new')
                build.assert_not_called()

    def test_failed_build_does_not_publish_or_touch_sources_and_output_hashes_match(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            client = root / 'client'
            client.mkdir()
            sentinel = client / 'sentinel'
            sentinel.write_bytes(b'read-only original')
            before = sentinel.stat().st_mtime_ns
            pack = dict(source_sha256={'fixture': 'digest'}, text='</script>&')
            files = {f'{n:04}.wav': bytes([n]) for n in builder.SOUNDS}
            with patch.object(builder, 'ROOT', root), patch.object(builder, 'build_pack', return_value=(pack, files)) as build:
                builder.build_pet_family_assets(client, root / 'var/one')
                manifest = json.loads((root / 'var/one/manifest.json').read_bytes())
                self.assertEqual(set(manifest['output_sha256']), set(builder.FILES) - {'manifest.json'})
                for name, digest in manifest['output_sha256'].items():
                    self.assertEqual(builder.sha((root / 'var/one' / name).read_bytes()), digest)
                js = (root / 'var/one/pet-family-assets.js').read_text()
                self.assertIn('root.PET_FAMILY_ASSETS=pack;', js)
                self.assertNotIn('</script>', js)
                build.side_effect = FormatError('bad source')
                with self.assertRaises(FormatError):
                    builder.build_pet_family_assets(client, root / 'var/failed')
                self.assertFalse((root / 'var/failed').exists())
                self.assertEqual(list((root / 'var').glob('.pet-family-*')), [])
            self.assertEqual(sentinel.read_bytes(), b'read-only original')
            self.assertEqual(sentinel.stat().st_mtime_ns, before)

    def test_cache_build_repeats_exactly_publishes_js_last_and_keeps_old_on_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            pack = dict(source_sha256={'fixture': 'digest'})
            files = {f'{n:04}.wav': bytes([n]) for n in builder.SOUNDS}
            published = []
            replace = Path.replace
            def record_replace(source, destination):
                published.append(Path(destination).name)
                return replace(source, destination)
            with patch.object(builder, 'ROOT', root), patch.object(builder, 'build_pack', return_value=(pack, files)) as build, \
                    patch.object(Path, 'replace', record_replace):
                self.assertEqual(builder.build_pet_family_cache(root / 'client'), pack)
                cache = root / 'web/pet-family'
                before = {p.name: p.read_bytes() for p in cache.iterdir()}
                self.assertEqual(published, list(builder.FILES))
                self.assertEqual(published[-1], 'pet-family-assets.js')
                builder.build_pet_family_cache(root / 'client')
                self.assertEqual(before, {p.name: p.read_bytes() for p in cache.iterdir()})
                self.assertEqual(published, list(builder.FILES) * 2)
                build.side_effect = FormatError('bad source')
                with self.assertRaisesRegex(FormatError, 'bad source'):
                    builder.build_pet_family_cache(root / 'client')
                self.assertEqual(before, {p.name: p.read_bytes() for p in cache.iterdir()})
                self.assertEqual(published, list(builder.FILES) * 2)
                self.assertEqual(list((root / 'var').iterdir()), [])

    def test_cache_rejects_foreign_entries_symlinks_and_source_overlap_before_build(self):
        cases = ('foreign', 'directory', 'file-link', 'var-link', 'web-link', 'cache-link', 'cache-file', 'overlap')
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary).resolve()
                cache = root / 'web/pet-family'
                cache.mkdir(parents=True)
                (root / 'var').mkdir()
                outside = root / 'outside'
                outside.mkdir()
                sentinel = outside / 'sentinel'
                sentinel.write_bytes(b'keep')
                if case == 'foreign':
                    (cache / 'foreign').write_bytes(b'keep')
                elif case == 'directory':
                    (cache / '0092.wav').mkdir()
                elif case == 'file-link':
                    (cache / '0092.wav').symlink_to(sentinel)
                elif case == 'var-link':
                    (root / 'var').rmdir()
                    (root / 'var').symlink_to(outside)
                elif case == 'web-link':
                    cache.rmdir()
                    (root / 'web').rmdir()
                    (root / 'web').symlink_to(outside)
                elif case == 'cache-link':
                    cache.rmdir()
                    cache.symlink_to(outside)
                elif case == 'cache-file':
                    cache.rmdir()
                    cache.write_bytes(b'keep')
                with patch.object(builder, 'ROOT', root), patch.object(builder, 'build_pet_family_assets') as build:
                    with self.assertRaises(FormatError):
                        builder.build_pet_family_cache(root if case == 'overlap' else root / 'client')
                    build.assert_not_called()
                self.assertEqual(sentinel.read_bytes(), b'keep')
                if case == 'foreign':
                    self.assertEqual((cache / 'foreign').read_bytes(), b'keep')

    def test_cli_requires_one_output_mode_and_dispatches_existing_output_api(self):
        pack = dict(profile=builder.PROFILE, source_sha256={}, families={}, resources={}, actors={}, sounds={})
        with patch.object(builder, 'build_pet_family_cache', return_value=pack) as cache, \
                patch.object(builder, 'build_pet_family_assets', return_value=pack) as output:
            for flags in ([], ['--cache', '--output', '/unused']):
                with patch('sys.argv', ['builder', '--client-root', '/client', *flags]), redirect_stderr(io.StringIO()), \
                        self.assertRaises(SystemExit) as failure:
                    builder.main()
                self.assertEqual(failure.exception.code, 2)
            cache.assert_not_called()
            output.assert_not_called()
            for flags in (['--cache'], ['--output', '/fresh-output']):
                with patch('sys.argv', ['builder', '--client-root', '/client', *flags]), redirect_stdout(io.StringIO()):
                    builder.main()
            cache.assert_called_once_with(Path('/client'))
            output.assert_called_once_with(Path('/client'), Path('/fresh-output'))

    @unittest.skipUnless(os.environ.get('LRMM_PET_FAMILY_CLIENT'), 'explicit original source path required')
    def test_original_pixels_anchors_hidden_steps_actors_wavs_and_determinism(self):
        client = Path(os.environ['LRMM_PET_FAMILY_CLIENT'])
        ref = builder.evidence()
        originals_before = {n: ((client / n).stat().st_mtime_ns, builder.sha((client / n).read_bytes())) for n in builder.INPUTS}
        parent = builder.ROOT / 'var'
        parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='t921-check-', dir=parent) as temporary:
            root = Path(temporary)
            pack = builder.build_pet_family_assets(client, root / 'one')
            builder.build_pet_family_assets(client, root / 'two')
            for name in builder.FILES:
                self.assertEqual((root / 'one' / name).read_bytes(), (root / 'two' / name).read_bytes())
            self.assertEqual(set(pack), {'schema_version', 'profile', 'tick_ms', 'evidence_sha256', 'source_sha256',
                                         'resources', 'families', 'actors', 'sounds'})
            self.assertEqual(set(pack['resources']), set(builder.RESOURCES))
            for name, resource in pack['resources'].items():
                original = ref['effects'][name]
                action = next(a for a in original['ina']['actions'] if a['id'] == resource['action'])
                self.assertEqual(resource['steps'], [dict(frame=s['layers'][0]['frame'], flags=s['layers'][0]['flags'],
                                 visible=(s['layers'][0]['flags'] & 0xf0) > 0x10) for s in action['steps']])
                for frame, expected in zip(resource['frames'], original['frames']):
                    self.assertEqual({k: frame[k] for k in ('x', 'y', 'width', 'height')},
                                     {k: expected[k] for k in ('x', 'y', 'width', 'height')})
                    ordinary = name == 'ef308'
                    fmt, field = ('<HHH', 'decoded_xy_rgb555_sha256') if ordinary else ('<HHBH', 'decoded_xy_keep_rgb555_sha256')
                    self.assertEqual(builder.sha(b''.join(struct.pack(fmt, *p) for p in frame['pixels'])), expected[field])
                    self.assertEqual(frame['pixels'], sorted(frame['pixels'], key=lambda p: (p[1], p[0])))
            self.assertEqual(pack['resources']['ef308']['frames'][0], dict(x=-30, y=-100, width=0, height=0, pixels=[]))
            self.assertEqual([s['frame'] for s in pack['resources']['ef308']['steps'][:17]], [0] * 17)
            self.assertEqual(pack['resources']['ef308']['steps'][17]['frame'], 1)
            for name, hidden in [('ef161', 11), ('ef171', 15), *[(n, 20) for n in ('ef061', 'ef062', 'ef063', 'ef071', 'ef072', 'ef073')]]:
                steps = pack['resources'][name]['steps']
                self.assertEqual([s['visible'] for s in steps[:hidden]], [False] * hidden)
                self.assertTrue(steps[hidden]['visible'])
            for key, actor in pack['actors'].items():
                self.assertEqual(actor['direction_frames'], ref['actors'][key]['resolved'])
                self.assertEqual(len(actor['direction_frames']), 8)
                self.assertEqual(actor['sound_events'], [dict(step=6, id=189)] if key == '327' else [])
            for sound in pack['sounds'].values():
                self.assertEqual((root / 'one' / sound['file']).read_bytes(), (client / 'data/effect' / sound['file']).read_bytes())
        originals_after = {n: ((client / n).stat().st_mtime_ns, builder.sha((client / n).read_bytes())) for n in builder.INPUTS}
        self.assertEqual(originals_before, originals_after)


if __name__ == '__main__':
    unittest.main()
