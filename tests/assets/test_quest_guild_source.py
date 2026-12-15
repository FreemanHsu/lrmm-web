"""Optional offline validation with LRMM_QUEST_IMAGE and LRMM_CLIENT_ROOT.

Reads only the pinned NPC script and s_item table from the local ext image.
No Lua evaluation, running server, account data, SQL or game session.
"""
import _paths
import hashlib
import json
import os
from pathlib import Path
import struct
import unittest

from quest_action_profile import profile
from quest_guild import AWARD_TEXT, MENUS, SOURCE_SHA256, SUBMIT_MENU
from research_hp_item import RawExt, TABLE_HASHES, crypt, TABLE
from research_npc_dialog import Lua51Reader, LUA_OPS

SCRIPT = 'root/mm2/server/zs1/script/quest27_勇士工会任务.lua'


def script(image, path=SCRIPT):
    parent = 2
    for part in path.split('/'):
        block = image.content(parent)
        pos = 0
        while pos < len(block):
            inode, size, n, _ = struct.unpack_from('<IHBB', block, pos)
            if not 8 <= size <= len(block) - pos or n > size - 8:
                raise ValueError('Invalid directory')
            if inode and block[pos + 8:pos + 8 + n] == part.encode():
                parent = inode
                break
            pos += size
        else:
            raise FileNotFoundError(part)
    return image.content(parent)


