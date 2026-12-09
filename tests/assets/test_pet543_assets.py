"""T929 pins an unsupported mixed actor and prevents partial gameplay publication."""
import _paths
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
import build_gameplay_assets as builder
from ina import parse_ina

PROJECT = Path(__file__).resolve().parents[2]
SOURCE_PINS = {
 'script/monster.sct': 'accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820',
 'sprite/mh124.ina': 'cb87af80fce0df873af6e07e958f2c5af6d54337afa636937718269cdad7d631',
 'sprite/mh124.an': '86ac134552d0df95119797f68424200d5383c89230310773e261160ef393c2e8',
 'sprite/mh248.an': 'ef7e70e3f1a797a002d2e0f4e8caf21dc0939c64607e667d2f8ad80a26ef374b',
}


class Pet543AssetsTests(unittest.TestCase):
    def test_unimplemented_actor_does_not_break_default_selection(self):
        self.assertNotIn(543, builder.DEFAULT_ACTORS)
        self.assertEqual(len(builder.DEFAULT_ACTORS), len(set(builder.DEFAULT_ACTORS)))
        self.assertTrue(set(builder.CURRENT_PET_ACTORS + builder.PET_TARGET_ACTORS).issubset(builder.DEFAULT_ACTORS))

    def test_observed_owned_pet_and_exact_source_mapping(self):
        report = PROJECT/'docs/evidence/t919-pet15-actual01/report.json'
        self.assertEqual(builder.sha256(report), '6c55f72899ed5c419c4ee6f0eda65bfba634cfae69cf25f1c9bcb04f8e91b818')
        pets = json.loads(report.read_text())['initial_assets']['pets']
        self.assertEqual([(p['slot'],p['level'],p['variant']) for p in pets.values() if p['resource']==543],
                         [(0,200,0),(1,200,0),(2,200,0)])
        if not all((builder.ROOT/name).is_file() for name in SOURCE_PINS):
            self.skipTest('Explicit original client source unavailable; owned-pet evidence checked')
        for name, digest in SOURCE_PINS.items():
            self.assertEqual(builder.sha256(builder.ROOT/name), digest)
        row = next(r for r in builder.rows('monster') if r[0]=='543')
        self.assertEqual(row, ['543','卡鲁昆','124','124','0','10','2','550','0','0','2','0','0'])
        ina = parse_ina(builder.ROOT/'sprite/mh124.ina')
        self.assertEqual(ina['enabled'], [1,1,0,0,0,0,0,0])
        self.assertEqual(ina['names'][:2], ['mh124','mh248'])
        self.assertEqual(ina['strides'][:2], [29,68])
        self.assertEqual(ina['banks'][:2], [5,5])
        self.assertEqual(ina['directions'], 8)
        self.assertEqual([len(a['steps']) for a in ina['actions']], [24,16,24,24,12,25])
        self.assertEqual((builder.ROOT/'sprite/mh248.an').read_bytes()[4:6], b'\x31\x75')
        self.assertEqual([(a['id'],i,s['events']) for a in ina['actions'] for i,s in enumerate(a['steps'])
                          if s['events']!=[-1]*5], [(2,6,[175,-1,-1,-1,-1]),(3,6,[175,-1,-1,-1,-1])])
        for layer in (0,1):
            self.assertTrue(any(s['layers'][layer]['raw_aux'] != [0,0,0] for s in ina['actions'][4]['steps']))
            last = ina['actions'][5]['steps'][-1]['layers'][layer]
            self.assertEqual((last['frame'],last['flags']), (-1,0))

    def test_mixed_layers_rejected_before_any_gameplay_output(self):
        if not all((builder.ROOT/name).is_file() for name in (*SOURCE_PINS,'script/item.sct')):
            self.skipTest('Explicit original client source unavailable')
        parent = Path(os.environ.get('LRMM_ASSET_TEST_TMP', str(PROJECT/'var/t929/tests')))
        parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as temp:
            target = Path(temp)/'never-publish'
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, r'unsupported enabled layers \[0, 1\]'):
                builder.build([543], target)
            self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
