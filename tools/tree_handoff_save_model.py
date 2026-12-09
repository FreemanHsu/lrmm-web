"""T1046 selected database observations, never a Lua VM or persistence ACK."""
import copy
from datetime import datetime
from pathlib import Path
import re
import sys
import uuid
import quest2_acceptance_save_model as accepted

safe, selected, public = accepted.safe, accepted.selected, accepted.public
require, exact = accepted.require, accepted.exact
NAME, SLOT, SERIAL = accepted.NAME, accepted.SLOT, accepted.SERIAL
CHARACTER = dict(owner=1, slot=2, type=0, name=NAME, serial=SERIAL)
QUERY_PLAN = (accepted.QUERY_PLAN[0], accepted.QUERY_PLAN[1], accepted.QUERY_PLAN[2],
    ('hidden_switches', 'SELECT switch_number,success_count,UNIX_TIMESTAMP(success_time) '
     'FROM gamedata.u_hero_quest WHERE '+public.OWNER+
     ' AND switch_number IN (9,10,61,1001) ORDER BY switch_number LIMIT 5;'), accepted.QUERY_PLAN[-1])
PROOF_FLAGS = ('save_inspection_authorized', 'fresh_offline_verified',
               'exclusive_owner_verified', 'gateway_stopped_verified', 'actual_inputs_verified')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gateway'))
try:
    from quest_handoff import TreeHandoffIntent
finally:
    sys.path.pop(0)
identity, observation = accepted.identity, accepted.observation


def utc(value):
    require(type(value) is str and len(value) <= 40, 'UTC timestamp required')
    parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(parsed.tzinfo is not None and parsed.utcoffset().total_seconds() == 0, 'Explicit UTC required')
    return parsed


