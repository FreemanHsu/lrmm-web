"""Read-only S0-B checks for the recipient and scope of social notifications."""
import os
import re
import struct
import unittest

from original_program import IMAGE, code, verified_bytes


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == str(IMAGE), 'Requires pinned S0-B image')
class SocialReceiptSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zone = code('zs1')

    def fields(self, start, stop):
        return [m[1] for pc, ins in self.zone.items() if start <= pc < stop and
                (m := re.search(r'XPACKET::((?:Add|Extract)\w+)\(', ins))]

    def test_party_subcommands_are_distinct(self):
        z = self.zone
        self.assertIn('cmpb $0xf', z[0x80deac6])
        self.assertIn('jmpl *0x812eb00', z[0x80dead6])
        entries = struct.unpack_from('<16I', verified_bytes('zs1'), 0x812eb00 - 0x8048000)
        cases = {1: (0x80deadd, 'PartyJoinCheck'), 2: (0x80deaeb, 'LeaveParty'),
                 4: (0x80deaf9, 'AddPartyMember'), 6: (0x80deb07, 'ChangeMaster'),
                 8: (0x80deb15, 'UpdatePosition'), 10: (0x80deb23, 'Chatting'),
                 15: (0x80deb35, 'ForceLeaveParty')}
        for mode, entry in enumerate(entries):
            if mode not in cases:
                self.assertEqual(entry, 0x80deaab)
                continue
            pc, name = cases[mode]
            self.assertEqual(entry, pc)
            self.assertIn('Party_' + name + '(', z[pc+7])

    def test_invite_and_answer_field_boundaries(self):
        # Only the subcommand and owner's private identity precede these bodies.
        self.assertEqual(self.fields(0x80dea50, 0x80deac6), ['ExtractByte', 'ExtractDWord'])
        self.assertEqual(self.fields(0x80de850, 0x80de919), ['ExtractWord', 'ExtractWord', 'ExtractDWord'])
        self.assertEqual(self.fields(0x80de985, 0x80dea23),
                         ['AddByte', 'AddByte', 'AddWord', 'AddDWord', 'AddString'])
        self.assertEqual(self.fields(0x80de430, 0x80de4c4), ['ExtractByte', 'ExtractWord', 'ExtractDWord'])
        self.assertIn('0x4(%ecx,%edx)', self.zone[0x80de49f])
        self.assertIn('0x80de657', self.zone[0x80de4c4])
        self.assertIn('0x5dc', self.zone[0x80de56c])
        for send in (0x80de64d, 0x80de825):
            self.assertIn('AddTo_GMS_SendQ', self.zone[send])

    def test_rejection_and_already_grouped_go_to_inviter(self):
        z = self.zone
        self.assertIn('ExtractWord', z[0x80de464])
        self.assertEqual(z[0x80de469], 'movw %ax, -0x106e(%ebp)')
        self.assertEqual(z[0x80de478], 'movzwl -0x106e(%ebp), %ebx')
        self.assertEqual(z[0x80de868], 'movzwl 0x8(%ebp), %edi')
        for origin, subcommand, value, dest, reg, result in [
                (0x80de66b, 0x80de681, 0x80de697, 0x80de6b1, '%ebx', 0),
                (0x80de924, 0x80de93a, 0x80de950, 0x80de96a, '%edi', 1)]:
            self.assertEqual(self.fields(origin, dest), ['AddByte'] * 3)
            for pc, byte in [(origin, 201), (subcommand, 11), (value, result)]:
                self.assertEqual(z[pc], f'movl ${byte:#x}, 0x4(%esp)')
            self.assertEqual(z[dest], f'movl {reg}, (%esp)')
            self.assertIn('AddTo_ZC_SendQ', z[dest+3])

    def test_trade_balance_and_notices_are_separately_queued(self):
        z = self.zone
        # Either positive GP offer enters the two balance updates. Both zero skip them.
        self.assertIn('jne 0x80bad81', z[0x80bad71])
        self.assertIn('je 0x80baf3b', z[0x80bad7b])
        for start, send in [(0x80badf9, 0x80bae35), (0x80baebd, 0x80baef9)]:
            self.assertIn('$0xbe', z[start])
            self.assertEqual(self.fields(start, send), ['AddByte', 'AddDWord'])
            self.assertIn('AddTo_ZC_SendQ', z[send])
        for start, mode, send in [(0x80baff1, 0x80bb005, 0x80bb042),
                                  (0x80bb053, 0x80bb067, 0x80bb0a4)]:
            self.assertIn('$0xaa', z[start])
            self.assertIn('$0x9,', z[mode])
            self.assertEqual(self.fields(start, send), ['AddByte', 'AddByte', 'AddWord'])
            self.assertIn('AddTo_ZC_SendQ', z[send])
