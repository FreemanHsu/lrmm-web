"""T475 root-only fixed slot2 empty-item-warehouse selected-field save check.

Import/help/digest are offline. Execution uses bounded fixed SELECTs, actual
strict offline samples, root exclusivity attestation and normal console logout.
No gameplay, arbitrary SQL, process access, automatic retry or full-save claim.
"""
from datetime import datetime, timezone
import json
import os
import select
import tempfile
import time
from pathlib import Path
import re
import subprocess
import sys
import urllib.request

import check_storage_configuration as configuration
import storage_save_model as model

ROOT = Path(__file__).resolve().parents[1]
transport, prior = configuration.transport, configuration.prior
require, sha = prior.require, prior.sha
QUERY_PLAN, QUERIES = model.QUERY_PLAN, model.QUERIES
# Reuse the reviewed socket, bounded command/fragments, credential-readiness,
# prompt scanner and diagnostic helpers verbatim. Only the single-query runner
# is replaced by a fixed, host-gated sequence in the SAME fresh console login.
REMOTE_PREFIX = configuration.REMOTE.split("try:\n    s=socket.socket", 1)[0]
require(REMOTE_PREFIX != configuration.REMOTE, 'Reviewed transport boundary changed')
REMOTE_RUNNER = r'''import sys
PLAN=FIXED_PLAN
completed=0
stop_requested=False
def emit(value):
    print(json.dumps(value),flush=True)
def permit(index, phase):
    global stop_requested
    emit({'kind':phase,'index':index})
    line=sys.stdin.readline(32)
    if line=='CONTINUE '+str(index)+'\n':return
    stop_requested=True
    raise ControlledFailure('internal')
def accept(index):
    global stop_requested
    line=sys.stdin.readline(32)
    if line=='CONTINUE '+str(index)+'\n':return
    stop_requested=True
    raise ControlledFailure('internal')
def parse_frame(output):
FRAME_BODY
    return result_frame,rows
def logout():
    global stage,logged_out
    stage='logout'
    confirmed("unset MYSQL_PWD LRMM_Q LRMM_U; printf '\\nLRMM_CLEARED\\n'",
              'LRMM_CLEARED',time.monotonic()+8)
    send('exit');read_until(r'login: \Z');logged_out=True
try:
    s=socket.socket(socket.AF_UNIX);s.settimeout(.3)
    s.connect('/Users/jun/lrmm-1707/console.sock')
    stage='initial_prompt'
    send('')
    prompt=read_until(r'(?:login: |'+shell+r')\Z')
    if re.search(shell,prompt) or not re.search(r'login:\s*$',prompt):
        raise ControlledFailure('existing_console_refused')
    stage='password_prompt'
    send(p['system_user']);read_until(r'Password: \Z')
    stage='login'
    send(p['system_password']);read_until(shell+r'\Z');logged_in=True
    stage='sql_setup'
    setup_values((('LRMM_U',p['db_user']),))
    stage='credential_ready'
    command("stty -echo && { printf '\\nLRMM_CREDENTIAL_READY\\n'; IFS= read -r MYSQL_PWD && export MYSQL_PWD && stty \"$LRMM_TTY\" && printf '\\nLRMM_CREDENTIAL_SET\\n'; }")
    read_until(r'(?m)^LRMM_CREDENTIAL_READY\r?\n\Z',8);echo_disabled=True
    send(p['db_password'])
    read_until(r'(?m)^LRMM_CREDENTIAL_SET\r?\n'+shell+r'\Z',8);echo_restored=True
    for index,(step,sql) in enumerate(PLAN):
        stage='sql_setup'
        query_done=False;query_command_sent=False;query_exit_code=None;sql_error_code=None
        setup_values((('LRMM_Q',sql),))
        permit(index,'ready')
        stage='query'
        query_command_sent=True
        command("printf '\\nLRMM_ROWS_BEGIN\\n'; mysql -u\"$LRMM_U\" --batch --skip-column-names -e \"$LRMM_Q\"; LRMM_S=$?; printf '\\nLRMM_QUERY_DONE:%s\\n' \"$LRMM_S\"")
        output=read_until(r'(?m)^LRMM_QUERY_DONE:[0-9]+\r?\n'+shell+r'\Z',15)
        stage='query_result'
        if not query_done or query_exit_code!=0:raise ControlledFailure('query_failed')
        frame,rows=parse_frame(output)
        emit({'kind':'rows','index':index,'frame':frame,'rows':rows})
        completed+=1
        accept(index)
    logout()
    reply={'kind':'final','read_only':True,'console_logged_out':True,
           'completed':completed,'stopped':False,'diagnostic':None}
except Exception as exc:
    code=exc.args[0] if isinstance(exc,ControlledFailure) else 'transport_error' if isinstance(exc,OSError) else 'internal'
    # A host gate may stop at a proven owned shell. Never exit an ambiguous
    # prompt, failed credential handshake, query timeout, or failed logout.
    if logged_in and not logged_out and echo_restored and last_prompt=='shell' and stage!='logout':
        try:logout()
        except Exception as cleanup:
            code=cleanup.args[0] if isinstance(cleanup,ControlledFailure) else 'transport_error'
    reply=failure(code)
    reply.update(kind='final',completed=completed,stopped=stop_requested)
finally:
    p.clear()
    if s is not None:
        try:s.close()
        except Exception:pass
emit(reply)
'''
REMOTE = (REMOTE_PREFIX + REMOTE_RUNNER.replace('FIXED_PLAN', repr(QUERY_PLAN), 1)
          .replace('FRAME_BODY', configuration.NEW_ROWS, 1))
