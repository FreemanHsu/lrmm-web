"""Review-only T1033 auth patch. No product writes, browser or network actions.
patch_source(text) returns patched text; --self-test/--diff/--check are offline.
"""
import argparse
from copy import deepcopy
import difflib
import hashlib
from pathlib import Path

SOURCE_SHA = '9208e628ab27ffb8675924e51e1af6af08d46e012f1bc596d8fdd6447c61e08d'
SOURCE = Path('/Users/jun/Repos/lrmm-web/var/t1033_subset_live.py')


def require(ok, message):
    if not ok:
        raise AssertionError(message)


AUTH_HELPERS = r'''
AUTH_CANCEL = '/api/characters/cancel'


def auth_journal_rows(path, offset, initial, current):
    # Read only this run's bounded tail; never emit raw journal dictionaries.
    size = path.stat().st_size
    require(0 <= offset <= size and size-offset <= 2*1024*1024, 'Authentication journal truncated or bound exceeded')
    with path.open('rb') as stream:
        stream.seek(offset); data = stream.read(size-offset)
    rows = []
    allowed = {'id','type','epoch','bridge_ms','phase','retry','reason','attempt',
               'stage','shape','result','direction','role','opcode','bytes'}
    passive = {'starter_reward','storage_session','shop_session','pet_revive_service','pet_synthesis_service'}
    for line in data[:data.rfind(b'\n')+1].splitlines():
        raw = json.loads(line)
        if not initial['last_event_id'] < raw['id'] <= current['last_event_id']:
            continue
        require(raw['bridge_ms'] <= current['bridge_ms'], 'Journal row exceeds frozen authentication snapshot')
        kind = raw.get('type')
        require(kind in passive | {'phase','protocol','login_status','character_selection'}, 'Non-authentication journal event; no adoption')
        row = {key: raw[key] for key in allowed if key in raw}
        if kind == 'character_selection':
            selection = raw.get('selection')
            row['selection'] = None if selection is None else {
                key: selection.get(key) for key in ('epoch','selection_id','status')}
        rows.append(row)
    require(rows and rows[-1]['id'] == current['last_event_id']
            and all(a['id'] < b['id'] for a,b in zip(rows, rows[1:])), 'Current authentication journal boundary missing')
    return rows


def auth_boundary(initial, current, requests, rows, *, cleanup=False, known=()):
    """One initial auth or one explicit manager0 retry; timeout is cancel-only.

    A cancel-only extra timeout needs a previously accepted local boundary to
    retain proof of every earlier full close. No unknown world/epoch is adopted.
    """
    from collections import Counter
    require(len(requests) == 1 and requests[0]['path'] == '/api/login'
            and requests[0]['body'] == {'select_character': True}
            and requests[0].get('http_status') == 200, 'One owned login and no selection/business dispatch required')
    first, retry = initial['epoch']+1, initial['retry']
    last = current['epoch']; count = last-first+1
    require(type(last) is int and 1 <= count <= (3 if cleanup else 2)
            and current['retry'] == retry+count-1, 'Authentication epoch/retry chain exceeds bound')
    require(current['mode'] == 'standalone' and current['phase'] == 'selecting' and current['connected']
            and not current['ready'] and current['world'] is None and current['pending'] is None
            and current['latest'] == [], 'Cleanup/adoption is limited to a world-free selecting session')
    transport = current['transport']; selection = current['character_selection']
    require(transport['manager_login_result'] == 1 and transport['zone_connections'] == 0
            and transport['zone_port'] is None and transport['handoffs'] == []
            and selection['epoch'] == last and selection['status'] == 'waiting'
            and type(selection['selection_id']) is int and selection['selection_id'] > 0, 'Exact authenticated no-zone selection required')
    require(rows and rows[-1]['id'] == current['last_event_id']
            and all(first <= row['epoch'] <= last for row in rows), 'Old or unrelated epoch in current journal tail')
    rejects = timeouts = 0
    safe = [row for row in rows if row['type'] in ('phase','protocol','login_status','character_selection')]
    for epoch in range(first, last+1):
        part = [row for row in safe if row['epoch'] == epoch]
        phases = [row for row in part if row['type'] == 'phase']
        statuses = [row for row in part if row['type'] == 'login_status']
        require(len(statuses) == 1 and statuses[0]['stage'] == 'manager_auth'
                and statuses[0]['shape'] == 'valid' and type(statuses[0]['result']) is int
                and statuses[0]['result'] in (0,1), 'One original valid manager0/1 result required')
        result = statuses[0]['result']; base_retry = retry+epoch-first
        expected = [('login',base_retry), ('characters',base_retry)]
        if result == 1:
            expected.append(('selecting',base_retry))
        if epoch < last:
            expected.append(('reconnecting',base_retry+1))
            reason = 'LoginRejected' if result == 0 else 'TimeoutError'
            require(phases and phases[-1].get('reason') == reason
                    and phases[-1].get('attempt') == epoch-first+1, 'Original bounded authentication failure reason missing')
            if result == 0:
                rejects += 1
            else:
                timeouts += 1
                require(cleanup, 'Authentication timeout cannot authorize another character selection')
            close = dict(epoch=epoch, complete=True, roles=['login','manager'])
            close_sources = [transport['last_close']] + [proof['context']['last_close'] for proof in known]
            require(close in close_sources, 'Every earlier pure-auth attempt needs an observed complete close')
        else:
            require(result == 1, 'Current manager authentication not successful')
        require([(row['phase'],row['retry']) for row in phases] == expected, 'Unexpected authentication phase chain')
        protocol = [row for row in part if row['type'] == 'protocol']
        counts = Counter((row['role'],row['direction'],row['opcode']) for row in protocol)
        required = {('login','send',10):1, ('login','receive',11):1,
                    ('login','send',21):1, ('login','receive',22):1,
                    ('login','send',27):1, ('login','receive',28):1,
                    ('manager','send',0):1, ('manager','receive',0):1}
        if result == 1:
            required.update({('manager','send',2):1, ('manager','receive',2):1})
        optional = {('manager','receive',7), ('manager','receive',9)}
        require(all(counts[key] == value for key,value in required.items())
                and all(key in required or key in optional and value == 1 for key,value in counts.items()),
                'Only original login/manager authentication protocol allowed; no zone/business')
        auth_receive = next(row for row in protocol if (row['role'],row['direction'],row['opcode']) == ('manager','receive',0))
        require(auth_receive['bytes'] == 2 and auth_receive['id'] < statuses[0]['id']
                and phases[0]['id'] < protocol[0]['id'] and phases[1]['id'] < auth_receive['id'], 'Original manager result ordering differs')
        if result == 1:
            request_list = next(row for row in protocol if (row['role'],row['direction'],row['opcode']) == ('manager','send',2))
            receive_list = next(row for row in protocol if (row['role'],row['direction'],row['opcode']) == ('manager','receive',2))
            require(statuses[0]['id'] < request_list['id'] < receive_list['id'] < phases[2]['id'], 'Original authenticated roster sequence differs')
        if epoch < last:
            require(statuses[0]['id'] < phases[-1]['id'], 'Failure precedes original authentication result')
        if epoch == last:
            require(current['packet_counts'] == {f'{role}:{direction}:{opcode}':n for (role,direction,opcode),n in counts.items()},
                    'Current packet counts differ from full original authentication tail')
            selections = [row['selection'] for row in part if row['type'] == 'character_selection']
            require(selections and selections[-1] == {key:selection[key] for key in ('epoch','selection_id','status')}, 'Original current selection boundary missing')
    require(rejects <= 1 and timeouts <= (1 if cleanup else 0), 'More than one rejection or cleanup-only timeout')
    previous = initial['transport']['last_close'] if count == 1 else dict(epoch=last-1,complete=True,roles=['login','manager'])
    require(transport['last_close'] == previous, 'Current previous-close identity differs')
    return dict(context=dict(epoch=last,retry=current['retry'],last_close=deepcopy(previous)),
                selection_id=selection['selection_id'],cleanup_only=bool(timeouts),
                manager_rejections=rejects,authentication_timeouts=timeouts,events=deepcopy(safe))
'''

