"""T1419 candidate pure proof, not a driver or authorization.
Existing root proves authentication/normal B0 transport before using the result.
"""
from copy import deepcopy
import dye807_assets as entry
import counter_learning_assets as common
import test_return_scroll_live as scroll
from test_area_stun_live import assets as full_assets
from return_scroll import ReturnScrollUse
from gameplay import inventory_delta
from live_owned_session import require

def fresh_proof(state,rows):
    entry.current(state);scroll.owner_motion(state)
    require(state['world']['map'] in ('057','111'),'Only fresh057 or111')
    require(state['shop_session']['catalog'] is None,'No open shop')
    result=entry.entry_proof(state,rows)
    require(entry.command_writes(state)=={'zone:send:100':1,'zone:send:105':1},'Fresh zero business')
    require(not any(p['skill']==7 for p in state['world']['skills']),'Skill7 already learned; do not replay')
    return dict(action='already057' if state['world']['map']=='057' else 'one_return',entry=result,
                source=None if state['world']['map']=='057' else scroll.choose(state))

def check_return_counts(before,after):
    a,b=entry.command_writes(before),entry.command_writes(after)
    delta={k:b.get(k,0)-a.get(k,0) for k in a.keys()|b.keys()}
    delta={k:v for k,v in delta.items() if v}
    require(delta in ({'zone:send:132':1,'zone:send:105':1},
                     {'zone:send:132':1,'zone:send:105':1,'zone:send:100':1}),
            'Exactly one84/69 and optional64; no unknown business')
    entry.heartbeat_progress(before,after,limit=7)
    return dict(commands=delta,heartbeat_before=entry.heartbeat_count(before,7),
                heartbeat_after=entry.heartbeat_count(after,7))

def return_proof(before,after,body,rows):
    """Confirmed destination057 only. Non057 gets root-owned cleanup, no learning.
    Retains full raw evidence, exact source85 and the real ReturnScrollUse result.
    """
    entry.current(before);entry.current(after)
    require(before['world']['map']=='111' and after['world']['map']=='057','Unexpected destination: stop, do not explore or consume again')
    require(after['epoch']==before['epoch']+1 and after['retry']==before['retry']
        and after['entry_generation']>before['entry_generation'],'One same-connection normal B0 entry')
    require(0<common.clock(after['bridge_ms'])-common.clock(before['bridge_ms'])<=180000,'Finite180-second prerequisite')
    item=scroll.choose(before);rid=body.get('request_id')
    require(common.raw_equal(body,dict(epoch=before['epoch'],request_id=rid,source_slot=1,expected=item)),'Full fixed8593 intent')
    # prefix validates all original row clocks/order; union never concatenates epochs.
    common.prefix(before,rows);common.prefix(after,rows)
    raw=[r for r in rows if r['epoch'] in (before['epoch'],after['epoch']) and before['bridge_ms']<r['received_ms']<=after['bridge_ms']]
    logical=common.logical_rows(raw);packets=[bytes.fromhex(r['data'])for r in logical]
    require(all(b[0] in common.ENTRY|common.VISIBILITY|{0xbd,0xb0,0xb1,0x85,0x65} for b in packets),'Unreviewed business/owner packet')
    p=scroll.proofs(raw,before['epoch'],after['epoch'],item)
    require(len(p['source85'])==1 and sum(b[0]==0x85 for b in packets)==1,'One complete actual source85; no other inventory write')
    scroll.verify_receipt(before,after,item,rid,p)
    for opcode in (0x85,0xb0,0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0xbd,0xbe,0x49,0xfc,0x75):
        key='zone:receive:'+str(opcode)
        require(all(type(s['packet_counts'].get(key,0)) is int and 0<=s['packet_counts'].get(key,0)<=4294967295 for s in (before,after)),
                'True bounded RX counters')
        require(after['packet_counts'].get(key,0)-before['packet_counts'].get(key,0)==sum(q[0]==opcode for q in packets),
                'Original interval/RX count differs: '+hex(opcode))
    writes=check_return_counts(before,after)
    entry.command_writes(before);entry.command_writes(after);entry.heartbeat_progress(before,after,limit=7)
    old_entry=entry.entry_proof(before,rows);new_entry=entry.entry_proof(after,rows)
    model=ReturnScrollUse(rid,before['epoch'],1,item,'1707120702','111',scroll.owner_motion(before)['cell'])
    role=deepcopy(before['world']['player']);new66=False
    for row,b in zip(logical,packets):
        if b[0]==0x66:new66=True
        elif b[0]==0xbd and not new66:common.natural(role,b)
        if b[0]==0xb0:model.transition()
        elif b[0]==0x85 and not new66:
            slot,record=inventory_delta(b);require(slot==1,'Actual source slot');model.observe_source(record)
    model.ready(after['epoch'],'057',after['world']['player']['cell'],after['world']['inventory']['pocket'].get('1'))
    actual=deepcopy(after['return_scroll_operation']);actual.pop('prior_session',None)
    require(common.raw_equal(model.public(),actual),'Actual return receipt differs from original model')
    # New66 starts from the exact prior owner plus actual old-tail BD. New-entry BD
    # is independently replayed by entry_proof; no arbitrary HPMP range omission.
    loaded=deepcopy(new_entry['player66']);loaded.update(hp=loaded['stats'][10],max_hp=loaded['stats'][12])
    if 'mp' in role:loaded['mp']=loaded['stats'][11]
    for v in (role,loaded):v.pop('cell');v.pop('entity_id')
    require(common.raw_equal(role,loaded),'New66 owner/GP/budget/full14stats differs from proved old tail')
    a,b=full_assets(before['world']),full_assets(after['world']);changes=[]
    require(a['pets'].keys()==b['pets'].keys(),'Complete six-pet address set changed')
    for key,old in before['world']['pets'].items():
        new=after['world']['pets'][key]
        require(common.raw_equal(a['pets'][key],b['pets'][key]) and entry.matches_transfer_record(old['record_hex'],new['record_hex']),
                'Pet full decoded/116B or address changed')
        oldraw,newraw=bytes.fromhex(old['record_hex']),bytes.fromhex(new['record_hex'])
        changes.append(dict(key=key,before=old['record_hex'],after=new['record_hex'],offsets=[i for i in range(120)if oldraw[i]!=newraw[i]]))
    source=scroll.after_source(item)
    if source is None:a['inventory']['pocket'].pop('1')
    else:a['inventory']['pocket']['1']=source
    # Only comparison copies: all removed identity/position values came from raw66;
    # full owner proof and exact pet proof above precede these substitutions.
    a['map']=b['map'];a['player']=deepcopy(b['player'])
    require(common.raw_equal(a,b),'Protected inventory/8326/fullskills/SP/XP/44/quests changed')
    return dict(receipt=deepcopy(after['return_scroll_operation']),raw=deepcopy(raw),return_raw=p,
                before_entry=old_entry,after_entry=new_entry,writes=writes,pet_wire_changes=changes,
                gold_before=before['world']['player']['gold'],gold_after=after['world']['player']['gold'],
                source_before=item,source_after=source,selected_save_verified=False)

