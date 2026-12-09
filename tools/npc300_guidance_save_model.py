"""T1061 selected quest observations. No Lua return or persistence ACK inference."""
import copy
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import tree_handoff_save_model as handoff

safe, public, accepted = handoff.safe, handoff.public, handoff.accepted
require, exact, utc, digest = handoff.require, handoff.exact, handoff.utc, handoff.digest
NAME, SLOT, SERIAL, CHARACTER = handoff.NAME, handoff.SLOT, handoff.SERIAL, handoff.CHARACTER
PROOF_FLAGS = handoff.PROOF_FLAGS
base = accepted.selected
COLUMNS = base.COLUMNS['u_QuestLog']
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gateway'))
try:
    from npc300_guidance import GuidanceIntent, expected_quests
    from quest_state import parse_quest_update
    from npc import npc_dialog
finally:
    sys.path.pop(0)


def schema_query():
    choices = ["WHEN BINARY COLUMN_NAME='"+c+"' THEN "+str(100+i) for i,c in enumerate(COLUMNS,1)]
    return ('SELECT CASE '+' '.join(choices)+' END,ORDINAL_POSITION,CASE DATA_TYPE '
        +' '.join("WHEN '"+t+"' THEN "+str(i) for i,t in enumerate(base.TYPES,1))
        +" ELSE 0 END,(COLUMN_TYPE LIKE '%unsigned%'),(IS_NULLABLE='YES') FROM information_schema.COLUMNS WHERE "
        +"BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='u_QuestLog' AND BINARY COLUMN_NAME IN ("
        +','.join("'"+c+"'" for c in COLUMNS)+') LIMIT 8;')


QUERY_PLAN = (('identity_before', public.IDENTITY_QUERY), ('quest_schema', schema_query()),
    ('quest_log', 'SELECT quest_index,quest_state,UNIX_TIMESTAMP(start_time),UNIX_TIMESTAMP(end_time),end_count '
     'FROM gamedata.u_QuestLog WHERE '+public.OWNER+' AND quest_index IN (165,167) ORDER BY quest_index LIMIT 3;'),
    ('identity_after', public.IDENTITY_QUERY))
WIDTHS = dict(identity_before=(5,2), quest_schema=(5,8), quest_log=(5,3), identity_after=(5,2))
identity = accepted.identity


def validate_schema(rows):
    require(base.bounded(rows,5,7) and len(rows)==7, 'Exact quest metadata')
    result, ordinals = {}, set()
    for tag, ordinal, kind, unsigned, nullable in rows:
        require(all(type(v) is int for v in (tag,ordinal,kind,unsigned,nullable))
            and 101 <= tag <= 107 and 1 <= ordinal <= 1024 and 1 <= kind <= len(base.TYPES)
            and unsigned in (0,1) and nullable in (0,1), 'Typed quest metadata')
        column, dtype = COLUMNS[tag-101], base.TYPES[kind-1]
        key = ('u_QuestLog',column)
        require(key not in result and ordinal not in ordinals, 'Unique metadata')
        ordinals.add(ordinal)
        if column.endswith('_time'):
            require(dtype in ('datetime','timestamp') and unsigned==0, 'Original date schema')
        else:
            require(dtype in base.TYPES[:5], 'Original integer schema')
            if column != 'end_count': require(nullable==0, 'Nonnullable quest key/state')
        result[key] = dict(table='u_QuestLog',column=column,ordinal=ordinal,type=dtype,
            unsigned=bool(unsigned),nullable=bool(nullable))
    return result


# The unchanged T610 executor calls model.selected.validate_schema.
selected = SimpleNamespace(validate_schema=validate_schema)


def validate_log(rows, schema):
    base.validate_values(rows,schema,'u_QuestLog',COLUMNS[2:],2)
    keys = [r[0] for r in rows]
    require(keys == sorted(set(keys)) and set(keys) <= {165,167}, 'Unique selected quest rows')
    found = {r[0]:dict(zip(COLUMNS[2:],r)) for r in rows}
    return {str(k):dict(present=k in found, **found.get(k, {c:None for c in COLUMNS[2:]})) for k in (165,167)}


