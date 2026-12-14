"""Static party answer UI checks on the inventoried original client only."""
import hashlib
import os
from pathlib import Path
import re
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
