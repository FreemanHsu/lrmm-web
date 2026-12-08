"""T671 pure selected-save comparison for the already completed T668 result.
No SQL execution or file/network access. T670 is input, never fabricated here.
"""
import copy
import re
from types import FunctionType
import pet_revive_payment_save_model as saved

safe, public, selected, mapped = saved.safe, saved.public, saved.selected, saved.mapped
require, exact = saved.require, saved.exact
NAME, SLOT, SERIAL, OWNER = saved.NAME, saved.SLOT, saved.SERIAL, saved.OWNER
PET_SLOTS = (0, 2, 3, 4, 5, 6)
TECHNIQUES = [0, 2, 0, 0, 0, 0, 0, 0, 0, 0]
PET_COLUMNS = saved.PET_COLUMNS + tuple('item_duration_'+str(i) for i in range(3))
COLUMNS = {'u_hero': saved.COLUMNS['u_hero'], 'u_item': mapped.ITEM_COLUMNS, 'u_hench_1': PET_COLUMNS}
require(all(set(c) <= set(mapped.COLUMNS[t]) | {'name'} for t,c in COLUMNS.items()), 'Established columns only')
TAGS = {'u_hero': 1, 'u_item': 2, 'u_hench_1': 3}
model = public.saved.model
schema_query = FunctionType(public.saved.schema_query.__code__, globals())
validate_schema = FunctionType(public.saved.validate_schema.__code__, globals())
QUERY_PLAN = (('identity_before', public.IDENTITY_QUERY), ('schema', schema_query(tuple(COLUMNS))),
    ('hero', public.HERO_QUERY), ('bag', public.BAG_QUERY.replace('LIMIT 81', 'LIMIT 13')),
    ('pets', 'SELECT '+','.join('CAST('+c+' AS CHAR)' if c in ('serial','exp') else c for c in PET_COLUMNS)
     +' FROM gamedata.u_hench_1 WHERE '+OWNER+' ORDER BY position,hench_order,serial LIMIT 7;'),
    ('identity_after', public.IDENTITY_QUERY))
WIDTHS = dict(identity_before=(5,2), schema=(5,sum(map(len,COLUMNS.values()))+1), hero=(5,2),
    bag=(12,13), pets=(len(PET_COLUMNS),7), identity_after=(5,2))
SUCCESS_FLAGS = ('real_browser', 'result_display_verified', 'recovery_verified', 'normal_close_verified',
    'ended_offline', 'protected_assets_verified', 'source_hashes_stable')
PROOF_FLAGS = ('full_assets_recovered', 'normal_close', 'old_conflict_not_upgraded', 'save_inspection_authorized')
ASSET_FIELDS = saved.ASSET_FIELDS + ('synthesis_techniques', 'synthesis_techniques_complete')


