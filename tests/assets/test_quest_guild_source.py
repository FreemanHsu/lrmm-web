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


def script(image):
    parent = 2
    for part in SCRIPT.split('/'):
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
