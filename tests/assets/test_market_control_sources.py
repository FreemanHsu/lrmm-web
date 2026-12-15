"""P53 and N1562 are independent auction leads. Never access a public market."""
from hashlib import sha256
import os
from pathlib import Path
import struct
import sys
import unittest

import _paths
import test_party_dialog_sources as dialog
from research_inventory import virtual_read
from research_basic_shop import static_member
from research_quest_entry import IMAGE, TABLE, RawExt, crypt, digest, member, row
from shop_session import shop_capabilities

sys.path.insert(0,str(_paths.ROOT/'tests/unit'))
from test_shop_travel_ring import Shop


@unittest.skipUnless(os.getenv('LRMM_CLIENT_ROOT') and dialog.CLIENT_ASM.is_file(),
                     'Requires original client and S0 disassembly')
class MarketControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        dialog.PartyDialog.setUpClass()
        cls.data = Path(os.environ['LRMM_CLIENT_ROOT'])/'data'
        cls.lines = dialog.PartyDialog.lines
        cls.client = dialog.PartyDialog.client

    def number(self, addr):
        return int.from_bytes(virtual_read(self.client,addr,4),'little')

    def test_market_rectangles_and_stall_control(self):
        labels = ('CLOSE AUCTION_TABITEM AUCTION_TABCORE MYINVENTORY_TABITEM MYINVENTORY_TABCORE '
                  'AUCTIONLIST MYINVENTORYLIST AUCTION_SCRUP AUCTION_SCRBAR AUCTION_SCRDOWN '
                  'MYINVENTORY_SCRUP MYINVENTORY_SCRBAR MYINVENTORY_SCRDOWN AUCTIONGP MYINVENTORYGP OK')
        for name,pin in (
            ('1024','c89cde79af5059c5b219501c5f9d19e1ceb03d83939527a25753a85458419765'),
            ('800','edd52191090df9e27a5dbb7f640b2c18d68783a515eb2301cdbe74c10fcdccad'),
            ('game','1c3a62ac22b85b35f9669b2d2fbc056fae26e48a881c4e872d217b417642b7ca')):
            ace = (self.data/'interface'/f'{name}.ace').read_bytes()
            self.assertEqual(sha256(ace).hexdigest(),pin)
            self.assertEqual(ace[661738:661804].split(b'\0')[0],b'ID_MAIN_AUCTION')
            self.assertEqual(struct.unpack_from('<I',ace,661738+706),(29,))
            for start,group,keys in ((671626,'AUCTION',labels),(397594,'SALESHOP','CONFIRM CANCEL')):
                for i,key in enumerate(keys.split()):
                    p = start+i*706
                    self.assertEqual(ace[p:p+64].split(b'\0')[0].decode(),f'ID_RECT_{group}_{key}')
        self.assertEqual(self.lines[0x48a5c1], 'lea eax, [ebx - 8]')
        self.assertEqual(self.lines[0x48a5cf], 'movzx eax, byte ptr [eax + 0x492054]')
        self.assertEqual(self.lines[0x48a5d6], 'jmp dword ptr [eax*4 + 0x491c74]')
        def branch(index):
            case = virtual_read(self.client,0x492054+index-8,1)[0]
            return case,self.number(0x491c74+case*4)
        self.assertEqual([branch(i) for i in range(0x3b7,0x3c7)],[(247,0x491c3d)]*16)
        self.assertEqual(branch(0x233),(126,0x48f390))
        self.assertEqual(branch(0x234),(124,0x48f34b))
        self.assertEqual(self.lines[0x48f39c],'push 0x22b')
        self.assertEqual(self.lines[0x48f357],'push 0x22c')

    def test_stall_cart_limits_and_space_messages(self):
        raw = (self.data/'script/gamemessage.sct').read_bytes()
        self.assertEqual(digest(raw),'e27e2475cdca1528ced6627eada01fdd8e0ab2dffbba1e0f3d0a952a5114392f')
        lines = crypt(raw,123,TABLE[500]).decode('gb18030').splitlines()
        self.assertIn('188\t宠物栏空间不足，无法购买宠物',lines)
        self.assertIn('189\t物品栏空间不足，无法购买物品',lines)
        # This is a client-side prefix scan, not a server limit on listings.
        for pc,op in {
            0x48f3c6:'mov eax, 0x986f51', 0x48f3d0:'cmp byte ptr [eax - 1], 1',
            0x48f3d4:'jne 0x48f3ed', 0x48f3d6:'cmp byte ptr [eax], 2',
            0x48f3db:'inc bl', 0x48f3df:'inc cl', 0x48f3e1:'add eax, 0xbc',
            0x48f3e6:'cmp eax, 0x9876a9', 0x48f3eb:'jl 0x48f3d0',
            0x48f3ef:'add dl, cl', 0x48f400:'je 0x491c3d',
            0x48f40d:'mov eax, 0x891cdc', 0x48f412:'cmp byte ptr [eax], 0',
            0x48f41f:'add eax, 0x18', 0x48f422:'cmp eax, 0x89245c',
            0x48f429:'mov eax, 0x8973dc', 0x48f430:'cmp byte ptr [eax], 0',
            0x48f437:'add eax, 0x1f8', 0x48f43c:'cmp eax, 0x899b3c',
            0x48f443:'cmp cl, bl', 0x48f445:'jae 0x48f45b',
            0x48f451:'push 0xbc', 0x48f456:'jmp 0x48df96',
            0x48f479:'cmp di, 1', 0x48f47d:'jbe 0x48f4c1',
            0x48f48b:'cmp cx, si', 0x48f48e:'jne 0x48f4b3',
            0x48f4a7:'add ebx, ebp', 0x48f4a9:'cmp ebx, ecx',
            0x48f4ab:'jg 0x48f4b1', 0x48f4ad:'inc byte ptr [esp + 0x15]',
            0x48f4d6:'cmp byte ptr [esp + 0x15], dl', 0x48f4da:'jae 0x48f4f0',
            0x48f4e6:'push 0xbd', 0x48f4eb:'jmp 0x48df96',
            0x48df96:'push 1', 0x48df98:'call 0x42f190', 0x48dfab:'jmp 0x491c3d',
        }.items():
            self.assertEqual(self.lines[pc],op,hex(pc))
        for start,end,stride,size in ((0x986f51,0x9876a9,0xbc,10),
                                      (0x891cdc,0x89245c,0x18,80),
                                      (0x8973dc,0x899b3c,0x1f8,20)):
            self.assertEqual(end-start,stride*size)

    def test_matching_numeric_constant_is_an_effect_lookup(self):
        # The direct literal matches the OK rectangle but goes to resource family 9.
        self.assertEqual([k for k,v in self.lines.items() if v=='push 0x3c6'],[0x433096])
        for pc,op in {
            0x433094:'push 9', 0x43309b:'push esi', 0x4330a1:'call 0x45ade0',
            0x45ae1d:'mov esi, dword ptr [esp + 0x340]', 0x45ae87:'mov eax, dword ptr [esp + 0x344]',
            0x45ae97:'jmp dword ptr [eax*4 + 0x45b72c]', 0x45aef8:'push esi',
            0x45aef9:'push 0x51d2f0', 0x45aefe:'jmp 0x45b12c', 0x45b134:'call 0x4f7304',
        }.items():
            self.assertEqual(self.lines[pc],op,hex(pc))
        self.assertEqual(self.number(0x45b72c+4*9),0x45aef8)
        self.assertEqual(virtual_read(self.client,0x51d2f0,11),b'ef%03d.ina\0')

    @unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE')==str(IMAGE), 'Requires S0-B')
    def test_header_without_menu_and_server_neighbors(self):
        raw = (self.data/'script/N1562.sct').read_bytes()
        self.assertEqual(digest(raw),'5c4e51f31df25ba2f633741744e8246bfd6aa79e9cda58792691b2aa970c9bc4')
        self.assertEqual(crypt(raw,123,TABLE[500]).decode('gb18030').splitlines(),
                         ['1562\t赌博/拍卖\t077\t0\t0\t51\t0'])
        fs = RawExt(IMAGE)
        try:
            npc = member(fs,'s_npc.MYD')
            sale = static_member(fs,'s_npc_sale.MYD')
        finally:
            fs.f.close()
        self.assertEqual(digest(sale),'21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc')
        names = set()
        for i,cell in enumerate(((142,53),(130,53),(123,61),(123,73))):
            fields = row(npc,51149+48*i,10,1560+i)['fields']
            self.assertEqual(list(map(int,fields[2:])),[4,230,*cell,0,0,0,0])
            names.add(fields[1])
        self.assertEqual(len(names),1)
        sellers = {n for mark,n,kind,item,ratio in struct.iter_unpack('<BHBIH',sale) if mark==255}
        self.assertIn(90,sellers)
        self.assertNotIn(1562,sellers)


class MarketIsolation(unittest.IsolatedAsyncioTestCase):
    async def test_candidate_cannot_open_an_ordinary_catalog(self):
        self.assertNotIn('1562',shop_capabilities())
        for resource,expected in ((1562,1562),(1562,90),(90,1562)):
            with self.subTest(resource=resource,expected=expected):
                h = Shop()
                self.addCleanup(h.cleanup)
                h.world['entities']['5:7']['resource'] = resource
                with self.assertRaises(ValueError):
                    await h.open(expected_resource=expected)
                self.assertFalse(h.client.sent)
