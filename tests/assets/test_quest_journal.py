"""Rebuild the QuestLog directory and supported sheets in memory."""
from collections import Counter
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
import build_quest_journal as journal

CLIENT = Path(os.environ.get('LRMM_CLIENT_ROOT', ROOT/'client-data'))


@unittest.skipUnless((CLIENT/'data').is_dir(), 'Set LRMM_CLIENT_ROOT for original quests')
class JournalTest(unittest.TestCase):
    def test_quest_catalog_and_supported_sheets(self):
        files = journal.assets(CLIENT)
        records = json.loads((ROOT/'assets-manifest.json').read_text())['files']
        for name, raw in files.items():
            self.assertEqual(records['quest-journal/'+name], dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
        catalog = json.loads(files.pop('catalog.js').decode().removeprefix('window.QUEST_CATALOG=').removesuffix(';\n'))
        self.assertEqual(Counter(r['group'] for r in catalog.values()), {0:113, 1:115})
        self.assertEqual(len(set(r['name'] for r in catalog.values())), 170)
        self.assertEqual(catalog['139']['name'], '勇士工会任务第2阶段')
        self.assertEqual([catalog[str(i)]['name'] for i in range(165, 168)],
                         ['约定的证据', '沃普的友情', '面向希南遗迹'])
        self.assertEqual([catalog[str(i)]['name'] for i in range(161, 164)],
                         ['购买新手皮甲吧!', '来狩猎宠物吧！', '和宠物的力量合体，猎杀那些变异的猪吧！'])
        ids = {key for key,row in catalog.items() if row.get('sheet')}
        self.assertEqual(ids, set('1 2 3 4 5 6 7 8 9 10 11 12 104 105 106 107 109 110 111 112 113 114 115 116 117 118 119 120 121 122 123 124 125 126 127 128 129 130 131 132 133 134 135 136 137 138 139 140 141 142 143 144 145 146 161 162 163 165 166 167 169 170 189 190 191 192 193 194 195 196 197 198 212 213 214 215'.split()))
        self.assertEqual(set(files), {key+'.png' for key in ids})
        for raw in files.values():
            with Image.open(io.BytesIO(raw)) as im:
                self.assertEqual(im.size, (305,252))
                self.assertEqual(im.mode, 'RGBA')
                im.verify()
