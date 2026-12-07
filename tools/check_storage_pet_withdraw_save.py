"""T541 post-withdrawal selected pet SQL/serial observation; root-only execution.

One fixed nine-SELECT console, no retry; offline preflight/help/digest.
SQL continuity never confirms the old single-domain withdrawal receipt.
"""
from datetime import datetime, timezone
import copy
import json
from pathlib import Path
import re
import subprocess
import sys
import check_storage_pet_recovery_save as previous

ROOT = Path(__file__).resolve().parents[1]
shared, framework, model = previous.shared, previous.framework, previous.model
configuration, transport, prior = previous.configuration, previous.transport, previous.prior
require, sha = previous.require, previous.sha
exact, read_json = previous.exact, previous.read_json
_validate_registry, REGISTRY_MAX_BYTES = previous._validate_registry, previous.REGISTRY_MAX_BYTES
ReportWriter, observation = previous.ReportWriter, previous.observation
QUERY_PLAN, QUERIES, REMOTE = previous.QUERY_PLAN, previous.QUERIES, previous.REMOTE
REGISTRY, PUBLIC_FIELDS = previous.REGISTRY, previous.PUBLIC_FIELDS
REPORT = 'docs/evidence/t539-pet-withdraw-recovery-01/report.json'
REPORT_SHA = 'ea1a3029ccfb0111e68bbfb8b65675d27629f51384b5c25119e0b2d516042f4b'
CUT = 'docs/evidence/t539-pet-withdraw-recovery-01/cut.json'
CUT_SHA = '7d732aea572a214039b189b16564a0b2ca26db6177385158c3c86b779baf0aa5'
EVENTS = 'docs/evidence/t539-pet-withdraw-recovery-01/events.ndjson'
EVENTS_SHA = 'a05b973f4efa91f096906c74928fe71ad5468a790d473c81f8d6e6fcb7b4f000'
ROOT_PROOF = 'docs/evidence/t539-root-verification.json'
ROOT_PROOF_SHA = 'a52a2d16df06aa6082482747f00b9af0542e367f576e113a0112a33005f58340'
OFFLINE = 'docs/evidence/t539-offline-final-state.json'
OFFLINE_SHA = '9c62065602d15be99db84c72f68946f020e2f1315afc446df793a25e2eb4e8b4'
BASELINE_COMMIT = 'f157f6275ac801614994bb879012f9e4992050b8'
PREVIOUS_REPORT = 'docs/evidence/t538-pet-recovery-save-01.json'
PREVIOUS_REPORT_SHA = '06ed4df4a02a208184c8170e30839d16b480760fd12c554c6baf0f6d177b1141'
PREVIOUS_PROOF = 'docs/evidence/t538-root-verification.json'
PREVIOUS_PROOF_SHA = '588364878cab6a85062f71ed59ff41e9eb3fa773987986703796b2fe26f8a9ac'
PREVIOUS_COMMIT = 'b3b457430e927eea8ab98e38e1f2e5495a4e32cb'
REQUEST_ID = 'baad66be-c3e4-4e75-b9e8-7831e691ba6e'
OFFLINE_EPOCH, CLOSE_EPOCH = 145, 144
NORMAL_CLOSE = dict(epoch=144, complete=True, roles=['login', 'manager', 'zone'])
OWN = ('tools/check_storage_pet_withdraw_save.py', 'tests/unit/test_storage_pet_withdraw_save_driver.py',
       'docs/tasks/T541-storage-pet-withdraw-save.md')
PINS = dict(previous.PINS, **{REPORT:REPORT_SHA, CUT:CUT_SHA, EVENTS:EVENTS_SHA,
    ROOT_PROOF:ROOT_PROOF_SHA, OFFLINE:OFFLINE_SHA,
    PREVIOUS_REPORT:PREVIOUS_REPORT_SHA, PREVIOUS_PROOF:PREVIOUS_PROOF_SHA})
