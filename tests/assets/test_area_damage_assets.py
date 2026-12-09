"""T885 explicit original-resource checks; default discovery does not open originals.

LRMM_CLIENT_ROOT and LRMM_AREA_DAMAGE_OUTPUT must both be set. Output must be
new and below this checkout's var; results are retained for root review.
"""
import _paths
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import unittest

import build_area_damage_assets as builder
from fireball_effect import decode_marked_an
from ina import parse_ina_bytes


class AreaDamageOriginalAssetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source, output = os.environ.get('LRMM_CLIENT_ROOT'), os.environ.get('LRMM_AREA_DAMAGE_OUTPUT')
        if not source or not output:
            raise unittest.SkipTest('Explicit LRMM_CLIENT_ROOT and LRMM_AREA_DAMAGE_OUTPUT required')
        cls.client, cls.output = Path(source), Path(output)
        cls.before = {n: (cls.client / n).stat().st_mtime_ns for n in builder.INPUTS}
        cls.pack = builder.build_area_damage_assets(cls.client, cls.output)
        cls.ref = builder.evidence()
        cls.center = cls.pack['effects'][0]

    def test_all_22_source_pins_and_frozen_schema(self):
        pack = self.pack
        self.assertEqual(set(pack), {'schema_version', 'profile', 'source_sha256', 'evidence_sha256',
                                     'tick_ms', 'pixel_fields', 'target_families', 'effects', 'sounds', 'metadata'})
        self.assertEqual((pack['schema_version'], pack['profile'], pack['tick_ms']), (1, builder.PROFILE, 25))
        self.assertEqual(pack['pixel_fields'], ['x', 'y', 'keep', 'rgb555'])
        self.assertEqual(pack['evidence_sha256'], builder.EVIDENCE_SHA256)
        self.assertEqual(len(pack['source_sha256']), 22)
        self.assertEqual(pack['source_sha256'], self.ref['source_sha256'])
        for name, digest in pack['source_sha256'].items():
            self.assertEqual(hashlib.sha256((self.client / name).read_bytes()).hexdigest(), digest)
            self.assertEqual((self.client / name).stat().st_mtime_ns, self.before[name])
        self.assertEqual(pack['target_families'], {'1': {'script': 230, 'low_family': '1-2'},
                                                 '2': {'script': 231, 'low_family': '3-4'}})
        self.assertEqual(len(pack['effects']), 1)
        center = {k: v for k, v in self.center.items() if k not in ('steps', 'frames', 'metadata')}
        self.assertEqual(center, dict(resource='ef296', script='spl232', slot=0, trigger=1, active=1,
            attach=2, **{'pass': 4}, direction=0, action=0, offset=[0, 0], ticks_per_step=2,
            timer_calls_per_tick=2, completion_step=55, completion_frame=0, successor_trigger=None,
            creation_sound=219, cleanup_rule='target_completed_check', motion=0, posture=1,
            loaded_by_sound_sct=False, playable_sound=None))

    def test_full_ina_56_steps_original_event_and_no_audio(self):
        ina = parse_ina_bytes((self.client / 'data/sprite/ef296.ina').read_bytes())
        self.assertEqual(ina, self.ref['center_effect']['ina'])
        steps = self.center['steps']
        self.assertEqual(len(steps), 56)
        self.assertEqual([s['frame'] for s in steps],
                         [frame for frame, count in enumerate([4, 4, 4, 6, 5, 4, 4, 4, 4, 4, 4, 4, 5])
                          for _ in range(count)])
        for index, (step, original) in enumerate(zip(steps, ina['actions'][0]['steps'])):
            self.assertEqual(step, dict(frame=original['layers'][0]['frame'], flags=32, visible=True,
                events=[219, -1, -1, -1, -1] if index == 18 else [-1] * 5))
            self.assertEqual(step['events'], original['events'])
        self.assertEqual(self.pack['sounds'], [])
        self.assertFalse(self.center['loaded_by_sound_sct'])
        self.assertIsNone(self.center['playable_sound'])
        self.assertEqual(sorted(p.name for p in self.output.iterdir()), sorted(builder.FILES))
        self.assertFalse(any(self.output.glob('*.wav')))

    def test_all_13_frames_pixels_keep_bounds_and_decoded_hashes(self):
        original = decode_marked_an((self.client / 'data/sprite/ef296.an').read_bytes(),
                                    max_frames=13, max_pixels=562739)
        frames, ref = self.center['frames'], self.ref['center_effect']
        self.assertEqual(len(frames), 13)
        counts = Counter()
        hashes = []
        overflow = 0
        for frame, source, expected in zip(frames, original['frames'], ref['frames']):
            self.assertEqual(frame, {k: source[k] for k in ('x', 'y', 'width', 'height', 'pixels')})
            digest = hashlib.sha256(b''.join(struct.pack('<HHBH', *p) for p in frame['pixels'])).hexdigest()
            self.assertEqual(digest, expected['decoded_xy_keep_rgb555_sha256'])
            hashes.append(digest)
            for x, y, keep, color in frame['pixels']:
                counts[str(keep)] += 1
                overflow += any(((color >> shift) & 31) + 31 * keep // 30 > 31 for shift in (10, 5, 0))
        self.assertEqual(sum(counts.values()), 562739)
        self.assertEqual(dict(counts), ref['keep_counts'])
        self.assertEqual(set(counts), {str(n) for n in range(31)})
        self.assertEqual(counts['30'], 17676)
        self.assertEqual(overflow, 17358)
        meta = self.center['metadata']
        self.assertEqual(meta['recorded_pixels'], 562739)
        self.assertEqual(meta['keep_counts'], dict(counts))
        self.assertEqual(meta['overflow_pixels_on_white'], overflow)
        self.assertEqual(meta['bounds'], [-214, -145, 199, 195])
        self.assertEqual(meta['decoded_frame_sha256'], hashes)
        self.assertEqual(meta['source_frames'], ref['frames'])

    def test_manifest_and_javascript_commonjs_browser_exports(self):
        manifest = json.loads((self.output / 'manifest.json').read_bytes())
        self.assertEqual(manifest['source_sha256'], self.pack['source_sha256'])
        self.assertEqual(manifest['evidence_sha256'], builder.EVIDENCE_SHA256)
        self.assertEqual(manifest['output_sha256'], {'area-damage-assets.js':
            hashlib.sha256((self.output / 'area-damage-assets.js').read_bytes()).hexdigest()})
        subprocess.run(['node', '-e',
            'const fs=require("fs"),vm=require("vm"),p=process.argv[1],c={window:{}};'
            'vm.runInNewContext(fs.readFileSync(p,"utf8"),c);'
            'if(JSON.stringify(c.window.LRMM_AREA_DAMAGE_ASSETS)!==JSON.stringify(require(p)))throw Error("global");'
            'const a=require(p);if(a.sounds.length||a.effects.length!==1||a.effects[0].frames.length!==13)throw Error("schema");',
            str((self.output / 'area-damage-assets.js').resolve())], check=True, capture_output=True, text=True)


if __name__ == '__main__':
    unittest.main()
