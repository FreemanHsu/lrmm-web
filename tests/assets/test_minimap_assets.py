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
from map_registered_regions import MAP_IDS, WALK_IDS, TRAVEL_IDS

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
        self.assertEqual(atlas.size, (280, 5600))
        self.assertEqual(hashlib.sha256(atlas.tobytes()).hexdigest(),
                         '9cd825c047ea281cc00ba5cbf0734db861aca0d92956d98ef9713ebd053cb5a3')
        pack = json.loads(files['maps.js'].decode().removeprefix('window.MINIMAPS=').removesuffix(';\n'))
        self.assertEqual((pack['width'],pack['height']),atlas.size)
        maps = pack['maps']
        legacy = MAP_IDS + WALK_IDS
        self.assertEqual({k:v['y'] for k,v in maps.items()},
                         {key:i*140 for i,key in enumerate(sorted(legacy+TRAVEL_IDS))})
        # Map 115 is inserted between existing rows. Reassemble both older
        # sets by ID to keep the independent pre-expansion pixel checks.
        def digest(ids):
            return hashlib.sha256(b''.join(atlas.crop((0,y,280,y+140)).tobytes()
                for y in (maps[key]['y'] for key in sorted(ids)))).hexdigest()
        self.assertEqual(digest(MAP_IDS),
                         '38a9616fd8faea8ce63a0052b69b17b3aef0aae483b240d6386059f23df02613')
        self.assertEqual(digest(legacy),
                         '92c754db0e88f98bc2024bb0241470769b68766d581c77552398ac361fc25143')
        self.assertEqual(sum(len(maps[key]['hints']) for key in legacy),144)
        self.assertEqual({k:len(maps[k]['hints']) for k in TRAVEL_IDS},{'115':1,'183':0,'184':0})
        self.assertEqual(maps['057']['hints'][0], [162, 61, 178, 77, '道具制造者'])
        self.assertEqual(maps['057']['hints'][6], [160, 59, 176, 75, '合成助手'])
        self.assertEqual(maps['111']['hints'][0][4], '纯白海岸方向')
