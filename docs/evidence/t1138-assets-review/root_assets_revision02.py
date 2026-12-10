"""Root finite equipment delta around existing complete asset comparison.

Only comparison copies are normalized after independent target validation.
Original snapshots/67 bytes are never changed or represented as received again.
"""
from copy import deepcopy
import hashlib
from owner_pet_session import _rows
from pet_view import PetView
from pet_summon_session import strict_equal
from live_owned_session import require
from tree_handoff_flow import asset_observation as protected_assets
from npc300_recall_preparation import TIMERS

KEY='1:5'
BAG='23'


def target_after(initial,receipt):
    p=initial['world']['pets'][KEY];item=initial['world']['inventory']['pocket'][BAG]
    require(receipt['kind']=='pet_equipment' and receipt['status']=='confirmed'
        and receipt['epoch']==initial['epoch'] and receipt['pocket_slot']==5
        and receipt['bag_slot']==23 and receipt['source_generation']==p['generation']
        and strict_equal(receipt['expected_pet'],p) and strict_equal(receipt['expected_item'],item),
        'Exact root target/source receipt required')
    require(p['storage']==1 and p['slot']==5 and p['resource']==1318 and p['level']==200
        and p['provenance']=='packet' and p['projection_revision']==0 and p['stats_current'] is True,
        'Fresh original target required')
    require(item['item']==3709 and item['count']==1 and item['duration']>0
        and all(item[k]==0 for k in ('option','option_level','synergy','synergy_level')),
        'Fresh ordinary source required')
    events=receipt['observations'];i,e,b=events['inventory'],events['equipment'],events['stats']
    require(all(receipt[k] is True for k in ('inventory_observed','equipment_observed','stats_observed'))
        and not receipt['partial_observed'] and events['rejection'] is None
        and i['source_after'] is None and i['sequence']<e['sequence']<b['sequence']
        and e['item']==item['item'] and e['duration']==item['duration'], 'Three exact ordered proofs required')
    pv=PetView.from_packet(b'\x67'+bytes.fromhex(p['record_hex']))
    require(strict_equal(_rows({KEY:dict(generation=p['generation'],projection=pv.public())})[KEY],p),
        'Initial target must match its complete received origin')
    slot=receipt['equipment_slot']
    require(slot==next((n for n in range(p['equipment_slots']) if p['equipment_items'][n]==0 and p['equipment_durations'][n]==0),None),
        'Original first opened empty equipment slot required')
    pv=pv.equipped(slot,e['item'],e['duration']).updated_pocket_stats(b['stats'],b['synergy'])
    return _rows({KEY:dict(generation=p['generation'],projection=pv.public())})[KEY]


def verify_target(initial,state,receipt):
    expected=target_after(initial,receipt);actual=state['world']['pets'][KEY]
    before_pet=initial['world']['pets'][KEY]
    observed=dict(before_stats=deepcopy(before_pet['stats']),after_stats=deepcopy(expected['stats']),
        changed_stats=[dict(index=i,before=a,after=b) for i,(a,b) in enumerate(zip(before_pet['stats'],expected['stats'])) if a!=b],
        before_synergy=before_pet['synergy'],after_synergy=expected['synergy'],
        hp_decreased=expected['stats'][10]<before_pet['stats'][10],mp_decreased=expected['stats'][11]<before_pet['stats'][11],
        source='actual_confirmed_pocket_BC',vital_rollback_resolved=False,benefit_verified=False)
    if state['epoch']==initial['epoch']:
        require(strict_equal(actual,expected),'Current target differs from exact 4E/BC-derived source')
        return dict(kind='same_entry_actual_equipment_projection',origin_unchanged=True,observed_target_delta=observed)
    # New full67 is current evidence; compare actual decoded fields, plus every
    # raw byte outside the previously observed stats/synergy/equipment delta.
    raw=bytes.fromhex(actual['record_hex']);pv=PetView.from_packet(b'\x67'+raw)
    require(actual['generation']>0 and type(actual['generation']) is int
        and strict_equal(_rows({KEY:dict(generation=actual['generation'],projection=pv.public())})[KEY],actual),
        'Recovery target must be a complete actual new67')
    view=deepcopy(expected)
    for key in ('generation','origin','projection_revision','provenance','stats_current','record_hex','raw_hash'):view.pop(key)
    require(strict_equal(pv.public()['view'],view),'Recovered target decoded fields differ from observed equipment result')
    before=bytes.fromhex(initial['world']['pets'][KEY]['record_hex']);slot=receipt['equipment_slot']
    changed=[i for i in range(120) if before[i]!=raw[i]]
    allowed=set(range(62,90))|{100}|set(range(102+slot*6,108+slot*6))|set(range(96,100))
    require(set(changed)<=allowed,'Recovered target raw changed outside proven fields and packet-local96..99')
    return dict(kind='recovered_original67_after_actual_projection',changed_offsets=changed,observed_target_delta=observed,
        before_raw_hash=hashlib.sha256(before).hexdigest(),after_raw_hash=hashlib.sha256(raw).hexdigest(),
        sql_verified=False,complete_persistence_verified=False)


def asset_observation(initial,previous,state,receipt=None):
    if receipt is None:
        evidence=protected_assets(initial,previous,state)
    else:
        target=verify_target(initial,state,receipt)
        require(BAG not in state['world']['inventory']['pocket'],'Consumed source bag must remain empty')
        if previous['epoch']==state['epoch']:
            require(previous['world']['pets'][KEY]['generation']==state['world']['pets'][KEY]['generation'],
                'Same-entry target generation changed')
        samples=[deepcopy(s) for s in (initial,previous,state)]
        for original,s in zip((initial,previous,state),samples):
            if original is not initial:
                if BAG not in original['world']['inventory']['pocket']:
                    verify_target(initial,original,receipt)
                else:
                    require(strict_equal(original['world']['inventory']['pocket'][BAG],initial['world']['inventory']['pocket'][BAG])
                        and strict_equal(original['world']['pets'][KEY],initial['world']['pets'][KEY]),'Unexplained previous source or target')
                s['world']['pets'][KEY]=deepcopy(initial['world']['pets'][KEY])
                s['world']['inventory']['pocket'][BAG]=deepcopy(initial['world']['inventory']['pocket'][BAG])
        evidence=protected_assets(*samples)
        evidence.update(target=target,comparison_only_normalized=['bag23 known single deletion','pocket5 independently checked projection'],original_snapshots_unchanged=True)
    for row in evidence['timers']:
        require(TIMERS.get((row['group'],str(row['slot'])))==initial['world']['inventory'][row['group']][str(row['slot'])]['item'],
            'Timer not at one of the nine known original addresses')
    return evidence
