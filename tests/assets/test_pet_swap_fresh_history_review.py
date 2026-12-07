"""T316 explicit historical Git asset check; requires complete archived Git history.

This is intentionally outside default unit discovery. It never uses a network,
runtime journal/config/credentials, shared generated cache, or game connection.
"""
import contextlib
import importlib.util
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('t316_history_target',
    ROOT / 'tests/browser/test_pet_pocket_swap_reentry_live.py')
p = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(p)
REAL_POPEN = subprocess.Popen


class FreshHistoryAssetReview(unittest.TestCase):
    def test_real_128_historical_git_blobs_at_original_commits(self):
        raws = {name: (ROOT / name).read_bytes() for name in p.BRIDGE_PINS}
        calls = []
        def exact_git_only(argv, *args, **kwargs):
            self.assertEqual(Path(kwargs['cwd']).resolve(), ROOT)
            self.assertFalse(args)
            self.assertFalse(kwargs.get('shell', False))
            allowed = (len(argv) == 5 and argv[:4] == ['git', 'ls-tree', '-r', '--name-only']
                       and argv[4] == p.FAILURE_COMMIT)
            allowed |= (len(argv) == 3 and argv[:2] == ['git', 'show']
                        and argv[2].split(':', 1)[0] in (p.FAILURE_COMMIT, p.BRIDGE_COMMIT))
            self.assertTrue(allowed, 'Only exact immutable history reads are authorized')
            calls.append(list(argv))
            return REAL_POPEN(argv, **kwargs)
        with contextlib.ExitStack() as stack:
            for name in ('socket.socket', 'socket.create_connection', 'urllib.request.urlopen',
                         'urllib.request.OpenerDirector.open'):
                stack.enter_context(patch(name, side_effect=AssertionError('real network forbidden')))
            stack.enter_context(patch.object(p.creation, 'read_regular',
                side_effect=AssertionError('runtime/cache reads forbidden')))
            stack.enter_context(patch('subprocess.Popen', side_effect=exact_git_only))
            result = p.historical_retry_sources(p.pinned_retry_bridge(raws))
        self.assertEqual(sum(map(len, result.values())), 128)
        self.assertEqual(len(calls), 129)
        self.assertEqual(set(result), set(p.BRIDGE_PINS))
        self.assertEqual(result[p.FAILURE], json.loads(raws[p.FAILURE])['tool_tracked_tree_sha256'])


if __name__ == '__main__':
    unittest.main()
