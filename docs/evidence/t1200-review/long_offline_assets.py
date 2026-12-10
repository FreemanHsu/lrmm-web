"""Root draft: local comparison only; caller first proves raw entry, hashes and ownership.
No login/transport/clock sampling/receipt fabrication. Originals are never changed.
The reused compare_inventory reads only its SHA-pinned historical timer profile.
"""
from copy import deepcopy
from math import isfinite
from tree_handoff_flow import asset_observation as protected_assets
from test_self_effect_family_live import EXISTING_TIMERS
from test_storage_expansion_recovery import interval_budget,compare_inventory,utc_seconds

def require(ok,why):
    if not ok:raise AssertionError(why)

def number(v):return type(v) in (int,float) and isfinite(v)

def compare_fresh(last,entry,fresh,*,anchor_68_received_ms,historical_intervals,current_start,current_fresh):
    """last=804 root_failed_current; entry=804 refined_recovered with proven68.

    historical_intervals: ordered reviewed {start,end,source} UTC online envelopes,
    starting with the complete old prepared02 report. Exclude offline gaps.
    current_{start,fresh}: actual {utc,monotonic_ms}, sampled before login/at fresh.
    Root must independently prove entry/raw, report pins, offline continuity and
    full current actor identity; this function grants no operation permission.
    """
    require(type(historical_intervals) is list and bool(historical_intervals),'Reviewed online envelopes required')
    require(all(type(x) is dict and set(x)=={'start','end','source'} and isinstance(x['source'],str) and x['source'] for x in historical_intervals),'Exact online envelopes required')
    for clock in (current_start,current_fresh):
        require(type(clock) is dict and set(clock)=={'utc','monotonic_ms'} and number(clock['monotonic_ms']),'Exact UTC/monotonic observation required')
    wall=utc_seconds(current_fresh['utc'])-utc_seconds(current_start['utc'])
    mono=(current_fresh['monotonic_ms']-current_start['monotonic_ms'])/1000
    require(wall>=0 and mono>=0 and abs(wall-mono)<=1,'Unknown or drifting current duration clock')
    intervals=deepcopy(historical_intervals)+[dict(start=current_start['utc'],end=current_fresh['utc'],source='current_observed_interval')]
    budget=interval_budget(intervals,monotonic_seconds=mono)
    require(number(anchor_68_received_ms) and all(number(s['bridge_ms']) for s in (entry,last,fresh))
            and anchor_68_received_ms<=entry['bridge_ms']<=last['bridge_ms'],'Invalid historical68 sampling origin')
    require(type(last['epoch']) is int and last['epoch']==entry['epoch'] and type(fresh['epoch']) is int and fresh['epoch']>last['epoch'],'Forward fresh epoch required')
    require(entry['entry_generation']==last['entry_generation'] and all(type(s['entry_generation']) is int and s['entry_generation']>0 for s in (entry,last,fresh)),'Bounded entry identities required')
    # New gateway may restart its entry_generation; its original66 must bind it.
    require(entry['world']['inventory']==last['world']['inventory'],'Final inventory no longer has proven80468 timer values')
    for s in (last,fresh):
        w=s['world'];p=w['player']
        require(w['map']=='057' and p['name']=='arlen1707' and type(p['type']) is int and p['type']==0,'Fixed role/map required')
        require(len(w['pets'])==8 and all(type(v['storage']) is int and v['storage']==1 for v in w['pets'].values()),'Eight pocket pets, no active required')
        require(type(p['budget']) is int and 1<=p['budget']<=31,'Valid owner budget required')
        owners=[m for m in s['latest'] if m['slot']==0]
        require(len(owners)==1 and type(owners[0]['budget']) is int and owners[0]['budget']==p['budget'],'Owner/latest budget disagreement')
        fx=w['skill_effects']
        require(p['effects']==[] and fx['complete'] is True and fx['effects']==[] and fx['epoch']==s['epoch'] and fx['kind']==3 and fx['entity']==p['entity_id'],'Current complete empty effects required')
    require(last['world']['player']['budget']==fresh['world']['player']['budget'],'Unproved budget change')
    require(last['world']['player']['cell']==fresh['world']['player']['cell'],'Unproved saved-position change')
    # Epoch-specific known_absent is history, not a carried-over current effect.
    old_inventory=last['world']['inventory'];new_inventory=fresh['world']['inventory']
    timers=[(g,row['item']) for g,rs in old_inventory.items() for row in rs.values() if (g,row['item']) in EXISTING_TIMERS]
    require(len(timers)==9 and set(timers)==EXISTING_TIMERS,'All nine original timer identities required')
    require(all(type(row['duration']) is int and row['duration']>0 for g,rs in old_inventory.items() for row in rs.values() if (g,row['item']) in EXISTING_TIMERS),'Positive original timers required')
    changes=compare_inventory(old_inventory,new_inventory,fresh_entry=True,budget=budget)
    a,b=deepcopy(last),deepcopy(fresh)
    for g,rs in a['world']['inventory'].items():
        for slot,row in rs.items():
            if (g,row['item']) in EXISTING_TIMERS:
                b['world']['inventory'][g][slot]['duration']=row['duration']
    # This zero comparison window is NOT an observation clock. All duration
    # permission came from the independently checked real intervals above.
    a['bridge_ms']=b['bridge_ms']=anchor_68_received_ms
    other=protected_assets(a,a,b)
    return dict(kind='reviewed_long_offline_fresh_mapping',before_epoch=last['epoch'],fresh_epoch=fresh['epoch'],
        timer_origin=dict(epoch=entry['epoch'],raw68_received_ms=anchor_68_received_ms,entry_snapshot_ms=entry['bridge_ms'],last_snapshot_ms=last['bridge_ms']),
        duration_budget=budget,timer_changes=changes,protected_assets=other,budget_before=last['world']['player']['budget'],budget_after=fresh['world']['player']['budget'],
        synthetic_comparison_clock_only=True,original_snapshots_modified=False,vital_rollback_resolved=False,selected_sql_verified=False)