def idle_proof(before,after,rows):
    """Only actual same-entry owner BD may change; no business or movement."""
    entry.current(before);entry.current(after)
    require(all(common.raw_equal(before[k],after[k]) for k in ('epoch','entry_generation','retry')),'Same current entry')
    require(0<=common.clock(after['bridge_ms'])-common.clock(before['bridge_ms'])<=180000,'Idle finite clock')
    entry.entry_proof(before,rows);entry.entry_proof(after,rows)
    raw=[r for r in common.prefix(after,rows) if r['received_ms']>before['bridge_ms']]
    role=deepcopy(before['world']['player'])
    for r in common.logical_rows(raw):
        b=bytes.fromhex(r['data'])
        require(b[0] in common.VISIBILITY|{0xbd},'Idle forbids business/movement')
        if b[0]==0xbd:common.natural(role,b)
    require(common.raw_equal(role,after['world']['player']),'Idle full owner replay')
    a,b=full_assets(before['world']),full_assets(after['world']);a['player']=b['player']=deepcopy(role)
    require(common.raw_equal(a,b) and common.raw_equal(before['world']['pets'],after['world']['pets']),'Idle full assets changed')
    require(common.raw_equal(entry.command_writes(before),entry.command_writes(after)),'Idle business command')
    entry.heartbeat_progress(before,after,limit=7)
    return dict(raw=deepcopy(raw),full_assets_unchanged=True)

def prior_mapping(before,fresh,rows):
    """Only same-slot2 future fresh, full original entry; no authorization."""
    require(type(fresh['epoch']) is int and fresh['epoch']>before['epoch'],'Forward fresh context')
    proof=fresh_proof(fresh,rows)
    a,b=full_assets(before['world']),full_assets(fresh['world'])
    left,right=deepcopy(before['world']['player']),deepcopy(fresh['world']['player'])
    for p in (left,right):p.pop('entity_id');p.pop('cell')
    require(common.raw_equal(left,right),'Prior full owner/GP/color/budget/14stats changed')
    if before['world']['map']==fresh['world']['map']:
        require(before['world']['player']['cell']==fresh['world']['player']['cell'],'Same-map saved position changed')
    require(a['pets'].keys()==b['pets'].keys(),'Prior six pockets')
    for key,p in before['world']['pets'].items():
        require(entry.matches_transfer_record(p['record_hex'],fresh['world']['pets'][key]['record_hex']),'Prior full116B/address changed')
    a['map']=b['map'];a['player']=b['player']=left
    require(common.raw_equal(a,b),'Prior full protected assets changed')
    return dict(entry=proof,prior_epoch=before['epoch'],fresh_epoch=fresh['epoch'],
                prior_map=before['world']['map'],fresh_map=fresh['world']['map'],raw_exception='96..99 only',not_persistence=True)
