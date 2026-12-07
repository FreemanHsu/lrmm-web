"""T534 root-only fixed nine-SELECT selected pet-save observation.

Help/digest/preflight never read credentials or registry and never access the
network. Execution requires root attestations, pinned T531 offline139 and an
unchanged read-only registry139/ready. One fresh console, no arbitrary SQL,
external target, mutation, retry, game action or historical serial claim.
"""
from datetime import datetime, timezone
import copy
import json
from pathlib import Path
import re
import subprocess
import sys

import check_storage_save as shared
import check_storage_gold_save as framework
import storage_pet_save_model as model

ROOT = Path(__file__).resolve().parents[1]
configuration = shared.configuration
transport, prior = configuration.transport, configuration.prior
require, sha = prior.require, prior.sha
exact, read_json = framework.exact, framework.read_json
_validate_registry, REGISTRY_MAX_BYTES = framework._validate_registry, framework.REGISTRY_MAX_BYTES
ReportWriter = shared.ReportWriter
QUERY_PLAN, QUERIES = model.QUERY_PLAN, model.QUERIES
REMOTE = (shared.REMOTE_PREFIX + shared.REMOTE_RUNNER.replace('FIXED_PLAN', repr(QUERY_PLAN), 1)
          .replace('FRAME_BODY', configuration.NEW_ROWS, 1))
REPORT = 'docs/evidence/t531-pet-live-01/report.json'
REPORT_SHA = 'd9b16e7ef94a371fa380b9e5ebf6bc0a1236554f68a3ba0ec2d7c0aa59d140db'
ROOT_PROOF = 'docs/evidence/t531-root-verification.json'
ROOT_PROOF_SHA = 'f820fc76333ab4e53bf86603c7befce8380bc1d8e933ae6f3489238cab3f88d3'
OFFLINE = 'docs/evidence/t531-offline-final-state.json'
OFFLINE_SHA = 'd3d159ae142c288c8ff3291516ffe431ffee8cbba8b4e81b59ed18622f043bab'
BASELINE_COMMIT = '16f7af5aec83c459ef56c9c067c66e59295745d0'
OFFLINE_EPOCH, CLOSE_EPOCH = 139, 138
NORMAL_CLOSE = dict(epoch=138, complete=True, roles=['login', 'manager', 'zone'])
REGISTRY = framework.REGISTRY
OWN = ('tools/check_storage_pet_save.py', 'tests/unit/test_storage_pet_save_driver.py',
       'docs/tasks/T534-storage-pet-save-driver.md')
SOURCE_NAMES = tuple(sorted(set(framework.SOURCE_NAMES) | set(OWN) | {
    'tools/storage_pet_save_model.py','tests/unit/test_storage_pet_save_model.py',
    'docs/tasks/T529-storage-pet-save-scope.md','docs/tasks/T532-storage-pet-save-model.md',
    'docs/evidence/t529-storage-pet-save-schema.json',REPORT,ROOT_PROOF,OFFLINE}))
PINS = {REPORT:REPORT_SHA, ROOT_PROOF:ROOT_PROOF_SHA, OFFLINE:OFFLINE_SHA}
PUBLIC_FIELDS = ('map','player','inventory','pets','skills','skill_points','quests',
    'pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete')
LIMITS = [
    'Only fixed name1707120702/slot2/type0; account resolved inside SQL and never output.',
    'Exactly nine bounded SELECTs, actual three-table metadata and unique identity/shard1 before pet reads.',
    'T531 original report remains failed for refresh receipt display; root accepted actual normal roundtrip only.',
    'Last actual open state supplies complete public/catalog; six pocket pets and empty warehouse are observed.',
    'First SQL serial sample establishes a new baseline, never historical or wire120 serial continuity.',
    'Offline139/close138/retry0 is pinned historical evidence, not a live HTTP offline sample.',
    'Root exclusivity, stopped gateway and unchanged assets are attestations, not locks or process checks.',
    'Root must check owned gateway and five ports; read-only registry139/ready byte guard cannot exclude external writers.',
    'One fresh console; dispatch and numeric evidence checkpointed before validation. No automatic retry.',
    'Provisional until all nine steps and normal console logout; unknown logout requires root resolution.',
    'Selected pet layout/resource/serial only; no full growth/equipment/duration or other-assets SQL acceptance.',
    'Shared account warehouse; no atomic snapshot, save queue barrier or crash durability claim.'
]