SOURCE_NAMES = tuple(sorted(set(previous.SOURCE_NAMES) | set(OWN) | set(PINS)))
# Actual pinned report is 2,434,096 bytes; only this input gets a 3 MiB cap.
REPORT_MAX_BYTES = 3*1024*1024
LIMITS = [
    'Fixed name1707120702/slot2/type0; account resolved only inside SQL, never output.',
    'Exactly nine bounded SELECTs; actual three-table metadata and unique shard1 identity gate before pet reads.',
    'T539 full before_normal_close public/catalog; pinned historical offline145/normal close144/retry1, no live HTTP.',
    'Root exclusive lease/stopped gateway/unchanged assets are attestations, not locks or process checks.',
    'Root must check owned gateway and five ports; read-only registry145/ready byte guard cannot exclude external writers.',
    'One fresh console, zero retries; each dispatch and numeric result checkpointed before validation.',
    'Provisional until all nine results, normal console logout and final local guards; unknown logout requires root action.',
    'T538 actual five-pocket/store0 numeric sample anchors selected SQL serial/layout/resource continuity.',
    'Old withdrawal remains unconfirmed/prior_session source=false/destination=true; SQL never supplies missing ACK.',
    'No full growth/equipment/duration or other-assets SQL, wire permanent serial binding, atomic snapshot, queue barrier or crash durability.'
]


def validate_offline(state):
    require(type(state) is dict and state.get('mode')=='standalone'
        and state.get('phase')=='offline' and state.get('ready') is False
        and state.get('connected') is False and exact(state.get('epoch'),OFFLINE_EPOCH)
        and exact(state.get('retry'),1)
        and all(k in state and state[k] is None for k in ('world','pending','character_selection')),
        'Actual T539 offline145/retry1 required')
    require(exact(state.get('transport'), dict(last_close=NORMAL_CLOSE,manager_login_result=None,
        zone_port=None,zone_connections=0,handoffs=[])), 'Complete normal close144 required')
    require(state.get('storage_pet_operation') is None and exact(state.get('storage_pet_operations'),[]),
        'Normal logout clears pet receipt')
    return state


def old_receipt(op, *, cut=False):
    require(op['kind']=='storage_pet' and op['request_id']==REQUEST_ID and op['direction']=='withdraw'
        and exact(op['source_slot'],0) and exact(op['target_slot'],5) and exact(op['epoch'],143)
        and op['source_observed'] is False and op['destination_observed'] is True
        and op['status']==('pending' if cut else 'unconfirmed')
        and (cut or op['prior_session'] is True), 'Original single-domain receipt required')


