"""T590 offline final-image checks; selected SQL has no gameplay authority."""
import copy
import re
import check_stack_purchase_save as saved

require, exact = saved.require, saved.exact
uint = saved.model.uint
NAME, SLOT, SERIAL = saved.NAME, saved.SLOT, saved.SERIAL
ITEM_FIELDS = saved.ITEM_FIELDS
COLUMNS = saved.COLUMNS
SCHEMA_TABLES = ('u_hero', 'u_item')
OWNER = 'id_idx=1 AND hero_order=2'
IDENTITY_QUERY = ("SELECT id_idx,hero_order,CAST(serial AS CHAR),hero_type,"
    "COALESCE(BINARY name=BINARY '1707120702',0) FROM gamedata.u_hero WHERE " + OWNER + ' LIMIT 2;')
HERO_QUERY = 'SELECT id_idx,hero_order,CAST(serial AS CHAR),hero_type,gold FROM gamedata.u_hero WHERE ' + OWNER + ' LIMIT 2;'
BAG_QUERY = ('SELECT id_idx,hero_order,CAST(serial AS CHAR),item_idx,socket_type,socket_num,count,opt,opt_level,duration,synergy,synergy_level '
    'FROM gamedata.u_item WHERE ' + OWNER + ' ORDER BY socket_type,socket_num,serial LIMIT 81;')
QUERY_PLAN = (('identity_before', IDENTITY_QUERY), ('schema', saved.schema_query(SCHEMA_TABLES)),
    ('hero', HERO_QUERY), ('bag', BAG_QUERY), ('identity_after', IDENTITY_QUERY))
WIDTHS = dict(identity_before=(5,2), schema=(5,19), hero=(5,2), bag=(12,81), identity_after=(5,2))


def identity(rows):
    saved.model.rows(rows,5,1)
    require(exact(rows,[[1,2,int(SERIAL),0,1]]),'Unique fixed owner/slot/serial/type/name')


def inventory(value):
    require(type(value) is dict and set(value)=={'pocket','equipment'} and exact(value['equipment'],{}),
            'Complete pocket and empty equipment')
    pocket=value['pocket'];require(type(pocket) is dict and len(pocket)<=80,'Bounded pocket')
    result=[]
    for key,row in pocket.items():
        require(type(row) is dict and set(row)==set(ITEM_FIELDS)
            and all(type(v) is int for v in row.values()) and key==str(row['slot']), 'Exact public item fields/address')
        saved.items.item(0,row['item'],row['slot'],row['count'],row['option'],row['option_level'],
                         row['duration'],row['synergy'],row['synergy_level'],maximum_slot=80)
        result.append(copy.deepcopy(row))
    return sorted(result,key=lambda r:r['slot'])


def public_world(state):
    world=state['world'];player=world['player']
    require(player['name']==NAME and exact(player['type'],0),'Fixed public player')
    require(uint(player['gold']) and uint(player['level'],16) and player['level']>0
        and uint(player['free_points'],16) and type(player['stats']) is list and len(player['stats'])==14
        and all(uint(v,16) for v in player['stats']),'Complete bounded public player')
    require('0x68' in world['initial_sections'] and world['quests_snapshot_complete'] is True,'Complete inventory/quest snapshot')
    quests=world['quests']
    require(type(quests) is dict and set(quests)<={'1'} and uint(quests.get('1',0),8)
        and quests.get('1',0) in (0,1,2),'Only observed task1 public state0/1/2')
    return player,inventory(world['inventory'])


def resolved_operations(state):
    """Check current operation surfaces, never interpret old history as new ACKs."""
    require(state.get('pending') is None and state.get('character_selection') is None,'No pending global action')
    for container in (state,state['world']):
        for key,value in container.items():
            if key.endswith('_pending'):
                require(exact(value,{}) if key=='pickup_pending' else value is None,'No pending action')
            if key.endswith('_operation') and value is not None:
                require(type(value) is dict and value.get('status') in ('confirmed','rejected'), 'Unresolved current operation')
            if key.endswith('_session') and type(value) is dict:
                require(value.get('pending') is None and value.get('uncertain',False) is False,'Unresolved session')
    for key in ('quest_action','skill_learning','pet_revive_service'):
        action=state.get(key,{})
        require(type(action) is dict and action.get('pending') is None and action.get('uncertain',False) is False
            and (action.get('operation') is None or action['operation'].get('status') in ('confirmed','rejected')),
            'Unresolved nested operation')


