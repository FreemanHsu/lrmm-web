"""T383 root-only fixed nine-SELECT check after an actual confirmed T379 sale.

Import/help/digest are offline. No arbitrary SQL, game action or retry.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys
import check_pet_management_save as previous
import shop_sale_save_model as model

ROOT = Path(__file__).resolve().parents[1]
transport, prior = previous.transport, previous.prior
live = model.live
require, sha = prior.require, prior.sha
QUERY_PLAN, QUERIES = transport.QUERY_PLAN, transport.QUERIES
run_console, load_credentials = transport.run_console, transport.load_credentials
strict_offline, expected_offline = transport.strict_offline, transport.expected_offline
offline_state, freshness = previous.offline_state, previous.freshness
total_deadline, read_report = transport.total_deadline, previous.read_report
PRIOR_SQL = 'docs/evidence/t370-pet-management-save-01.json'
PINS = {PRIOR_SQL: model.PRIOR_SQL_SHA256}
OWN = ('tools/check_shop_sale_save.py', 'tools/shop_sale_save_model.py',
       'tests/unit/test_shop_sale_save_model.py', 'tests/unit/test_shop_sale_save_driver.py',
       'docs/tasks/T383-sale-save.md')


def source_fingerprints():
    result = previous.source_fingerprints()
    result.update(live.hashes())
    for path in (*OWN, *PINS):
        result[path] = sha(prior.no_symlink(ROOT/path).read_bytes())
    require(all(result[p] == h for p,h in PINS.items()), 'Fixed history changed')
    return result


def read_evidence(path, wanted):
    return {PRIOR_SQL:read_report(ROOT/PRIOR_SQL, PINS[PRIOR_SQL]),
            'sale':read_report(path, wanted)}


def validate_sale_report(report, expected, operation_sha):
    require(report['tool'] == 'T379' and report['status'] == 'observed'
        and report['synthetic_events'] is False and report['errors'] == []
        and not any(report.get(k) for k in ('error','cleanup_error','final_integrity_error','root_action_required'))
        and all(report.get(k) is True for k in ('actual_game_server','sale_confirmed','cancel_zero_post',
            'refresh_zero_action','other_assets_unchanged','source_hashes_stable','assets_stable','ended_offline',
            'original_reward_unchanged','uid_is_root_attestation','exclusive_root_lease_attested',
            'loaded_source_attested_by_root','process_identity_is_root_attestation')),
        'Actual completed T379 report required')
    require(report['fixed_target'] == prior.FIXED_TARGET and type(report['expected_uid']) is int
        and report['expected_uid'] == 1 and report['gateway_owner_cwd'] == str(ROOT)
        and type(report['gateway_owner_pid']) is int and report['gateway_owner_pid'] > 0
        and report['original_reward_operation_sha256'] == report['original_reward_operation_sha256_after']
            == live.OPERATION_SHA, 'Fixed identity/reward provenance differs')
    before, after = model.management.public(report['before_public']), model.management.public(report['after_public'])
    live.compare_assets(before, after, submitted=True, confirmed=True)
    require(model.pocket._equal(after, report['last_public']), 'Last actual sale public differs')
    epoch = after['epoch']
    require(expected == expected_offline(epoch+1, epoch)
        and report['expected_offline_epoch'] == epoch-1
        and report['owned_close_identity'] == dict(connection_epoch=epoch,last_public_epoch=epoch,zone_connections=1)
        and report['closes'] == [dict(epoch=epoch,complete=True,roles=['login','manager','zone'])],
        'Same-entry normal close required')
    terminal = report['last_terminal_state']
    strict_offline(terminal, expected)
    require(terminal['world'] is None and terminal['character_selection'] is None and terminal['pending'] is None
        and terminal['transport']['zone_connections'] == 0 and terminal['transport']['handoffs'] == [],
        'Normal offline terminal required')
    paths = ['/api/login','/api/characters/select',live.OPEN,live.SELL,'/api/logout']
    transport.request_trace(report, paths, ['login','select','open','sell','logout'])
    posts = [r['body'] for r in report['requests'] if r['method']=='POST']
    require(posts[0] == {'select_character':True} and posts[4] == {}
        and posts[1] == dict(epoch=epoch,selection_id=posts[1]['selection_id'],slot=1,name='1707120701')
        and type(posts[1]['selection_id']) is int and posts[1]['selection_id'] > 0,
        'Fixed login/selection/logout bodies required')
    npc, service = report['target_npc'], report['service_offer']
    require(type(npc['id']) is int and 0 <= npc['id'] <= 63
        and npc == dict(key=f"5:{npc['id']}",id=npc['id'],resource=90,cell=[100,104]), 'NPC90 differs')
    live.offer(dict(shop_sale_session=dict(pending=None,uncertain=False,offer=service)),npc,posts[2]['request_id'])
    for path, body in zip((live.OPEN,live.SELL), posts[2:4]):
        require(live.intent(path,body,epoch,npc,before,service) == report['intents'][path], 'Actual intent differs')
    body = posts[3]
    receipt = dict(kind='shop_sell_one',request_id=body['request_id'],epoch=epoch,item_slot=3,
        item=5904,quantity=1,item_count_before=1,offer={k:service[k] for k in ('npc','mode','sell_type','sell_ratio')},
        base_price=550,revenue=275,gold_before=0,expected_gold_after=275,status='confirmed',
        inventory_observed=True,gold_received=True,npc_key=body['npc_key'],npc_resource=90,
        service_request_id=body['service_request_id'],service_revision=body['revision'])
    require(type(operation_sha) is str and re.fullmatch('[0-9a-f]{64}',operation_sha)
        and live.digest(receipt) == operation_sha, 'Explicit actual operation digest differs')
    confirmation = report['confirmation']
    refreshed = report['refresh_confirmation']
    require(confirmation['receipt'] == receipt
        and {k:v for k,v in refreshed.items() if k != 'packet_counts_after'}
            == {k:v for k,v in confirmation.items() if k != 'packet_counts_after'}
        and confirmation['full_same_entry_pet_bytes'] == 720 and confirmation['other_assets_unchanged'] is True
        and confirmation['ordered_85_then_be_by_frozen_authoritative_observer'] is True,
        'Bound actual confirmed receipt required')
    first, last = confirmation['packet_counts_before'], confirmation['packet_counts_after']
    require(first == report['counts_before'], 'Pre-send counts differ')
    live.audit(dict(packet_counts=first),opened=True,complete=True)
    live.audit(dict(packet_counts=last),opened=True,sold=True,complete=True)
    live.audit(dict(packet_counts=refreshed['packet_counts_after']),opened=True,sold=True,complete=True)
    for key in set(last)|set(refreshed['packet_counts_after']):
        if key.startswith('zone:') and key != 'zone:send:None':
            require(last.get(key,0) == refreshed['packet_counts_after'].get(key,0), 'Refresh changed Zone packets')
    for key in ('zone:send:158','zone:receive:133','zone:receive:190'):
        require(last.get(key,0)-first.get(key,0) == 1, 'Unique 9E/85/BE proof required')
    owned, sale = report['last_owned_observation'], report['last_sale_observation']
    require(owned['epoch'] == sale['epoch'] == epoch and owned['phase'] == sale['phase'] == 'online'
        and owned['ready'] is True and sale['ready'] is True
        and model.pocket._equal(dict(owned['public'],epoch=epoch),after)
        and owned['operation'] is None and owned['scroll_operation'] is None
        and sale['shop_sale_operation'] == receipt and sale['shop_sale_operations'] == [receipt]
        and sale['packet_counts'] == owned['packet_counts'] == terminal['packet_counts'],
        'Final actual owned observations differ')
    for key in set(last)|set(terminal['packet_counts']):
        if key.startswith('zone:') and key != 'zone:send:None':
            require(last.get(key,0) == terminal['packet_counts'].get(key,0), 'Unexpected post-sale Zone packets')
    require(report['original_receipt_before'] == report['original_receipt_last'], 'Reward receipt changed')
    return dict(before=before,after=after)


def validate_evidence(evidence, sources, commit, expected, loaded_commit, now, operation_sha):
    require(set(evidence) == {PRIOR_SQL,'sale'} and sha(evidence[PRIOR_SQL]) == PINS[PRIOR_SQL],
            'Pinned historical SQL required')
    frozen = transport.git_fingerprints(commit,sources)
    require(set(OWN)|set(PINS)|set(live.OWN)|live.PRODUCTION <= frozen.keys()
        and all(sources[p] == h for p,h in frozen.items()), 'Current source freeze differs')
    report = json.loads(evidence['sale'],object_pairs_hook=transport.unique_pairs)
    current = validate_sale_report(report, expected, operation_sha)
    require(set(live.OWN)|live.PRODUCTION <= report['tool_tracked_tree_sha256'].keys(),
            'Actual sale source inventory required')
    previous.previous.historical_sources(report,report['commit_start'],sources,
        loaded_commit=loaded_commit,current=True)
    # Compare report validator/producer code against the actual sale commit,
    # even if the SQL driver was committed later.
    require(all(sources[p] == report['source_sha256_start'].get(p) for p in live.OWN),
            'Sale producer code changed since actual operation')
    freshness(report,now)
    prior_end = datetime.fromisoformat(json.loads(evidence[PRIOR_SQL])['observed_end_utc'])
    start,end = transport.report_times(report)
    require(prior_end <= start <= end <= now, 'Sale must follow historical SQL')
    model.history(evidence[PRIOR_SQL],current['before'],current['after'])
    return current,report


# T370's bounded adapter is retained explicitly, changing only the pure model
# call. Shared console/credential/schema functions are reused without rebinding.
def inspect_save(result, sources, setup_doc, expected, current, evidence, evidence_guard):
    credentials, index = {}, 0

    def sample():
        require(source_fingerprints() == sources, 'Source drift')
        evidence_guard()
        state = strict_offline(offline_state(), expected)
        require(source_fingerprints() == sources, 'Source drift')
        result.setdefault('offline_samples', []).append(state)

    def query(step):
        nonlocal index
        require(index < len(QUERY_PLAN) and QUERY_PLAN[index][0] == step, 'Fixed query order required')
        _, sql, key = QUERY_PLAN[index]
        sample()
        result.update(query_step=step, console_logged_out=False)
        index += 1
        result['queries_dispatched'] = index  # Consume BEFORE dispatch, never retry.
        try:
            reply = run_console(dict(credentials, query=sql))
            require(type(reply) is dict and set(reply) == {'read_only', 'console_logged_out',
                'npc_columns', 'tabular_rows'} and reply['read_only'] is True
                and reply['console_logged_out'] is True, 'Read/logout not confirmed')
            result['console_logged_out'] = True
        except transport.ConsoleFailure as exc:
            result['console_diagnostic'] = exc.diagnostic
            result['console_logged_out'] = exc.diagnostic['console_logged_out']
            raise
        finally:
            sample()
        require(type(reply['npc_columns']) is list and len(reply['npc_columns']) <= 128
                and type(reply['tabular_rows']) is list and len(reply['tabular_rows']) <= 1866,
                'Unexpected transport capacity')
        return reply[key]

    try:
        sample()  # Source/evidence/strict offline gates precede any credential read.
        credentials = load_credentials(setup_doc)
        tables = query('tables')
        model.validate_tables(tables)
        metadata = model.split_metadata_group(query('schemas'))
        model.validate_metadata(metadata)
        before = query('counts_before')
        counts = transport.model.validate_counts(before)
        rows = {}
        for table in model.TABLES:
            value = query('data_' + table)
            width = len(transport.model.COLUMNS[table]) + (2 if table == 'u_hero' else 1)
            require(len(value) == counts[table] and all(type(row) is list and len(row) == width
                and all(type(n) is int and 0 <= n < 2**64 for n in row) for row in value),
                'Missing, NULL, invalid or truncated numeric row')
            rows[table] = value
        after = query('counts_after')
        comparison = model.compare_sale_save(current['before'], current['after'],
            prior_sql_report_bytes=evidence[PRIOR_SQL], table_rows=tables, metadata=metadata,
            rows=rows, counts_before=before, counts_after=after)
        sample()
        require(index == len(QUERY_PLAN) and comparison['persistence'] == 'partial_field_observation'
            and comparison['state'] in ('compared_fields_match', 'mismatch'), 'Incomplete or invalid comparison')
        result.update(status='selected_fields_observed', comparison=comparison,
            selected_fields_match=comparison['state'] == 'compared_fields_match',
            metadata=metadata, counts_before=before, counts_after=after,
            source_sha256_end=sources, inspection_complete=True)
    finally:
        credentials.clear()


def argument_parser():
    parser = prior.SafeParser(description=__doc__,allow_abbrev=False)
    for name in ('exclusive-root-lease','loaded-source-attested','read-only','print-source-digest'):
        parser.add_argument('--'+name,action='store_true')
    for name in ('source-digest','source-commit','loaded-gateway-commit','sale-sha256','sale-operation-sha256'):
        parser.add_argument('--'+name)
    for name in ('setup-doc','output','sale-report'):
        parser.add_argument('--'+name,type=Path)
    for name in ('expected-offline-epoch','expected-close-epoch'):
        parser.add_argument('--'+name,type=int)
    return parser


def main(argv=None):
    try:
        raw = list(sys.argv[1:] if argv is None else argv)
        flags = [v.split('=',1)[0] for v in raw if v.startswith('--')]
        require(len(flags) == len(set(flags)), 'Duplicate options refused')
        args = argument_parser().parse_args(raw)
        options = vars(args).copy(); options.pop('print_source_digest')
        if args.print_source_digest:
            require(not any(options.values()), 'Mixed digest mode refused')
            print(prior.source_digest(source_fingerprints()))
            return 0
        require(all(options.values()), 'All root execution opt-ins required')
        require(re.fullmatch('[0-9a-f]{64}',args.source_digest)
            and re.fullmatch('[0-9a-f]{40}',args.source_commit)
            and re.fullmatch('[0-9a-f]{40}',args.loaded_gateway_commit), 'Explicit source freeze required')
        expected = expected_offline(args.expected_offline_epoch,args.expected_close_epoch)
        output = prior.validate_output(args.output)
        prior.no_symlink(args.setup_doc)
        evidence = read_evidence(args.sale_report,args.sale_sha256)
        sources = source_fingerprints()
        require(prior.source_digest(sources) == args.source_digest, 'Reviewed sources differ')
        current,report = validate_evidence(evidence,sources,args.source_commit,expected,
                                           args.loaded_gateway_commit,datetime.now(timezone.utc),args.sale_operation_sha256)
    except Exception:
        print(json.dumps(dict(status='refused',error='preflight_failed')))
        return 1
    result = dict(tool='T383',status='running',read_only=True,uid=1,slot=1,
        serial=str(transport.model.SERIAL),selected_fields_match=False,inspection_complete=False,
        persistence='partial_field_observation',game_actions=False,retries=0,
        exclusive_root_lease_attested=True,loaded_source_attested_by_root=True,lock_acquired=False,
        source_sha256_start=sources,source_digest=args.source_digest,source_commit_attested=args.source_commit,
        evidence_sha256=dict(PINS,sale=args.sale_sha256),
        observation_commit=report['commit_start'],loaded_gateway_commit=args.loaded_gateway_commit,
        loaded_gateway_sha256=report['loaded_gateway_sha256'],
        loaded_gateway_provenance='root_attestation_and_local_git_byte_comparison_not_process_self_proof',
        original_reward_operation_sha256=report['original_reward_operation_sha256'],
        current_public=current['after'],current_starter_snapshot_available=False,
        sale_operation_sha256=args.sale_operation_sha256,
        sale_receipt=report['confirmation']['receipt'],browser_reentry_verified=False,
        expected_offline=expected,console_logged_out=True,queries_dispatched=0,
        maximum_queries=len(QUERY_PLAN),query_sha256=[sha(sql.encode()) for sql in QUERIES],
        total_timeout_seconds=prior.TOTAL_TIMEOUT_SECONDS,maximum_console_bytes=transport.MAX_CONSOLE_BYTES,
        observed_start_utc=datetime.now(timezone.utc).isoformat(),
        limits=['Only the actual SHA-bound T379 confirmed sale and normal close authorize this comparison.',
                'Browser reentry after sale is not verified by SQL or same-entry browser reload.',
                'Selected SQL fields only; no full-record database mapping or permanent wire identity.',
                'Separate SELECTs are not an atomic snapshot, save queue barrier or crash durability proof.',
                'Root must independently attest current loaded process and exclusive ownership.'])
    try:
        def guard():
            require(read_evidence(args.sale_report,args.sale_sha256) == evidence, 'Evidence changed')
            freshness(report,datetime.now(timezone.utc))
        with total_deadline():
            inspect_save(result,sources,args.setup_doc,expected,current,evidence,guard)
    except Exception:
        result.update(status='failed',error='inspection_failed',selected_fields_match=False,
            inspection_complete=False,root_action_required=not result['console_logged_out'])
    result['observed_end_utc'] = datetime.now(timezone.utc).isoformat()
    try:
        output = prior.validate_output(output)
        output.parent.mkdir(parents=True,exist_ok=True)
        with output.open('x') as stream:
            stream.write(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    except Exception:
        print(json.dumps(dict(status='failed',error='output_failed')))
        return 1
    print(json.dumps({k:result[k] for k in ('status','read_only','selected_fields_match')}))
    return 0 if result['inspection_complete'] and result['selected_fields_match'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
