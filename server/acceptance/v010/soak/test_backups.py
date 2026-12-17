import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import backups as b


def example():
    log = [dict(event='start',interval=b.INTERVAL,cycles=12,software=b.SOFTWARE,ts=100)]
    for n in range(13):
        t = 100+n*b.INTERVAL
        log.append(dict(event='initial' if n==0 else 'scheduled',cycle=n,ts=t+3,
                        at=(t+1)*1000,completed_at=(t+2)*1000,sha256='a'*64,
                        archive=f'b-20261214T110300Z-{n:016x}', size=1,
                        elapsed=t-100+3,delay=3))
    log.append(dict(event='rotation',ts=t+4,retain=[e['archive'] for e in log[:0:-1]],review=[]))
    log.append(dict(event='complete',ts=t+5))
    return log


class BackupChecks(unittest.TestCase):
    def test_sequence(self):
        log = example()
        end = log[-1]['ts']
        items,done,alerts = b.schedule(log,end,True)
        self.assertEqual((len(items),done,alerts),(13,True,[]))
        self.assertFalse(b.schedule(log[:2],110,False)[1])
        for broken in (log[:-1],log[:4]+log[5:],log+[log[-1]]):
            with self.assertRaises(ValueError):
                b.schedule(broken,end,True)
        log[-2]['retain'].pop()
        with self.assertRaisesRegex(ValueError,'retention'):
            b.schedule(log,end,True)

    def test_delayed_and_repeated(self):
        log = example()
        end = log[-1]['ts']
        with self.assertRaisesRegex(ValueError,'overdue'):
            b.schedule(log[:2],end,False)
        with self.assertRaisesRegex(ValueError,'daily copy overdue'):
            b.copies([],log[1:4],end,False)
        log[2]['archive'] = log[1]['archive']
        with self.assertRaisesRegex(ValueError,'duplicate'):
            b.schedule(log,end,True)

    def test_local_failure_alert_and_halt(self):
        # Replace every host/process interaction. Nothing touches a real deployment.
        c = b.cycle
        with tempfile.TemporaryDirectory() as path, contextlib.ExitStack() as s:
            root = Path(path).resolve()
            (root/'var/s7').mkdir(parents=True)
            for file in (root/'cluster.id',root/'var/s7/fixture.id'):
                file.write_text(str(root)+' 42')
            (root/'lrmm').write_text('mock')
            s.enter_context(patch.object(c,'ROOT',root))
            s.enter_context(patch.object(c,'PROFILE',root))
            s.enter_context(patch.object(c.Path,'cwd',return_value=root))
            s.enter_context(patch.object(c.subprocess,'check_output',return_value='Mac16,10'))
            s.enter_context(patch.object(c,'backup',side_effect=ValueError('invalid archive')))
            wait = s.enter_context(patch.object(c.time,'sleep'))
            buf = s.enter_context(contextlib.redirect_stdout(io.StringIO()))
            with self.assertRaisesRegex(ValueError,'invalid archive'):
                c.run(1)
            self.assertEqual([v.args[0] for v in wait.call_args_list],[60,60])
            records = [json.loads(line) for line in buf.getvalue().splitlines()]
            self.assertEqual([e['event'] for e in records],['start','alert','alert','alert'])
            self.assertEqual([e['attempt'] for e in records[1:]],[1,2,3])
            self.assertNotIn('invalid archive',buf.getvalue())