def assets(state):
    require(state['mode']=='standalone' and state['phase']=='online' and state['ready'] is True
        and state['connected'] is True and state['world']['map']=='057', 'Complete current057 snapshot')
    chosen=[c for c in state['characters'] if exact(c['slot'],SLOT)]
    w=state['world'];p=w['player']
    require(len(chosen)==1 and chosen[0]['name']==p['name']==NAME and exact(chosen[0]['type'],0)
        and exact(p['type'],0) and exact(p['level'],15) and exact(p['gold'],2825212), 'Fixed result owner/wallet')
    require(all(w[k] is True for k in saved.ASSET_FIELDS[-3:]) and w['synthesis_techniques_complete'] is True
        and '0x68' in w['initial_sections'] and exact(w['synthesis_techniques'],TECHNIQUES), 'Complete public assets/44')
    bag=public.inventory(w['inventory'])
    require([r['slot'] for r in bag]==list(range(12)), 'Exactly twelve occupied pockets and no equipment')
    require(set(w['pets'])=={'1:'+str(i) for i in PET_SLOTS}, 'Exactly six pockets; consumed source slot1 empty')
    result={k:copy.deepcopy(w[k]) for k in ASSET_FIELDS};generations=[]
    for address,row in result['pets'].items():
        require(type(row.get('generation')) is int and row['generation']>0
            and type(row.get('record_hex')) is str and re.fullmatch('[0-9a-f]{240}',row['record_hex']), 'Complete pet packet')
        view=saved.PetView.from_packet(b'\x67'+bytes.fromhex(row['record_hex']))
        require(exact(row,saved.row_from_view(view,row['generation'])) and row['storage']==1
            and address=='1:'+str(row['slot']) and type(row['equipment_slots']) is int
            and 0<=row['equipment_slots']<=3 and exact(row['equipment_items'],[0]*3)
            and exact(row['equipment_durations'],[0]*3), 'Exact packet-derived pet including empty open capacity')
        generations.append(row['generation'])
        raw=bytearray.fromhex(row['record_hex']);raw[96:100]=b'\x00'*4  # T373 established transient timer only.
        for key in ('generation','origin','raw_hash','record_hex','projection_revision','provenance'):row.pop(key)
        row['stable_record_hex']=raw.hex()
    require(len(set(generations))==6,'Distinct pet generations')
    # New66 owns position/entity identity; adapter compares each actual new66.
    for field in ('cell','entity_id'):result['player'].pop(field)
    return result


def snapshot(report, offline_epoch, live_source_commit, baseline):
    require(report.get('tool')=='T670' and report.get('status')=='passed'
        and report.get('actual_game_server') is True and report.get('synthetic_events') is False
        and report.get('root_action_required') is False and exact(report.get('errors'),[])
        and all(report.get(k) is True for k in SUCCESS_FLAGS), 'Actual completed T670 required')
    require(type(live_source_commit) is str and re.fullmatch('[0-9a-f]{40}',live_source_commit)
        and report.get('source_commit')==live_source_commit, 'Bound actual source commit')
    sources=report['source_sha256']
    require(type(sources) is dict and sources and all(type(k) is str and type(v) is str
        and re.fullmatch('[0-9a-f]{64}',v) for k,v in sources.items())
        and report['source_digest']==safe.prior.source_digest(sources), 'Actual source inventory digest')
    finals=[x['state'] for x in report['steps'] if x.get('step')=='before_normal_close']
    require(len(finals)==1, 'Unique final snapshot');final=finals[0]
    require(exact(assets(final),assets(baseline)), 'All actual308 protected assets remain unchanged')
    require(final['epoch']>baseline['epoch'] and exact(final['epoch'],offline_epoch-1)
        and exact(final['retry'],report['terminal_state']['retry']) and exact(final['transport']['zone_connections'],1)
        and exact(report['close_identity'],dict(attempt=final['epoch'],public=final['epoch'],zones=1,retry=final['retry'])),
        'Owned recovered entry and normal close')
    requests=report['requests']
    require([r['path'] for r in requests]==['/api/login','/api/characters/select','/api/resync','/api/logout'],
        'Exactly login/select/resync/logout, no economic replay')
    require(exact(requests[1]['body']['slot'],2) and requests[1]['body']['name']==NAME
        and exact(requests[-1]['body'],{}), 'Directed dedicated selection and close')
    require(all(report['recovery'].get(k) is True for k in ('no_old_POST_replay','full_assets_verified',
        'actual44_verified','new_receipt_absent','old307_conflict_not_upgraded','old_service_and_selection_isolated')),
        'Actual recovery and no old conflict upgrade')
    require(final.get('pet_synthesis_operation') is None and exact(final['pet_synthesis_operations'],[])
        and all(final['pet_synthesis_service'].get(k) is None for k in ('service','pending','result','candidate')),
        'No synthesized receipt or selected service carried into new gateway')
    for container in (final,final['world']):
        for key,value in container.items():
            if key.endswith('_operation'):require(value is None,'No current economic operation')
            if key.endswith('_pending'):require(value=={} if key=='pickup_pending' else value is None,'No pending operation')
    require(final['pending'] is None and final['character_selection'] is None,'No global pending operation')
    return dict(character=dict(name=NAME,slot=SLOT,type=0,serial=SERIAL),gold=2825212,
        public_player=copy.deepcopy(final['world']['player']),inventory=public.inventory(final['world']['inventory']),
        pets=copy.deepcopy(final['world']['pets']),synthesis_techniques=TECHNIQUES[:],
        snapshot_epoch=final['epoch'],offline_epoch=offline_epoch,report_source_commit=live_source_commit,
        report_source_digest=report['source_digest'],historical_receipt_status='conflict_prior_session_preserved')