def baseline(report, proof, terminal, cut):
    require(report['tool']=='T539' and report['status']=='passed' and report['actual_game_server'] is True
        and report['synthetic_events'] is False and report['persistence_sql_verified'] is False
        and report['root_action_required'] is False
        and all(report[k] is True for k in ('ended_offline','normal_close_verified','source_hashes_stable','final_budget_verified','attempted'))
        and report['commit_start']==report['commit_end']==BASELINE_COMMIT
        and exact(report['source_sha256_start'],report['source_sha256_end']), 'Actual T539 provenance required')
    require(proof['status']=='verified_single_pet_withdraw_recovery' and proof['source_commit']==BASELINE_COMMIT
        and exact(proof['files_sha256'],{'report.json':REPORT_SHA,'cut.json':CUT_SHA,'events.ndjson':EVENTS_SHA})
        and all(proof[k] is True for k in ('source_git_verified','source_current_verified',
            'remaining_five_full_pet_rows_exact','non_target_public_assets_exact',
            'target_reentry_nonaddress118bytes_equal','owned_forward_wrapper_exited','five_ports_free'))
        and proof['source_observed'] is False and proof['destination_observed'] is True
        and proof['old_receipt']=='unconfirmed/prior_session' and proof['request_id']==REQUEST_ID
        and exact(proof['entry_epochs'],[143,144]) and exact(proof['offline_epoch'],OFFLINE_EPOCH)
        and exact(proof['normal_close'],NORMAL_CLOSE) and exact(proof['actual_command_exit_code'],0)
        and proof['sql_save_verified'] is False and proof['permanent_serial_continuity_verified'] is False,
        'Root actual withdrawal recovery acceptance required')
    require(exact(report['cut'],cut) and exact(cut['epoch'],143)
        and cut['boundary']=='post_production_apply_before_next_buffered_frame'
        and exact(cut['receive_sequence'],19) and exact(cut['write_barrier'],18)
        and cut['body_hex'].startswith('670105'), 'Pinned production post-67 cut required')
    old_receipt(cut['operation'],cut=True)
    require(exact(report['intent'],cut['source_intent']) and report['intent']['request_id']==REQUEST_ID
        and exact(report['withdraw_retry'],0) and exact(report['send_epochs'],[143])
        and exact(report['f7_writes'],dict(open=2,withdraw=1,pet_detail=1))
        and exact(report['f7_completed_sends'],report['f7_writes'])
        and exact(report['zone_sends'],{'105':2,'247':4}), 'Single withdrawal without replay required')
    selected_steps=[s for s in report['steps'] if s['step']=='before_normal_close']
    require(len(selected_steps)==1,'Unique before-normal-close state required')
    step=selected_steps[0];state=step['state'];world=state['world']
    session=state['storage_session'];stored=session['state']
    require(state['mode']=='standalone' and state['phase']=='online' and state['connected'] is True
        and state['ready'] is True and exact(state['epoch'],CLOSE_EPOCH) and exact(state['retry'],1)
        and state['character_selection'] is None and state['pending'] is None
        and exact(state['transport']['zone_connections'],1),'Complete owned epoch144 required')
    selected=[r for r in state['characters'] if exact(r.get('slot'),2)]
    require(len(selected)==1 and selected[0]['name']==model.NAME and exact(selected[0]['type'],0)
        and world['player']['name']==model.NAME and exact(world['player']['type'],0)
        and type(world['player']['entity_id']) is int and world['player']['entity_id']>0,'Actual slot2/player required')
    require(all(world[k] is True for k in PUBLIC_FIELDS[-3:]) and world['map']==state['map']=='057',
        'Complete public projection required')
    public=copy.deepcopy({k:world[k] for k in PUBLIC_FIELDS})
    non_target=copy.deepcopy(public);del non_target['pets']['1:5']
    require(exact(non_target,cut['source_public']),'Full non-target public and five original pet rows unchanged')
    old_receipt(state['storage_pet_operation']);old_receipt(step['operation'])
    require(exact(step['operation'],state['storage_pet_operation'])
        and exact(step['operations'],state['storage_pet_operations']),'Saved receipt differs')
    require(session['closed'] is False and session['uncertain'] is False and session['pending'] is None
        and type(session['session_id']) is str and bool(session['session_id'])
        and exact(stored['epoch'],CLOSE_EPOCH) and exact(stored['generation'],session['generation'])
        and stored['npc_key']==session['npc_key']=='5:15'
        and exact(stored['resource'],session['resource']) and exact(session['resource'],84),
        'Same owned storage directory required')
    pets=model._public_pets(public);store_pets=model._catalog_pets(stored)
    require(exact(pets,[dict(storage=1,slot=i,resource=r) for i,r in enumerate((208,208,208,341,327,278))])
        and exact(store_pets,[]) and exact(stored['pet_details'],{})
        and exact(stored['catalog']['pet_capacity'],60) and exact(stored['catalog']['item_capacity'],60)
        and exact(stored['catalog']['items'],{}) and exact(stored['catalog']['stored_gold'],4199999900)
        and exact(public['player']['gold'],9100),'Observed six-pocket/empty-store layout required')
    for pet in public['pets'].values():
        raw=pet['record_hex']
        require(type(raw) is str and re.fullmatch('[0-9a-f]{240}',raw)
            and sha(bytes.fromhex(raw))==pet['raw_hash']
            and bytes.fromhex(raw)[:2]==bytes((pet['storage'],pet['slot'])),'Complete original pet record required')
    source=cut['source_intent']['expected_source']
    require(type(source['record_hex']) is str and re.fullmatch('[0-9a-f]{240}',source['record_hex'])
        and sha(bytes.fromhex(source['record_hex']))==source['raw_hash']
        and source['record_hex'].startswith('0200'), 'Actual store0 source record required')
    target=public['pets']['1:5']['record_hex']
    require(target[4:]==source['record_hex'][4:]
        and target==report['recovered_comparison']['actual_record_hex']
        and exact(report['close'],NORMAL_CLOSE) and exact(report['terminal_state'],terminal),
        'Actual target nonaddress118 bytes and complete terminal source required')
    validate_offline(terminal)
    return dict(source_commit=BASELINE_COMMIT,original_report_status=report['status'],acceptance=proof['status'],
        entry_epoch=CLOSE_EPOCH,offline_epoch=OFFLINE_EPOCH,normal_close=NORMAL_CLOSE,pocket=pets,stored=store_pets,
        old_receipt=copy.deepcopy(step['operation']),prior_sql_report_sha256=PREVIOUS_REPORT_SHA),public,copy.deepcopy(stored)


