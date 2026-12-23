"""11C02 stop gate. Read-only lease totals and two completed viewer metrics windows.

Window.Online is live; Pending is the maximum from the last completed two-second
window. Never infer a quiet window from an absent server log line.
"""
from http.client import HTTPConnection
from http.cookies import SimpleCookie
import json
import os
from pathlib import Path
import re
import subprocess
import time

from . import lab
from .extension.evidence import STANDARD, revision


def assert_idle(db):
    if not __debug__:
        raise SystemExit('drain requires assertions')
    row, = db.query("""SELECT json_build_object('leases',count(*),
        'unreleased',count(*) FILTER (WHERE expires_at IS NOT NULL),
        'epochs',coalesce(sum(epoch),0)) FROM public.login_leases""")
    assert set(row)=={'leases','unreleased','epochs'}
    assert all(type(v) is int and v>=0 for v in row.values())
    assert row['unreleased']==0, 'unreleased lease, including expired lease'
    return row


def _identity(site):
    assert lab.OPS=='http://127.0.0.1:18975/ops/'
    assert site.root.parent==lab.LAB and site.profile==site.root/'var/s1/candidate'
    assert not os.path.lexists(site.profile/'network.json')
    assert site.proof['package']==lab.PINS[site.root.name]
    assert site.proof['binary']==lab.binary_for(site.proof['package'])
    state = site.check()
    assert state['manifest']==lab.CONTENT and state['schema']==15 and state['active']==0
    assert state['rules_digest']==revision(state['rules_version'],lab.CONTENT)['digest']
    lines = subprocess.check_output(['/usr/sbin/lsof','-nP','-a','-p',str(site.pids[0]),
                                     '-iTCP','-sTCP:LISTEN','-Fn'],text=True,timeout=10,
                                    env=lab.restricted_env()).splitlines()
    assert sorted(s[1:] for s in lines if s.startswith('n'))==['127.0.0.1:18975','[::1]:18974']
    return state


class _Viewer:
    def __init__(self):
        self.cookie = None

    def post(self, action, body=None):
        assert action in ('login','read','logout')
        assert (action=='login')==(self.cookie is None)==(body is not None)
        headers = {'Origin':'http://127.0.0.1:18975','Content-Type':'application/json','X-LRMM-Admin':'1'}
        if self.cookie:
            headers['Cookie'] = self.cookie
        # Pin IP, port and path. No proxy, redirect, browser storage or player cookie.
        conn = HTTPConnection('127.0.0.1',18975,timeout=5)
        try:
            conn.request('POST','/ops/'+action,json.dumps(body or {}).encode(),headers)
            response = conn.getresponse()
            assert response.status==200 and response.headers.get_content_type()=='application/json'
            if action=='login':
                jar = SimpleCookie(response.getheader('Set-Cookie',''))
                sid = jar['lrmm_ops_18975']
                assert sid['httponly'] and sid['path']=='/ops/' and sid['samesite'].lower()=='strict'
                assert re.fullmatch('[a-zA-Z0-9_-]{16,128}',sid.value)
                self.cookie = sid.key+'='+sid.value
            return json.loads(response.read())
        finally:
            conn.close()


def _windows(read, version, start):
    deadline = time.monotonic()+15
    boundary = None
    accepted = []
    latest = 0
    while time.monotonic()<deadline:
        row = read('read')
        assert row['role']==row['name']=='viewer' and row['test_world'] is False
        assert row['build']['id']==lab.CONTENT and row['current']==dict(version=version,values=STANDARD)
        metrics = row['metrics']
        sample = {k:metrics[k] for k in ('end_ms','pending_max','online','truncated','overflow')}
        assert all(type(v) is int and v>=0 for v in sample.values())
        assert sample['online']==row['online']==0
        end = sample['end_ms']
        assert latest<=end<=time.time_ns()//1_000_000
        latest = end
        if end>start:
            if boundary is None:
                # May contain the final logout or a previous checkpoint. Credit nothing in it.
                boundary = end
            elif end!=boundary:
                assert 1500<=end-boundary<=2500, 'missing or irregular metrics window'
                assert not any(sample[k] for k in ('pending_max','truncated','overflow'))
                accepted.append(dict(sample,start_ms=boundary))
                boundary = end
                if len(accepted)==2:
                    return accepted
        time.sleep(.35)
    raise TimeoutError('missing two completed idle metrics windows')


def verify(site, folder):
    if not __debug__ or Path.cwd()!=lab.ROOT or not isinstance(site,lab.Installation):
        raise SystemExit('expected pinned live client-11 installation with assertions')
    folder = lab.owned(folder,directory=True,private=True)
    assert lab.LAB in folder.parents or lab.ROOT/'var/client11' in folder.parents
    target = folder/'drain.json'
    assert not os.path.lexists(target)
    before = _identity(site)
    leases = assert_idle(site)
    start = time.time_ns()//1_000_000
    path = lab.owned(site.profile/'initial-access.json',private=True)
    viewer, = (entry for entry in json.loads(path.read_bytes()) if entry['name']==entry['role']=='viewer')
    client = _Viewer()
    try:
        login = client.post('login',dict(name='viewer',password=viewer['password']))
        assert login==dict(name='viewer',role='viewer')
        windows = _windows(client.post,before['rules_version'],start)
    finally:
        if client.cookie:
            assert client.post('logout')=={'ok':True}
            client.cookie = None
    assert _identity(site)==before and assert_idle(site)==leases
    result = dict(role='viewer',started_ms=start,windows=windows,leases=leases,
                  package=site.proof['package'],system_id=site.system_id,
                  rules_digest=before['rules_digest'],rules_version=before['rules_version'])
    lab.save(target,result)
    lab.owned(target,private=True)
    return result
