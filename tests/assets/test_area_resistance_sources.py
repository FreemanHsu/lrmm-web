"""Pinned originals only. Per-target resistance is separate from cast cancellation."""
import hashlib
import os
from pathlib import Path
import unittest

from original_program import IMAGE, code
from research_inventory import HASHES, virtual_read


@unittest.skipUnless(os.getenv('LRMM_CLIENT_ROOT'), 'Supply original LRMM_CLIENT_ROOT')
class AreaResistanceClient(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exe = (Path(os.environ['LRMM_CLIENT_ROOT']) / 'MixMaster.exe').read_bytes()
        if hashlib.sha256(cls.exe).hexdigest() != HASHES['client']:
            raise ValueError('Unknown client build')

    def number(self, address, width=4):
        return int.from_bytes(virtual_read(self.exe, address, width), 'little')

    def expect(self, address, pattern):
        data = bytes.fromhex(pattern)
        self.assertEqual(virtual_read(self.exe, address, len(data)), data, hex(address))

    def test_separate_stun_and_fire_dispatch(self):
        for skill, index, start, ground in ((11, 6, 0x41ae0a, 211), (13, 8, 0x41ae7e, 232)):
            self.assertEqual(self.number(0x41b028 + skill - 2, 1), index)
            self.assertEqual(self.number(0x41affc + 4*index), start)
            immediate = 0x41ae45 if skill == 11 else 0x41aea4
            self.assertEqual(self.number(immediate), 0x9876a8 + 0x278*ground)
        # Stun compares the row to 14 and selects script +2. Fire uses EBP
        # directly. Both compare kind and ID before adding the center layer.
        self.expect(0x41ae0a, '807c245c0e 6a016a006a015657 8d8b987b9800 7402 8bcd e8eaca0100')
        self.assertEqual(self.number(0x41ae19), 0x9876a8 + 2*0x278)
        self.expect(0x41ae26, '8a542440 3a542454 0f85c2000000 668b442444 663b442458 0f85b2000000')
        self.expect(0x41ae7e, '6a016a006a015657 8bcd e883ca0100 8a442440 3a442454 755f 668b4c2444 663b4c2458 7553')

    def test_common_overlay_precedes_success_only_branch(self):
        self.expect(0x41aef6, '8a5c2448 80fb0e 7512 6a026a006a015657 b950589800 e8ffc90100')
        self.expect(0x41af11, '8b17 6a03 8bcf ff5228 80fb01 7573')


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == str(IMAGE), 'Requires pinned S0-B image')
class AreaResistanceZone(unittest.TestCase):
    def test_original_area_packet_broadcast_includes_caster(self):
        zone = code('zs1')
        # Nonzero range class bypasses the single-target 99/9A builders.
        self.assertIn('MakeCreatureUseAreaSkillPacket(', zone[0x807c92f])
        self.assertIn('X_ZONE::SendPacketToCompanySubZone(', zone[0x807c97c])
        for address, instruction in {
            0x807c765: 'cmpb $0x0, -0x11a3(%ebp)', 0x807c76c: 'jne 0x807c8d5',
            0x80cff15: 'movl $0x95, 0x4(%esp)',
            0x807c961: 'movl $0xffffffff, 0x10(%esp)',
        }.items():
            self.assertEqual(zone[address].split(' <')[0].split(' #')[0], instruction, hex(address))

    def test_row_result_inside_area_evaluation(self):
        zone = code('zs1')
        for address, name in ((0x80e00ab,'XHERO::UseSkill'), (0x80b3a78,'CSkillDriver::CallSkill'),
                              (0x807c5b6,'ApplyDamageToMutipleCreatures'), (0x807b4bc,'BreakSkillBlock'),
                              (0x807b5ad,'ApplySkillEffectiveTime'), (0x807c92f,'MakeCreatureUseAreaSkillPacket')):
            self.assertIn(name+'(', zone[address])
        for address, instruction in {
            0x807b4c1:'testb %al, %al', 0x807b4c3:'je 0x807b664',
            0x807b5b8:'movb $0x1, -0xd(%ebp)', 0x807b667:'movb $0xe, -0xd(%ebp)',
            0x807b66b:'movw $0x0, -0x46(%ebp)', 0x807b675:'jne 0x807b5c6',
            0x807b5ee:'movzbl -0xd(%ebp), %eax', 0x807b609:'jmp 0x807b409',
        }.items():
            self.assertEqual(zone[address].split(' <')[0], instruction, hex(address))
