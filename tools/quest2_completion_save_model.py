"""T626 offline task2 completion model; no gameplay, credentials or SQL access."""
import copy
import re
import quest2_acceptance_save_model as accepted

safe, selected, public = accepted.safe, accepted.selected, accepted.public
require, exact = accepted.require, accepted.exact
NAME, SLOT, SERIAL = accepted.NAME, accepted.SLOT, accepted.SERIAL
QUERY_PLAN, WIDTHS = accepted.QUERY_PLAN, accepted.WIDTHS
identity, observation = accepted.identity, accepted.observation
HISTORICAL_REPORT = 'docs/evidence/t610-quest2-save-01.json'
HISTORICAL_SHA = '244fd8a949375e33ed7fac21c4106bde7d47b260576ca892a03c3ed7744b54b8'
HISTORICAL_START = 1796694080
SUCCESS_FLAGS = ('real_browser', 'ended_offline', 'normal_close_verified', 'source_hashes_stable',
    'protected_assets_verified', 'route_verified', 'recovery_verified', 'quest2_submission_confirmed',
    'cancel_zero_POST', 'same_session_refresh_zero_POST')
RECOVERY_FLAGS = ('real_browser', 'ended_offline', 'normal_close_verified', 'source_hashes_stable',
    'protected_assets_verified', 'completion_recovered', 'recovery_verified', 'same_session_refresh_zero_POST')
# Root-reviewed T615 actual02: failed diagnostic flags remain in that original report.
SUBMISSION_REPORT_SHA = 'e4d8e17a7a90eafb2d308604554ad946582f4c21a69a3d88917c575ea79fc589'
SUBMISSION_SOURCE_COMMIT = 'a0574a15830f3fde89f0f98988a2eb2e06316700'
PROOF_FLAGS = ('save_inspection_authorized', 'complete_final_public_snapshot_verified',
               'no_unresolved_economic_result', 'quest2_completion_confirmed')


def complete_state(state, quests):
    world = state['world']; player = world['player']
    require(state['mode'] == 'standalone' and state['phase'] == 'online'
        and state['connected'] is True and state['ready'] is True, 'Complete online public state')
    chosen = [c for c in state['characters'] if exact(c.get('slot'), SLOT)]
    require(len(chosen) == 1 and chosen[0]['name'] == NAME and exact(chosen[0]['type'], 0)
        and player['name'] == NAME and exact(player['type'], 0), 'Fixed slot2 identity')
    require(world['map'] == '017' and '0x68' in world['initial_sections']
        and world['quests_snapshot_complete'] is True and exact(world['quests'], quests)
        and selected.uint(player['gold']), 'Complete task/inventory/gold snapshot')
    public.resolved_operations(state)
    return public.inventory(world['inventory'])