def validate_offline(state):
    require(type(state) is dict and state.get('mode')=='standalone'
        and state.get('phase')=='offline' and state.get('ready') is False
        and state.get('connected') is False and exact(state.get('epoch'),139)
        and exact(state.get('retry'),0)
        and all(k in state and state[k] is None for k in ('world','pending','character_selection')),
        'Actual T531 offline139/retry0 required')
    require(exact(state.get('transport'), dict(last_close=NORMAL_CLOSE,manager_login_result=None,
        zone_port=None,zone_connections=0,handoffs=[])), 'Complete normal close138 required')
    require(state.get('storage_pet_operation') is None and exact(state.get('storage_pet_operations'),[]),
        'Normal logout clears pet receipt')
    return state


def baseline(report, proof, terminal):
    require(report['tool']=='T531' and report['status']=='failed' and report['failed_stage']=='refresh'
        and report['actual_game_server'] is True and report['synthetic_events'] is False
        and all(report[k] is True for k in ('ended_offline','source_hashes_stable','assets_stable','real_browser'))
        and report['commit_start']==report['commit_end']==report['loaded_gateway_commit']==BASELINE_COMMIT
        and report['source_sha256_start']==report['source_sha256_end'], 'Pinned actual T531 provenance required')
    require(proof['status']=='accepted_actual_roundtrip_limited_refresh_receipt_defect'
        and proof['original_report_status']=='failed' and proof['report_sha256']==REPORT_SHA
        and proof['source_commit']==BASELINE_COMMIT and exact(proof['fresh_epoch'],138)
        and exact(proof['normal_close_epoch'],138) and exact(proof['offline_epoch'],139)
        and all(proof[k] is True for k in ('actual_game_server','actual_browser','deposit_dual_verified',
            'withdraw_dual_verified','hard_reload_actual_assets_same','hard_reload_history_display_failed','no_economic_replay'))
        and proof['persistence_sql_verified'] is False, 'Root actual roundtrip acceptance required')
    for direction in ('deposit','withdraw'):
        op=report['receipts'][direction]
        require(op['kind']=='storage_pet' and op['direction']==direction and op['status']=='confirmed'
            and op['source_observed'] is True and op['destination_observed'] is True
            and exact(op['epoch'],138), 'Both actual economic domains required')
    # Do not use last_public or disconnected retained catalog: select the last open.
    opened=[s for s in report['steps'] if s['step']=='open'][-1]
    state=opened['state'];world=state['world'];session=state['storage_session'];stored=session['state']
    require(state['mode']=='standalone' and state['phase']=='online' and state['connected'] is True
        and state['ready'] is True and exact(state['epoch'],138) and exact(state['retry'],0)
        and state['character_selection'] is None and state['pending'] is None
        and exact(state['transport']['zone_connections'],1), 'Complete owned epoch138 required')
    selected=[r for r in state['characters'] if exact(r.get('slot'),2)]
    require(len(selected)==1 and selected[0]['name']==model.NAME and exact(selected[0]['type'],0)
        and world['player']['name']==model.NAME and exact(world['player']['type'],0)
        and type(world['player']['entity_id']) is int and world['player']['entity_id']>0,
        'Actual selected slot2/player required')
    require(all(world[k] is True for k in PUBLIC_FIELDS[-3:]) and world['map']==state['map']=='057',
        'Complete public projection required')
    public=copy.deepcopy({k:world[k] for k in PUBLIC_FIELDS});public['epoch']=138
    require(exact(public,opened['public']), 'Saved public must match actual full world projection')
    require(session['closed'] is False and session['uncertain'] is False and session['pending'] is None
        and type(session['session_id']) is str and bool(session['session_id'])
        and exact(stored['epoch'],138) and exact(stored['generation'],session['generation'])
        and stored['npc_key']==session['npc_key']=='5:15'
        and exact(stored['resource'],session['resource']) and exact(session['resource'],84),
        'Same owned storage directory required')
    pets=model._public_pets(public);model._catalog_pets(stored)
    require([p['slot'] for p in pets]==list(range(6)) and all(p['storage']==1 for p in pets)
        and exact(stored['catalog'],dict(unowned=0,pet_capacity=60,pets={},item_capacity=60,
            items={},stored_gold=4199999900)) and exact(public['player']['gold'],9100),
        'Observed six-pocket empty warehouse baseline required')
    for pet in public['pets'].values():
        raw=pet['record_hex']
        require(type(raw) is str and re.fullmatch('[0-9a-f]{240}',raw)
            and sha(bytes.fromhex(raw))==pet['raw_hash']
            and bytes.fromhex(raw)[:2]==bytes((pet['storage'],pet['slot'])), 'Complete original pet record required')
    require(public['pets']['1:5']['record_hex']==proof['packet_time_observed_change']['actual_record_hex'],
        'Retain actual destination packet time bytes')
    validate_offline(terminal)
    return dict(source_commit=BASELINE_COMMIT,original_report_status='failed',
        acceptance=proof['status'],entry_epoch=138,offline_epoch=139,normal_close=NORMAL_CLOSE,
        pocket=pets,stored=[],first_sql_serial_baseline=True,prior_serial_continuity_verified=False), public, copy.deepcopy(stored)


