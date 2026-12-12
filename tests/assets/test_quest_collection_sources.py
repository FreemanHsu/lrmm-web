"""Opt-in, bounded original NPC and monster evidence. No Lua execution or network."""
import _paths
from hashlib import sha256
import os
from pathlib import Path
import re
import struct
import tempfile
import unittest

from build_npc_assets import build_npc_assets
from quest_goddess import MENUS, PROFILES, REPLIES, SOURCE_SHA256
from quest_guild import SOURCE_SHA256 as GUILD_SHA
from quest_guild_hunt import MENU_TEXT, ACCEPT_TEXT, DELIVERY_MENU, DELIVERY_TEXT
from research_core_save import Ext3Snapshot, SOURCES
from research_hp_item import crypt, TABLE
from research_npc_dialog import Lua51Reader
from research_quest_entry import PINS, row

STAGES = {
    # NPC offset, then monster, level, monster offset, spawn ID and offset, layer, loot ID and offset, weight.
    263: (7613, [(53, 5, 5259, 25, 15943, 4, 21, 1773, 2000), (93, 7, 7727, 35, 16819, 2, 31, 2637, 2000)]),
    220: (5517, [(203, 15, 11372, 71, 13116, 1, 67, 5757, 4000)]),
    217: (5378, [(214, 17, 12552, 83, 604, 1, 79, 6845, 200), (29, 20, 2832, 91, 1040, 3, 87, 7577, 2000)]),
}


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE'), 'set LRMM_QUEST_IMAGE to local ext partition image')
class QuestCollectionSources(unittest.TestCase):
    def setUp(self):
        self.image = Ext3Snapshot(Path(os.environ['LRMM_QUEST_IMAGE']))
        self.addCleanup(self.image.handle.close)

    def table(self, name):
        key = '/var/lib/mysql/S_Data/' + name + '.MYD'
        data = self.image.file(key)
        pin = SOURCES[key]['sha256'] if name == 's_monster' else PINS[name + '.MYD']
        self.assertEqual(sha256(data).hexdigest(), pin)
        return data

    def test_three_goddess_stages(self):
        data = self.image.file('/root/mm2/server/zs1/script/任务quest_220.lua')
        self.assertEqual(sha256(data).hexdigest(), SOURCE_SHA256)
        text = data.decode('gb18030')
        npcs, items = self.table('s_npc'), self.table('s_item')
        positions = {263: (202, 164), 220: (37, 61), 217: (134, 121)}
        for resource, (offset, drops) in STAGES.items():
            spec = PROFILES[resource]
            q, target, zone = spec['quest'], spec['item'], int(spec['map'])
            npc = row(npcs, offset, 10, resource)['fields']
            self.assertEqual(list(map(int, npc[2:6])), [52, zone, *positions[resource]])
            fragment = text.split(f'function NPC_QUEST_{resource}(', 1)[1].split('function NPC_QUEST_', 1)[0]
            for action, (body, choice, label) in MENUS[q].items():
                self.assertIn(f'"{body}", {choice}, "{label}"', fragment)
                self.assertEqual(choice, spec['choices'][action])
            for reply in REPLIES[q].values():
                self.assertIn(f'"{reply}"', fragment)
            active = re.sub(r'--[^\n]*', '', fragment)
            for literal in ('GetHeroLv(cnum,1) < 6', f'GetItemCount(cnum,{target},0) == 0',
                            f'StartQuest(cnum, {q})', f'EndQuest(cnum, {q})'):
                self.assertIn(literal, active)
            self.assertNotRegex(active, r'AddMoney|AddItemCount|AddHeroExp')
            self.assertIn('--AddMoney(cnum,1000)', fragment)
            if q == 104:
                self.assertIn('AddSwitchCount(cnum,3,1)', active)
            else:
                self.assertIn('GetSwitchCount(cnum,3) == 0', active)
            if q == 106:
                for literal in ('GetSwitchCount(cnum,4) == 0', 'GetSwitchCount(cnum, 1019) < 1',
                                'GetSwitchCount(cnum, 1020) < 1', 'GetSwitchCount(cnum, 5) < 1'):
                    self.assertIn(literal, active)
            self.assertEqual(row(items, {178: 23395, 179: 23515, 180: 23639}[target], 50, target)['fields'][6], '0')
            for drop in drops:
                self.verify_drop(zone, target, *drop)
        # The original fourth branch removes every copy and grants no free points.
        final = text.split('function NPC_QUEST_296(', 1)[1].split('function NPC_QUEST_', 1)[0]
        self.assertIn('--AddHeroFreePoint(cnum,15)', final)
        active = re.sub(r'--[^\n]*', '', final)
        for index in range(1, 4):
            self.assertIn(f'AddItemCount(cnum,id{index},-count{index})', active)
        self.assertNotRegex(active, r'AddHeroFreePoint|StartQuest|EndQuest')
        self.assertNotIn(296, PROFILES)

    def verify_drop(self, zone, target, monster, level, monster_at, mob, mob_at, layer, loot, loot_at, weight):
        species = row(self.table('s_monster'), monster_at, 31, monster)['fields']
        self.assertEqual(int(species[3]), level)
        spawn = row(self.table('s_mob'), mob_at, 61, mob)['fields']
        self.assertEqual([int(spawn[i]) for i in (1, 7, 14, 18)], [zone, layer, monster, loot])
        self.assertEqual(species[1], spawn[15])
        drop = row(self.table('s_mobitem'), loot_at, 33, loot)['fields']
        slot = drop[3:13].index(str(target))
        self.assertEqual((int(drop[13 + slot]), int(drop[23 + slot])), (weight, 1))

    def test_guild_follow_up_script_and_hides(self):
        data = self.image.file('/root/mm2/server/zs1/script/quest27_勇士工会任务.lua')
        self.assertEqual(sha256(data).hexdigest(), GUILD_SHA)
        func = Lua51Reader(data).prototype()['children'][0]
        def constant(pc):
            return func['constants'][func['code'][pc - 1] >> 14]
        self.assertEqual((constant(77), constant(78), constant(79)), (MENU_TEXT, 62, '想啊'))
        self.assertEqual((constant(84), constant(85), constant(86)), (DELIVERY_MENU, 72, '是的'))
        self.assertEqual([constant(pc) for pc in (283, 285, 286, 292, 305, 307, 320)],
                         ['GetItemCount', 4418, 0, '你没有带来10张拳击兔的皮', 'AddSwitchCount', 294, DELIVERY_TEXT])
        # CALL C=1 discards results. A7/42 alone cannot establish receipt of any asset.
        for pc in (299, 304, 309, 313, 317):
            self.assertEqual((func['code'][pc - 1] >> 14) & 511, 1)
        self.assertEqual([constant(pc) for pc in (266, 268, 271, 273, 277)],
                         ['AddSwitchCount', 293, 'StartQuest', 139, ACCEPT_TEXT])
        self.assertEqual([constant(pc) for pc in (295, 297, 298, 300, 302, 303, 310, 312, 314, 316)],
                         ['AddItemCount', 4418, -10, 'AddHench', 101, 1, 'AddHeroExp', 8000, 'EndQuest', 139])
        self.assertEqual(row(self.table('s_item'), 236638, 50, 4418)['fields'][6], '10')
        self.verify_drop(25, 4418, 101, 18, 7928, 85, 20932, 1, 81, 7037, 5000)
        rabbit = row(self.table('s_monster'), 7928, 31, 101)['fields']
        self.assertEqual([int(rabbit[n]) for n in (3, 20, 21, 29, 30)], [18, 2, 62, 0, 0])
        self.assertEqual(int(rabbit[3]) + (0 if int(rabbit[20]) & 16 else 25), 43)