CLASS_METHODS = '''        def accept_authentication(self, state, *, cleanup=False):
            rows = auth_journal_rows(self.auth_journal, self.auth_journal_offset, self.root_offline, state)
            proof = auth_boundary(self.root_offline, state, self.report['requests'], rows,
                                  cleanup=cleanup, known=self.report.get('authentication_boundaries', []))
            self.owned_context = deepcopy(proof['context'])
            previous = self.report.setdefault('authentication_boundaries', [])
            if not previous or previous[-1]['context'] != proof['context']:
                previous.append(proof)
            self.save()
            return proof

        def write(self, path, expected, action, *, fresh=False):
            # Fail before inherited expect_response arms a long HTTP wait.
            if path in ('/api/characters/select', AUTH_CANCEL):
                if path != AUTH_CANCEL:
                    require(not self.report['errors'], 'Earlier error; only bounded auth cleanup allowed')
                proof = self.accept_authentication(self.state(), cleanup=path == AUTH_CANCEL)
                require(expected['epoch'] == proof['context']['epoch']
                        and expected['selection_id'] == proof['selection_id'], 'Old selected UI boundary; no POST')
            return super().write(path, expected, action, fresh=fresh)

        def wait(self, predicate, timeout=40):
            if self.report['requests'] and self.report['requests'][-1]['path'] == AUTH_CANCEL:
                return d.OwnedSession.wait(self, predicate, timeout=min(timeout,40))
            return super().wait(predicate, timeout=timeout)

'''


