"""S0-B. Distinguish coincident counter status from an attributable attack result."""
import os
import unittest

from original_program import IMAGE, code


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == str(IMAGE), 'Requires pinned S0-B image')
class CounterHitSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zone = code('zs1')

    def expect(self, rows):
        for pc, op in rows.items():
            self.assertEqual(self.zone[pc].split(' #')[0].split(' <')[0], op, hex(pc))

    def test_monster_sends_attack_before_testing_owner_counter(self):
        for pc, name in [(0x80c2440,'MakeCreatureMRAttackPacket'), (0x80c2487,'SendPacketToCompanySubZone'),
                         (0x80c260d,'XHERO::DoSkillCounter'), (0x80ad61a,'CallPESkill'),
                         (0x80ad68a,'XMOB::Damage')]:
            self.assertIn(name+'(',self.zone[pc])
        self.expect({
            0x80c248c:'cmpb $0x3, -0x8d(%ebp)', 0x80c2493:'je 0x80c25d8',
            0x80c25db:'movl $0x4, 0x8(%esp)', 0x80c25e3:'movl %eax, 0xc(%esp)',
            0x80c25ee:'addl %ebx, %eax', 0x80c25f3:'movl %eax, 0x4(%esp)',
            0x80ad59e:'cmpb $0x0, 0x1899c(%edi)', 0x80ad5a5:'jne 0x80ad5b0',
            0x80ad5a7:'cmpb $0x0, 0x1898c(%edi)', 0x80ad5ae:'jne 0x80ad5c0',
            0x80ad5bc:'retl', 0x80ad61f:'testw %ax, %ax', 0x80ad626:'je 0x80ad5b0',
            0x80ad63a:'cmpb $0x4, %bl', 0x80ad640:'jne 0x80ad5b0',
        })
        # XHERO::IsEffect uses 16-byte slots, see test_evasion_hit_sources.
        self.assertEqual([0x1895c + i*16 for i in (3,4)], [0x1898c,0x1899c])

    def test_private_hit_has_no_counter_discriminator(self):
        z = self.zone
        for pc in (0x80ad6cf,0x80ad9b9):
            self.assertIn('MakeAlarmMRAttackPacket(', z[pc])
        self.assertIn('AddTo_ZC_SendQ(', z[0x80ad6e9])
        self.assertIn('MakeCreatureMRAttackPacket(', z[0x80ad735])
        self.expect({
            # Counter and ordinary attack both permit hero -> monster, result 1,
            # same upper flag bits from the hero, damage in word 1 and zero in word 2.
            0x80ad68f:'movl $0x4, -0x20(%ebp)', 0x80ad696:'movl $0x0, 0x1c(%esp)',
            0x80ad69e:'movl %ebx, 0x18(%esp)', 0x80ad6a2:'movzbl 0x1aee5(%edi), %eax',
            0x80ad6a9:'movl $0x1, 0x10(%esp)', 0x80ad6b5:'movl $0x3, 0x4(%esp)',
            0x80ad6bd:'movl %eax, 0x14(%esp)', 0x80ad97b:'movl $0x0, 0x1c(%esp)',
            0x80ad983:'movl %esi, 0x18(%esp)', 0x80ad987:'movzbl 0x1aee5(%edi), %eax',
            0x80ad98e:'movl %ebx, 0x10(%esp)', 0x80ad992:'movl %eax, 0x14(%esp)',
            0x80ad9a6:'movl $0x3, 0x4(%esp)', 0x80ae77f:'movl $0x1, %ebx',
            0x80ae79f:'jmp 0x80ad97b', 0x80ce587:'leal (,%ebx,4), %eax',
            0x80ce58e:'orl %esi, %eax', 0x80ce590:'movb %al, -0x11(%ebp)',
            0x80ce59a:'movw %ax, -0x10(%ebp)', 0x80ce5a2:'movw %ax, -0xe(%ebp)',
            0x80ce5ab:'movl $0x7b, 0x4(%esp)', 0x80ce5be:'movl $0x7, 0x8(%esp)',
        })
