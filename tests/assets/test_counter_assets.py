"""T842 bounded original assets, script dispatch and isolated export."""
import _paths
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from build_counter_assets import build_pack, build_counter_assets, javascript
from fireball_effect import decode_marked_an, blend_rgb565
from research_evasion_presentation import native_oracle
from research_counter_presentation import source_summary
from ina import FormatError

ROOT = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))

class CounterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not CLIENT.is_dir():
            raise unittest.SkipTest('Set LRMM_CLIENT_ROOT to original assets')
        cls.pack, cls.wav = build_pack(CLIENT)

    def test_original_dispatch_mapping_and_complete_timeline(self):
        evidence = source_summary(CLIENT)
        self.assertEqual(evidence['anchors'][-2]['hex'], '0a')
        self.assertEqual(evidence['anchors'][-1]['hex'], 'e7ae4100')
        self.assertEqual([(r['hidden_steps'], r['effect_cleanup_ms']) for r in evidence['levels']],
                         [(8,775),(8,775),(0,875),(0,875),(0,1675)])
        p = self.pack
        self.assertEqual(p['steps'], [i//2 for i in range(34)])
        self.assertEqual((len(p['frames']),sum(len(f['pixels']) for f in p['frames'])), (17,188844))
        self.assertEqual(p['metadata']['bounds'], [-81,-117,79,41])
        self.assertEqual((p['metadata']['completion_ms'],p['metadata']['cleanup_ms']), (1650,1675))
        self.assertEqual(p['actor']['step_ms'], [50,25]*10)
        self.assertEqual(p['sound']['id'], 91)
        self.assertEqual(evidence['outputs']['counter-assets.js'], hashlib.sha256(javascript(p).encode()).hexdigest())

    def test_source_pixel_pairs_against_independent_native_register_oracle(self):
        pairs = {(p[3],p[2]) for resource in [self.pack,*self.pack['lower'].values()]
                 for f in resource['frames'] for p in f['pixels']}
        for color, keep in pairs:
            for background in (0,0x20,0x7e0,0xffff,0xf800,0x1f,0x4208):
                self.assertEqual(blend_rgb565(color,keep,background), native_oracle(color,keep,background))

    def test_lower_level_scripts_and_hidden_layers(self):
        from protocol import crypt, TABLE
        for level,(ef,sp,extra,cool) in enumerate([(414,4,10,4000),(414,10,20,4000),
                                                  (290,20,32,5000),(290,32,45,5000)],1):
            file = CLIENT/f'data/script/spl{119+level}.sct'
            script = crypt(file.read_bytes(),123,TABLE[500]).decode('gb18030').splitlines()
            self.assertEqual(list(map(int,script[0].split('\t')[2:])),
                             [ef,1,1,1,1,8,15,1,0,level*10,sp,extra,cool])
            self.assertEqual([list(map(int,row.split('\t'))) for row in script[1:13]],
                             [[n,0,0,0,0,0] for n in (1,1,2,0,1,0,2,0,1,0,91,ef)])
        self.assertEqual(self.pack['lower']['ef414']['steps'],[-1]*8+[0,0,1,1,1,2,2,2])
        self.assertEqual(self.pack['lower']['ef290']['steps'],[i//2 for i in range(18)])
        raw = javascript(self.pack).encode()
        self.assertEqual(json.loads((ROOT/'assets-manifest.json').read_text())['files']['counter/counter-assets.js'],
                         dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))

    def test_partial_and_wrong_original_assets_fail_closed(self):
        raw = (CLIENT/'data/sprite/ef270.an').read_bytes()
        decoded = decode_marked_an(raw,max_frames=17,max_pixels=188844)
        for end in {0,1,3,4,len(raw)-1} | {f['next_offset']-1 for f in decoded['frames']}:
            with self.assertRaises(FormatError):
                decode_marked_an(raw[:end],max_frames=17,max_pixels=188844)
        with self.assertRaises(FormatError):
            decode_marked_an(raw+b'\0',max_frames=17,max_pixels=188844)
        base = ROOT/'var/t842-assets/tests'
        base.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as name:
            source=Path(name)
            (source/'MixMaster.exe').write_bytes(b'not the original')
            with self.assertRaises(FormatError):build_pack(source)

    def test_reproducible_export_and_source_output_protection(self):
        base = ROOT/'var/t842-assets/tests'
        base.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as name:
            out = Path(name)/'assets'
            build_counter_assets(CLIENT,out)
            first=(out/'counter-assets.js').read_bytes()
            build_counter_assets(CLIENT,out)
            self.assertEqual((out/'counter-assets.js').read_bytes(),first)
            self.assertEqual((out/'0091.wav').read_bytes(),self.wav)
            (out/'0091.wav').unlink()
            (out/'0091.wav').symlink_to(CLIENT/'data/effect/0091.wav')
            with self.assertRaises(FormatError):build_counter_assets(CLIENT,out)
        for out in [CLIENT,ROOT/'web/not-counter',ROOT/'var/not-t842']:
            with self.assertRaises(FormatError):build_counter_assets(CLIENT,out)

if __name__=='__main__':unittest.main()
