"""Read-only evidence for the original assistant menus. No rename requests."""
import hashlib
import os
from pathlib import Path
import unittest

import _paths
from original_program import IMAGE, code
from protocol import crypt, TABLE
from pet_revive_session import POLICY


MENUS = {
    16: ('057', '188286fd7d8d33474513f5ebb04b2c50aa48fe176c8ff50cea2329d443178914'),
    17: ('057', 'a3118879511c898cc9805bd878e4111d60b79703b2903cde875d2de6e254b93e'),
    19: ('060', 'e56f26b3b264b6bcc1023115361e01504654553a696c33286a467d705c7cb942'),
    21: ('067', '2c9627658fca6909f0cdda4ec3c2dda777472b19794b9adc18b7a66b056e162f'),
    28: ('057', 'fde02623c2873603aaf4d7ef114ccdf7e1b8c8e643b7dbefd05eeecd3c5a3e6b'),
}


class AssistantMenus(unittest.TestCase):
    @unittest.skipUnless(os.getenv('LRMM_CLIENT_ROOT'), 'requires local client scripts')
    def test_current_five_menus(self):
        root = Path(os.environ['LRMM_CLIENT_ROOT'])/'data/script'
        self.assertEqual(set(POLICY), set(MENUS))
        for resource, (town, digest) in MENUS.items():
            with self.subTest(resource=resource):
                raw = (root/f'N{resource:04d}.sct').read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(), digest)
                lines = crypt(raw, 123, TABLE[500]).decode('gb18030').splitlines()
                fields = lines[0].split('\t')
                self.assertEqual(fields[:2], [str(resource), POLICY[resource]['name']])
                self.assertEqual(POLICY[resource]['map'], town)
                self.assertEqual(fields[5:], ['4', str(len(lines)-2)])
                rename = '宠物更名' if resource == 17 else '宠物名变更'
                self.assertEqual(lines[-1].rstrip('\t').split('@'),
                                 ['恢复宠物', '合成', '确认合成技巧', rename, '销售宠物'])


@unittest.skipUnless(os.getenv('LRMM_QUEST_IMAGE') == str(IMAGE), 'requires the S0-B image')
class AssistantNameRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.zone = code('zs1')

    def test_pocket_slot_and_name_byte_count(self):
        for pc, rule, branch in ((0x80e1b04, 'cmpb $0x13, -0x201e(%ebp)', 0x80e1b0b),
                                 (0x80e1b3b, 'cmpl $0xc, %ecx', 0x80e1b3e),
                                 (0x80e1b40, 'cmpl $0x1, %ecx', 0x80e1b43)):
            self.assertEqual(self.zone[pc], rule)
            self.assertTrue(self.zone[branch].startswith(
                ('jbe' if pc == 0x80e1b40 else 'ja')+' 0x80e1b81 '))
        self.assertEqual(self.zone[0x80e1b39], 'subl %ebx, %ecx')
        self.assertIn('XNPC::ChangeHenchName', self.zone[0x80e1b77])

    def test_taxed_price_balance_and_occupancy_are_separate_conditions(self):
        self.assertEqual(self.zone[0x80c94b7], 'movl $0x4, 0x4(%esp)')
        self.assertIn('XNPC::SendCheckValidNpc', self.zone[0x80c94c2])
        self.assertEqual(self.zone[0x80c94e8], 'cmpb $0x0, 0x1214(%esi,%ebx)')
        self.assertTrue(self.zone[0x80c94f0].startswith('jne 0x80c9500 '))
        self.assertTrue(self.zone[0x80c9500].startswith('movl $0x1f4, 0x4(%esp)'))
        self.assertIn('X_ZONE::GetCurTaxPrice', self.zone[0x80c9511])
        self.assertEqual(self.zone[0x80c9519], 'cmpl %ecx, %eax')
        self.assertTrue(self.zone[0x80c951b].startswith('ja 0x80c94f2 '))
        self.assertEqual(self.zone[0x80c951d], 'subl %eax, %ecx')
        self.assertIn('XHERO::SetAsyncGold', self.zone[0x80c9526])
        self.assertIn('X_ZONE::AddGuildTax', self.zone[0x80c95ce])