# One-line stdin bootstrap leaves stdin available for only CONTINUE n / STOP.
# Neither code nor credentials appear in remote command arguments.
SSH_COMMAND = ['ssh', '-o', 'BatchMode=yes', 'mini',
               "python3 -c 'import sys; exec(sys.stdin.readline())'"]
REPORT = 'docs/evidence/t471-storage-01/report.json'
REPORT_SHA = '14cdc98b439c76a7de4145050e544a585012318374a1682b593b06bf7b5d8e88'
OWN = ('tools/check_storage_save.py', 'tools/storage_save_model.py',
       'tests/unit/test_storage_save.py', 'docs/tasks/T475-storage-save.md')
SOURCE_NAMES = tuple(sorted(set(configuration.SOURCE_NAMES) | set(OWN) | {
    REPORT, 'docs/tasks/T472-storage-save-ownership.md', 'docs/evidence/t472-storage-ownership-source.json',
    'docs/tasks/T460-storage-server-contract.md', 'docs/evidence/t460-storage-source.json'}))
LIMITS = [
    'Only fixed name1707120702/slot2/type0 resolves the account; no account key is output.',
    'Shared-account u_store/u_store_item; not character-exclusive storage or a cross-character test.',
    'Pinned T471 failed/refresh remains failed; only its dual-confirmed roundtrip and selected final fields are reused.',
    'Comparison expects an empty item warehouse, state3/capacity40, stored gold4200000000, bag3 ordinary5904x1 and GP9000.',
    'No u_store_hench/pet SQL, other inventory, full-save, atomic snapshot, queue barrier or crash durability claim.',
    'Nonempty warehouse rows are observed and mismatch the fixed baseline; no full-detail wire comparison is inferred.',
    'Serials are decimal strings; wire has no permanent serial/time identity. NULL timestamps remain explicit.',
    'Root lease and unchanged selected baseline are attestations, not an acquired lock or process verification.',
    'One fresh console login; host gates each SELECT and persists each result before final logout. No automatic retry.',
    'Unknown console logout keeps provisional observations but requires root resolution before further console use.'
]


def source_fingerprints():
    result = {p: sha(prior.no_symlink(ROOT/p).read_bytes()) for p in SOURCE_NAMES}
    require(result[REPORT] == REPORT_SHA, 'Pinned evidence differs')
    return result