def schema(rows):
    result={(t,c):(dtype,unsigned) for t,c,dtype,unsigned in validate_schema(rows,tuple(COLUMNS)).values()}
    require(result['u_hench_1','exp'][0]=='bigint','Exact u64 XP schema')
    return result


def pet_values(row):
    return dict(saved.pet_values(row),**{'item_duration_'+str(i):row['equipment_durations'][i] for i in range(3)})


def validate_step(step,rows,metadata,expected):
    require(selected.bounded(rows,*WIDTHS[step]),'Bounded complete numeric result')
    if step.startswith('identity_'):public.identity(rows);return
    if step=='schema':metadata.update(schema(rows));return
    table={'hero':'u_hero','bag':'u_item','pets':'u_hench_1'}[step]
    columns=COLUMNS[table][:-1] if step=='hero' else COLUMNS[table]
    saved.numeric_rows(rows,table,columns,metadata)
    if step in ('hero','bag'):return public.validate_step(step,rows,metadata,expected)
    require(len(rows)==6,'Exactly six saved pets; overflow refused')
    records=[dict(zip(PET_COLUMNS,r)) for r in rows]
    require([r['hench_order'] for r in records]==list(PET_SLOTS) and all(r['position']==1 for r in records),
        'Exact current six saved pocket addresses')
    require(len({r['serial'] for r in records})==6 and all(r['serial']>0 for r in records),'Unique nonzero observed pet serials')
    for r in records:
        for k in ('serial','exp'):r[k]=str(r[k])
        wanted=pet_values(expected['pets']['1:'+str(r['hench_order'])])
        require(exact({k:r[k] for k in wanted},wanted),'Every selected pet mapped field including mixnum/capacity')
    return records


def observation(step,frame,rows):
    valid=frame=='complete' and selected.bounded(rows,*WIDTHS[step])
    columns=PET_COLUMNS if step=='pets' else COLUMNS['u_item'] if step=='bag' else ('id_idx','hero_order','serial','hero_type','gold')
    return dict(result_frame=frame,row_count=len(rows) if type(rows) is list else None,
        rows=[[str(v) if step!='schema' and columns[i] in ('serial','exp') and type(v) is int else v
            for i,v in enumerate(row)] for row in rows] if valid else None)


def comparison(data,metadata,expected):
    require(set(data)=={s for s,_ in QUERY_PLAN},'All six results required')
    pets=validate_step('pets',data['pets'],metadata,expected)
    bag=validate_step('bag',data['bag'],metadata,expected)
    return dict(character=expected['character'],selected_fields_match=True,gold=expected['gold'],inventory=bag,pets=pets,
        gold_sql_verified=True,inventory_sql_verified=True,pets_sql_verified=True,
        synthesis_techniques=expected['synthesis_techniques'],techniques_reentry_verified=True,techniques_sql_verified=False,
        technique_sql_limitation='No established saved-column mapping; actual44 reentry only.',
        historical_receipt_status=expected['historical_receipt_status'],owner_cumulative_XP_compared=False,
        metadata=[dict(table=t,column=c,type=d,unsigned=u) for (t,c),(d,u) in metadata.items()],
        immediate_SQL_before_state_available=False,pet_serial_continuity_verified=False,
        permanent_wire_identity_verified=False,atomic_multi_table_save_verified=False,
        crash_durability_verified=False,full_save_verified=False)
