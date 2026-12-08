"""T643 pure paid-revive report and selected SQL comparison; no I/O."""
import copy
import re
from types import FunctionType
import quest2_acceptance_save_model as accepted
import starter_reward_save_model as mapped
from pet_view import PetView

safe, public, selected = accepted.safe, accepted.public, accepted.selected
require, exact = accepted.require, accepted.exact
NAME, SLOT, SERIAL = accepted.NAME, accepted.SLOT, accepted.SERIAL
OWNER = public.OWNER
BASELINE = 'docs/evidence/t639-map023-npc-actual01/report.json'
BASELINE_SHA = '65324162a425de6ec5aa7fc36740a70bab525b30a6dac84f6018de9acce44cc1'
PROOF_FLAGS = ('save_inspection_authorized', 'complete_final_public_snapshot_verified',
    'no_unresolved_economic_result', 'paid_revive_confirmed', 'authoritative_BE_then_A4_verified',
    'recovered_new_entry_verified', 'normal_offline_verified', 'complete_protected_assets_verified')
SUCCESS_FLAGS = ('real_browser', 'ended_offline', 'normal_close_verified', 'source_hashes_stable',
    'protected_assets_verified', 'recovery_verified', 'paid_revive_confirmed',
    'cancel_zero_POST', 'same_session_refresh_zero_POST')
ASSET_FIELDS = ('player', 'inventory', 'pets', 'skills', 'skill_points', 'quests',
    'pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete')
PET_COLUMNS = ('id_idx', 'hero_order', 'serial', 'position', 'hench_order', 'monster_type',
    'sex', 'state', 'mixnum', 'baselevel', 'exp', 'hp', 'mp', 'growthtype', 'enchant_grade',
    'item_slot_total', 'item_idx_0', 'item_idx_1', 'item_idx_2')
require(set(PET_COLUMNS) <= set(mapped.PET_COLUMNS), 'Only established saved columns')
COLUMNS = {'u_hero': ('id_idx', 'hero_order', 'serial', 'hero_type', 'gold', 'name'),
           'u_hench_1': PET_COLUMNS}
TAGS = {'u_hero': 1, 'u_hench_1': 2}
# Reviewed numeric schema functions, locally bound to this small inventory.
model = public.saved.model
schema_query = FunctionType(public.saved.schema_query.__code__, globals())
validate_schema = FunctionType(public.saved.validate_schema.__code__, globals())
QUERY_PLAN = (('identity_before', public.IDENTITY_QUERY),
    ('schema', schema_query(tuple(COLUMNS))), ('hero', public.HERO_QUERY),
    ('pets', 'SELECT '+','.join('CAST('+c+' AS CHAR)' if c in ('serial','exp') else c for c in PET_COLUMNS)
     +' FROM gamedata.u_hench_1 WHERE '+OWNER+' ORDER BY position,hench_order,serial LIMIT 7;'),
    ('identity_after', public.IDENTITY_QUERY))
WIDTHS = dict(identity_before=(5,2), schema=(5,sum(map(len,COLUMNS.values()))+1),
    hero=(5,2), pets=(len(PET_COLUMNS),7), identity_after=(5,2))
identity = public.identity


def row_from_view(view, generation):
    p = view.public()
    return dict(p['view'], generation=generation, origin=p['origin'], projection_revision=p['revision'],
        provenance=p['provenance'], stats_current=p['stats_current'],
        record_hex=p['origin']['record_hex'], raw_hash=p['origin']['raw_hash'])


def pet(row, address, *, revived=False):
    require(type(row) is dict and type(row.get('generation')) is int and row['generation'] > 0
        and type(row.get('record_hex')) is str and re.fullmatch('[0-9a-f]{240}', row['record_hex']),
        'Complete original pet row')
    view = PetView.from_packet(b'\x67'+bytes.fromhex(row['record_hex']))
    if revived: view = view.revived()
    require(exact(row, row_from_view(view,row['generation'])) and row['storage']==1
        and address=='1:'+str(row['slot']) and row['equipment_slots']==0, 'Exact full PetView row')
    return view


