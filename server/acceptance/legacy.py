"""Run the original offline assertions with a larger local TCP listen queue.

The legacy page opens many parallel static asset requests. Python 3.14's
ThreadingHTTPServer defaults to only five queued connections on macOS.
"""
import http.server
from pathlib import Path
import runpy
import sys
import time


def main():
    root = Path(__file__).resolve().parents[2]
    old_size = http.server.ThreadingHTTPServer.request_queue_size
    old_args = sys.argv
    try:
        http.server.ThreadingHTTPServer.request_queue_size = max(old_size, 128)
        for test, prefix in [('selection', 't160'), ('creation_submit', 't183-creation-submit-browser')]:
            script = root / 'tests/browser' / f'test_character_{test}_browser.py'
            output = root / 'var' / f'{prefix}-remake-{time.time_ns()}'
            print(output.name, flush=True)
            sys.argv = [str(script), '--output', str(output)]
            runpy.run_path(str(script), run_name='__main__')
    finally:
        http.server.ThreadingHTTPServer.request_queue_size = old_size
        sys.argv = old_args


if __name__ == '__main__':
    main()
