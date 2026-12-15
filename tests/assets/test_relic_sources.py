"""Read-only S0-B inventory paths used by the three relic calls at NPC 296."""
import os
import unittest

from original_program import IMAGE, code


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == str(IMAGE), 'Requires pinned S0-B image')
class RelicSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zone = code('zs1')

    def expect(self, rows):
        for pc, op in rows.items():
            self.assertEqual(self.zone[pc].split(' #')[0].split(' <')[0], op, hex(pc))

    def test_category_zero_sums_all_active_copies(self):
        self.assertIn('Q_GetItemCount(', self.zone[0x8078460])
        self.expect({
            0x8078460:'calll 0x80a5790', 0x80a579f:'testb %al, %al', 0x80a57a1:'jne 0x80a57e9',
            0x80a57a3:'xorl %esi, %esi', 0x80a57a5:'xorl %edx, %edx', 0x80a57a7:'jmp 0x80a57bb',
            0x80a57b0:'addl $0x28, %edx', 0x80a57b3:'cmpl $0xc80, %edx', 0x80a57b9:'je 0x80a57e3',
            0x80a57bb:'cmpb $0x0, 0x18abc(%edx,%ecx)', 0x80a57c3:'je 0x80a57b0',
            0x80a57c5:'cmpl 0x18ac0(%edx,%ecx), %ebx', 0x80a57cc:'jne 0x80a57b0',
            0x80a57ce:'movzwl 0x18ad0(%edx,%ecx), %eax', 0x80a57d6:'addl $0x28, %edx',
            0x80a57d9:'addl %eax, %esi', 0x80a57db:'cmpl $0xc80, %edx',
            0x80a57e1:'jne 0x80a57bb', 0x80a57e3:'movl %esi, %eax',
        })
        self.assertEqual(0xc80 // 0x28, 80)

    def test_negative_full_count_consumes_matching_slots_in_order(self):
        self.assertIn('SendRefreshPocketItem(', self.zone[0x80a66f7])
        self.expect({
            0x807800b:'movl $0x1, 0xc(%esp)', 0x8078041:'calll 0x80a6530',
            0x80a6623:'addl $0x28, %edx', 0x80a6626:'cmpl $0xc80, %edx',
            0x80a6631:'cmpb $0x0, 0x18abc(%edx,%edi)', 0x80a6639:'je 0x80a6623',
            0x80a663e:'cmpl 0x18ac0(%edx,%edi), %eax', 0x80a6645:'jne 0x80a6623',
            0x80a6647:'movzwl 0x18ad0(%edx,%edi), %eax', 0x80a664f:'addl %eax, %ecx',
            0x80a6657:'addl %ebx, %edx', 0x80a6659:'js 0x80a6914',
            0x80a665f:'movl %ebx, %edi', 0x80a6661:'negl %edi',
            0x80a6668:'movl $0x0, -0x80(%ebp)', 0x80a666f:'jg 0x80a668f',
            0x80a6676:'cmpl $0x4f, -0x80(%ebp)', 0x80a667a:'je 0x80a67b7',
            0x80a6680:'addl $0x1, -0x80(%ebp)', 0x80a6684:'addl $0x28, %esi',
            0x80a6687:'testl %edi, %edi', 0x80a6689:'jle 0x80a67b7',
            0x80a668f:'cmpb $0x0, 0x18abc(%esi)', 0x80a6696:'je 0x80a6676',
            0x80a669b:'cmpl %ebx, 0x18ac0(%esi)', 0x80a66a1:'jne 0x80a6676',
            0x80a66ad:'cmpl %eax, %edi', 0x80a66af:'jl 0x80a67be',
            0x80a66d3:'movb $0x0, 0x18abc(%esi)', 0x80a66da:'movw $0x0, 0x18ad0(%esi)',
            0x80a66e3:'subl %eax, %edi', 0x80a66f7:'calll 0x809f940',
            0x80a670b:'jne 0x80a6676', 0x80a67b2:'jmp 0x80a6676',
        })
