import _paths
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from account_lease import exclusive_gateway
import settings


class GatewayLeases(unittest.TestCase):
    def test_conflicts_and_independent_release(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            def hold(user, folder):
                return exclusive_gateway(user, root / folder, directory=root / 'locks')
            with hold(b'Alice', 'a'):
                with self.assertRaisesRegex(RuntimeError, 'already in use'):
                    with hold(b'alice', 'other'):
                        self.fail()
                with self.assertRaisesRegex(RuntimeError, 'already in use'):
                    with hold(b'Bob', 'a'):
                        self.fail()
                with hold(b'Bob', 'b'):
                    pass
                with self.assertRaises(RuntimeError):
                    with hold(b'Alice', 'b'):
                        self.fail()
            with hold(b'Alice', 'a'):
                self.assertTrue(all('alice' not in p.name for p in (root/'locks').iterdir()))

    def test_changed_config_cannot_change_the_live_identity(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / 'config'
            def configure(name):
                path.write_text(json.dumps(dict(version=1.707, account=name,
                                                password='test', character='fixture')))
            with patch.object(settings, 'CONFIG', path), patch.object(settings, 'RUNTIME', root), \
                 patch('account_lease.exclusive_gateway', side_effect=lambda u, r:
                       exclusive_gateway(u, r, directory=root / 'locks')):
                configure('first')
                with settings.gateway_lease():
                    self.assertEqual(settings.account()[1], b'first')
                    configure('second')
                    with self.assertRaisesRegex(ValueError, 'Account changed'):
                        settings.account()
                self.assertEqual(settings.account()[1], b'second')