def read_baseline():
    report,_=read_json(ROOT/REPORT,8*1024*1024,REPORT_SHA)
    proof,_=read_json(ROOT/ROOT_PROOF,transport.MAX_REPORT_BYTES,ROOT_PROOF_SHA)
    terminal,_=read_json(ROOT/OFFLINE,transport.MAX_REPORT_BYTES,OFFLINE_SHA)
    summary,public,stored=baseline(report,proof,terminal)
    return summary,terminal,public,stored


def read_offline(args, terminal):
    require(args.offline_state_sha256==OFFLINE_SHA,'Pinned latest offline SHA required')
    state,digest=read_json(args.offline_state,transport.MAX_REPORT_BYTES,OFFLINE_SHA)
    validate_offline(state)
    require(exact(state,terminal),'Full latest terminal bytes/state required')
    return digest


def persistent_epoch():
    value,digest=read_json(ROOT/REGISTRY,REGISTRY_MAX_BYTES)
    value=_validate_registry(value)
    require(value['epoch_state']=='ready' and exact(value['epoch_high_water'],139),
        'Persistent registry must remain139/ready')
    return dict(epoch_high_water=139,epoch_state='ready',sha256=digest)


def console_stream(credentials):
    return shared.ConsoleStream(credentials,remote=REMOTE)


def run_console(credentials,before_query,observe,result,checkpoint):
    return shared.run_console(credentials,before_query,observe,result,checkpoint,
        query_plan=QUERY_PLAN,stream_factory=console_stream)


def observation(step,frame,value):
    """Retain bounded raw numeric frames, including NULL and partial row widths."""
    result=dict(result_frame=frame,row_count=len(value) if type(value) is list else None,rows=None)
    # Transport is capped at 128KiB. Never persist arbitrary console text.
    if type(value) is not list or len(value)>128:return result
    if not all(type(row) is list and len(row)<=16 and all(n is None or type(n) is int
            and -2**63<=n<2**64 for n in row) for row in value):return result
    serial_column=5 if step.startswith('identity_') else 0 if step in ('pocket','stored') else None
    result['rows']=[[str(n) if i==serial_column and type(n) is int else n
        for i,n in enumerate(row)] for row in value]
    return result


def validate_output(path):
    output=prior.validate_output(path)
    relative=output.relative_to((ROOT/'var').resolve())
    require(relative.parts[0].startswith('t534-'),'Fresh var/t534-* report required')
    return output


def source_fingerprints():
    result={p:sha(prior.no_symlink(ROOT/p).read_bytes()) for p in SOURCE_NAMES}
    require(all(result[p]==digest for p,digest in PINS.items()),'Pinned T531 evidence differs')
    return result


def verify_source_commit(commit,sources):
    require(type(commit) is str and re.fullmatch('[0-9a-f]{40}',commit),'Full source commit required')
    def git(*args):
        p=subprocess.run(['git','-C',str(ROOT),*args],capture_output=True,timeout=10)
        require(p.returncode==0,'Source Git check')
        return p.stdout
    require(git('rev-parse','HEAD').decode().strip()==commit,'Source HEAD differs')
    require(set(sources)==set(SOURCE_NAMES),'Source inventory differs')
    tracked=set(git('ls-files','-z','--',*SOURCE_NAMES).decode().split('\0'))
    require(set(sources)<=tracked,'Tracked sources required')
    for name,digest in sources.items():
        require(sha(git('show',commit+':'+name))==digest,'Committed bytes differ')