def observation(step, frame, rows):
    valid = frame=='complete' and base.bounded(rows,*WIDTHS[step])
    return dict(result_frame=frame,row_count=len(rows) if type(rows) is list else None,
        rows=[[str(v) if step.startswith('identity_') and i==2 and type(v) is int else v
               for i,v in enumerate(row)] for row in rows] if valid else None)


def selected_image(data):
    require(type(data) is dict and set(data)=={k for k,_ in QUERY_PLAN}, 'Exactly four observations')
    identity(data['identity_before']); identity(data['identity_after'])
    schema = validate_schema(data['quest_schema'])
    return dict(character=copy.deepcopy(CHARACTER), public_logs=validate_log(data['quest_log'],schema))


def before_image(report):
    require(report.get('tool')=='T1061' and report.get('mode')=='before'
        and report.get('status')=='selected_fields_observed'
        and report.get('inspection_complete') is True and report.get('observation_provisional') is False
        and report.get('console_logged_out') is True and report.get('source_hashes_stable') is True
        and report.get('root_action_required') is False and exact(report.get('queries_dispatched'),4)
        and exact(report.get('console_completed_steps'),4) and exact(report.get('console_sessions_started'),1)
        and exact(report.get('retries'),0) and exact(report.get('queries'),[q for _,q in QUERY_PLAN]),
        'Completed actual before observation required')
    observations = report['step_observations']
    require(type(observations) is dict and set(observations)=={k for k,_ in QUERY_PLAN}, 'Exact before frames')
    data = {}
    for step,_ in QUERY_PLAN:
        entry=observations[step]; rows=copy.deepcopy(entry['rows'])
        require(entry['result_frame']=='complete' and type(rows) is list
            and exact(entry['row_count'],len(rows)), 'Complete before frame')
        if step.startswith('identity_'):
            require(len(rows)==1 and len(rows[0])==5 and rows[0][2]==SERIAL,'Before serial representation')
            rows[0][2]=int(SERIAL)
        data[step]=rows
    image=selected_image(data)
    require(all(exact(report['comparison'][k],v) for k,v in image.items()), 'Before comparison equals frames')
    require(utc(report['observed_start_utc']) <= utc(report['observed_end_utc']), 'Before observation time order')
    return image


