"""Static relationship between slot 1 and a monster's ordinary 7C attack."""
import os
import unittest

from original_program import IMAGE, code


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == str(IMAGE), 'Requires pinned S0-B image')
class EvasionHitSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.z = code('zs1')

    def expect(self, sites):
        for pc, instruction in sites.items():
            self.assertEqual(self.z[pc].split(' #')[0].split(' <')[0], instruction, hex(pc))

    def test_owner_effect_slot_is_the_same_byte(self):
        # Kind 3 writes an active byte at the owner's effect base plus slot*16.
        self.expect({
            0x807acc9:'cmpb $0x3, %dl', 0x807accc:'movzbl 0x1c(%ebp), %esi',
            0x807acd7:'je 0x807adc0', 0x807ae02:'movl %esi, %ecx',
            0x807ae04:'addl 0x91005dc, %edx', 0x807ae0a:'movzbl %cl, %ecx',
            0x807ae0d:'movl %ecx, %eax', 0x807ae0f:'shll $0x4, %eax',
            0x807ae18:'leal 0x189c8(%eax,%edx), %esi', 0x807ae22:'jmp 0x807ad26',
            0x807ad90:'movl %eax, 0x4(%esi)', 0x807ad9a:'movb $0x1, (%esi)',
            0x807ad9d:'movb %al, 0x1(%esi)', 0x807adab:'movb %al, 0xd(%esi)',
            0x80c2683:'movl $0x1, 0x4(%esp)', 0x80c268f:'addl 0x91005dc, %eax',
            0x80c2695:'addl $0x6c, %eax', 0x80c2698:'movl %eax, (%esp)',
            0x809b4f3:'movl 0xc(%ebp), %eax', 0x809b4f6:'shll $0x4, %eax',
            0x809b4f9:'addl 0x8(%ebp), %eax', 0x809b4fd:'movzbl 0x1895c(%eax), %eax',
        })
        self.assertIn('XHERO::IsEffect(int)', self.z[0x80c269b])
        self.assertEqual(0x6c + 0x1895c + 16, 0x189c8 + 16)

    def test_effect_and_normal_miss_converge_before_damage(self):
        self.assertIn('IsHit(', self.z[0x80c267e])
        self.assertIn('GetDamage(', self.z[0x80c26f4])
        self.assertIn('XHERO::Damage(', self.z[0x80c28ee])
        self.expect({
            0x80c23d7:'cmpb $0x3, -0x8d(%ebp)', 0x80c23de:'je 0x80c2620',
            0x8090b9a:'cmpl %eax, %edx', 0x8090b9c:'setg %al',
            0x80c268b:'movl %eax, %ebx', 0x80c26a0:'testb %al, %al', 0x80c26a2:'je 0x80c26bf',
            0x80c26a6:'xorl %ecx, %ecx', 0x80c26a8:'xorl %edx, %edx',
            0x80c26aa:'xorl %eax, %eax', 0x80c26ac:'movl $0x3, %edi', 0x80c26ba:'jmp 0x80c2405',
            0x80c26bf:'cmpb $0x1, %bl', 0x80c26c2:'je 0x80c26e0',
            0x80c26c4:'movzbl %bl, %eax', 0x80c26c7:'xorl %ecx, %ecx',
            0x80c26cb:'xorl %edx, %edx', 0x80c26cd:'movl $0x3, %edi', 0x80c26db:'jmp 0x80c2405',
            0x80c28fd:'movl $0x1, %eax', 0x80c2902:'jmp 0x80c2405',
        })

    def test_packet_has_no_separate_evasion_reason(self):
        self.assertIn('MakeCreatureMRAttackPacket(', self.z[0x80c2440])
        self.expect({
            0x80c2405:'movl %ecx, 0x20(%esp)', 0x80c2409:'movl %edx, 0x1c(%esp)',
            0x80c240d:'movl $0x0, 0x18(%esp)', 0x80c2415:'movl %eax, 0x14(%esp)',
            0x80c241f:'movl %edi, 0xc(%esp)', 0x80c242d:'movl $0x4, 0x4(%esp)',
            0x80ce4b6:'movzbl 0x20(%ebp), %esi', 0x80ce4bd:'movzbl 0x1c(%ebp), %edi',
            0x80ce4de:'leal (,%esi,4), %eax', 0x80ce4e5:'orl %edi, %eax',
            0x80ce4e7:'movb %al, -0x11(%ebp)', 0x80ce4ee:'movw %ax, -0xe(%ebp)',
            0x80ce4f6:'movw %ax, -0x10(%ebp)', 0x80ce508:'movl $0x7c, 0x4(%esp)',
            0x80ce518:'leal -0x15(%ebp), %eax', 0x80ce522:'movl $0x9, 0x8(%esp)',
        })
        self.assertIn('AddStruct', self.z[0x80ce52d])
