"""T610 fixed task2 acceptance save observation; all validators are offline."""
import copy
import re
import check_quest_acceptance_save as selected
import quest_bead_save_model as public

safe=selected.safe
require,exact=selected.require,selected.exact
NAME,SLOT,SERIAL=public.NAME,public.SLOT,public.SERIAL
OWNER=public.OWNER
QUERY_PLAN=(('identity_before',public.IDENTITY_QUERY),('quest_schema',selected.schema_query()),
    ('quest_log','SELECT quest_index,quest_state,UNIX_TIMESTAMP(start_time),UNIX_TIMESTAMP(end_time),end_count '
     'FROM gamedata.u_QuestLog WHERE '+OWNER+' AND quest_index IN (1,2) ORDER BY quest_index LIMIT 3;'),
    ('hidden_switches','SELECT switch_number,success_count,UNIX_TIMESTAMP(success_time) '
     'FROM gamedata.u_hero_quest WHERE '+OWNER+' AND switch_number IN (8,9,10,1001) ORDER BY switch_number LIMIT 5;'),
    ('schema',public.QUERY_PLAN[1][1]),('hero',public.HERO_QUERY),('bag',public.BAG_QUERY),
    ('identity_after',public.IDENTITY_QUERY))
WIDTHS={**public.WIDTHS,'quest_schema':(5,13),'quest_log':(5,3),'hidden_switches':(3,5)}
BEADS={13:356,14:354,15:355}
SUCCESS_FLAGS=('ended_offline','normal_close_verified','source_hashes_stable','protected_assets_verified',
               'quest2_accepted','missing_leaf_rejected','post_accept_reentry_verified',
               'cancel_zero_POST','same_session_refresh_zero_POST')


def snapshot(report,offline_epoch,live_source_commit):
    require(report.get('tool')=='T609' and report.get('status')=='passed'
        and report.get('actual_game_server') is True and report.get('synthetic_events') is False
        and report.get('root_action_required') is False and exact(report.get('errors'),[])
        and all(report.get(k) is True for k in SUCCESS_FLAGS),'Completed actual T609 acceptance/refusal/reentry report required')
    require(type(live_source_commit) is str and re.fullmatch('[0-9a-f]{40}',live_source_commit)
        and report.get('source_commit')==live_source_commit,'Explicit live source commit')
    states=[s['state'] for s in report['steps'] if s.get('step')=='before_normal_close']
    require(len(states)==1,'Unique final online snapshot');state=states[0];world=state['world'];player=world['player']
    require(state['mode']=='standalone' and state['phase']=='online' and state['connected'] is True
        and state['ready'] is True and exact(state['epoch'],offline_epoch-1)
        and exact(state['retry'],report['terminal_state']['retry'])
        and exact(state['transport']['zone_connections'],1),'Owned final online snapshot')
    chosen=[c for c in state['characters'] if exact(c.get('slot'),SLOT)]
    require(len(chosen)==1 and chosen[0]['name']==NAME and exact(chosen[0]['type'],0)
        and player['name']==NAME and exact(player['type'],0),'Fixed slot2 public identity')
    public.resolved_operations(state)
    require(world['map']=='017' and '0x68' in world['initial_sections']
        and world['quests_snapshot_complete'] is True and exact(world['quests'],{'1':2,'2':1})
        and exact(player['gold'],282476),'Complete task1/task2 inventory/gold final snapshot')
    bag=public.inventory(world['inventory'])
    require([r['slot'] for r in bag]==list(range(13)) and not any(r['item'] in (354,355,356,357) for r in bag),
        'Exactly remaining13 slots; three beads and missing leaf absent')
    # Bind consumption to complete before/after images, never flags alone.
    action=report['accept'];before=action['before']['world'];after=action['after']['world'];receipt=action['receipt']
    require(exact(receipt,report['accept_receipt']) and receipt.get('kind')=='quest_action'
        and receipt.get('action')=='accept' and exact(receipt.get('quest'),2)
        and receipt.get('status')=='confirmed' and receipt.get('request_id')==action['body'].get('request_id')
        and type(receipt.get('request_id')) is str and bool(receipt['request_id'])
        and exact(before['quests'],{'1':2}) and exact(after['quests'],world['quests'])
        and exact(before['player']['gold'],282476) and exact(after['player']['gold'],282476),
        'Actual acceptance receipt and public images')
    old=public.inventory(before['inventory']);new=public.inventory(after['inventory'])
    require([r['slot'] for r in old]==list(range(16)) and exact(new,bag)
        and exact(old[:13],bag),'Exact complete consumption image and restored inventory')
    expected=[]
    for row in old[13:]:
        slot=row['slot'];require(exact(row,dict(slot=slot,item=BEADS[slot],count=1,option=0,
            option_level=0,duration=0,synergy=0,synergy_level=0)),'Exact three ordinary source beads')
        expected.append(dict(item=row['item'],quantity=1,slot=slot,before=row,after=None))
    observed=receipt.get('observed');require(type(observed) is dict,'Acceptance evidence required')
    consumed=observed.get('consumed')
    require(type(consumed) is list and len(consumed)==3
        and all(type(r) is dict and type(r.get('slot')) is int for r in consumed)
        and exact(sorted(consumed,key=lambda r:r['slot']),expected),'Three exact distinct bead receipts')
    return dict(character=dict(name=NAME,slot=SLOT,type=0,serial=SERIAL),public_player=copy.deepcopy(player),
        inventory=bag,public_quests=copy.deepcopy(world['quests']),snapshot_epoch=state['epoch'],
        offline_epoch=offline_epoch,report_source_commit=live_source_commit,
        confirmed_acceptance_request_id=receipt['request_id'])