def verify_source_commit(commit, sources):
    require(type(commit) is str and re.fullmatch('[0-9a-f]{40}', commit), 'Full source commit required')
    def git(*args):
        result = subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, timeout=10)
        require(result.returncode == 0, 'Source Git check')
        return result.stdout
    require(git('rev-parse', 'HEAD').decode().strip() == commit, 'Source HEAD differs')
    require(set(sources) == set(SOURCE_NAMES), 'Source inventory differs')
    tracked = set(git('ls-files', '-z', '--', *SOURCE_NAMES).decode().split('\0'))
    require(set(sources) <= tracked, 'Tracked sources required')
    for name, digest in sources.items():
        require(sha(git('show', commit+':'+name)) == digest, 'Committed bytes differ')


def read_baseline():
    raw = prior.no_symlink(ROOT/REPORT).read_bytes()
    require(len(raw) <= transport.MAX_REPORT_BYTES and sha(raw) == REPORT_SHA, 'Pinned baseline bytes')
    return model.baseline(json.loads(raw, object_pairs_hook=transport.unique_pairs))


def strict_offline(state, expected):
    clean = prior.require_offline(state)
    require(clean == expected and 'world' in state and state['world'] is None
        and state.get('character_selection') is None and state.get('pending') is None,
        'Actual strict offline identity required')
    t = state['transport']
    require(type(t.get('zone_connections')) is int and t['zone_connections'] == 0
        and t.get('handoffs') == [] and t.get('manager_login_result') is None
        and t.get('zone_port') is None, 'Actual closed transport required')
    return dict(clean, world=None, character_selection=None, pending=None,
                transport=dict(clean['transport'], zone_connections=0, handoffs=[],
                               manager_login_result=None, zone_port=None))


def offline_state():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), prior.NoRedirect())
    request = urllib.request.Request(prior.STATE_URL, method='GET')
    with opener.open(request, timeout=5) as response:
        require(response.status == 200 and response.geturl() == prior.STATE_URL, 'State response')
        raw = response.read(transport.MAX_REPORT_BYTES+1)
    require(len(raw) <= transport.MAX_REPORT_BYTES, 'State byte bound')
    return json.loads(raw, object_pairs_hook=transport.unique_pairs)


class ConsoleStream:
    """One owned SSH child; bounded bytes/time, no raw output persisted."""
    def __init__(self, credentials, *, remote=None):
        keys = {'system_user', 'system_password', 'db_user', 'db_password'}
        require(type(credentials) is dict and set(credentials) == keys and all(
            type(v) is str and 0 < len(v) <= 1024 and not any(c in v for c in '\r\n\0')
            for v in credentials.values()), 'Credential shape')
        self.process = None
        self.buffer = b''
        self.received = 0
        self.deadline = time.monotonic()+150
        try:
            self.process = subprocess.Popen(SSH_COMMAND, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                            stderr=subprocess.DEVNULL, bufsize=0)
            os.set_blocking(self.process.stdin.fileno(), False)
            os.set_blocking(self.process.stdout.fileno(), False)
            script = REMOTE if remote is None else remote
            self.send('exec('+repr(script.replace('PAYLOAD', repr(credentials), 1))+')\n')
        except Exception:
            self.close()
            raise transport.transport_failure('transport_error') from None

    def remaining(self, deadline):
        left = min(deadline, self.deadline)-time.monotonic()
        if left <= 0: raise transport.transport_failure('ssh_timeout')
        return left

    def send(self, value):
        raw=value.encode(); deadline=time.monotonic()+50
        try:
            while raw:
                fd=self.process.stdin.fileno()
                if not select.select([], [fd], [], self.remaining(deadline))[1]:
                    raise transport.transport_failure('ssh_timeout')
                size=os.write(fd,raw[:4096])
                if size <= 0: raise transport.transport_failure('transport_error')
                raw=raw[size:]
        except transport.ConsoleFailure: raise
        except Exception: raise transport.transport_failure('transport_error') from None

    def receive(self):
        deadline=time.monotonic()+50
        try:
            while b'\n' not in self.buffer:
                fd=self.process.stdout.fileno()
                if not select.select([fd], [], [], self.remaining(deadline))[0]:
                    raise transport.transport_failure('ssh_timeout')
                chunk=os.read(fd,16384)
                if not chunk: raise transport.transport_failure('ssh_failed')
                self.received+=len(chunk);self.buffer+=chunk
                require(self.received <= 131072 and len(self.buffer) <= 32768, 'Reply byte bound')
            raw,self.buffer=self.buffer.split(b'\n',1)
            return json.loads(raw,object_pairs_hook=transport.unique_pairs)
        except transport.ConsoleFailure: raise
        except Exception: raise transport.transport_failure('invalid_reply') from None

    def finish(self):
        self.process.stdin.close()
        try:
            require(self.process.wait(timeout=5) == 0 and not self.buffer, 'SSH completion')
            # Any extra stdout is invalid; fixed final is the sole terminal frame.
            require(not self.process.stdout.read(1), 'Trailing stdout')
        except Exception: raise transport.transport_failure('ssh_failed') from None

    def close(self):
        if self.process is not None:
            if self.process.poll() is None:
                self.process.kill()  # Only this tool's SSH child, never a remote service.
                self.process.wait(timeout=5)
            for stream in (self.process.stdin, self.process.stdout):
                if stream and not stream.closed:stream.close()