class GuildQuestSources(unittest.TestCase):
    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE'), 'set LRMM_QUEST_IMAGE to local ext partition image')
    def test_original_script_and_certificate(self):
        image = RawExt(Path(os.environ['LRMM_QUEST_IMAGE']))
        self.addCleanup(image.f.close)
        raw = script(image)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), SOURCE_SHA256)
        reader = Lua51Reader(raw)
        root = reader.prototype()
        self.assertEqual(reader.pos, len(raw))
        self.assertEqual(root['constants'][root['code'][1] >> 14], 'NPC_QUEST_250')
        func = root['children'][root['code'][0] >> 14]
        code, constants = func['code'], func['constants']
        self.assertEqual((func['offset'], len(code)), (228, 493))

        def literal(pc, op='LOADK'):
            word = code[pc - 1]
            self.assertEqual(LUA_OPS[word & 63], op)
            if op in ('EQ', 'LT'):
                return constants[(word >> 14 & 511) - 256]
            return constants[word >> 14]

        self.assertEqual(profile(250)['reads'], tuple(MENUS))
        for pc, read in zip((47, 176, 186, 196, 206), MENUS, strict=True):
            self.assertEqual(tuple(map(literal, range(pc, pc + 3))), MENUS[read])
        self.assertEqual(tuple(map(literal, range(54, 57))), SUBMIT_MENU)
        self.assertEqual(profile(250)['choices'], {'accept': literal(212, 'EQ'), 'submit': literal(225, 'EQ')})
        self.assertEqual((literal(227, 'GETGLOBAL'), literal(230, 'LT')), ('GetHeroLv', 10))
        for pc, name, args in ((214, 'AddSwitchCount', [291, 1]), (219, 'StartQuest', [138]),
                               (237, 'AddItemCount', [4417, 1]), (242, 'AddSwitchCount', [292, 1]),
                               (247, 'AddHeroExp', [600]), (251, 'EndQuest', [138])):
            self.assertEqual(literal(pc, 'GETGLOBAL'), name)
            self.assertEqual([literal(pc + 2 + i) for i in range(len(args))], args)
            call = code[pc + 1 + len(args)]
            self.assertEqual((LUA_OPS[call & 63], call >> 23, call >> 14 & 511), ('CALL', len(args) + 2, 1))
        self.assertEqual((LUA_OPS[code[222] & 63], 224 + (code[222] >> 14) - 131071), ('JMP', 493))
        self.assertEqual((LUA_OPS[code[492] & 63], code[492] >> 23), ('RETURN', 1))
        self.assertEqual(literal(257) + '{' + literal(258, 'GETGLOBAL') + '}' + literal(259), AWARD_TEXT)

        items = image.static_table('s_item.MYD')
        self.assertEqual(hashlib.sha256(items).hexdigest(), TABLE_HASHES['s_item.MYD'])
        self.assertTrue(items.startswith(b'\x044417\x0e' + '勇士工会认证书'.encode('gb18030'), 236511))

    @unittest.skipUnless(os.getenv('LRMM_CLIENT_ROOT'), 'set LRMM_CLIENT_ROOT to 1707 resources')
    def test_names_and_historical_location(self):
        path = Path(os.environ['LRMM_CLIENT_ROOT']) / 'data/script'
        def rows(file):
            return crypt((path / file).read_bytes(), 123, TABLE[500]).decode('gb18030').splitlines()
        self.assertIn('138\t1\t勇士工会任务第1阶段', rows('QuestLog.sct'))
        self.assertIn('250\t贝乐 合成员\t24\t5\t0\t51\t0', rows('N0250.sct'))
        data = json.loads((_paths.ROOT / 'docs/evidence/t014-npc-configuration.json').read_text())
        self.assertIn([250, 52, 57, 70, 151], data['rows'])

    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE'), 'set LRMM_QUEST_IMAGE to local ext partition image')
    def test_late_stage_bytecode_and_static_placements(self):
        from quest_guild_late import MENUS, REPLIES, FRUIT, REFUSAL
        from research_basic_shop import static_member
        from research_ordinary_consumables import excerpt
        image = RawExt(Path(os.environ['LRMM_QUEST_IMAGE']))
        self.addCleanup(image.f.close)
        raw = script(image)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), SOURCE_SHA256)
        root = Lua51Reader(raw).prototype()
        self.assertEqual(root['constants'], [f'NPC_QUEST_{r}' for r in [250, 268, 311, 320]])
        funcs = dict(zip((250, 268, 311, 320), root['children'], strict=True))

        def literal(resource, pc, op='LOADK'):
            f = funcs[resource]
            word = f['code'][pc-1]
            self.assertEqual(LUA_OPS[word & 63], op)
            return f['constants'][(word >> 14 & 511) - 256 if op in ('LT', 'EQ') else word >> 14]

        for key, pc in zip((k for k in MENUS if k[1] in (140, 141, 142)), (107, 328, 114, 137, 398, 144, 161, 462, 7, 7, 17, 18, 40), strict=True):
            self.assertEqual(tuple(literal(key[0], pc+i) for i in range(3)), MENUS[key])
        for q, choice, pc in [(140, 92, 334), (140, 102, 351), (141, 122, 404), (141, 132, 421), (142, 152, 468)]:
            self.assertEqual(literal(250, pc, 'EQ'), choice)
        for pc, key in [(347, (140, 'accept')), (390, (140, 'submit')), (417, (141, 'accept')),
                        (454, (141, 'submit')), (486, (142, 'accept'))]:
            self.assertEqual(literal(250, pc), REPLIES[key])
        self.assertEqual(literal(250, 431), REFUSAL)
        self.assertEqual(literal(311, 63), REPLIES[142, 'submit'])
        for resource, pc, name, args in [
                (250, 336, 'AddSwitchCount', [295, 1]), (250, 341, 'StartQuest', [140]),
                (250, 353, 'GetItemCount', [4421, 0]), (250, 365, 'AddItemCount', [4421, -10]),
                (250, 370, 'AddItemCount', [876, 1]), (250, 380, 'AddHeroExp', [23000]),
                (250, 384, 'EndQuest', [140]), (250, 406, 'AddSwitchCount', [297, 1]),
                (250, 411, 'StartQuest', [141]), (250, 423, 'GetSwitchCount', [299]),
                (250, 434, 'AddItemCount', [875, 1]), (250, 444, 'AddHeroExp', [23000]),
                (250, 448, 'EndQuest', [141]), (250, 470, 'AddItemCount', [4422, 1]),
                (250, 475, 'AddSwitchCount', [300, 1]), (250, 480, 'StartQuest', [142]),
                (268, 25, 'AddSwitchCount', [299, 1]), (311, 5, 'GetSwitchCount', [300]),
                (311, 26, 'GetItemCount', [4422, 0]), (311, 48, 'AddItemCount', [4422, -1]),
                (311, 53, 'AddHeroExp', [23000]), (311, 57, 'EndQuest', [142]),
                (320, 15, 'SetRandom', [1, 1000]), (320, 24, 'AddItemCount', [4419, 1]),
                (320, 40, 'AddItemCount', [4420, 1]), (320, 50, 'AddItemCount', [4421, 1])]:
            self.assertEqual(literal(resource, pc, 'GETGLOBAL'), name)
            self.assertEqual([literal(resource, pc + 2 + i) for i in range(len(args))], args)
        self.assertEqual([literal(250, pc, 'LT') for pc in (98, 128, 152, 358)], [20, 25, 25, 10])
        self.assertEqual([literal(320, pc, 'LT') for pc in (22, 38)], [501, 901])
        self.assertEqual([literal(320, pc) for pc in (31, 47, 57)], list(FRUIT.values()))
        code = funcs[268]['code']
        self.assertEqual((LUA_OPS[code[29] & 63], 31 + (code[29] >> 14) - 131071), ('JMP', 35))
        self.assertEqual((LUA_OPS[code[34] & 63], code[34] >> 23), ('RETURN', 1))

        npcs = static_member(image, 's_npc.MYD')
        self.assertEqual(hashlib.sha256(npcs).hexdigest(),
                         '8920ce8cba7fc502ef6c9ee002de486d31c7ab656d84123e5bdb19e276fd1aed')
        for at, resource, kind, zone, x, y in [(6990, 250, 52, 57, 70, 151), (7858, 268, 52, 84, 119, 124),
                                                (9989, 311, 52, 59, 173, 192), (10390, 320, 51, 15, 86, 79)]:
            self.assertTrue(npcs.startswith(bytes([3])+str(resource).encode(), at))
            # NPC names in this image are not reliably GB18030. Skip exactly one length-prefixed field.
            fields, _ = excerpt(npcs, at + 5 + npcs[at+4], 4)
            self.assertEqual(list(map(int, fields)), [kind, zone, x, y])
        items = image.static_table('s_item.MYD')
        self.assertEqual(hashlib.sha256(items).hexdigest(), TABLE_HASHES['s_item.MYD'])
        for at, item, name, maximum in [(111731, 875, '精炼的命中石', 999), (111867, 876, '精炼的攻击石', 999),
                                       (236763, 4419, '未熟的香柚', 100), (236891, 4420, '熟透的香柚', 100),
                                       (237019, 4421, '熟的香柚', 100), (237143, 4422, '被封印的箱子', 10)]:
            fields, _ = excerpt(items, at, 50)
            self.assertEqual((fields[0], fields[1], fields[6]), (str(item), name, str(maximum)))

    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE'), 'set LRMM_QUEST_IMAGE to local ext partition image')
    def test_fruit_box_quest_and_separate_mismatched_end(self):
        from quest_guild_late import DELIVERY_SHA256, MENUS, REPLIES
        image = RawExt(Path(os.environ['LRMM_QUEST_IMAGE']))
        self.addCleanup(image.f.close)
        raw = script(image, 'root/mm2/server/zs1/script/quest29_克拉卡斯任务.lua')
        self.assertEqual(hashlib.sha256(raw).hexdigest(), DELIVERY_SHA256)
        root = Lua51Reader(raw).prototype()
        self.assertEqual(root['constants'][:3], ['NPC_QUEST_206', 'NPC_QUEST_205', 'NPC_QUEST_219'])
        def k(index, pc):
            f = root['children'][index]
            return f['constants'][f['code'][pc-1] >> 14]
        for idx, pc, key in ((0, 13, (206, 145, False, 1)), (0, 28, (206, 145, False, 2)), (1, 24, (205, 145, True, 1))):
            self.assertEqual(tuple(k(idx, pc+n) for n in range(3)), MENUS[key])
        self.assertEqual([k(0, pc) for pc in (36, 38, 39, 46, 48, 52)],
                         ['AddItemCount', 4423, 1, 'StartQuest', 145, REPLIES[145, 'accept']])
        self.assertEqual([k(1, pc) for pc in (54, 56, 57, 59, 61, 63, 65, 69)],
                         ['AddItemCount', 4423, -1, 'AddHeroExp', 8000, 'EndQuest', 145, REPLIES[145, 'submit']])
        self.assertEqual([k(2, pc) for pc in (74, 76, 112, 114)], ['StartQuest', 146, 'EndQuest', 145])
        # NPC 219 checks the medicinal fruit and requests the same XP as NPC 205.
        # The item name, not the quest title, identifies the disputed handoff.
        self.assertEqual(root['constants'][3], 'NPC_QUEST_304')
        for index, pc, api, args in (
                (2,86,'GetItemCount',[4426,0]), (2,98,'AddItemCount',[4426,-1]),
                (2,103,'AddHeroExp',[8000]), (2,112,'EndQuest',[145]),
                (3,24,'AddItemCount',[4424,1]), (3,40,'AddItemCount',[4425,1]),
                (3,50,'AddItemCount',[4426,1])):
            seq = root['children'][index]['code'][pc-1:pc+2+len(args)]
            self.assertEqual([LUA_OPS[x & 63] for x in seq],
                             ['GETGLOBAL','MOVE']+['LOADK']*len(args)+['CALL'])
            self.assertEqual(k(index,pc),api)
            self.assertEqual([k(index,pc+2+i) for i in range(len(args))],args)
            self.assertEqual(seq[-1] >> 23,2+len(args))
        from research_ordinary_consumables import excerpt
        items = image.static_table('s_item.MYD')
        self.assertEqual(hashlib.sha256(items).hexdigest(), TABLE_HASHES['s_item.MYD'])
        for offset,item,label in [(237271,'4423','水果箱子'), (237395,'4424','未熟的克拉卡斯果实'),
                                  (237527,'4425','熟透的克拉卡斯果实'), (237659,'4426','10年的克拉卡斯果实')]:
            self.assertEqual(excerpt(items,offset,2)[0],[item,label])
