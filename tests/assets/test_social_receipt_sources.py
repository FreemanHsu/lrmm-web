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

    def test_party_invite_and_answer_have_no_direct_deadline_branch(self):
        # Bound to these two routines, including the rare exit paths. Neither
        # function forwards an invite to GMS or creates a timer via a helper.
        for start, end, branches, queues in [
                (0x80de850,0x80dea45,[0x80de8bf,0x80de8c7,0x80de8f1,0x80de905,0x80de90e],
                 ['ZC','ZC']),
                (0x80de430,0x80de843,[0x80de485,0x80de4a3,0x80de4c4,0x80de573],
                 ['GMS','ZC','GMS'])]:
            body = {p:op for p,op in self.zone.items() if start<=p<end}
            self.assertEqual([p for p,op in body.items() if op.startswith('j') and
                              not op.startswith('jmp')], branches)
            self.assertEqual([s.split('AddTo_')[1].split('_')[0] for s in body.values()
                              if s.startswith('call') and 'AddTo_' in s], queues)
            for pc, op in body.items():
                if op.startswith('call'):
                    self.assertRegex(op, r'<(XPACKET::|strcpy@plt|_Unwind_Resume@plt|AddTo_(GMS|ZC)_SendQ)',hex(pc))
                if op.startswith('mov'):
                    dest = op.split(', ')[-1].split(' #')[0]
                    self.assertRegex(dest, r'^(%\w+|(?:-?0x[0-9a-f]+)?\(%e(?:sp|bp)\))$', hex(pc))
        for pc, field in [(0x80de8ba,'0x24('),(0x80de8c1,'$0x5dc'),(0x80de8eb,'0x9100424'),
                          (0x80de902,'0x4('),(0x80de907,'$0x5dc'),(0x80de47f,'0x9100424'),
                          (0x80de49f,'0x4('),(0x80de4c2,'testb'),(0x80de56c,'$0x5dc')]:
            self.assertIn(field,self.zone[pc])

    def test_only_positive_answer_routes_to_party_create_or_add(self):
        # The 0x13 modes here are inter-service messages, not new client actions.
        z, g = self.zone, code('gms')
        for pc, value in [(0x80de58d,19),(0x80de5a3,4),(0x80de630,40),
                          (0x80de75f,19),(0x80de775,0),(0x80de7ee,40),(0x80de808,40)]:
            self.assertTrue(z[pc].startswith(f'movl ${value:#x},'), hex(pc))
        self.assertIn('jmpl *0x80c30f8',g[0x808df35])
        modes = struct.unpack_from('<18I',verified_bytes('gms'),0x80c30f8-0x8048000)
        self.assertEqual((modes[0],modes[4]), (0x808df3c,0x808e04f))
        fields = [g[pc].split('::Extract')[1].split('(')[0] for pc in sorted(g)
                  if 0x808de30<=pc<=0x808df35 and 'XPACKET::Extract' in g[pc]]
        self.assertEqual(fields,['Byte','Word','DWord','Byte','Word'])
        for pc,name in [(0x808dfa0,'CreateParty'),(0x808e06f,'AddPartyMember')]:
            self.assertIn('CParty::'+name+'(',g[pc])
        for size,pc in [(0x80727da,0x80727e2),(0x80727f8,0x8072800),(0x8073411,0x8073423)]:
            self.assertEqual(g[size],'movl $0x28, 0x8(%esp)')
            self.assertIn('XPACKET::ExtractStruct(',g[pc])
        for pc in (0x80728f8,0x8072932,0x80737fc):
            self.assertIn('CParty::SendToPartyMemberList(',g[pc])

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