def action_result(action):
    """Rebuild actual public receipt; root proves original stream/clock attribution."""
    require(type(action) is dict, 'Actual action object')
    body, receipt = action['body'], action['receipt']
    require(type(body) is dict and set(body)=={'epoch','request_id','npc_key','expected_resource','revision','action','expected'},
        'Exact seven-field guidance body')
    require(type(body['epoch']) is int and 0 <= body['epoch'] < 2**53
        and type(body['revision']) is int and 1 <= body['revision'] < 2**53
        and exact(action['epoch'],body['epoch']) and exact(body['expected_resource'],300)
        and type(body['npc_key']) is str and re.fullmatch(r'5:(0|[1-9][0-9]?)',body['npc_key']),
        'Fixed guidance epoch/resource/NPC')
    require(exact(action['character'],CHARACTER) and action['map']=='113'
        and exact(action['http_attempts'],1) and exact(action['a6_send_count_delta'],1), 'Fixed identity and one request')
    npc=int(body['npc_key'][2:]); require(npc <= 63,'NPC index')
    require(type(receipt) is dict and receipt.get('prior_session',False) is False
        and exact(receipt.get('epoch'),body['epoch']), 'Original current-epoch receipt')
    intent=GuidanceIntent(body['request_id'],body['action'],body['expected'],npc=npc,sequence=receipt['initial_sequence'])
    require(intent.mark_write_started(sequence=receipt['write_sequence']) is True,'Single write reservation')
    packets=action['packets']
    require(type(packets) is list and 1 <= len(packets) <= 16,'Bounded complete result packets')
    last=receipt['write_sequence']; original_index=-1; received_ms=-1; seen_dialog=False; seen_quests={}; packet_hashes=[]
    for packet in packets:
        require(type(packet) is dict and set(packet)=={'original_index','received_ms','replay_sequence','body_hex'},'Exact packet fields')
        sequence, raw = packet['replay_sequence'], packet['body_hex']
        require(type(packet['original_index']) is int and original_index < packet['original_index'] < 2**53
            and type(packet['received_ms']) in (int,float) and received_ms <= packet['received_ms'] < float('inf')
            and packet['received_ms'] >= 0, 'Original capture order and time')
        original_index, received_ms = packet['original_index'], packet['received_ms']
        require(type(sequence) is int and sequence == last+1 < 2**53 and type(raw) is str
            and 2 <= len(raw) <= 2000 and len(raw)%2==0 and re.fullmatch('[0-9a-f]+',raw), 'Current bounded ordered raw packet')
        last=sequence; payload=bytes.fromhex(raw)
        require(payload[0] in (0x42,0xa7),'Only original 42/A7 result packets')
        # Terminal pure receipts are stable. Explicitly inspect every later packet,
        # so a late contradiction cannot be hidden by replay's terminal early return.
        if payload[0]==0xa7:
            require(npc_dialog(payload)['npc']==npc and not seen_dialog,'One original matching A7')
            seen_dialog=True
        else:
            row=parse_quest_update(payload); key=str(row['quest'])
            require(key not in seen_quests,'One original update per target; duplicates outside this finite report scope')
            seen_quests[key]=row['state']
        require(intent.public()['status']=='pending','No extra packet after terminal receipt')
        intent.observe(payload,sequence=sequence)
        packet_hashes.append(dict(original_index=original_index,received_ms=received_ms,
            replay_sequence=sequence,sha256=safe.sha(payload)))
    rebuilt=intent.public()
    host_receipt = dict(rebuilt, epoch=body['epoch'], npc_key=body['npc_key'],
        revision=body['revision'], write_started=True)
    if 'prior_session' in receipt:
        host_receipt['prior_session'] = False
    require(seen_dialog and rebuilt['status'] in ('confirmed','reply_observed')
        and exact(receipt,host_receipt), 'Exact complete original host/branch/42/A7 receipt')
    final=expected_quests(body['action'],body['expected'],rebuilt['branch'])
    changes={k:v for k,v in final.items() if body['expected']['quests'].get(k)!=v}
    require(exact(changes,seen_quests),'All and only required original42 updates')
    require(utc(action['write_observed_utc']) <= utc(action['result_observed_utc']),'Action time order')
    return dict(request_id=body['request_id'],action=body['action'],epoch=body['epoch'],npc_key=body['npc_key'],
        status=rebuilt['status'],branch=rebuilt['branch'],result=rebuilt['result'],
        before_quests=copy.deepcopy(body['expected']['quests']),after_quests=final,
        write_observed_utc=action['write_observed_utc'],result_observed_utc=action['result_observed_utc'],
        original_packet_sha256=packet_hashes)


def guidance_results(actions):
    require(type(actions) is list and 1 <= len(actions) <= 2,'One or two unique actual actions')
    results=[action_result(a) for a in actions]
    require(results[0]['action']=='check_passage','Normal passage check first')
    if len(results)==2:
        first,second=results
        require(first['branch']=='no_pass' and second['action']=='ask_guidance'
            and first['request_id']!=second['request_id'] and first['epoch']==second['epoch']
            and first['npc_key']==second['npc_key'] and exact(first['after_quests'],second['before_quests'])
            and exact(actions[0]['body']['expected']['gold'],actions[1]['body']['expected']['gold'])
            and exact(actions[0]['body']['expected']['inventory'],actions[1]['body']['expected']['inventory'])
            and utc(first['result_observed_utc']) <= utc(second['write_observed_utc'])
            and actions[0]['packets'][-1]['original_index'] < actions[1]['packets'][0]['original_index']
            and actions[0]['packets'][-1]['received_ms'] <= actions[1]['packets'][0]['received_ms']
            and actions[0]['receipt']['write_sequence'] < actions[1]['receipt']['write_sequence'],
            'Normal unique no-pass/guidance order and continuous baseline')
    return results