def snapshot(report, offline_epoch, live_source_commit):
    recovery_only = report.get('tool') == 'T630'
    flags = RECOVERY_FLAGS if recovery_only else SUCCESS_FLAGS
    require(report.get('tool') in ('T615', 'T630') and report.get('status') == 'passed'
        and report.get('actual_game_server') is True and report.get('synthetic_events') is False
        and report.get('root_action_required') is False and exact(report.get('errors'), [])
        and all(report.get(k) is True for k in flags), 'Completed actual T615 or T630 required')
    require(type(live_source_commit) is str and re.fullmatch('[0-9a-f]{40}', live_source_commit)
        and report.get('source_commit') == live_source_commit, 'Explicit live source commit')
    finals = [s['state'] for s in report['steps'] if s.get('step') == 'before_normal_close']
    require(len(finals) == 1, 'Unique final complete snapshot')
    state = finals[0]; world = state['world']; bag = complete_state(state, {'1': 2, '2': 2})
    require(exact(state['epoch'], offline_epoch - 1)
        and exact(state['retry'], report['terminal_state']['retry'])
        and exact(state['transport']['zone_connections'], 1), 'Final restored connection binding')
    require(exact(report['close_identity'], dict(attempt=state['epoch'], public=state['epoch'],
        zones=1, retry=state['retry'])), 'Final owned close identity')
    recovery = report['recovery']
    receipt_flag = 'current_receipt_absent' if recovery_only else 'prior_receipt_unchanged'
    require(all(recovery.get(k) is True for k in ('fresh66_68_43', 'new43_preserves_task',
        receipt_flag, 'no_old_POST_replay'))
        and exact(recovery['public_epoch'], state['epoch'])
        and exact(recovery['new_attempt'], state['epoch']), 'Actual completed recovery required')
    if recovery_only:
        require('submit' not in report and 'submit_receipt' not in report,
            'T630 must not represent a new submission')
        action = report['historical_submission']
        require(action.get('report_sha256') == SUBMISSION_REPORT_SHA
            and action.get('source_commit') == SUBMISSION_SOURCE_COMMIT,
            'Root-reviewed original actual02 submission binding')
        for step in report['steps']:
            current = step.get('state')
            if type(current) is dict and current.get('phase') == 'online':
                require(current['quest_action']['operation'] is None,
                    'Fresh recovery session cannot acquire an old/current receipt')
        require(state['quest_action']['operation'] is None, 'Final current receipt absent')
    else:
        action = report['submit']
    before = action['before']; after = action['after']; body = action['body']
    receipt = action['receipt']; old = complete_state(before, {'1': 2, '2': 1})
    new = complete_state(after, {'1': 2, '2': 2})
    require((recovery_only or exact(receipt, report['submit_receipt'])) and receipt.get('kind') == 'quest_action'
        and receipt.get('action') == 'submit' and exact(receipt.get('quest'), 2)
        and receipt.get('status') == 'confirmed' and receipt.get('write_started') is True
        and not receipt.get('prior_session') and type(receipt.get('request_id')) is str
        and bool(receipt['request_id']) and all(exact(receipt[k], body[k]) for k in
            ('epoch', 'request_id', 'npc_key', 'revision', 'action', 'expected'))
        and exact(before['epoch'], body['epoch']) and exact(after['epoch'], body['epoch'])
        and body['epoch'] < state['epoch']
        and exact(after['quest_action']['operation'], receipt)
        and (recovery_only or exact(state['quest_action']['operation'], dict(receipt, prior_session=True))),
        'Current submission receipt and historical-only restored receipt')
    expected = body['expected']; gold = world['player']['gold']
    require(exact(expected['inventory'], before['world']['inventory'])
        and exact(expected['quests'], before['world']['quests'])
        and exact(expected['gold'], gold) and exact(before['world']['player']['gold'], gold)
        and exact(after['world']['player']['gold'], gold), 'Bound complete preimage and unchanged gold')
    leaves = [r for r in old if r['item'] == 357]
    require(bool(leaves), 'Actual submitted leaf preimage required')
    leaf = leaves[0]; remaining = dict(leaf, count=leaf['count'] - 1) if leaf['count'] > 1 else None
    consumed = dict(item=357, quantity=1, slot=leaf['slot'], before=leaf, after=remaining)
    wanted = [r for r in old if r['slot'] != leaf['slot']]
    if remaining is not None: wanted.append(remaining)
    wanted.sort(key=lambda r: r['slot'])
    require(exact(receipt['observed']['consumed'], [consumed])
        and exact(receipt['observed']['quest'], dict(quest=2, state=2))
        and exact(new, wanted) and exact(new, bag), 'Exact numeric first-slot leaf consumption and restored full bag')
    result = dict(character=dict(name=NAME, slot=SLOT, type=0, serial=SERIAL),
        public_player=copy.deepcopy(world['player']), inventory=bag, equipment=copy.deepcopy(world['inventory']['equipment']),
        public_quests=copy.deepcopy(world['quests']), snapshot_epoch=state['epoch'], offline_epoch=offline_epoch,
        report_source_commit=live_source_commit, confirmed_submission_request_id=receipt['request_id'],
        submitted_leaf=copy.deepcopy(consumed))
    if recovery_only:
        result['historical_submission'] = dict(report_sha256=action['report_sha256'],
            source_commit=action['source_commit'], current_session_receipt_absent=True,
            new_snapshot_is_submission_ack=False)
    return result


def validate_log(rows, schema):
    selected.validate_values(rows, schema, 'u_QuestLog', selected.COLUMNS['u_QuestLog'][2:], 2)
    require(len(rows) == 2 and exact(rows[0], [1, 2, 1796684025, 1796690807, 1]),
        'Task1 actual completed log retained')
    task2 = rows[1]
    require(exact(task2[:3], [2, 2, HISTORICAL_START]) and exact(task2[4], 1)
        and selected.uint(task2[3]) and task2[3] > HISTORICAL_START,
        'Task2 completed once with actual nonzero end time and historical start')
    return {str(r[0]): dict(zip(selected.COLUMNS['u_QuestLog'][2:], r)) for r in rows}


def validate_switches(rows, schema):
    values = accepted.validate_switches(rows, schema)
    require(values['9']['present'] is True and exact(values['9']['success_count'], 1),
        'Original task2 submit switch9 count1 required')
    # No reopen251 is permitted to create/refresh switch10. Absence, NULL and 0 stay distinct.
    return values


def comparison(data, schema, expected):
    return dict(character=expected['character'], public_tasks_match=True,
        public_logs=validate_log(data['quest_log'], schema), hidden_switches=validate_switches(data['hidden_switches'], schema),
        quest_metadata=list(schema.values()), inventory_sql_verified=True, gold_sql_verified=True,
        equipment_sql_verified=True, inventory=expected['inventory'], equipment=expected['equipment'],
        gold=expected['public_player']['gold'], submission_evidence=copy.deepcopy(expected.get('historical_submission')),
        historical_baseline_comparison=dict(report=HISTORICAL_REPORT,
            sha256=HISTORICAL_SHA, quest2=dict(state=1, start_time=HISTORICAL_START, end_time=0, end_count=0),
            switch9=dict(present=False), switch10=dict(present=False)),
        immediate_before_state_available=False, hidden_delta_verified=False, old_action_ack_inferred=False,
        atomic_multi_table_save_verified=False, pets_sql_verified=False, full_save_verified=False)