def prior_sample(report, proof, public, stored, earlier):
    """Recompute T538 from its actual numeric frames and T535 actual projection."""
    require(report['tool']=='T538' and report['status']=='selected_fields_observed' and report['read_only'] is True
        and report['selected_fields_match'] is True and report['serial_continuity_match'] is True
        and report['inspection_complete'] is True and report['console_logged_out'] is True
        and report['comparison_provisional_until_normal_logout'] is False
        and report['root_action_required'] is False and report['source_hashes_stable'] is True
        and report['source_commit']==report['source_commit_end']==PREVIOUS_COMMIT
        and exact(report['source_sha256_start'],report['source_sha256_end'])
        and exact(report['queries_dispatched'],9) and exact(report['console_completed_steps'],9)
        and exact(report['console_sessions_started'],1) and exact(report['retries'],0)
        and exact(report['query_sha256'],[sha(q.encode()) for q in QUERIES]),'Actual prior nine-SELECT session required')
    require(proof['status']=='verified_pet_deposit_save_serial_continuity' and proof['source_commit']==PREVIOUS_COMMIT
        and proof['report_sha256']==PREVIOUS_REPORT_SHA
        and all(proof[k] is True for k in ('source_git_verified','source_current_verified','selected_fields_match',
            'normal_console_logout_verified','registry_current_unchanged','serial_continuity_verified'))
        and proof['old_receipt_confirmed'] is False and exact(proof['offline_epoch'],142)
        and exact(proof['actual_selects'],9) and exact(proof['actual_command_exit_code'],0),'Root prior SQL verification required')
    data={}
    require(set(report['step_observations'])=={n for n,_ in QUERY_PLAN},'Complete prior observations required')
    for step,_ in QUERY_PLAN:
        observed=report['step_observations'][step]
        require(observed['result_frame']=='complete' and type(observed['rows']) is list
            and exact(observed['row_count'],len(observed['rows'])),'Complete prior numeric frame required')
        data[step]=copy.deepcopy(observed['rows'])
        serial_column=5 if step.startswith('identity_') else 0 if step in ('pocket','stored') else None
        if serial_column is not None:
            for row in data[step]:
                value=row[serial_column]
                require(type(value) is str and re.fullmatch('[1-9][0-9]{0,19}',value),'Prior decimal serial required')
                row[serial_column]=int(value)
    selected=model.compare(data,public,stored)
    require(exact(selected,report['comparison']) and selected['selected_fields_match'] is True
        and exact(selected['counts'],dict(pocket=5,stored=1))
        and exact(selected['pocket'],proof['pocket']) and exact(selected['stored'],proof['stored']),
        'Prior raw numeric observations must reproduce accepted baseline')
    continuity=previous.serial_continuity(selected,earlier)
    require(continuity['match'] is True and exact(continuity,report['serial_continuity'])
        and continuity['previous_report_sha256']==proof['previous_report_sha256'],
        'Recomputed T534 to T538 continuity must match accepted prior evidence')
    return selected


def serial_continuity(current, historical):
    before=historical['pocket'];after=current['pocket'];store=current['stored']
    old_serials=[p['serial'] for p in before+historical['stored']]
    new_serials=[p['serial'] for p in after+store]
    target=[p for p in historical['stored'] if p['storage']==2 and p['slot']==0]
    require(len(target)==1,'Prior store0 target row required')
    checks=dict(character=exact(current['character'],historical['character']),
        five_pocket_rows=exact([p for p in after if p['slot']!=5],before),
        target_pocket5=exact([p for p in after if p['slot']==5],[dict(target[0],storage=1,slot=5)]),
        empty_store=exact(store,[]),serial_set_unchanged=set(old_serials)==set(new_serials),
        serials_unique=len(old_serials)==len(set(old_serials))==6 and len(new_serials)==len(set(new_serials))==6,
        count_transition=exact(historical['counts'],dict(pocket=5,stored=1))
            and exact(current['counts'],dict(pocket=6,stored=0)))
    return dict(match=all(checks.values()),checks=checks,previous_report_sha256=PREVIOUS_REPORT_SHA,
        previous_character=copy.deepcopy(historical['character']),before_counts=historical['counts'],
        after_counts=current['counts'],prior_target=copy.deepcopy(target[0]),
        old_receipt_confirmed=False,wire_permanent_serial_binding_verified=False)


def read_baseline():
    report,_=read_json(ROOT/REPORT,REPORT_MAX_BYTES,REPORT_SHA)
    proof,_=read_json(ROOT/ROOT_PROOF,transport.MAX_REPORT_BYTES,ROOT_PROOF_SHA)
    terminal,_=read_json(ROOT/OFFLINE,transport.MAX_REPORT_BYTES,OFFLINE_SHA)
    cut,_=read_json(ROOT/CUT,transport.MAX_REPORT_BYTES,CUT_SHA)
    with prior.no_symlink(ROOT/EVENTS).open('rb') as source:events=source.read(32769)
    require(len(events)<=32768 and sha(events)==EVENTS_SHA,'Pinned bounded recovery events required')
    summary,public,stored=baseline(report,proof,terminal,cut)
    old_report,_=read_json(ROOT/PREVIOUS_REPORT,transport.MAX_REPORT_BYTES,PREVIOUS_REPORT_SHA)
    old_proof,_=read_json(ROOT/PREVIOUS_PROOF,transport.MAX_REPORT_BYTES,PREVIOUS_PROOF_SHA)
    _,_,old_public,old_stored,earlier=previous.read_baseline()
    historical=prior_sample(old_report,old_proof,old_public,old_stored,earlier)
    return summary,terminal,public,stored,historical