def digest(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None


def validate_log(rows, schema):
    selected.validate_values(rows, schema, 'u_QuestLog', selected.COLUMNS['u_QuestLog'][2:], 2)
    require(len(rows) == 2 and exact([r[0] for r in rows], [1, 2]), 'Unique ordered task1/task2 logs')
    require(all(exact(r[1], 2) for r in rows), 'Selected public tasks completed')
    return {str(r[0]): dict(zip(selected.COLUMNS['u_QuestLog'][2:], r)) for r in rows}


def validate_switches(rows, schema):
    selected.validate_values(rows, schema, 'u_hero_quest', selected.COLUMNS['u_hero_quest'][2:], 4)
    keys = [r[0] for r in rows]
    require(keys == sorted(set(keys)) and set(keys) <= {9, 10, 61, 1001}, 'Unique ordered selected switches')
    found = {r[0]: r for r in rows}
    return {str(k): dict(present=k in found, success_count=found[k][1] if k in found else None,
                        success_time=found[k][2] if k in found else None) for k in (9, 10, 61, 1001)}


def selected_image(data):
    require(type(data) is dict and set(data) == {k for k, _ in QUERY_PLAN}, 'Exactly five observations')
    identity(data['identity_before']); identity(data['identity_after'])
    schema = selected.validate_schema(data['quest_schema'])
    return dict(character=copy.deepcopy(CHARACTER), public_logs=validate_log(data['quest_log'], schema),
                hidden_switches=validate_switches(data['hidden_switches'], schema))


def before_image(report):
    require(report.get('tool') == 'T1046' and report.get('mode') == 'before'
        and report.get('status') == 'selected_fields_observed'
        and report.get('inspection_complete') is True and report.get('observation_provisional') is False
        and report.get('console_logged_out') is True and report.get('source_hashes_stable') is True
        and report.get('root_action_required') is False and exact(report.get('queries_dispatched'), 5)
        and exact(report.get('console_completed_steps'), 5) and exact(report.get('console_sessions_started'), 1)
        and exact(report.get('retries'), 0) and exact(report.get('queries'), [q for _, q in QUERY_PLAN]),
        'Completed actual before observation required')
    observations = report['step_observations']
    require(set(observations) == {k for k, _ in QUERY_PLAN}, 'Exact before frames')
    data = {}
    for step, _ in QUERY_PLAN:
        entry = observations[step]; rows = copy.deepcopy(entry['rows'])
        require(entry['result_frame'] == 'complete' and type(rows) is list
                and exact(entry['row_count'], len(rows)), 'Complete before frame')
        if step.startswith('identity_'):
            require(len(rows) == 1 and len(rows[0]) == 5 and rows[0][2] == SERIAL, 'Before serial representation')
            rows[0][2] = int(SERIAL)
        data[step] = rows
    image = selected_image(data)
    for key in image:
        require(exact(report['comparison'][key], image[key]), 'Before comparison must match actual frames')
    require(utc(report['observed_start_utc']) <= utc(report['observed_end_utc']), 'Before time order')
    return image


def handoff_result(action):
    """Rebuild receipt only; root owns original stream attribution and clock proof."""
    require(type(action) is dict, 'Unique actual handoff required')
    body, receipt = action['body'], action['receipt']
    require(set(body) == {'epoch', 'request_id', 'npc_key', 'expected_resource', 'revision', 'baseline_digest'}, 'Exact handoff body')
    request_id = body['request_id']
    require(type(request_id) is str and str(uuid.UUID(request_id)) == request_id, 'Canonical request ID')
    require(all(type(body[k]) is int and 0 <= body[k] < 2**53 for k in ('epoch', 'revision'))
        and exact(body['expected_resource'], 251) and digest(body['baseline_digest'])
        and type(body['npc_key']) is str and re.fullmatch(r'5:(0|[1-9][0-9]?)', body['npc_key']), 'Fixed handoff fields')
    npc = int(body['npc_key'].split(':')[1])
    require(0 <= npc <= 63 and exact(action['character'], CHARACTER)
        and action['map'] == '017' and exact(action['http_attempts'], 1)
        and exact(action['a6_send_count_delta'], 1), 'Unique identity and request budget')
    intent = TreeHandoffIntent(request_id, npc=npc, sequence=receipt['initial_sequence'])
    intent.mark_write_started(sequence=receipt['write_sequence'])
    raw = action['raw_a7_hex']
    if raw is None:
        require(receipt['observed'] is None, 'Missing A7 cannot carry an observation')
        intent.finish()
    else:
        require(type(raw) is str and len(raw) <= 2000 and len(raw) % 2 == 0
            and re.fullmatch('[0-9a-f]+', raw), 'Bounded original A7')
        require(intent.observe(bytes.fromhex(raw), sequence=receipt['observed']['sequence'])
            in ('reply_observed', 'unexpected_reply'), 'Original current NPC A7 required')
    require(all(k in receipt and exact(receipt[k], v) for k, v in intent.public().items()), 'Receipt and original A7 disagree')
    require(receipt.get('prior_session', False) is False, 'Original result, not restored history')
    require(utc(action['write_observed_utc']) <= utc(action['result_observed_utc']), 'Actual action time order')
    return dict(request_id=request_id, status=receipt['status'], epoch=body['epoch'],
                raw_a7_sha256=safe.sha(bytes.fromhex(raw)) if raw is not None else None,
                write_observed_utc=action['write_observed_utc'], result_observed_utc=action['result_observed_utc'])


def comparison(data, schema, expected):
    image = selected_image(data)
    result = dict(image, public_tasks_match=True, observation_mode=expected['mode'],
        immediate_before_state_available=False, database_before_image_available=expected['mode'] == 'after',
        hidden_delta_verified=False,
        hidden_write_verified=False, persistence_verified=False, hidden_count=None,
        vm_preconditions_verified=False, atomic_multi_table_save_verified=False,
        save_barrier_verified=False, crash_durability_verified=False, full_save_verified=False,
        old_action_ack_inferred=False, attribution='selected_database_fields_only')
    if expected['mode'] == 'after':
        before = expected['before_image']
        result['before_report_sha256'] = expected['before_report_sha256']
        result['handoff_result'] = expected['handoff_result']
        differences = []
        for section in ('public_logs', 'hidden_switches'):
            for key in before[section]:
                for field, old in before[section][key].items():
                    new = image[section][key][field]
                    if not exact(old, new):
                        differences.append(dict(field=section+'.'+key+'.'+field, before=old, after=new))
        old, new = before['hidden_switches']['10'], image['hidden_switches']['10']
        count = old['success_count']
        possible = 1 if not old['present'] else ((count + 1) & 65535 if type(count) is int else None)
        result.update(differences=differences, switch10_expected_if_single_addw=possible,
            switch10_single_addw_compatible=(None if possible is None else
                new['present'] and exact(new['success_count'], possible)),
            switch10_modular_delta=((new['success_count']-count) & 65535
                if old['present'] and new['present'] and type(count) is int
                and type(new['success_count']) is int else None),
            attribution='root_bound_interval_observation_not_vm_or_write_success_proof')
    return result