def identity(rows):public.identity(rows)


def validate_log(rows,schema):
    selected.validate_values(rows,schema,'u_QuestLog',selected.COLUMNS['u_QuestLog'][2:],2)
    require(len(rows)==2 and exact([r[0] for r in rows],[1,2]),'Unique ordered task1/task2 log')
    task1,task2=rows
    require(exact(task1[:3],[1,2,1796684025]) and exact(task1[4],1)
        and exact(task1[3],1796690807),'Completed task1 actual start/end/count retained')
    require(exact(task2[:2],[2,1]) and exact(task2[4],0)
        and selected.uint(task2[2]) and task2[2]>0
        and (task2[3] is None or exact(task2[3],0)),'Actual task2 start, incomplete state/count; NULL distinct from zero')
    return {str(r[0]):dict(zip(selected.COLUMNS['u_QuestLog'][2:],r)) for r in rows}


def validate_switches(rows,schema):
    selected.validate_values(rows,schema,'u_hero_quest',selected.COLUMNS['u_hero_quest'][2:],4)
    keys=[r[0] for r in rows]
    require(keys==sorted(set(keys)) and set(keys)<={8,9,10,1001},'Unique selected hidden switches')
    found={r[0]:r for r in rows}
    require(all(k in found and exact(found[k][1],1) for k in (8,1001)),
        'Known completed task1 switch8 and accepted task2 switch1001 count1')
    return {str(k):dict(present=k in found,success_count=found[k][1] if k in found else None,
        success_time=found[k][2] if k in found else None) for k in (8,9,10,1001)}


def observation(step,frame,rows):
    valid=frame=='complete' and selected.bounded(rows,*WIDTHS[step])
    return dict(result_frame=frame,row_count=len(rows) if type(rows) is list else None,
        rows=[[str(v) if (step.startswith('identity_') or step in ('hero','bag')) and i==2 and type(v) is int else v
               for i,v in enumerate(row)] for row in rows] if valid else None)


def comparison(data,schema,expected):
    return dict(character=expected['character'],public_tasks_match=True,
        public_logs=validate_log(data['quest_log'],schema),hidden_switches=validate_switches(data['hidden_switches'],schema),
        quest_metadata=list(schema.values()),inventory_sql_verified=True,gold_sql_verified=True,
        inventory=expected['inventory'],gold=expected['public_player']['gold'],
        immediate_before_state_available=False,hidden_delta_verified=False,old_action_ack_inferred=False,
        atomic_multi_table_save_verified=False,pets_sql_verified=False,full_save_verified=False)
