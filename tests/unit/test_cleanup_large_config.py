"""T363 offline config-size regression; shared close fixtures, no real IO."""
import _paths
import base64
import contextlib
import copy
import io
import json
import unittest
from unittest.mock import patch

import test_starter_reward_cross_zone_close as fixtures

p = fixtures.p
LIMIT = 4*1024*1024


class ConfigReply(io.BytesIO):
    status = 200

    def __init__(self, url, raw, reads):
        super().__init__(raw)
        self.url, self.reads = url, reads

    def geturl(self):
        return self.url

    def read(self, size=-1):
        self.reads.append(size)
        if size < 0:
            raise AssertionError('Unbounded config read')
        return super().read(size)


class LargeConfigOpener(fixtures.Opener):
    """Reuse known close/auth/uncertain-delivery behavior; vary config bytes only."""

    def __init__(self, raw=None):
        super().__init__()
        state = copy.deepcopy(self.state)
        state['world']['map_collision'] = {
            'flags_b64': base64.b64encode(bytes(256*256)).decode('ascii')}
        self.raw = raw if raw is not None else json.dumps(dict(state, token=self.token)).encode()
        self.reads = []

    def open(self, request, timeout):
        if isinstance(request, str):
            # Preserve the original fixture's URL and post-config state checks.
            with super().open(request, timeout):
                pass
            return ConfigReply(request, self.raw, self.reads)
        return super().open(request, timeout)


def sized_config(size):
    raw = json.dumps({'token': fixtures.Opener.token, 'padding': ''}).encode()
    assert len(raw) <= size
    # Valid JSON at the exact byte limit, not an implementation-specific mock.
    return raw[:-2] + b'x'*(size-len(raw)) + raw[-2:]


class LargeConfigTests(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        for name in ('socket.socket', 'socket.create_connection', 'subprocess.Popen',
                     'urllib.request.urlopen', 'urllib.request.build_opener'):
            stack.enter_context(patch(name, side_effect=AssertionError('Real IO forbidden')))
        stack.enter_context(patch.object(p.creation, 'read_regular',
                                        side_effect=AssertionError('Runtime read forbidden')))

    def cleanup(self, opener, budget=None, records=None):
        budget = budget if budget is not None else p.reentry.Once()
        records = records if records is not None else []
        return p.cleanup_owned(opener, lambda: opener.state, 2, 3, 2, budget, records.append)

    def test_full_state_config_above_64k_authenticates_exactly_one_logout(self):
        opener = LargeConfigOpener()
        self.assertGreater(len(opener.raw), 65536)
        records = []
        budget = p.reentry.Once()
        result = self.cleanup(opener, budget, records)
        self.assertEqual(result, fixtures.closed()['transport']['last_close'])
        self.assertEqual(opener.reads, [LIMIT+1])
        self.assertEqual(len(opener.posts), 1)
        request = opener.posts[0]
        self.assertEqual(request.full_url, p.ORIGIN+'/api/logout')
        self.assertEqual(request.method, 'POST')
        self.assertEqual(json.loads(request.data), {})
        self.assertEqual(request.get_header('X-bridge-token'), opener.token)
        self.assertEqual(records, ['/api/logout'])
        self.assertNotIn(opener.token, json.dumps({'result': result, 'records': records}))
        self.cleanup(opener, budget, records)
        self.assertEqual(len(opener.posts), 1)
        self.assertEqual(len(opener.gets), 1)

    def test_exact_limit_accepted_overflow_probe_rejects_without_post(self):
        for size in (LIMIT-1, LIMIT, LIMIT+1, LIMIT+100):
            with self.subTest(size=size):
                opener = LargeConfigOpener(sized_config(size))
                budget = p.reentry.Once()
                records = []
                if size <= LIMIT:
                    self.cleanup(opener, budget, records)
                    self.assertEqual(len(opener.posts), 1)
                else:
                    with self.assertRaises(AssertionError):
                        self.cleanup(opener, budget, records)
                    self.assertEqual(opener.posts, [])
                    self.assertEqual(budget.used, set())
                    self.assertEqual(records, [])
                self.assertEqual(opener.reads, [LIMIT+1])

    def test_truncated_json_never_consumes_close_budget(self):
        opener = LargeConfigOpener(sized_config(LIMIT)[:-1])
        budget = p.reentry.Once()
        with self.assertRaises(ValueError):
            self.cleanup(opener, budget)
        self.assertEqual(opener.posts, [])
        self.assertEqual(budget.used, set())

    def test_large_config_does_not_bypass_post_auth_owner_recheck(self):
        states = [fixtures.online(public=4), dict(fixtures.online(), retry=1),
                  fixtures.online(zones=1),
                  dict(fixtures.online(), world={'player': {'name': 'other'}})]
        for state in states:
            with self.subTest(state=state):
                opener = LargeConfigOpener(sized_config(LIMIT))
                opener.after_config = state
                with self.assertRaises(AssertionError):
                    self.cleanup(opener)
                self.assertEqual(opener.posts, [])
        opener = LargeConfigOpener()
        opener.after_config = fixtures.closed()
        self.cleanup(opener)
        self.assertEqual(opener.posts, [])

    def test_large_config_uncertain_delivery_still_never_resends(self):
        opener = LargeConfigOpener()
        opener.fail_post = True
        budget = p.reentry.Once()
        with self.assertRaises(OSError):
            self.cleanup(opener, budget)
        opener.state = fixtures.online()
        with self.assertRaises(AssertionError):
            self.cleanup(opener, budget)
        self.assertEqual(len(opener.posts), 1)
        self.assertEqual(budget.used, {'close'})


if __name__ == '__main__':
    unittest.main()
