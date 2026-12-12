"""Reproduce the local 1707 map panel assets without writing to web/."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
import build_minimap_assets as m

CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', ROOT/'client-data'))


class MinimapTests(unittest.TestCase):
    def test_rectangles_are_bounded_and_ordered(self):
        def encode(text):
            return m.crypt(text.encode('gb18030'), 123, m.TABLE[500])
        for row in ('42 32 45 65', '-1 0 2 4', '0 0 281 2', '3 1 3 2', '1 5 4 3', '1 2 3 141'):
            raw = encode(row.replace(' ', '\t')+'\t出口')
            if row.startswith('42'):
                self.assertEqual(m.hints(raw), [[42,32,45,65,'出口']])
            else:
                with self.assertRaises(ValueError):
                    m.hints(raw)

    @unittest.skipUnless((CLIENT/'data').is_dir(), 'Set LRMM_CLIENT_ROOT for original assets')
    def test_registered_art_and_text(self):
        files = m.assets(CLIENT)
        specs = json.loads((ROOT/'assets-manifest.json').read_text())['files']
        for name, raw in files.items():
            self.assertEqual(specs['minimap/'+name], dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
        atlas = Image.open(io.BytesIO(files['atlas.png']))
        self.assertEqual(atlas.size, (280, 2100))
        self.assertEqual(hashlib.sha256(atlas.tobytes()).hexdigest(),
                         '38a9616fd8faea8ce63a0052b69b17b3aef0aae483b240d6386059f23df02613')
        maps = json.loads(files['maps.js'].decode().removeprefix('window.MINIMAPS=').removesuffix(';\n'))['maps']
        self.assertEqual(set(maps), set(m.MAPS))
        self.assertEqual(sorted(v['y'] for v in maps.values()), list(range(0, 2100, 140)))
        self.assertEqual(sum(len(v['hints']) for v in maps.values()), 76)
        self.assertEqual(maps['057']['hints'][0], [162, 61, 178, 77, '道具制造者'])
        self.assertEqual(maps['057']['hints'][6], [160, 59, 176, 75, '合成助手'])
        self.assertEqual(maps['111']['hints'][0][4], '纯白海岸方向')
