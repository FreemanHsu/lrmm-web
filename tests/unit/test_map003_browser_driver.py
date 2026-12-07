"""T561 pure boundaries only; no browser, server, cache, network or live state."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / 'browser/test_map003_offline.py'


def load():
    spec = importlib.util.spec_from_file_location('t561_driver', PATH)
    module = importlib.util.module_from_spec(spec)
    with patch.object(sys, 'path', [str(PATH.parent), *sys.path]):
        spec.loader.exec_module(module)
    return module


probe = load()


class Map003DriverTests(unittest.TestCase):
    def test_import_inert_and_reuses_isolation_without_rebinding(self):
        with patch('socket.socket', side_effect=AssertionError('No socket')), \
             patch('subprocess.Popen', side_effect=AssertionError('No process')), \
             patch.object(Path, 'read_bytes', side_effect=AssertionError('No cache read')), \
             patch.dict(sys.modules, {'playwright.sync_api': None}):
            module = load()
        self.assertIs(module.static_files, probe.static_files)
        self.assertIs(module.request_kind, probe.request_kind)
        self.assertEqual(module.MAP_SEQUENCE, ('057', '003', '111', '003'))

    def test_fresh_output_rejects_overwrite_escape_and_wrong_task(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / 'var/t561-map003-browser-existing').mkdir(parents=True)
            (root / 'var/link').symlink_to(root.parent, target_is_directory=True)
            with patch.object(probe, 'ROOT', root):
                self.assertEqual(probe.fresh_output('var/t561-map003-browser-new'), root / 'var/t561-map003-browser-new')
                for value in ('var/t561-map003-browser-existing', 'var/t192-map130-browser-new',
                              'var/link/t561-map003-browser-new', '../t561-map003-browser-new'):
                    with self.assertRaises(ValueError):
                        probe.fresh_output(value)

    def test_five_artifacts_must_match_evidence_exactly(self):
        with tempfile.TemporaryDirectory() as temp:
            web = Path(temp)
            folder = web / 'maps/003'
            folder.mkdir(parents=True)
            for name in probe.ARTIFACTS:
                (folder / name).write_text(name)
            pins = {name: probe.sha(folder / name) for name in probe.ARTIFACTS}
            self.assertEqual(probe.artifact_fingerprints(web, {'output_sha256': pins}), pins)
            for bad in ({**pins, 'unexpected': 'x'}, {k:v for k,v in pins.items() if k != 'world.json'},
                        {**pins, 'world.json': '0'*64}):
                with self.assertRaises(ValueError):
                    probe.artifact_fingerprints(web, {'output_sha256': bad})

    def test_measurement_rejects_false_grid_preview_and_live_claims(self):
        m = dict(map='057', offline=True, player=[1,1], spawn=[1,1], pet_spawn=[0,1],
                 pets=[[0,1],[0,1],[0,1]], stationary=True, preview_walkable=True,
                 nav_matches=True, source_matches=True, flags_length=4, metadata_length=8,
                 width=2, height=2, title='map', label='map', sample_colors=40, canvas=[1280,820],
                 draw_order=[{'id': name} for name in ('character','pet','pet-2','pet-3')])
        probe.validate_measurement(m, '057')
        for key, value in [('offline',False), ('nav_matches',False), ('source_matches',False),
                           ('flags_length',3), ('metadata_length',7), ('player',[0,0]),
                           ('pets',[[1,1]]*3), ('sample_colors',1), ('title','wrong'), ('draw_order',[])]:
            with self.subTest(key=key), self.assertRaises(AssertionError):
                probe.validate_measurement({**m, key:value}, '057')

    def test_map003_requires_original_evidence_and_explicit_preview(self):
        evidence = json.loads((PATH.parents[2] / probe.EVIDENCE).read_text())
        expected = dict(label='马吉利塔北部', **evidence['preview'],
                        objects=[None]*498, ground=[None]*16384)
        m = dict(map='003', offline=True, player=[127,127], **evidence['preview'],
                 pets=[[126,127],[125,127],[124,127]], stationary=True, preview_walkable=True,
                 nav_matches=True, source_matches=True, flags_length=65536, metadata_length=131072,
                 width=256, height=256, title=expected['label'], label=expected['label'],
                 sample_colors=40, canvas=[1280,820], status='当前为离线演示点',
                 flags=evidence['export_summary']['flags'], objects=498, ground_tiles=16384,
                 draw_order=[{'id': name} for name in ('character','pet','pet-2','pet-3',0)])
        probe.validate_measurement(m, '003', expected, evidence)
        for key, value in [('objects',497), ('ground_tiles',16383), ('preview',None),
                           ('flags',{'0':65536}), ('status','服务器出生点')]:
            with self.subTest(key=key), self.assertRaises(AssertionError):
                probe.validate_measurement({**m,key:value}, '003', expected, evidence)

    def test_atlas_bounds_fail_closed(self):
        expected = dict(ground_atlas='ground.png', objects_atlas='objects.png', ground=[0,16],
                        textures=[dict(sx=0,sy=0,w=10,h=10)])
        textures = [dict(src='ground.png',width=2048,height=128,complete=True),
                    dict(src='objects.png',width=10,height=10,complete=True)]
        probe.validate_textures(textures, expected)
        for index, key, value in [(0,'height',64), (1,'width',9), (1,'complete',False), (0,'src','wrong')]:
            bad = copy.deepcopy(textures)
            bad[index][key] = value
            with self.assertRaises(AssertionError):
                probe.validate_textures(bad, expected)

    def test_preflight_failure_is_retained_without_opening_resources(self):
        with tempfile.TemporaryDirectory() as temp, \
             patch.object(probe, 'ROOT', Path(temp).resolve()), \
             patch.object(probe, 'hashes', side_effect=ValueError('Deliberate missing input')), \
             patch('socket.socket', side_effect=AssertionError('No socket')), \
             patch('subprocess.Popen', side_effect=AssertionError('No process')):
            self.assertEqual(probe.main(['--output','var/t561-map003-browser-failure']), 1)
            out = Path(temp) / 'var/t561-map003-browser-failure'
            report = json.loads((out / 'report.json').read_text())
            self.assertEqual(report['failed_stage'], 'preflight')
            self.assertFalse(report['source_hashes_stable'])
            self.assertFalse(report['actual_browser'])
            self.assertTrue(all(report['cleanup'].values()))
            self.assertIn('Deliberate missing input', (out / 'failure.txt').read_text())


if __name__ == '__main__':
    unittest.main()