SHUTDOWN_JOURNAL = 'var/standalone-events.ndjson'
SHUTDOWN_REGISTRY = 'var/starter-reward-characters/registry.json'
MAX_SHUTDOWN_JOURNAL = 1024 * 1024 * 1024
MAX_SHUTDOWN_EVENT = 1024 * 1024


def validate_shutdown(value, terminal, offline_sha256):
    """Validate only the explicit root proof; actual local files are sampled later."""
    keys = {'kind', 'api_offline_epoch', 'api_offline_retry', 'api_offline_sha256',
        'normal_shutdown_verified', 'journal_path', 'journal_sha256', 'journal_bytes',
        'last_event', 'registry_path', 'registry_sha256', 'registry_epoch'}
    require(type(value) is dict and set(value) == keys, 'Exact normal shutdown proof')
    require(value['kind'] == 'normal_offline_logout_plus_one'
        and value['normal_shutdown_verified'] is True
        and exact(value['api_offline_epoch'], terminal['epoch'])
        and exact(value['api_offline_retry'], terminal['retry'])
        and value['api_offline_sha256'] == offline_sha256
        and digest(value['api_offline_sha256'])
        and value['journal_path'] == SHUTDOWN_JOURNAL
        and value['registry_path'] == SHUTDOWN_REGISTRY
        and digest(value['journal_sha256']) and digest(value['registry_sha256'])
        and type(value['journal_bytes']) is int and 1 <= value['journal_bytes'] <= MAX_SHUTDOWN_JOURNAL
        and type(value['registry_epoch']) is int
        and value['registry_epoch'] == terminal['epoch'] + 1 < 2**53,
        'Fixed files and exact API-to-shutdown plus one')
    event = value['last_event']
    require(type(event) is dict and set(event) == {'id','type','bridge_ms','epoch','phase','retry'}
        and type(event['id']) is int and 1 <= event['id'] < 2**53
        and event['type'] == 'phase' and event['phase'] == 'offline'
        and exact(event['epoch'], value['registry_epoch'])
        and exact(event['retry'], terminal['retry'])
        and type(event['bridge_ms']) in (int,float)
        and terminal['bridge_ms'] <= event['bridge_ms'] < float('inf'),
        'Original final offline phase after API, same retry')
    return copy.deepcopy(value)


def comparison(data, schema, expected):
    image=selected_image(data)
    result=dict(image,selected_observation_valid=True,public_tasks_match=None,observation_mode=expected['mode'],
        immediate_before_state_available=False,database_before_image_available=expected['mode']=='after',
        persistence_verified=False,lua_function_return_verified=False,hidden_write_verified=False,
        atomic_multi_table_save_verified=False,save_barrier_verified=False,crash_durability_verified=False,
        full_save_verified=False,old_action_ack_inferred=False,timestamp_is_server_ack=False,
        attribution='selected_database_fields_only')
    if expected['mode']=='after':
        before=expected['before_image']; actions=expected['guidance_results']
        diffs=[]
        for key,old in before['public_logs'].items():
            for field,value in old.items():
                new=image['public_logs'][key][field]
                if not exact(value,new): diffs.append(dict(field='public_logs.'+key+'.'+field,before=value,after=new))
        def visible(logs):return {k:r['quest_state'] for k,r in logs.items() if r['present']}
        def chosen(quests):return {k:v for k,v in quests.items() if k in ('165','167')}
        result.update(before_report_sha256=expected['before_report_sha256'],guidance_results=actions,differences=diffs,
            database_before_matches_visible_baseline=exact(visible(before['public_logs']),chosen(actions[0]['before_quests'])),
            database_after_matches_visible_result=exact(visible(image['public_logs']),chosen(actions[-1]['after_quests'])),
            attribution='root_bound_interval_observation_not_vm_or_write_success_proof')
        result['public_tasks_match'] = result['database_after_matches_visible_result']
    return result
