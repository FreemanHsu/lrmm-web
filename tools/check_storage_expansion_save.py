"""T488 root-only fixed arlen1707 slot0 expansion selected-field save check.

Import/help/digest/preflight-only are offline. Execution uses fixed SELECTs, actual
strict offline samples, root exclusivity attestation and normal console logout.
No gameplay, arbitrary SQL, process access, automatic retry or full-save claim.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

import check_storage_save as shared
import storage_expansion_save_model as model

ROOT = Path(__file__).resolve().parents[1]
configuration = shared.configuration
transport, prior = configuration.transport, configuration.prior
require, sha = prior.require, prior.sha
QUERY_PLAN, QUERIES = model.QUERY_PLAN, model.QUERIES
# Reuse the proven T475 transport and lifecycle with explicit fixed parameters.
REMOTE = (shared.REMOTE_PREFIX + shared.REMOTE_RUNNER.replace('FIXED_PLAN', repr(QUERY_PLAN), 1)
          .replace('FRAME_BODY', configuration.NEW_ROWS, 1))
REPORT = 'docs/evidence/t483-storage-expansion-02/report.json'
REPORT_SHA = '409870810fec728ca79d14ff46740f1b49b5ef13c02041f9ff6a80cf7ff074fd'
ROOT_PROOF = 'docs/evidence/t483-root-verification-02.json'
ROOT_PROOF_SHA = '209d86353d6883ed5f979f6d49b4dbcf0899a4768a7dde6760b25e3458525209'
OWN = ('tools/check_storage_expansion_save.py', 'tools/storage_expansion_save_model.py',
       'tests/unit/test_storage_expansion_save.py', 'docs/tasks/T488-storage-expansion-save.md')
SOURCE_NAMES = tuple(sorted(set(configuration.SOURCE_NAMES) | set(shared.OWN) | set(OWN) | {
    REPORT, ROOT_PROOF, 'docs/tasks/T472-storage-save-ownership.md',
    'docs/evidence/t472-storage-ownership-source.json',
    'docs/tasks/T460-storage-server-contract.md', 'docs/evidence/t460-storage-source.json'}))
LIMITS = [
    'Only fixed arlen1707/slot0/type0 resolves the account; no account key is output.',
    'Shared-account u_store/u_store_item; not character-exclusive storage or a cross-character test.',
    'Pinned T48302 report and root proof cover the one completed 500000 GP expansion. Never repeat it.',
    'Only state4/capacity50, GP4171724835, stored gold4200000000 and empty item count are compared.',
    'No bag, equipment, pet, item detail or timestamp SQL; complete asset protection stays in T48302.',
    'No full-save, atomic snapshot, queue barrier, disconnect recovery or crash durability claim.',
    'Serials are decimal strings and NULL is explicit in observations; missing numeric fields fail.',
    'Root lease and unchanged selected baseline are attestations, not an acquired lock or process verification.',
    'One fresh console login; host gates each SELECT and persists each result before final logout. No automatic retry.',
    'Unknown console logout keeps provisional observations but requires root resolution before further console use.'
]
strict_offline, offline_state, ReportWriter = shared.strict_offline, shared.offline_state, shared.ReportWriter


def console_stream(credentials):
    return shared.ConsoleStream(credentials, remote=REMOTE)


def run_console(credentials, before_query, observe, result, checkpoint):
    return shared.run_console(credentials, before_query, observe, result, checkpoint,
                              query_plan=QUERY_PLAN, stream_factory=console_stream)


def source_fingerprints():
    result = {p: sha(prior.no_symlink(ROOT/p).read_bytes()) for p in SOURCE_NAMES}
    require(result[REPORT] == REPORT_SHA and result[ROOT_PROOF] == ROOT_PROOF_SHA, 'Pinned evidence differs')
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
    def pinned(name, digest):
        raw = prior.no_symlink(ROOT/name).read_bytes()
        require(len(raw) <= transport.MAX_REPORT_BYTES and sha(raw) == digest, 'Pinned baseline bytes')
        return json.loads(raw, object_pairs_hook=transport.unique_pairs)
    report, proof = pinned(REPORT, REPORT_SHA), pinned(ROOT_PROOF, ROOT_PROOF_SHA)
    require(proof['report_sha256'] == REPORT_SHA, 'Root report pin differs')
    return model.baseline(report, proof)


def observation(step, frame, value):
    """Bounded numeric evidence, NULL retained, serials never JSON numbers."""
    widths=dict(tables=2, schema=5, identity_before=8, identity_after=8,
                counts_before=2, counts_after=2, store=2, hero=4)
    limits=dict(tables=4, schema=11, identity_before=1, identity_after=1,
                counts_before=2, counts_after=2, store=2, hero=2)
    result=dict(result_frame=frame, row_count=len(value) if type(value) is list else None, rows=None)
    if type(value) is not list or len(value)>limits[step]:return result
    serial_column=5 if step.startswith('identity_') else 0 if step == 'hero' else None
    if not all(type(row) is list and len(row)==widths[step] and all(
        n is None or type(n) is int and -2**63 <= n < 2**64 for n in row) for row in value):return result
    result['rows']=[[str(n) if i==serial_column and type(n) is int else n
                     for i,n in enumerate(row)] for row in value]
    return result


def inspect_save(result, args, sources, expected, checkpoint=lambda:None):
    credentials = {};data={}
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
        elif step=='schema':result['metadata']=model.validate_metadata(value)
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
    for name in ('print-source-digest', 'read-only', 'exclusive-root-lease', 'baseline-unchanged-attested', 'preflight-only'):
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
        require(all(v for k, v in vars(args).items() if k not in ('print_source_digest', 'preflight_only')), 'All root opt-ins required')
        require(re.fullmatch('[0-9a-f]{64}', args.source_digest), 'Source digest format')
        expected = transport.expected_offline(args.expected_offline_epoch, args.expected_close_epoch)
        require(args.expected_offline_epoch >= 116 and args.expected_close_epoch >= 115, 'Baseline must precede inspection')
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Reviewed source digest')
        verify_source_commit(args.source_commit, sources)
        baseline = read_baseline()
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed', network_access=False, credentials_loaded=False)))
            return 0
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed')))
        return 1
    result = dict(tool='T488', schema_version=2, status='running', read_only=True,
        fixed_target=dict(name=model.NAME, slot=model.SLOT, type=0), baseline=baseline,
        baseline_report_sha256=REPORT_SHA, baseline_root_proof_sha256=ROOT_PROOF_SHA, baseline_unchanged_attested=True,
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