def checked_final(reply, result, *, query_plan=None):
    query_plan = QUERY_PLAN if query_plan is None else query_plan
    require(type(reply) is dict and set(reply) == {'kind','read_only','console_logged_out',
        'completed','stopped','diagnostic'} and reply['kind']=='final' and reply['read_only'] is True
        and type(reply['console_logged_out']) is bool and type(reply['stopped']) is bool
        and type(reply['completed']) is int and 0 <= reply['completed'] <= len(query_plan), 'Final envelope')
    if reply['diagnostic'] is not None:
        diagnostic=transport.checked_diagnostic(reply['diagnostic'])
        require(diagnostic['console_logged_out']==reply['console_logged_out'], 'Final logout mismatch')
        result['console_diagnostic']=diagnostic
    else:
        require(reply['console_logged_out'] is True and reply['stopped'] is False
                and reply['completed']==len(query_plan), 'Complete successful final')
    result.update(console_logged_out=reply['console_logged_out'], console_completed_steps=reply['completed'],
                  root_action_required=not reply['console_logged_out'])
    return reply


def run_console(credentials, before_query, observe, result, checkpoint, *, query_plan=None, stream_factory=None):
    """One fresh console; host gates every fixed SELECT and every result."""
    query_plan = QUERY_PLAN if query_plan is None else query_plan
    stream_factory = ConsoleStream if stream_factory is None else stream_factory
    stream=None; final=None; failure=None
    result.update(console_sessions_started=1,console_logged_out=False,root_action_required=True)
    checkpoint()
    try:
        stream=stream_factory(credentials)
        for index,(step,sql) in enumerate(query_plan):
            reply=stream.receive()
            if type(reply) is dict and reply.get('kind')=='final':
                final=checked_final(reply,result,query_plan=query_plan)
                raise ValueError('Remote stopped before fixed plan completed')
            require(type(reply) is dict and reply==dict(kind='ready',index=index)
                    and type(reply['index']) is int, 'Ordered ready required')
            before_query(index,step)
            stream.send('CONTINUE '+str(index)+'\n')
            reply=stream.receive()
            if type(reply) is dict and reply.get('kind')=='final':
                final=checked_final(reply,result,query_plan=query_plan)
                raise ValueError('Remote query failed')
            require(type(reply) is dict and set(reply)=={'kind','index','frame','rows'}
                and reply['kind']=='rows' and type(reply['index']) is int and reply['index']==index
                and type(reply['frame']) is str and reply['frame'] in configuration.FRAME_REASONS,
                'Ordered result frame required')
            observe(index,step,reply['frame'],reply['rows'])
            stream.send('CONTINUE '+str(index)+'\n')
        final=checked_final(stream.receive(),result,query_plan=query_plan)
        require(final['diagnostic'] is None and final['completed']==len(query_plan), 'Normal final logout required')
        stream.finish()
    except Exception as error:
        failure=error
        if isinstance(error,transport.ConsoleFailure):
            result['console_diagnostic']=error.diagnostic
        if stream is not None and final is None:
            try:
                stream.send('STOP\n')
                # A timeout may race one already-running SELECT. STOP is consumed
                # only at a known-shell checkpoint; never authorize another query.
                for _ in range(3):
                    reply=stream.receive()
                    if type(reply) is dict and reply.get('kind')=='final':
                        final=checked_final(reply,result,query_plan=query_plan)
                        stream.finish()
                        break
                require(final is not None,'Missing stop acknowledgement')
            except Exception as cleanup:
                result['console_logged_out']=False
                result['root_action_required']=True
                if isinstance(cleanup,transport.ConsoleFailure):result['console_cleanup_diagnostic']=cleanup.diagnostic
    finally:
        if stream is not None:stream.close()
        checkpoint()
    if failure is not None:raise failure