def assets(state, *, projected=False):
    require(state['mode']=='standalone' and state['phase']=='online' and state['connected'] is True
        and state['ready'] is True, 'Complete online public state')
    chosen=[c for c in state['characters'] if exact(c.get('slot'),SLOT)];w=state['world']
    require(len(chosen)==1 and chosen[0]['name']==NAME and exact(chosen[0]['type'],0)
        and w['player']['name']==NAME and exact(w['player']['type'],0), 'Fixed slot2 identity')
    require(all(w[k] is True for k in ASSET_FIELDS[-3:]) and '0x68' in w['initial_sections']
        and set(w['pets'])=={'1:'+str(i) for i in range(6)}, 'Complete six-pet and asset snapshot')
    public.resolved_operations(state); public.inventory(w['inventory'])
    generations=[]
    for address,row in w['pets'].items():
        pet(row,address,revived=projected and address=='1:1');generations.append(row['generation'])
    require(len(set(generations))==6,'Unique source generations')
    result={k:copy.deepcopy(w[k]) for k in ASSET_FIELDS}
    for field in ('cell','entity_id'):result['player'].pop(field)
    return result


def cross_entry(before, after, *, paid=False):
    """Compare actual records/all fields; only the established timer may drift."""
    require(set(before)==set(after)=={'1:'+str(i) for i in range(6)}, 'All six addresses')
    for address,a in before.items():
        b=after[address];pet(a,address,revived=paid and address=='1:1');pet(b,address)
        aa=bytearray.fromhex(a['record_hex']);bb=bytes.fromhex(b['record_hex'])
        if paid and address=='1:1':
            aa[30]=0
            aa[81:85]=aa[85:89]  # stats[10:12] HP/MP from stats[12:14].
        require(all(aa[i]==bb[i] for i in range(120) if i not in range(96,100)),
            'Cross-entry record changed outside paid state/HP/MP and T373 timer')
        left=copy.deepcopy(a);right=copy.deepcopy(b)
        for row in (left,right):
            for key in ('generation','origin','record_hex','raw_hash','projection_revision','provenance'):row.pop(key)
        require(exact(left,right), 'Every recovered pet functional field preserved')