def snapshot(report,offline_epoch,live_source_commit):
    require(report.get('status') in ('passed','partial') and report.get('actual_game_server') is True
        and report.get('synthetic_events') is False and report.get('root_action_required') is False
        and all(report.get(k) is True for k in ('ended_offline','normal_close_verified','source_hashes_stable',
                                             'protected_assets_verified')),'Completed actual report required; failed refused')
    require(type(live_source_commit) is str and re.fullmatch('[0-9a-f]{40}',live_source_commit)
        and report.get('source_commit')==live_source_commit,'Explicit live source commit')
    selected=[s for s in report['steps'] if s.get('step')=='before_normal_close']
    require(len(selected)==1,'Unique final online snapshot')
    state=selected[0]['state']
    require(state['mode']=='standalone' and state['phase']=='online' and state['connected'] is True
        and state['ready'] is True and exact(state['epoch'],offline_epoch-1)
        and exact(state['retry'],report['terminal_state']['retry'])
        and exact(state['transport']['zone_connections'],1),'Owned final online snapshot')
    chosen=[c for c in state['characters'] if exact(c.get('slot'),SLOT)]
    require(len(chosen)==1 and chosen[0]['name']==NAME and exact(chosen[0]['type'],0),'Selected slot2 identity')
    resolved_operations(state);player,bag=public_world(state)
    changes=[]
    for p in report.get('pickups',[]):
        receipt=p['receipt'];body=p['body'];drop=receipt['drop']
        require(receipt['kind']=='pickup_item' and receipt['status']=='confirmed'
            and receipt['own_pickup_observed'] is True and receipt['recovery_required'] is False
            and receipt['reason'] is None and receipt['request_id']==body['request_id']
            and exact(drop,body['expected']) and exact(drop['kind'],0)
            and uint(drop['item'],16) and drop['item'] in (354,355,356)
            and uint(drop['count'],16) and drop['count']>0,'Confirmed ordinary bead double evidence')
        before=p['before'];after=p['after']
        require(exact(before['epoch'],body['epoch']) and exact(after['epoch'],body['epoch']),'Pickup epoch binding')
        _,old=public_world(before);_,new=public_world(after)
        old={r['slot']:r for r in old};new={r['slot']:r for r in new}
        row=receipt['item_observed'];slot=receipt['slot']
        require(type(slot) is int and slot in new and exact(row,new[slot]) and row['item']==drop['item'], 'Receipt destination image')
        prior=old.get(slot);target=copy.deepcopy(row)
        require(row['count']==(prior['count'] if prior else 0)+drop['count'],'Pickup exact quantity delta')
        if prior:
            target['count']=prior['count'];require(exact(target,prior),'Stack fields preserved')
        require(exact({k:v for k,v in old.items() if k!=slot},{k:v for k,v in new.items() if k!=slot}),
                'Other pickup slots preserved')
        require(all(row[k]==0 for k in ('option','option_level','duration','synergy','synergy_level')),'Ordinary bead fields')
        changes.append(dict(request_id=body['request_id'],epoch=body['epoch'],slot=slot,item=drop['item'],count=drop['count']))
    require(len({c['request_id'] for c in changes})==len(changes),'Unique pickup evidence')
    return dict(character=dict(name=NAME,slot=SLOT,type=0,serial=SERIAL), public_player=copy.deepcopy(player),
        inventory=bag,public_quests=copy.deepcopy(state['world']['quests']),confirmed_pickups=changes,
        snapshot_epoch=state['epoch'],offline_epoch=offline_epoch,report_source_commit=live_source_commit)


def schema(rows):
    return {(t,c):(dtype,unsigned) for t,c,dtype,unsigned in saved.validate_schema(rows,SCHEMA_TABLES).values()}


def validate_step(step,rows,metadata,expected):
    saved.model.rows(rows,*WIDTHS[step])
    if step.startswith('identity_'):identity(rows);return
    if step=='schema':metadata.update(schema(rows));return
    table='u_hero' if step=='hero' else 'u_item'
    cols=('id_idx','hero_order','serial','hero_type','gold') if step=='hero' else COLUMNS['u_item']
    for row in rows:
        for column,value in zip(cols,row):
            dtype,unsigned=metadata[table,column]
            bits=(8,16,24,32,64)[saved.model.TYPES.index(dtype)]
            require(uint(value,bits-(not unsigned)),'Selected schema numeric bound')
        require(exact(row[:2],[1,2]),'Selected row ownership')
    if step=='hero':
        require(exact(rows,[[1,2,int(SERIAL),0,expected['public_player']['gold']]]),'Saved role/wallet')
    else:
        bag=[]
        for r in rows:
            require(r[4]==0,'Equipment must remain empty')
            bag.append(saved.items.item(r[2],r[3],r[5],*r[6:],maximum_slot=80))
        require(exact([{k:r[k] for k in ITEM_FIELDS} for r in sorted(bag,key=lambda r:r['slot'])],
                      expected['inventory']),'Every saved slot/count/additional field')
        return sorted(bag,key=lambda r:r['slot'])