def observation(step, frame, value):
    """Bounded numeric evidence, NULL retained, serials never JSON numbers."""
    widths=dict(tables=2,storage_schema=5,role_schema=5,identity_before=8,identity_after=8,
                counts_before=2,counts_after=2,store=4,items=11,hero=4,bag=10)
    limits=dict(tables=5,storage_schema=16,role_schema=19,identity_before=1,identity_after=1,
                counts_before=3,counts_after=3,store=2,items=61,hero=2,bag=3)
    result=dict(result_frame=frame, row_count=len(value) if type(value) is list else None, rows=None)
    if type(value) is not list or len(value)>limits[step]:return result
    serial_column=5 if step.startswith('identity_') else 0 if step in ('items','hero','bag') else None
    if not all(type(row) is list and len(row)==widths[step] and all(
        n is None or type(n) is int and -2**63 <= n < 2**64 for n in row) for row in value):return result
    result['rows']=[[str(n) if i==serial_column and type(n) is int else n
                     for i,n in enumerate(row)] for row in value]
    return result


class ReportWriter:
    """Create once, then atomically replace only this tool's unchanged report."""
    def __init__(self,path):self.path=path;self.last_sha=None
    def write(self,result):
        prior.no_symlink(self.path)
        raw=(json.dumps(result,allow_nan=False,indent=2)+'\n').encode()
        if self.last_sha is None:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            with self.path.open('xb') as out:
                out.write(raw);out.flush();os.fsync(out.fileno())
        else:
            require(sha(self.path.read_bytes())==self.last_sha,'Owned report changed externally')
            temporary=None
            try:
                with tempfile.NamedTemporaryFile(dir=self.path.parent,prefix='.t475-',delete=False) as out:
                    temporary=Path(out.name);out.write(raw);out.flush();os.fsync(out.fileno())
                prior.no_symlink(self.path)
                require(sha(self.path.read_bytes())==self.last_sha,'Owned report changed before replace')
                os.replace(temporary,self.path);temporary=None
            finally:
                if temporary is not None:temporary.unlink(missing_ok=True)
        self.last_sha=sha(raw)


def inspect_save(result, args, sources, expected, checkpoint=lambda:None):
    credentials = {};data={};metadata=[]
    def guard():
        require(source_fingerprints() == sources, 'Source drift')
        p = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],capture_output=True, timeout=10)
        require(p.returncode == 0 and p.stdout.decode().strip() == args.source_commit, 'Source HEAD drift')
    def sample():
        guard();state=strict_offline(offline_state(), expected);guard()
        result.setdefault('offline_samples', []).append(state)
    def before_query(index,step):
        sample()
        result.update(query_step=step,queries_dispatched=index+1)
        checkpoint()  # Consume and persist BEFORE permitting actual dispatch.
    def observe(index,step,frame,value):
        result.setdefault('step_observations',{})[step]=observation(step,frame,value)
        checkpoint()  # Preserve successful SQL before any local gate or logout.
        sample()
        require(frame=='complete','Complete result frame required')
        data[step]=value
        if step=='tables':model.validate_tables(value)
        elif step in ('storage_schema','role_schema'):
            tables=('u_store','u_store_item') if step=='storage_schema' else ('u_hero','u_item')
            metadata.extend(model.validate_metadata(value,tables))
            result['metadata']=metadata
        elif step=='identity_before':model.identity(value)
        elif step=='counts_before':model.counts(value)
        elif step=='identity_after':
            result['comparison']=model.compare(data)
            result['comparison_provisional_until_normal_logout']=True
        checkpoint()
    try:
        verify_source_commit(args.source_commit, sources)
        sample();checkpoint()
        credentials=prior.load_credentials(args.setup_doc)
        run_console(credentials,before_query,observe,result,checkpoint)
        sample()
        require(result.get('console_completed_steps')==len(QUERY_PLAN) and result['console_logged_out'] is True,
                'One complete normal console session')
        result.update(status='selected_fields_observed',
            selected_fields_match=result['comparison']['state']=='compared_fields_match',
            comparison_provisional_until_normal_logout=False,inspection_complete=True,source_sha256_end=sources)
        checkpoint()
    finally:credentials.clear()