def snapshot(report, offline_epoch, live_source_commit, baseline):
    require(report.get('tool')=='T641' and report.get('status')=='passed'
        and report.get('actual_game_server') is True and report.get('synthetic_events') is False
        and report.get('root_action_required') is False and exact(report.get('errors'),[])
        and all(report.get(k) is True for k in SUCCESS_FLAGS),'Actual completed paid revive required')
    require(type(live_source_commit) is str and re.fullmatch('[0-9a-f]{40}',live_source_commit)
        and report.get('source_commit')==live_source_commit, 'Explicit live source binding')
    sources=report['source_sha256']
    require(type(sources) is dict and bool(sources) and all(type(k) is str and type(v) is str
        and re.fullmatch('[0-9a-f]{64}',v) for k,v in sources.items())
        and report['source_digest']==safe.prior.source_digest(sources), 'Live source inventory digest')
    finals=[s['state'] for s in report['steps'] if s.get('step')=='before_normal_close']
    require(len(finals)==1,'Unique final restored snapshot');final=finals[0]
    action=report['payment'];before=action['before'];after=action['after'];body=action['body'];receipt=action['receipt']
    original=assets(baseline);old=assets(before);new=assets(after,projected=True);restored=assets(final)
    cross_entry(original['pets'],old['pets']);original['pets']=copy.deepcopy(old['pets'])
    require(exact(original,old) and exact(old['player']['gold'],1719915), 'Exact T639 full protected preimage')
    require(before['world']['map']==after['world']['map']==final['world']['map']=='057', 'Current resource28 map')
    require(exact(final['epoch'],offline_epoch-1) and final['epoch']>before['epoch']
        and exact(final['retry'],report['terminal_state']['retry'])
        and exact(final['transport']['zone_connections'],1)
        and exact(report['close_identity'],dict(attempt=final['epoch'],public=final['epoch'],zones=1,retry=final['retry'])),
        'Restored owned connection and close')
    require(set(body)=={'epoch','request_id','pocket_slot','expected_source','expected_service','expected_fee','expected_gold'}
        and exact(body['epoch'],before['epoch']) and exact(after['epoch'],before['epoch'])
        and exact(body['pocket_slot'],1) and exact(body['expected_source'],old['pets']['1:1'])
        and exact(body['expected_gold'],1719915), 'Exact payment request preimage')
    service=body['expected_service'];fee=body['expected_fee'];tax=service['tax_ratio_raw']
    require(type(tax) is int and 0<tax<=255 and type(fee) is int and fee==(1024*tax+50)//100
        and fee>0 and service['service']=='pet_revive' and exact(service['mode'],0)
        and exact(service['resource'],28) and exact(before['pet_revive_service']['service'],service),
        'Positive actual original tax/fee and current resource28 service')
    require(old['pets']['1:1']['variant']==1 and old['pets']['1:1']['level']==16, 'Fixed dead target')
    wanted=dict(kind='pet_revive',request_id=body['request_id'],pocket_slot=1,
        source_generation=old['pets']['1:1']['generation'],epoch=body['epoch'],npc=service['npc'],
        resource=28,tax_ratio_raw=tax,service_request_id=service['request_id'],
        service_revision=service['revision'],fee=fee,gold_before=1719915,status='confirmed')
    require(type(body['request_id']) is str and re.fullmatch('[A-Za-z0-9_-]{1,80}',body['request_id'])
        and exact(receipt,wanted) and exact(after['pet_revive_operation'],receipt)
        and exact(final['pet_revive_operation'],dict(receipt,prior_session=True))
        and exact(after['pet_revive_operations'],[receipt]) and exact(final['pet_revive_operations'],[]),
        'Confirmed current receipt; restored receipt is historical only')
    intended=copy.deepcopy(old);intended['player']['gold']-=fee
    intended['pets']['1:1']=row_from_view(pet(old['pets']['1:1'],'1:1').revived(),old['pets']['1:1']['generation'])
    require(exact(intended,new),'Only exact gold debit and full A4 target projection may change')
    cross_entry(new['pets'],restored['pets'],paid=True);new['pets']=copy.deepcopy(restored['pets'])
    require(exact(new,restored),'Complete recovered protected assets')
    requests=report['requests'];events=report['events']
    require(type(requests) is list and type(events) is list and bool(events), 'Actual request/event evidence')
    recovery=report['recovery']
    require(all(recovery.get(k) is True for k in ('fresh66_six67_68_43','prior_receipt_unchanged','no_old_POST_replay'))
        and exact(recovery['new_attempt'],final['epoch']) and exact(recovery['public_epoch'],final['epoch']),
        'Fresh full recovered entry with no payment replay')
    rows=[e for e in events if exact(e.get('epoch'),body['epoch'])
        and type(e.get('id')) is int and e['id']>before['last_event_id']]
    gold=[e for e in rows if e.get('type')=='gold' and exact(e.get('gold'),1719915-fee)]
    owner=[e for e in rows if e.get('type')=='owner_pets' and exact(e.get('opcode'),164)]
    confirmed=[e for e in rows if e.get('type')=='pet_revive_operation' and exact(e.get('operation'),receipt)]
    require(gold and len(owner)==1 and confirmed and gold[0]['id']<owner[0]['id']<confirmed[-1]['id'],
        'Ordered authoritative gold then owner A4 then confirmed receipt')
    payments=[r for r in requests if r.get('path')=='/api/pets/revive/one']
    require(len(payments)==1 and exact(payments[0]['body'],body), 'Exactly one payment POST')
    return dict(character=dict(name=NAME,slot=SLOT,type=0,serial=SERIAL),gold=restored['player']['gold'],
        pets=copy.deepcopy(restored['pets']),snapshot_epoch=final['epoch'],offline_epoch=offline_epoch,
        report_source_commit=live_source_commit,report_source_digest=report['source_digest'],
        confirmed_request_id=receipt['request_id'],fee=fee,tax_ratio_raw=tax)


