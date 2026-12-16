"""Independent bounded display coverage checks. No NPC service or player operation."""
import _paths
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
import build_gameplay_assets as game
import build_npc_assets as npc
from _npc_catalog import FRONTIER_RESOURCES, RETURN_RESOURCES, TRAVEL_RESOURCES
from review_frontier_art import registry


class FrontierArtAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (game.ROOT/'script/monster.sct').is_file():
            raise unittest.SkipTest('Original client unavailable')
        tmp = tempfile.TemporaryDirectory(dir=os.environ.get('LRMM_ASSET_TEST_TMP'))
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.npcs = npc.build_npc_assets(game.ROOT.parent, cls.root)
        cls.monsters = [61, 497, 254, 287, 373, 374, 354, 355]
        with redirect_stdout(io.StringIO()):
            cls.report = game.build(cls.monsters, cls.root)

    def test_shared_npc_banks_keep_actual_name_and_digest(self):
        self.assertEqual(set(npc.FRONTIER_NPCS), set(FRONTIER_RESOURCES))
        self.assertEqual(len(self.npcs), 249)
        paths = {a['atlas'] for a in self.npcs.values()}
        self.assertEqual(len(paths), 79)
        self.assertEqual({str(p.relative_to(self.root)) for p in (self.root/'npc').glob('*.png')}, paths)
        self.assertNotIn('npc:1147', self.npcs)
        for r in FRONTIER_RESOURCES:
            actor = self.npcs[f'npc:{r}']
            self.assertEqual(actor['resource'], r)
            self.assertEqual(actor['source_sha256'], npc.VERIFIED[r]['files'])
            self.assertNotIn('menu_type', actor)
            owner = actor.get('atlasResource', r)
            original = self.npcs[f'npc:{owner}']
            self.assertEqual(actor['atlas'], f'npc/{owner}.png')
            for name in ('source', 'clips', 'textures', 'source_references'):
                self.assertEqual(actor[name], original[name])
        for path in paths:
            with Image.open(self.root/path) as im:
                self.assertLessEqual(max(im.size), 4096)
        for r, name in ((205, '水果商贩'), (206, '农场主'), (248, '合成员'), (268, '久远的石碑'),
                        (271, '沃普'), (311, '媞特'), (320, '香气之树'), (86, '仓库管理员'), (88, '仓库管理员')):
            self.assertEqual(self.npcs[f'npc:{r}']['name'], name)

    def test_return_route_npcs_reuse_only_graphics_and_preserve_prior_exports(self):
        self.assertEqual(set(npc.RETURN_NPCS), set(RETURN_RESOURCES))
        self.assertEqual(set(npc.TRAVEL_NPCS), set(TRAVEL_RESOURCES))
        self.assertEqual({r:self.npcs[f'npc:{r}'].get('atlasResource',r) for r in TRAVEL_RESOURCES},
                         {254:254, 356:355, 357:355, 360:45, 361:45, 364:364, 365:364,
                          368:19, 369:19, 1206:16, 1207:16})
        guide = self.npcs['npc:281']
        self.assertEqual((guide['name'], guide['atlasResource'], guide['source']), ('莫纳斯', 383, 'np028'))
        self.assertIn('data/script/N0281.sct', guide['source_sha256'])
        self.assertNotIn('data/script/N0383.sct', guide['source_sha256'])
        later = RETURN_RESOURCES + TRAVEL_RESOURCES + (270, 281)
        old = {k: v for k, v in self.npcs.items() if v['resource'] not in later}
        self.assertEqual(len(old), 141)
        raw = 'window.NPC_ASSETS=' + json.dumps(old, ensure_ascii=False, separators=(',', ':')) + ';\n'
        self.assertEqual(npc.digest(raw.encode()), '74302ac8cd39ed77af6b0a533d8c05992ad2e9cd5dbd567659870d9f48be85ef')
        self.assertEqual({r for r in RETURN_RESOURCES if 'atlasResource' not in self.npcs[f'npc:{r}']},
                         {218, 323, 331, 355, 917, 975, 1153})
        for r in (1128, 1348, 1420):
            self.assertNotIn(f'npc:{r}', self.npcs)
        for r, name, owner in ((11, '武器商人', 10), (13, '武器商人', 33), (20, '合成助手', 19),
                               (31, '防具商人', 19), (52, '饰品商人', 33), (54, '饰品商人', 42),
                               (85, '仓库管理员', 9), (87, '仓库管理员', 265), (687, '宠物管理员', 33),
                               (688, '宠物管理员', 33), (317, '皮斯科', 38), (961, '新手引导', 38)):
            pack = self.npcs[f'npc:{r}']
            self.assertEqual((pack['name'], pack['atlasResource']), (name, owner))
        self.assertEqual(self.npcs['npc:85']['source'], 'np004')

    def test_quest_icons_and_monsters(self):
        catalog = json.loads((self.root/'game-catalog.json').read_text())
        for r, name, sprite in ((61, '达Q拉', 22), (254, '钳子怪', 99), (497, '变种大嘴怪', 571)):
            self.assertEqual(catalog['monsters'][str(r)]['name'], name)
            self.assertEqual(self.report['actors'][str(r)], f'mh{sprite:03d}')
            self.assertEqual(self.report['actor_coverage'][str(r)]['clips'], 48)
        expected = {4410:946, 4411:947, 4419:954, 4420:954, 4421:955, 4422:956, 4423:625, 4435:960, 4436:961}
        with Image.open(self.root/'gameplay/items.png') as icons:
            for r, icon in expected.items():
                self.assertEqual(catalog['items'][str(r)]['icon'], icon)
                x, y = (icon % 32)*40, (icon // 32)*40
                self.assertIsNotNone(icons.crop((x, y, x+40, y+40)).getchannel('A').getbbox())

    def test_independent_gameplay_namespaces_aliases_and_mixed_layer_scope(self):
        raw = (self.root/'gameplay-assets.js').read_text()
        packs = json.loads(raw.removeprefix('window.GAMEPLAY_ASSETS=').removesuffix(';\n'))
        for r, owner in ((354, 374), (355, 373)):
            self.assertEqual(packs[str(r)], packs[str(owner)])
            self.assertEqual(packs[str(r)]['atlas'], f'gameplay/{owner}.png')
            self.assertFalse((self.root/f'gameplay/{r}.png').exists())
        self.assertEqual(self.npcs['npc:61']['source'], 'np019')
        self.assertEqual(packs['61']['source'], 'mh022')
        self.assertEqual(packs['287']['source'], 'mh120')
        self.assertIn('mh264.an', self.report['actor_coverage']['287']['excluded_layer'])
        self.assertEqual(self.report['sprite_source_sha256']['sprite/mh264.an'], registry()['an']['mh264'])

    def test_changed_shared_sources_never_publish(self):
        original = Path.read_bytes
        for source in ('N0320.sct', 'np079.an', 'mh571.ina', 'mh264.an', 'mh028.an', 'N0085.sct', 'np066.ina', 'N0281.sct'):
            def changed(path):
                return original(path) + (b'!' if path.name == source else b'')
            output = self.root/source
            with self.subTest(source=source), patch.object(Path, 'read_bytes', changed), self.assertRaises(ValueError):
                if source.startswith('mh'):
                    game.build([287, 497, 85], output)
                else:
                    npc.build_npc_assets(game.ROOT.parent, output, [308, 320, 9, 85, 218, 281])
            self.assertFalse(output.exists())
