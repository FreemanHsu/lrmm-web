"""Static party answer UI checks on the inventoried original client only."""
import hashlib
import os
from pathlib import Path
import re
import struct
import unittest

import _paths
from research_inventory import CLIENT_ASM, HASHES, virtual_read


@unittest.skipUnless(os.getenv('LRMM_CLIENT_ROOT') and CLIENT_ASM.is_file(),
                     'Requires original client and the local S0 disassembly')
class PartyDialog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        client = (Path(os.environ['LRMM_CLIENT_ROOT'])/'MixMaster.exe').read_bytes()
        asm = CLIENT_ASM.read_bytes()
        for source, label in [(client,'client'),(asm,'client_asm')]:
            if hashlib.sha256(source).hexdigest()!=HASHES[label]:
                raise ValueError('Unrecognized source')
        cls.client = client
        cls.lines = {int(row[:8],16):row[9:].strip()
                     for row in asm.decode('ascii','replace').splitlines()
                     if re.match(r'^[0-9a-fA-F]{8} ', row)}

    def expect(self, sites):
        for pc, instruction in sites.items():
            self.assertEqual(self.lines[pc], instruction, hex(pc))

    def test_other_player_rectangles_and_dispatch(self):
        # Panel P23 in the three inventoried layouts. The press image and
        # disabled overlay have separate ids from the actual click rectangle.
        hashes = {
            '1024':'c89cde79af5059c5b219501c5f9d19e1ceb03d83939527a25753a85458419765',
            '800':'edd52191090df9e27a5dbb7f640b2c18d68783a515eb2301cdbe74c10fcdccad',
            'game':'1c3a62ac22b85b35f9669b2d2fbc056fae26e48a881c4e872d217b417642b7ca',
        }
        for layout,digest in hashes.items():
            data = (Path(os.environ['LRMM_CLIENT_ROOT'])/'data/interface'/f'{layout}.ace').read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),digest)
            for index,role in enumerate(('TRADE','FRIEND','WHISPER','PARTY','GUILD')):
                pos = 333332+706*index
                field = data[pos:pos+64].split(b'\0')[0]
                self.assertEqual(field.decode('ascii'),'ID_RECT_OTHERUSER_REQUEST'+role)
            self.assertEqual(struct.unpack_from('<4i',data,335450+568),(17,109,76,23))
            for pos,label in [(330508,'PUSH'),(331920,'DISABLE')]:
                self.assertEqual(data[pos:pos+64].split(b'\0')[0],
                                 ('ID_SUB_OTHERUSER_REQUESTPARTY_'+label).encode())
        self.expect({
            0x4337b8:'call 0x46b150', 0x46b176:'push 0x1d0',
            0x46b1fb:'call 0x4a2820', 0x46b206:'push 0x1d6',
            0x46b20b:'call 0x4409a0', 0x46b210:'mov byte ptr [eax + 0x119], 1',
            0x46b21d:'push 0x1d7', 0x46b227:'cmp byte ptr [0x89186b], 0xb',
            0x46b232:'setb cl', 0x46b235:'mov byte ptr [eax + 0x119], cl',
            0x48a5c1:'lea eax, [ebx - 8]', 0x48a5c4:'cmp eax, 0x491',
            0x48a5cf:'movzx eax, byte ptr [eax + 0x492054]',
            0x48a5d6:'jmp dword ptr [eax*4 + 0x491c74]',
            0x491c3d:'mov al, byte ptr [0x19ec18c]', 0x491c4d:'pop edi',
        })
        # Four siblings take distinct cases. The party rectangle reaches
        # common cleanup in this table only. No inference about other builds.
        for index,(branch,address) in enumerate(((100,0x48d53d),(101,0x48d5e9),
                  (102,0x48d4b9),(247,0x491c3d),(103,0x48d3f4))):
            code = virtual_read(self.client,0x492054+0x1d8+index-8,1)[0]
            self.assertEqual(code,branch)
            self.assertEqual(int.from_bytes(virtual_read(self.client,0x491c74+4*code,4),'little'),address)
            if branch!=247:
                self.expect({address+1:f'push {0x1d1+index:#x}',address+12:'push 0x1d0'})

    def test_pre_dispatch_callbacks_and_literal_party_headers(self):
        # Two handlers see the click first. Pin their direct switch ranges
        # rather than assuming the large table is the only handler.
        self.expect({
            0x48041d:'call 0x4afb10', 0x480426:'mov dword ptr [0x19f6d70], eax',
            0x48047e:'call 0x4ae420', 0x480487:'mov dword ptr [0x19f729c], eax',
            0x4afb15:'mov dword ptr [edx], 0x51e0c8', 0x4ae428:'mov dword ptr [esi], 0x51e050',
            0x48a588:'mov ecx, dword ptr [0x19f6d70]', 0x48a5a7:'call dword ptr [eax + 8]',
            0x48a5aa:'mov ecx, dword ptr [0x19f729c]', 0x48a5be:'call dword ptr [edx + 8]',
            0x4af7b5:'add eax, 0xfffffb63', 0x4af7ba:'cmp eax, 6', 0x4af7bf:'ja 0x4af916',
            0x4aec05:'add eax, 0xfffffb57', 0x4aec0a:'cmp eax, 4', 0x4aec0f:'ja 0x4aed54',
        })
        for table,target in [(0x51e0c8,0x4af7a0),(0x51e050,0x4aebf0)]:
            self.assertEqual(virtual_read(self.client,table+8,4),struct.pack('<I',target))
        rows = list(self.lines.items())
        modes = {}
        for i,(addr,ins) in enumerate(rows):
            if ins!='push 0xc9':
                continue
            call = next(j for j in range(i+1,i+8) if rows[j][1].startswith('call '))
            if rows[call][1]=='call 0x4515c0':
                modes[addr] = rows[call+1][1]
        self.assertEqual(modes,{0x40736a:'push 1',0x407404:'push 1',0x40ad26:'push 1',
                         0x40c4e4:'push 8',0x430ac9:'push 0xa',0x4891f1:'push 0xf',
                         0x490106:'push 6',0x4901d5:'push 2'})

    def test_shared_dialog_and_old_callback(self):
        # One target record is written before the dialog helper is entered.
        self.expect({
            0x40acd1:'mov word ptr [0x19f74b0], di',
            0x40aced:'mov dword ptr [0x19f74b4], ebx',
            0x40ad15:'jne 0x40adb8',
            0x40adb8:'mov ecx, dword ptr [0x19f32b0]',
            0x40adbe:'push 0x407320', 0x40adcb:'call 0x441250',
            0x44125e:'mov cl, byte ptr [eax + 0x119]',
            0x441266:'je 0x441287',
            0x441268:'mov eax, dword ptr [esi + 0x140]',
            0x441270:'je 0x441287',
            0x441272:'mov cl, byte ptr [esi + 0x144]',
            0x44127a:'je 0x441280', 0x44127c:'push 2',
            0x44127e:'jmp 0x441282', 0x441280:'push 1', 0x441282:'call eax',
            0x4412b3:'mov eax, dword ptr [esp + 0x18]',
            0x4412bf:'mov dword ptr [esi + 0x140], eax',
            0x4412c5:'setne al', 0x4412da:'mov byte ptr [esi + 0x144], al',
        })

    def test_answer_uses_current_target_not_a_closure(self):
        self.expect({
            0x44378c:'cmp edi, ecx', 0x44378e:'je 0x44379f',
            0x443790:'cmp edi, dword ptr [esi + 0x3c]',
            0x44379f:'mov eax, dword ptr [esi + 0x140]',
            0x4437ab:'cmp edi, ecx', 0x4437ad:'setne dl', 0x4437b0:'inc edx',
            0x4437b1:'push edx', 0x4437b2:'call eax',
            0x407354:'dec eax', 0x407355:'je 0x4073f8',
            0x40735b:'dec eax', 0x40735c:'jne 0x4074af',
            0x40739d:'push 0', 0x407441:'push 1',
            0x4a2920:'mov ax, word ptr [ecx + 0xb8]',
            0x4a2930:'mov eax, dword ptr [ecx + 0xbc]',
        })
        for header, first, second in [(0x40736a,0x4073a8,0x4073bb),
                                      (0x407404,0x40744f,0x407466)]:
            self.assertEqual(virtual_read(self.client,header,5),bytes.fromhex('68c9000000'))
            self.expect({first:'mov ecx, 0x19f73f8', first+5:'call 0x4a2920',
                         second:'mov ecx, 0x19f73f8', second+5:'call 0x4a2930'})
        self.assertEqual((0x19f73f8+0xb8,0x19f73f8+0xbc), (0x19f74b0,0x19f74b4))