def replace_one(source, old, new):
    require(source.count(old) == 1, 'Exact patch anchor changed; re-review instead of guessing')
    return source.replace(old, new, 1)


def patch_source(source):
    require(hashlib.sha256(source.encode()).hexdigest() == SOURCE_SHA, 'Only the reviewed9208 source is accepted')
    source = replace_one(source, '\ndef session_type(d):', AUTH_HELPERS+'\n\ndef session_type(d):')
    source = replace_one(source, '        def guard(self, route):', CLASS_METHODS+'        def guard(self, route):')
    source = replace_one(source, "require(path in PATHS and not any(v['path'] == path", "require((path in PATHS or path == AUTH_CANCEL) and not any(v['path'] == path")
    source = replace_one(source, "if path!='/api/logout':require(", "if path not in ('/api/logout',AUTH_CANCEL):require(")
    old = """                        self.exact(state, self.owned_context, online=False)
                        require(state['phase'] == 'selecting' and state['connected'] and state['world'] is None
                                and state['transport']['zone_connections'] == 0 and state['transport']['manager_login_result'] == 1,
                                'Exact first authentication required; no extra attempt')"""
    new = """                        self.accept_authentication(state)
                    elif path == AUTH_CANCEL:
                        require(self.report.get('auth_cancel_attempted') is True, 'Cancel is only an explicit cleanup intent')
                        proof = self.accept_authentication(state, cleanup=True)
                        require(route.request.post_data_json == dict(epoch=state['epoch'],selection_id=proof['selection_id']), 'Stale selection cancel')
                        self.closing = dict(epoch=state['epoch'],retry=state['retry'],roles=['login','manager'])"""
    source = replace_one(source, old, new)
    source = replace_one(source, "state['connected'] and state['phase'] in ('online', 'selecting')", "state['connected'] and state['phase'] == 'online' and state['world'] is not None")
    source = replace_one(source, "require(not any(r['path'] == '/api/logout' for r in self.report['requests']), 'Logout already sent; never retry')", "require(not self.report.get('auth_cancel_attempted') and not any(r['path'] in ('/api/logout',AUTH_CANCEL) for r in self.report['requests']), 'Close already attempted; never retry')")
    source = replace_one(source, "            self.write('/api/logout', {}, lambda: self.page.evaluate('() => worldPreview.live.disconnect()'))", """            current = self.state()
            if current['phase'] == 'selecting':
                proof = self.accept_authentication(current, cleanup=True)
                body = dict(epoch=current['epoch'],selection_id=proof['selection_id'])
                self.report['auth_cancel_attempted'] = True; self.save()
                self.write(AUTH_CANCEL, body, lambda: self.page.evaluate('body => worldPreview.live.disconnect(body)',body))
            else:
                self.write('/api/logout', {}, lambda: self.page.evaluate('() => worldPreview.live.disconnect()'))""")
    source = replace_one(source, 'def run(a):\n    d, growth = helpers();', """def run(a):
    auth_journal = ROOT/'var/standalone-events.ndjson'
    auth_journal_offset = auth_journal.stat().st_size
    if auth_journal_offset:
        with auth_journal.open('rb') as stream:
            stream.seek(auth_journal_offset-1)
            require(stream.read(1) == b'\\n', 'Authentication journal starts at an incomplete line')
    d, growth = helpers();""")
    source = replace_one(source, '        x.root_offline = deepcopy(fresh);', "        x.auth_journal = auth_journal; x.auth_journal_offset = auth_journal_offset\n        report['auth_journal_start_offset'] = auth_journal_offset\n        x.root_offline = deepcopy(fresh);")
    source = replace_one(source, "if any(r['path'] == '/api/logout' for r in report['requests']):", "if any(r['path'] in ('/api/logout',AUTH_CANCEL) for r in report['requests']):")
    compile(source, '<T1033-auth-patched>', 'exec')
    return source