def schema(rows):
    result={(t,c):(dtype,unsigned) for t,c,dtype,unsigned in validate_schema(rows,tuple(COLUMNS)).values()}
    require(result['u_hench_1','exp'][0]=='bigint','Exact u64 XP schema')
    return result


def numeric_rows(rows, table, columns, metadata):
    for row in rows:
        require(type(row) is list and len(row)==len(columns), 'Selected row width')
        for c,v in zip(columns,row):
            dtype,unsigned=metadata[table,c]
            bits=min(mapped.INTEGER_BITS[dtype]-(not unsigned),mapped._supported_bits(table,c))
            require(mapped._uint(v,bits), 'Exact numeric value within observed schema')
        require(exact(row[:2],[1,2]),'Owner1 slot2 only')


def pet_values(row):
    raw=bytes.fromhex(row['record_hex'])
    return dict(position=row['storage'],hench_order=row['slot'],monster_type=row['resource'],sex=row['sex'],
        state=row['variant'],mixnum=int.from_bytes(raw[31:33],'little'),baselevel=row['level'],
        exp=row['experience'],hp=row['stats'][10],mp=row['stats'][11],growthtype=raw[90],
        enchant_grade=raw[91],item_slot_total=row['equipment_slots'],
        **{'item_idx_'+str(i):row['equipment_items'][i] for i in range(3)})


def validate_step(step,rows,metadata,expected):
    require(selected.bounded(rows,*WIDTHS[step]),'Bounded complete selected rows')
    if step.startswith('identity_'):identity(rows);return
    if step=='schema':metadata.update(schema(rows));return
    table='u_hero' if step=='hero' else 'u_hench_1'
    columns=COLUMNS[table][:-1] if step=='hero' else PET_COLUMNS
    numeric_rows(rows,table,columns,metadata)
    if step=='hero':
        require(exact(rows,[[1,2,int(SERIAL),0,expected['gold']]]),'Saved identity and exact paid wallet');return
    require(len(rows)==6,'Exactly six saved pets; overflow refused')
    records=[dict(zip(PET_COLUMNS,r)) for r in rows]
    require([r['hench_order'] for r in records]==list(range(6)) and all(r['position']==1 for r in records),
        'All six unique pocket addresses in order')
    require(len({r['serial'] for r in records})==6 and all(r['serial']>0 for r in records),'Unique nonzero observed pet serials')
    for r in records:
        for key in ('serial','exp'):r[key]=str(r[key])
        wanted=pet_values(expected['pets']['1:'+str(r['hench_order'])])
        require(exact({k:r[k] for k in wanted},wanted),'Every selected saved pet field')
    return records


def observation(step,frame,rows):
    valid=frame=='complete' and selected.bounded(rows,*WIDTHS[step])
    columns=PET_COLUMNS if step=='pets' else ('id_idx','hero_order','serial','hero_type','gold')
    return dict(result_frame=frame,row_count=len(rows) if type(rows) is list else None,
        rows=[[str(v) if step!='schema' and columns[i] in ('serial','exp') and type(v) is int else v
            for i,v in enumerate(row)] for row in rows] if valid else None)


def comparison(data,metadata,expected):
    pets=validate_step('pets',data['pets'],metadata,expected)
    return dict(character=expected['character'],selected_fields_match=True,gold=expected['gold'],
        gold_sql_verified=True,pets_sql_verified=True,pets=pets,fee=expected['fee'],
        target='1:1',confirmed_request_id=expected['confirmed_request_id'],
        metadata=[dict(table=t,column=c,type=d,unsigned=u) for (t,c),(d,u) in metadata.items()],
        immediate_SQL_before_state_available=False,pet_serial_continuity_verified=False,
        permanent_wire_identity_verified=False,atomic_multi_table_save_verified=False,
        crash_durability_verified=False,full_save_verified=False)