def argument_parser():
    parser = prior.SafeParser(description=__doc__, allow_abbrev=False)
    for name in ('print-source-digest', 'read-only', 'exclusive-root-lease', 'baseline-unchanged-attested'):
        parser.add_argument('--'+name, action='store_true')
    for name in ('source-commit', 'source-digest'):
        parser.add_argument('--'+name)
    for name in ('setup-doc', 'output'):
        parser.add_argument('--'+name, type=Path)
    for name in ('expected-offline-epoch', 'expected-close-epoch'):
        parser.add_argument('--'+name, type=int)
    return parser


def main(argv=None):
    try:
        raw = list(sys.argv[1:] if argv is None else argv)
        flags = [v.split('=', 1)[0] for v in raw if v.startswith('--')]
        require(len(flags) == len(set(flags)), 'Duplicate options')
        args = argument_parser().parse_args(raw)
        if args.print_source_digest:
            require(not any(v for k, v in vars(args).items() if k != 'print_source_digest'), 'Mixed digest mode')
            print(prior.source_digest(source_fingerprints()))
            return 0
        require(all(v for k, v in vars(args).items() if k != 'print_source_digest'), 'All root opt-ins required')
        require(re.fullmatch('[0-9a-f]{64}', args.source_digest), 'Source digest format')
        expected = transport.expected_offline(args.expected_offline_epoch, args.expected_close_epoch)
        require(args.expected_offline_epoch >= 102, 'Baseline must precede inspection')
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Reviewed source digest')
        verify_source_commit(args.source_commit, sources)
        baseline = read_baseline()
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed')))
        return 1
    result = dict(tool='T475', schema_version=2, status='running', read_only=True,
        fixed_target=dict(name=model.NAME, slot=model.SLOT, type=0), baseline=baseline,
        baseline_report_sha256=REPORT_SHA, baseline_unchanged_attested=True,
        exclusive_root_lease_attested=True, lock_acquired=False, source_commit=args.source_commit,
        source_digest=args.source_digest, source_sha256_start=sources,
        expected_offline=expected, selected_fields_match=False, inspection_complete=False,
        console_logged_out=True, queries_dispatched=0, maximum_queries=len(QUERY_PLAN),
        query_sha256=[sha(q.encode()) for q in QUERIES], retries=0, game_actions=False,
        service_process_access=False, persistence='partial_field_observation', limits=LIMITS,
        maximum_console_sessions=1,console_sessions_started=0,console_completed_steps=0,root_action_required=False,
        observed_start_utc=datetime.now(timezone.utc).isoformat())
    writer=ReportWriter(output)
    try:
        writer.write(result)
        with prior.total_deadline():
            inspect_save(result, args, sources, expected, lambda:writer.write(result))
    except Exception:
        result.update(status='failed', error='inspection_failed', selected_fields_match=False,
                      inspection_complete=False)
    result['root_action_required'] = result['console_logged_out'] is not True
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        writer.write(result)
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed')))
        return 1
    print(json.dumps({k: result[k] for k in ('status', 'selected_fields_match', 'console_logged_out')}))
    return 0 if result['inspection_complete'] and result['selected_fields_match'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