def read_offline(args, terminal):
    require(args.offline_state_sha256==OFFLINE_SHA,'Pinned latest offline SHA required')
    state,digest=read_json(args.offline_state,transport.MAX_REPORT_BYTES,OFFLINE_SHA)
    validate_offline(state)
    require(exact(state,terminal),'Full latest terminal bytes/state required')
    return digest


def persistent_epoch():
    value,digest=read_json(ROOT/REGISTRY,REGISTRY_MAX_BYTES)
    value=_validate_registry(value)
    require(value['epoch_state']=='ready' and exact(value['epoch_high_water'],OFFLINE_EPOCH),
        'Persistent registry must remain145/ready')
    return dict(epoch_high_water=OFFLINE_EPOCH,epoch_state='ready',sha256=digest)


def console_stream(credentials):
    return shared.ConsoleStream(credentials,remote=REMOTE)


def run_console(credentials,before_query,observe,result,checkpoint):
    return shared.run_console(credentials,before_query,observe,result,checkpoint,
        query_plan=QUERY_PLAN,stream_factory=console_stream)


def validate_output(path):
    output=prior.validate_output(path)
    relative=output.relative_to((ROOT/'var').resolve())
    require(relative.parts[0].startswith('t541-'),'Fresh var/t541-* report required')
    return output


def source_fingerprints():
    result={p:sha(prior.no_symlink(ROOT/p).read_bytes()) for p in SOURCE_NAMES}
    require(all(result[p]==digest for p,digest in PINS.items()),'Pinned recovery/SQL evidence differs')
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


def inspect_save(result, args, sources, terminal, actual_public, actual_storage_state, historical, checkpoint=lambda:None):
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
            result['serial_continuity']=serial_continuity(result['comparison'], historical)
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
            serial_continuity_match=result['serial_continuity']['match'],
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
        selected_baseline, terminal, actual_public, actual_storage_state, historical = read_baseline()
        read_offline(args, terminal)
        if args.preflight_only:
            print(json.dumps(dict(status='preflight_passed', network_access=False,
                credentials_loaded=False, registry_access=False, output_created=False)))
            return 0
    except Exception:
        print(json.dumps(dict(status='refused', error='preflight_failed')))
        return 1
    result = dict(tool='T541', schema_version=1, status='running', read_only=True,
        fixed_target=dict(name=model.NAME, slot=model.SLOT, type=0), baseline=selected_baseline,
        baseline_report_sha256=REPORT_SHA, baseline_root_proof_sha256=ROOT_PROOF_SHA,
        baseline_unchanged_attested=True, exclusive_root_lease_attested=True, gateway_stopped_attested=True,
        fixed_selects_authorized=True, lock_acquired=False, source_commit=args.source_commit,
        source_digest=args.source_digest, source_sha256_start=sources,
        offline_evidence=dict(kind='pinned_historical_T539_terminal', epoch=OFFLINE_EPOCH, close_epoch=CLOSE_EPOCH,
                             retry=1, sha256=args.offline_state_sha256, live_http_sample=False),
        selected_fields_match=False, serial_continuity_match=False, inspection_complete=False,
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
            inspect_save(result, args, sources, terminal, actual_public, actual_storage_state, historical, lambda:writer.write(result))
    except Exception:
        result.update(status='failed', error='inspection_failed', selected_fields_match=False, serial_continuity_match=False,
                      inspection_complete=False, comparison_provisional_until_normal_logout=True)
    result['root_action_required'] = result['console_logged_out'] is not True
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        writer.write(result)
    except Exception:
        print(json.dumps(dict(status='failed', error='output_failed')))
        return 1
    print(json.dumps({k: result[k] for k in ('status', 'selected_fields_match', 'serial_continuity_match', 'console_logged_out', 'root_action_required')}))
    return 0 if result['inspection_complete'] and result['selected_fields_match'] and result['serial_continuity_match'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
