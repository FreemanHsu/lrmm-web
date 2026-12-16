"""Offline source anchors for the 5F recipient. No game or server execution."""
import os
import subprocess
import unittest

from original_program import IMAGE, code, verified_bytes


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == str(IMAGE), 'requires the S0-B image')
class PartyRewardSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zone = code('zs1')

    def instructions(self, expected):
        for address, text in expected.items():
            with self.subTest(address=hex(address)):
                self.assertEqual(self.zone[address], text)

    def test_damage_list_updated_before_remaining_hp_comparison(self):
        self.instructions({
            0x80c6c25: 'movzwl 0x1c(%ebp), %esi',
            0x80c6c42: 'movzwl %si, %eax',
            0x80c6c4c: 'movl $0x1, 0x14(%esp)',
            0x80c6c54: 'movl %eax, 0x10(%esp)',
            0x80c6c6b: 'calll 0x80c3300 <XMOB::AddDamageList(XMOB_DAMAGE_KEY, unsigned short, bool)>',
            0x80c6c70: 'movzwl 0x76(%ebx), %eax',
            0x80c6c74: 'cmpw %ax, %si',
        })

    def test_update_and_insert_write_time_separately_from_damage(self):
        symbols = subprocess.check_output(['/usr/bin/objdump', '-t', '-C', '-'],
                                          input=verified_bytes('zs1')).decode('ascii', 'replace')
        self.assertRegex(symbols, r'(?m)^091005f4\s+g\s+O\s+\.bss\s+00000004\s+ZS_Time$')
        self.instructions({
            0x808a73d: 'movl %eax, 0x91005f4',
            0x80c3310: 'movzwl 0x18(%ebp), %esi',
            0x80c333c: 'movl 0x91005f4, %edx',
            0x80c3342: 'movl %edx, -0x1c(%ebp)',
            0x80c3345: 'movzbw 0x1c(%ebp), %dx',
            0x80c334a: 'movw %dx, -0x18(%ebp)',
            0x80c33a8: 'addl %esi, 0x10(%ecx)',
            0x80c33b2: 'movl -0x1c(%ebp), %eax',
            0x80c33b5: 'movl %eax, 0x14(%ecx)',
            0x80c33b8: 'movzwl -0x18(%ebp), %eax',
            0x80c33be: 'movl -0x1c(%ebp), %edx',
            0x80c33c1: 'addl %eax, 0xc(%ecx)',
            0x80c33c7: 'movl %edx, 0x18(%ecx)',
            0x80c3421: 'movl %eax, 0x10(%esi)',
            0x80c3424: 'movl -0x1c(%ebp), %eax',
            0x80c3427: 'movl %eax, 0x14(%esi)',
            0x80c342a: 'movl %eax, 0x18(%esi)',
        })

    def test_nonzero_count_strict_unsigned_time_and_independent_damage_maximum(self):
        self.instructions({
            0x80c6800: 'movw $0x0, -0x232(%ebp)',
            0x80c6825: 'movl $0x0, -0x228(%ebp)',
            0x80c6846: 'movl 0xc(%eax), %ecx',
            0x80c6849: 'testl %ecx, %ecx',
            0x80c684b: 'je 0x80c68c1 <XMOB::ProcDeath()+0x121>',
            0x80c6870: 'movl 0x18(%eax), %edx',
            0x80c6873: 'cmpl -0x228(%ebp), %edx',
            0x80c6879: 'jbe 0x80c688c <XMOB::ProcDeath()+0xec>',
            0x80c687b: 'movzwl 0x6(%eax), %esi',
            0x80c687f: 'movl %edx, -0x228(%ebp)',
            0x80c6885: 'movw %si, -0x232(%ebp)',
            0x80c68a5: 'movl 0x10(%eax), %edx',
            0x80c68a8: 'cmpl -0x224(%ebp), %edx',
            0x80c68ae: 'jbe 0x80c68c1 <XMOB::ProcDeath()+0x121>',
            0x80c68ba: 'movw %ax, -0x230(%ebp)',
        })

    def test_drop_sound_goes_to_time_candidate_when_nonzero(self):
        self.instructions({
            0x80c6ad8: 'cmpw $0x0, -0x232(%ebp)',
            0x80c6ae2: 'je 0x80c6b43 <XMOB::ProcDeath()+0x3a3>',
            0x80c6af0: 'movl $0x5f, 0x4(%esp)',
            **{pc: 'calll 0x80cc7d0 <XPACKET::AddByte(unsigned char)>'
               for pc in (0x80c6aff, 0x80c6b14, 0x80c6b27)},
            0x80c6b2c: 'movzwl -0x232(%ebp), %eax',
            0x80c6b3b: 'movl %eax, (%esp)',
            0x80c6b3e: 'calll 0x80e47c0 <AddTo_ZC_SendQ(unsigned short, XPACKET*)>',
        })
