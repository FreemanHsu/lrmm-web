"""T596 task1 completion snapshot and fixed selected SQL validation, offline only."""
import check_quest_acceptance_save as selected
import quest_bead_save_model as public

safe=selected.safe
require,exact=selected.require,selected.exact
NAME,SLOT,SERIAL=selected.NAME,selected.SLOT,selected.SERIAL
QUERY_PLAN,WIDTHS=selected.QUERY_PLAN,selected.WIDTHS
HISTORICAL_START=1796684025
HISTORICAL_REPORT='docs/evidence/t572-quest-save-01.json'
HISTORICAL_SHA='fb6aa1adb1a025948d2bc358011a476d2ae0dcb436cb87770b480da2c1d54fd3'


def snapshot(report,offline_epoch,live_source_commit):
    require(report.get('status')=='passed','Only completed passed gameplay reports')
    expected=public.snapshot(report,offline_epoch,live_source_commit)
    require(exact(expected['public_quests'],{'1':2}),'Completed task1 required')
    return expected


def identity(rows):
    require(selected.identity(rows)==1,'Fixed owner1 identity')


def validate_log(rows,schema):
    selected.validate_values(rows,schema,'u_QuestLog',selected.COLUMNS['u_QuestLog'][2:],1)
    require(len(rows)==1 and exact(rows[0][:3],[1,2,HISTORICAL_START])
        and exact(rows[0][4],1),'Completed task1/count1 and historical start retained')
    # EndQuest sets an actual completion time. NULL/zero cannot prove that write.
    require(selected.uint(rows[0][3]) and rows[0][3]>HISTORICAL_START,'Actual completion timestamp required')
    return dict(zip(selected.COLUMNS['u_QuestLog'][2:],rows[0]))


def validate_switches(rows,schema):
    values=selected.validate_switches(rows,schema)
    require(all(v['present'] is True and exact(v['success_count'],1) for v in values.values()),
            'Selected switches7/8/1000 each present count1')
    return values


def comparison(data,schema,expected):
    return dict(character=expected['character'],public_task1_matches=True,
        public_log=validate_log(data['quest_log'],schema),
        hidden_switches=validate_switches(data['hidden_switches'],schema),metadata=list(schema.values()),
        historical_baseline_comparison=dict(report=HISTORICAL_REPORT,sha256=HISTORICAL_SHA,
            quest_log=dict(quest_state=1,start_time=HISTORICAL_START,end_time=0,end_count=0),
            hidden_switches={'7':dict(present=False),'8':dict(present=False),
                             '1000':dict(present=True,success_count=1,success_time=0)}),
        immediate_before_state_available=False,hidden_delta_verified=False,old_action_ack_inferred=False,
        atomic_two_table_save_verified=False,inventory_sql_verified=False,pets_sql_verified=False)
