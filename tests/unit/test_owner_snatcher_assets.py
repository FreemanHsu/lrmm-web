"""T997 fixed owner5 original assets: all pixels, sources, output and refusal paths."""
import _paths
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest import mock
import build_owner_snatcher_assets as builder
from ina import FormatError

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))


class OwnerSnatcherAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not CLIENT.is_dir():
            if 'LRMM_CLIENT_ROOT' in os.environ:
                raise AssertionError('Explicit LRMM_CLIENT_ROOT is unavailable')
            raise unittest.SkipTest('Original client unavailable; set LRMM_CLIENT_ROOT')
        base = ROOT / 'var/t997-assets'
        base.mkdir(parents=True, exist_ok=True)
        cls.tmp = tempfile.TemporaryDirectory(prefix='test-', dir=base)
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.base = Path(cls.tmp.name)
        cls.output = cls.base / 'pack'
        cls.pack = builder.build_owner_snatcher_assets(CLIENT, cls.output)
        cls.ref = builder.evidence()
        cls.sources = {name: (CLIENT / name).read_bytes() for name in builder.INPUTS}

    def test_fixed_owner_script_and8_source_pins(self):
        self.assertEqual(set(self.pack), {'schema_version', 'profile', 'tick_ms', 'evidence_sha256', 'source_sha256', 'effects', 'caster', 'sounds', 'base'})
        self.assertEqual(self.pack['profile'], 'owner5lv7-spl146-ef230-v1')
        self.assertEqual(self.pack['evidence_sha256'], builder.EVIDENCE_SHA256)
        self.assertEqual(len(self.pack['source_sha256']), 8)
        for name, digest in self.pack['source_sha256'].items():
            self.assertEqual(hashlib.sha256(self.sources[name]).hexdigest(), digest)
        self.assertEqual([e['script'] for e in self.pack['effects'].values()], ['spl146'])
        self.assertEqual(set(self.pack['sounds']), {'94'})
        self.assertEqual(self.pack['caster'], dict(type=0, action=3, step_ms=[50, 25] * 10))
        self.assertEqual(sum(self.pack['caster']['step_ms']), 750)
        self.assertEqual(self.pack['base'], 'ef230')
        manifest = json.loads((self.output / 'manifest.json').read_text())
        self.assertEqual(manifest['metadata']['effects']['ef230']['script'], 'spl146')
        self.assertEqual(set(manifest['metadata']['scripts']), {'spl146'})

    def test_all19_frames123701_pixels_and_full_original_steps(self):
        packed = self.pack['effects']['ef230']
        ref = self.ref['effects']['ef230']
        self.assertEqual(packed['steps'], [{k: s[k] for k in ('frame', 'flags', 'visible')} for s in ref['steps']])
        self.assertEqual(packed['completion_step'] * 50, 1850)
        self.assertEqual(len(packed['frames']), 19)
        self.assertEqual(len(packed['steps']), 38)
        self.assertEqual([s['frame'] for s in packed['steps']], [i for i in range(19) for _ in range(2)])
        for frame, expected in zip(packed['frames'], ref['frames']):
            for key in ('x', 'y', 'width', 'height'):
                self.assertEqual(frame[key], expected[key])
            digest = hashlib.sha256(b''.join(struct.pack('<HHBH', *p) for p in frame['pixels'])).hexdigest()
            self.assertEqual(digest, expected['decoded_xy_keep_rgb555_sha256'])
        self.assertEqual(sum(len(f['pixels']) for f in packed['frames']), 123701)
        self.assertEqual((self.output / '0094.wav').read_bytes(), self.sources['data/effect/0094.wav'])
        self.assertEqual(self.pack['sounds']['94']['sample_frames'] / 22.05, 1833.7868480725624)

    def test_deterministic_complete_output_and_browser_commonjs_validation(self):
        second = self.base / 'second'
        builder.build_owner_snatcher_assets(CLIENT, second)
        manifest = json.loads((self.output / 'manifest.json').read_text())
        self.assertEqual(set(p.name for p in self.output.iterdir()), set(builder.FILES))
        for name in builder.FILES:
            raw = (self.output / name).read_bytes()
            self.assertEqual(raw, (second / name).read_bytes())
            if name != 'manifest.json':
                self.assertEqual(builder.sha(raw), manifest['output_sha256'][name])
        subprocess.run(['node', '-e', 'const fs=require("fs"),vm=require("vm"),p=process.argv[1],c={window:{}};'
                        'vm.runInNewContext(fs.readFileSync(p,"utf8"),c);'
                        'if(JSON.stringify(c.window.OWNER_SNATCHER_ASSETS)!==JSON.stringify(require(p)))throw Error("global");'
                        'if(!require(process.argv[2]).validPack(require(p)))throw Error("invalid runtime pack");',
                        str(self.output / 'owner-snatcher-assets.js'), str(ROOT / 'web/owner-snatcher-presentation.js')], check=True)

    def test_all8_source_mutations_and_missing_sources_refuse_without_output(self):
        fake = self.base / 'source-copy'
        for name, raw in self.sources.items():
            path = fake / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        rejected = self.base / 'rejected'
        for name, raw in self.sources.items():
            path = fake / name
            path.write_bytes(raw + b'\0')
            with self.subTest(name=name), self.assertRaisesRegex(FormatError, 'SHA256'):
                builder.build_owner_snatcher_assets(fake, rejected)
            self.assertFalse(rejected.exists())
            path.unlink()
            with self.subTest(missing=name), self.assertRaises(FileNotFoundError):
                builder.build_owner_snatcher_assets(fake, rejected)
            self.assertFalse(rejected.exists())
            path.write_bytes(raw)

    def test_changed_evidence_profile_output_and_pixel_proofs_refuse(self):
        rejected = self.base / 'rejected'
        bad = self.base / 'bad-evidence'
        bad.write_bytes(builder.EVIDENCE.read_bytes() + b' ')
        with mock.patch.object(builder, 'EVIDENCE', bad), self.assertRaisesRegex(FormatError, 'evidence SHA256'):
            builder.build_owner_snatcher_assets(CLIENT, rejected)
        with self.assertRaisesRegex(FormatError, 'profile'):
            builder.build_owner_snatcher_assets(CLIENT, rejected, profile='pet20lv2-ef090-ef091-v1')
        with self.assertRaisesRegex(FormatError, 'new'):
            builder.build_owner_snatcher_assets(CLIENT, self.output)
        with self.assertRaisesRegex(FormatError, 'below'):
            builder.build_owner_snatcher_assets(CLIENT, ROOT / 'web/owner-snatcher')
        for mutate in (lambda r: r['effects']['ef230']['steps'][0].update(frame=1),
                       lambda r: r['effects']['ef230']['frames'][0].update(decoded_xy_keep_rgb555_sha256='0' * 64),
                       lambda r: r['scripts']['spl146']['slots'][0].__setitem__(10, 97),
                       lambda r: r['caster_type0']['ina_action']['steps'][0]['events'].__setitem__(0, 98),
                       lambda r: r['caster_type0'].__setitem__('total_ms', 800),
                       lambda r: r['sounds']['94'].__setitem__('pcm_sha256', '0' * 64)):
            ref = copy.deepcopy(self.ref)
            mutate(ref)
            with mock.patch.object(builder, 'evidence', return_value=ref), self.assertRaises(FormatError):
                builder.build_owner_snatcher_assets(CLIENT, rejected)
        self.assertFalse(rejected.exists())


if __name__ == '__main__':
    unittest.main()
