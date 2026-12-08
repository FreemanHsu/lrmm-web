"""T809 NPC77 art reuses the reviewed np044 decoder, without service authority."""
import _paths
import json
import os
from pathlib import Path
import tempfile
import unittest
from PIL import Image

import build_npc_assets as npc
from protocol import TABLE, crypt

REPO = Path(__file__).resolve().parents[2]
CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'))


class Npc77AssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        parent = REPO / 'var/t809-assets/tests'
        parent.mkdir(parents=True, exist_ok=True)
        cls.temp = tempfile.TemporaryDirectory(dir=parent)
        cls.out = Path(cls.temp.name)
        cls.actors = npc.build_npc_assets(CLIENT, cls.out, [77, 90])
        cls.reference = json.loads((REPO / 'docs/evidence/t555-service-npc-source.json').read_text())['mappings']['npc:90']
        cls.source = json.loads((REPO / 'docs/evidence/t804-random-enchant-source.json').read_text())['npc77_menu']

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_exact_original_identity_closed_shop_body_and_menu_layout(self):
        raw = (CLIENT / 'data/script/N0077.sct').read_bytes()
        self.assertEqual(npc.digest(raw), self.source['sha256'])
        plaintext = crypt(raw, 123, TABLE[500]).decode('gb18030')
        self.assertEqual(plaintext, self.source['plaintext'])
        self.assertEqual(plaintext.splitlines()[1].split('\t')[0],
                         '嗨！还没开门的商店，推门是不礼貌的~！下次再来吧！')
        self.assertEqual(plaintext.splitlines()[2].split('\t')[0], '买@卖')
        meta = npc.parse_npc(raw, 77)
        self.assertEqual(meta['raw_fields'], ['77', '预备商人', '44', '5', '0', '2', '1'])
        self.assertEqual(npc.ART_TEXT_LAYOUTS[77], (2, 1, [7, 7], [], 1))
        for path, expected in npc.VERIFIED[77]['files'].items():
            self.assertEqual(npc.digest((CLIENT / path).read_bytes()), expected)
        for changed in (plaintext.replace('\t2\t1\r\n', '\t2\t2\r\n'),
                        plaintext.replace('买@卖\t\t\t\t\t\t', '买@卖\t\t\t\t\t')):
            with self.assertRaises(ValueError):
                npc.parse_npc(crypt(changed.encode('gb18030'), 123, TABLE[500]), 77)

    def test_every_reference_and_original_pixel_reuse_reviewed_np044(self):
        actor = self.actors['npc:77']
        self.assertEqual((actor['name'], actor['source'], actor['directions']), ('预备商人', 'np044', 1))
        self.assertEqual(actor['source_references'], self.reference['references'])
        self.assertEqual(actor['source_sha256'], npc.VERIFIED[77]['files'])
        self.assertEqual(len(actor['textures']), 8)
        with Image.open(self.out / actor['atlas']) as atlas:
            for texture, frame in zip(actor['textures'], self.reference['an_frames']):
                x, y, w, h = (texture[k] for k in ('sx', 'sy', 'w', 'h'))
                self.assertEqual(npc.digest(atlas.crop((x, y, x+w, y+h)).tobytes()), frame['rgba_sha256'])
        existing = self.actors['npc:90']
        for key in ('textures', 'clips', 'source_references', 'timing', 'placement_offset'):
            self.assertEqual(actor[key], existing[key], key)
        self.assertEqual((self.out / actor['atlas']).read_bytes(), (self.out / existing['atlas']).read_bytes())
        self.assertEqual(actor['clips']['0:0']['duration'], 4150)
        self.assertFalse(actor['timing']['phase_verified'])

    def test_published_art_contains_no_new_service_authorization(self):
        published = json.loads((self.out / 'npc-assets.json').read_text())
        self.assertEqual(published, self.actors)
        self.assertEqual(set(published['npc:77']), set(published['npc:90']))
        self.assertEqual((self.out / 'npc-assets.js').read_text(),
                         'window.NPC_ASSETS=' + json.dumps(published, ensure_ascii=False, separators=(',', ':')) + ';\n')
        self.assertIn('Only explicitly fingerprinted NPC art is reviewed; no service authorization implied.',
                      published['npc:77']['limitations'])


if __name__ == '__main__':
    unittest.main()