class QuestCollectionClient(unittest.TestCase):
    @unittest.skipUnless(os.getenv('LRMM_CLIENT_ROOT'), 'set LRMM_CLIENT_ROOT to 1707 resources')
    def test_names_and_profiles(self):
        script = Path(os.environ['LRMM_CLIENT_ROOT']) / 'data/script'
        def rows(file):
            lines = crypt((script / file).read_bytes(), 123, TABLE[500]).decode('gb18030').splitlines()
            return {r[0]: r for r in (line.split('\t') for line in lines)}
        quests = rows('QuestLog.sct')
        for resource, spec in PROFILES.items():
            self.assertEqual(rows(f'N{resource:04d}.sct')[str(resource)][1], spec['name'])
            self.assertEqual(quests[str(spec['quest'])][2], f"女神的祝福第{spec['quest'] - 103}阶段")
        self.assertEqual(quests['139'][2], '勇士工会任务第2阶段')
        items = rows('item.sct')
        self.assertEqual([items[s][1] for s in ('178', '179', '180', '4418')],
                         ['祝福项链', '女神的腰带', '精灵的戒指', '莱皮恩的皮'])

    @unittest.skipUnless(os.getenv('LRMM_CLIENT_ROOT'), 'set LRMM_CLIENT_ROOT to 1707 resources')
    def test_ring_hunt_region_and_npc217_original_art(self):
        root = Path(os.environ['LRMM_CLIENT_ROOT'])
        zone = (root/'data/map/002.xmp').read_bytes()
        self.assertEqual(sha256(zone).hexdigest(), '96b76e1a6027e45b1d4fe30b6f4a42454fafe895a2fdf2e3e96f8ff2f9e08a3a')
        at = 21 + 5 * 256 * 256
        for size in (16, 34):
            at += 4 + size * struct.unpack_from('<I', zone, at)[0]
        regions = [struct.unpack_from('<5h', zone, at + 1 + 10*i) for i in range(zone[at])]
        self.assertIn((3, 172, 186, 195, 211), regions)
        self.assertIn((1, 83, 99, 89, 105), regions)
        self.assertEqual(zone[21 + 5 * (179 * 256 + 203)] & 7, 0)
        with tempfile.TemporaryDirectory() as out:
            actors = build_npc_assets(root, out, [217, 220])
            actor = actors['npc:217']
            self.assertEqual((actor['name'], actor['source'], actor['atlas']), ('洛维德', 'np024', 'npc/217.png'))
            self.assertEqual((Path(out)/'npc/217.png').read_bytes(), (Path(out)/'npc/220.png').read_bytes())
