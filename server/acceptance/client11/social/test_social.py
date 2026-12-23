"""No network or browser required. Verify the scenario's fail-closed checks."""
import unittest

from server.acceptance.client11.social.main import dialog_allowed, validate_roles


class Checks(unittest.TestCase):
    def test_dialog_scope(self):
        names = ['甲乙', '丁丙', '行者']
        name = '远行ABC'
        for prompt in (
            '确认拉黑「甲乙」？这会同时删除双方的好友关系和申请。',
            '确认将「行者」移出公会？',
            '确认退出「远行ABC」？',
            '确认把「远行ABC」的会长转让给「丁丙」？',
        ):
            self.assertTrue(dialog_allowed(prompt, name, names))
        for prompt in (
            '确认将「丁丙」移出公会？',
            '确认退出「其他公会」？',
            '确认把「远行ABC」的会长转让给「行者」？',
            '确认解散公会',
        ):
            self.assertFalse(dialog_allowed(prompt, name, names))

    def test_roles(self):
        expected = {'1':'member', '2':'leader', '3':'member'}
        rows = [dict(id=i, role=r) for i, r in expected.items()]
        validate_roles(dict(id='abc', members=rows), 'abc', expected)
        for members in (rows[:-1], rows+[rows[1]], [rows[0], rows[0], rows[2]],
                        rows[:2]+[dict(id='3', role='deputy')]):
            with self.assertRaises(AssertionError):
                validate_roles(dict(id='abc', members=members), 'abc', expected)
        with self.assertRaises(AssertionError):
            validate_roles(dict(id='old', members=rows), 'abc', expected)

    def test_bad_expectation(self):
        expected = {'1':'leader', '2':'leader'}
        rows = [dict(id=i, role=r) for i, r in expected.items()]
        with self.assertRaises(AssertionError):
            validate_roles(dict(id='abc', members=rows), 'abc', expected)


if __name__ == '__main__':
    unittest.main()