def probe():
    # Synthetic metadata only. No login packet body, token, account or browser.
    namespace = dict(require=require, deepcopy=deepcopy)
    exec(AUTH_HELPERS, namespace)
    boundary = namespace['auth_boundary']
    initial = dict(epoch=100,retry=2,last_event_id=0,transport={'last_close':None})
    requests = [dict(path='/api/login',body={'select_character':True},http_status=200)]
    def fixture(results, reasons=()):
        rows=[]
        def add(epoch, kind, **values):
            rows.append(dict(id=len(rows)+1,type=kind,epoch=epoch,bridge_ms=len(rows)+1,**values))
        for i,result in enumerate(results):
            epoch=101+i; retry=2+i
            add(epoch,'phase',phase='login',retry=retry)
            for direction,opcode in [('send',10),('receive',11),('send',21),('receive',22),('send',27),('receive',28)]:
                add(epoch,'protocol',role='login',direction=direction,opcode=opcode,bytes=1)
            add(epoch,'phase',phase='characters',retry=retry)
            add(epoch,'protocol',role='manager',direction='send',opcode=0,bytes=45)
            add(epoch,'protocol',role='manager',direction='receive',opcode=0,bytes=2)
            add(epoch,'login_status',stage='manager_auth',shape='valid',result=result)
            if result:
                for direction in ('send','receive'):
                    add(epoch,'protocol',role='manager',direction=direction,opcode=2,bytes=1)
                add(epoch,'phase',phase='selecting',retry=retry)
                add(epoch,'character_selection',selection=dict(epoch=epoch,selection_id=7+i,status='waiting'))
            if i<len(results)-1:
                add(epoch,'phase',phase='reconnecting',retry=retry+1,reason=reasons[i],attempt=i+1)
        from collections import Counter
        counts=Counter(f"{r['role']}:{r['direction']}:{r['opcode']}" for r in rows if r['epoch']==epoch and r['type']=='protocol')
        state=dict(mode='standalone',epoch=epoch,retry=retry,phase='selecting',connected=True,ready=False,world=None,pending=None,latest=[],
                   character_selection=dict(epoch=epoch,selection_id=7+len(results)-1,status='waiting'),packet_counts=dict(counts),
                   last_event_id=rows[-1]['id'],bridge_ms=rows[-1]['bridge_ms'],transport=dict(manager_login_result=1,zone_connections=0,zone_port=None,handoffs=[],
                    last_close=None if len(results)==1 else dict(epoch=epoch-1,complete=True,roles=['login','manager'])))
        return state,rows
    def rejected(state,rows,**kwargs):
        try:boundary(initial,state,requests,rows,**kwargs)
        except AssertionError:return
        raise AssertionError('Unsafe synthetic authentication chain accepted')
    s,rows=fixture([1]); assert boundary(initial,s,requests,rows)['context']['epoch']==101
    s,rows=fixture([0,1],['LoginRejected']); prior=boundary(initial,s,requests,rows); assert prior['manager_rejections']==1
    missing=[r for r in rows if not(r['type']=='login_status' and r.get('result')==0)];rejected(s,missing)
    for patch in ({'epoch':101},{'world':{}},{'phase':'online'}):
        bad=deepcopy(s);bad.update(patch);rejected(bad,rows,cleanup=True)
    bad=deepcopy(s);bad['transport']['zone_connections']=1;rejected(bad,rows,cleanup=True)
    bad=deepcopy(s);bad['transport']['last_close']['complete']=False;rejected(bad,rows)
    extra=deepcopy(rows);extra.insert(-1,dict(id=rows[-1]['id']-.5,type='protocol',epoch=102,bridge_ms=1,role='zone',direction='send',opcode=100,bytes=1));rejected(s,extra,cleanup=True)
    timeout,timeout_rows=fixture([1,1],['TimeoutError']);rejected(timeout,timeout_rows)
    assert boundary(initial,timeout,requests,timeout_rows,cleanup=True)['cleanup_only']
    third,third_rows=fixture([0,1,1],['LoginRejected','TimeoutError']);rejected(third,third_rows,cleanup=True)
    assert boundary(initial,third,requests,third_rows,cleanup=True,known=[prior])['authentication_timeouts']==1
    rejected(third,third_rows,known=[prior])
    double,double_rows=fixture([0,0,1],['LoginRejected','LoginRejected']);rejected(double,double_rows,cleanup=True,known=[prior])
    try:boundary(initial,s,requests+[dict(path='/api/characters/select')],rows,cleanup=True)
    except AssertionError:pass
    else:raise AssertionError('Dispatched selection adopted as pure-auth cleanup')
    print('PASS offline auth probes: initial, one proved rejection, missing evidence, old epoch, no-zone/full-close, timeout cancel-only, retained prior close, duplicate rejection and no-business boundaries')


def main(argv=None):
    parser=argparse.ArgumentParser(description='Offline review-only patch; never writes target or executes live driver')
    parser.add_argument('--self-test',action='store_true');parser.add_argument('--diff',action='store_true');parser.add_argument('--check',action='store_true')
    a=parser.parse_args(argv)
    if a.self_test:probe()
    if a.diff or a.check:
        original=SOURCE.read_text();patched=patch_source(original)
        if a.diff:print(''.join(difflib.unified_diff(original.splitlines(True),patched.splitlines(True),fromfile='reviewed-t1033',tofile='auth-patched-t1033')))
        if a.check:print('PASS exact-source patch and pure compile; patched SHA256 '+hashlib.sha256(patched.encode()).hexdigest())
    return 0


if __name__=='__main__':
    raise SystemExit(main())