def inspect_save(result, args, sources, terminal, actual_public, actual_storage_state, checkpoint=lambda:None):
    credentials = {};data={};metadata=[]
    def guard():
        require(source_fingerprints() == sources, 'Source drift')
        p = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'],capture_output=True, timeout=10)
        require(p.returncode == 0 and p.stdout.decode().strip() == args.source_commit, 'Source HEAD drift')
    def sample():
        guard()
        read_offline(args, terminal)
        registry = persistent_epoch()
        if 'registry_before' in result:
            require(registry == result['registry_before'], 'Persistent registry bytes drift')
        else:
            result['registry_before'] = registry
        guard()
        result.setdefault('local_guard_samples', []).append(dict(registry,
            checked_utc=datetime.now(timezone.utc).isoformat(), offline_file_sha256=args.offline_state_sha256))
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
        elif step in ('role_schema','pet_schema'):
            tables=('u_hero',) if step=='role_schema' else ('u_hench_1','u_store_hench_1')
            validated=model.validate_metadata(value,tables)
            metadata.extend(dict(table=t,column=c,**v) for (t,c),v in validated.items())
            result['metadata']=metadata
        elif step=='identity_before':model.identity(value)
        elif step in ('counts_before','counts_after'):model.counts(value)
        elif step=='pocket':model.rows(value,4,23)
        elif step=='stored':model.rows(value,3,60)
        elif step=='identity_after':
            result['comparison']=model.compare(data, actual_public, actual_storage_state)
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
    finally:
        credentials.clear()
        result['source_sha256_end']=source_fingerprints()
        p=subprocess.run(['git','-C',str(ROOT),'rev-parse','HEAD'],capture_output=True,timeout=10)
        result['source_commit_end']=p.stdout.decode().strip() if p.returncode==0 else None
        result['source_hashes_stable']=(result['source_sha256_end']==sources and result['source_commit_end']==args.source_commit)
        require(result['source_hashes_stable'],'Final source drift')



def argument_parser():
    parser = prior.SafeParser(description=__doc__, allow_abbrev=False)
    for name in ('print-source-digest', 'read-only', 'exclusive-root-lease', 'gateway-stopped',
                 'baseline-unchanged-attested', 'execute-fixed-query', 'preflight-only'):
        parser.add_argument('--'+name, action='store_true')
    for name in ('source-commit', 'source-digest', 'offline-state-sha256'):
        parser.add_argument('--'+name)
    for name in ('setup-doc', 'output', 'offline-state'):
        parser.add_argument('--'+name, type=Path)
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
        require(all(v for k, v in vars(args).items() if k not in ('print_source_digest', 'preflight_only')),
                'All root opt-ins required')
        require(all(re.fullmatch('[0-9a-f]{64}', v) for v in (args.source_digest, args.offline_state_sha256)),
                'Source and offline SHA format')
        output = validate_output(args.output)
        prior.no_symlink(args.setup_doc)  # Path check only, never read credentials in preflight.
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Reviewed source digest')
        verify_source_commit(args.source_commit, sources)
        selected_baseline, terminal, actual_public, actual_storage_state = read_baseline()
        read_offline(args, terminal)
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed', network_access=False,
                credentials_loaded=False, registry_access=False, output_created=False)))
            return 0
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed')))
        return 1
    result = dict(tool='T534', schema_version=1, status='running', read_only=True,
        fixed_target=dict(name=model.NAME, slot=model.SLOT, type=0), baseline=selected_baseline,
        baseline_report_sha256=REPORT_SHA, baseline_root_proof_sha256=ROOT_PROOF_SHA,
        baseline_unchanged_attested=True, exclusive_root_lease_attested=True, gateway_stopped_attested=True,
        fixed_selects_authorized=True, lock_acquired=False, source_commit=args.source_commit,
        source_digest=args.source_digest, source_sha256_start=sources,
        offline_evidence=dict(kind='pinned_historical_T531_terminal', epoch=139, close_epoch=138,
                             retry=0, sha256=args.offline_state_sha256, live_http_sample=False),
        selected_fields_match=False, inspection_complete=False,
        comparison_provisional_until_normal_logout=True, console_logged_out=True,
        queries_dispatched=0, maximum_queries=len(QUERY_PLAN), query_sha256=[sha(q.encode()) for q in QUERIES],
        retries=0, game_actions=False, service_process_access=False, gateway_access=False,
        persistence='partial_field_observation', limits=LIMITS, maximum_console_sessions=1,
        console_sessions_started=0, console_completed_steps=0, root_action_required=False,
        observed_start_utc=datetime.now(timezone.utc).isoformat())
    writer = ReportWriter(output)
    try:
        writer.write(result)
        with prior.total_deadline():
            inspect_save(result, args, sources, terminal, actual_public, actual_storage_state, lambda:writer.write(result))
    except Exception:
        result.update(status='failed', error='inspection_failed', selected_fields_match=False,
                      inspection_complete=False, comparison_provisional_until_normal_logout=True)
    result['root_action_required'] = result['console_logged_out'] is not True
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        writer.write(result)
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed')))
        return 1
    print(json.dumps({k: result[k] for k in ('status', 'selected_fields_match', 'console_logged_out', 'root_action_required')}))
    return 0 if result['inspection_complete'] and result['selected_fields_match'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
