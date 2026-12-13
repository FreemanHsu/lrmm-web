"""Pinned route music. Isolated build, preview wiring and cache import only."""
import _paths
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock
import build_map_bgm_assets as builder

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', ROOT / 'client-data')).expanduser()
TEST_BASE = ROOT / 'var/t1483/integration-tests'
PREVIEW = ROOT / 'tools/build_preview.py'
MANIFEST = ROOT / 'assets-manifest.json'


class MapBgmBuildIntegrationTests(unittest.TestCase):
    def setUp(self):
        if not CLIENT.is_dir():
            self.skipTest('Original client unavailable; set LRMM_CLIENT_ROOT')
        TEST_BASE.mkdir(parents=True, exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=TEST_BASE)
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        for name, pin in builder.DEPENDENCY_PINS.items():
            source = ROOT / name
            self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), pin)
            dest = self.project / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
        patcher = mock.patch.object(builder, 'ROOT', self.project)
        patcher.start(); self.addCleanup(patcher.stop)
        self.out = self.project / 'web/map-bgm'

    def test_original_bytes_rebuild_and_registered_manifest(self):
        pack = builder.build(CLIENT, self.out)
        self.assertEqual(pack['maps'], {'002':4, '003':4, '006':4, '014':4, '017':4,
                                        '023':2, '025':4, '057':101, '059':3, '063':5,
                                        '111':8, '112':8, '113':8, '114':8, '130':1,
                                        '015':2, '021':2, '031':2, '033':2, '035':6,
                                        '036':6, '038':9, '050':6, '052':6, '060':9,
                                        '066':6, '067':1, '081':7, '082':7, '083':7,
                                        '084':7, '085':7, '086':7, '087':7, '131':2,
                                        '160':4, '161':4})
        self.assertEqual(pack['entry'], {'server':6, 'characters':0})
        self.assertEqual(set(pack['tracks']), {'0','1','2','3','4','5','6','7','8','9','101'})
        self.assertEqual(pack['original'], {'volume_max': 130, 'loop_count': 999})
        for track, meta in pack['tracks'].items():
            name = track + '.mp3'
            raw = (CLIENT/'data/bgm'/name).read_bytes()
            self.assertEqual((self.out/name).read_bytes(), raw)
            self.assertEqual(meta, {'src':'map-bgm/'+name, 'bytes':len(raw),
                                    'sha256':hashlib.sha256(raw).hexdigest()})
        files = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.out.iterdir()}
        builder.build(CLIENT, self.out)
        self.assertEqual(files, {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in self.out.iterdir()})
        manifest = json.loads(MANIFEST.read_text())['files']
        self.assertEqual({k for k in manifest if k.startswith('map-bgm/')}, {'map-bgm/'+n for n in builder.OUTPUT_NAMES})
        for name, (data, _) in files.items():
            self.assertEqual(manifest['map-bgm/'+name], {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
        (self.out/'unexpected').write_text('keep')
        with self.assertRaisesRegex(ValueError, 'Unrelated'):
            builder.build(CLIENT, self.out)
        self.assertEqual((self.out/'unexpected').read_text(), 'keep')

    def test_reject_wrong_music_or_unproven_mapping_before_output(self):
        with mock.patch.dict(builder.MAPS, {'017': 2}), self.assertRaisesRegex(ValueError, '017'):
            builder.build(CLIENT, self.out)
        self.assertFalse(self.out.exists())
        for track in (0,1,2,3,4,5,6,7,8,9,101):
            with self.subTest(track=track), mock.patch.dict(builder.PINS, {f'data/bgm/{track}.mp3':'f'*64}):
                with self.assertRaisesRegex(ValueError, 'Source SHA differs'):
                    builder.build(CLIENT, self.out)
                self.assertFalse(self.out.exists())

    def test_standard_preview_calls_real_bgm_and_preserves_other_call_sequence(self):
        # Every other build is an explicit pure stub; this does not rebuild art.
        tree = ast.parse(PREVIEW.read_text())
        modules, calls = {}, []
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                name = node.module
                if name == 'build_map_bgm_assets':
                    modules[name] = builder
                    continue
                m = modules.setdefault(name, types.ModuleType(name))
                for a in node.names:
                    setattr(m, a.name, lambda *args, _name=name, **kw: calls.append(_name))
        modules['build_world'].MAPS = ['057']
        modules['map_registered_regions'].FRONTIER_IDS = ()
        modules['map_registered_regions'].PROFILE = 'synthetic-isolation'
        modules['decode'].CLIENT = CLIENT
        modules['decode'].OUT = self.project/'web'
        modules['decode'].PROJECT = self.project
        f = self.project/'tests/fixtures/runtime-calibration.json'
        f.parent.mkdir(parents=True); f.write_text('{}')
        (self.project/'web').mkdir()
        with mock.patch.dict(sys.modules, modules), mock.patch.object(builder, 'build', wraps=builder.build) as real:
            runpy.run_path(str(PREVIEW), run_name='__main__')
        real.assert_called_once_with(CLIENT, self.out)
        self.assertTrue((self.out/'101.mp3').is_file())
        self.assertEqual(calls[0], 'build_animations')
        self.assertEqual(calls[-1], 'stage_evidence')
        self.assertFalse((self.project/'assets-manifest.json').exists())

    def test_existing_import_checks_new_audio_before_any_cache_copy(self):
        builder.build(CLIENT, self.out)
        source = self.project/'source'
        shutil.copytree(self.out, source/'map-bgm')
        manifest = json.loads(MANIFEST.read_text())
        manifest['files'] = {k:v for k,v in manifest['files'].items() if k.startswith('map-bgm/')}
        dest = self.project/'import-project'; dest.mkdir()
        (dest/'assets-manifest.json').write_text(json.dumps(manifest))
        spec = importlib.util.spec_from_file_location('isolated_bgm_setup', ROOT/'scripts/setup_local.py')
        setup = importlib.util.module_from_spec(spec); spec.loader.exec_module(setup); setup.ROOT = dest
        good = (source/'map-bgm/101.mp3').read_bytes()
        (source/'map-bgm/101.mp3').write_bytes(b'wrong')
        args = ['setup_local.py', '--preview-output', str(source)]
        with mock.patch.object(sys,'argv',args), mock.patch('sys.stderr',new_callable=io.StringIO), self.assertRaises(SystemExit):
            setup.main()
        self.assertFalse((dest/'web').exists())
        (source/'map-bgm/101.mp3').write_bytes(good)
        with mock.patch.object(sys,'argv',args), mock.patch('sys.stdout',new_callable=io.StringIO):
            setup.main()
        for name in builder.OUTPUT_NAMES:
            self.assertEqual((dest/'web/map-bgm'/name).read_bytes(),(self.out/name).read_bytes())
        self.assertFalse((dest/'config.local.json').exists())


if __name__ == '__main__':
    unittest.main()
