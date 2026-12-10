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
    require(all(last['world']['inventory'][g].get(k)==row for g,rows in entry['world']['inventory'].items() for k,row in rows.items() if (g,row['item']) in EXISTING_TIMERS),'Final timer records differ from proven entry68')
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

# Root adapters: only reviewed876 predecessor or reviewed two-purchase877 phase.
import datetime as dt, hashlib, json, time
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web')
import test_equipment_enchant_live as flow
from pet_summon_session import strict_equal

def clock():
    return dict(utc=dt.datetime.now(dt.timezone.utc).isoformat(),monotonic_ms=time.monotonic_ns()/1e6)

def unique(report,name):
    values=[q['state'] for q in report['steps'] if q['step']==name]
    require(len(values)==1,'One exact original boundary required: '+name)
    return values[0]

def raw_anchor(report,path,entry,key):
    data=path.read_bytes();require(hashlib.sha256(data).hexdigest()==report['raw_sha256'],'Bound raw archive changed')
    rows=[json.loads(line) for line in data.splitlines() if line.strip()]
    proof=flow.refined_entry_proof(rows,entry)
    require(proof==report[key],'Actual original complete entry differs')
    values=[r['received_ms'] for r in rows if r['epoch']==entry['epoch'] and r['received_ms']<=entry['bridge_ms'] and bytes.fromhex(r['data'])[0]==0x68]
    require(len(values)==1,'Unique actual full68 timer origin required')
    return values[0]

def from_876(report,audit,fresh,*,current_start,current_fresh):
    require(audit['status']=='root_prepared_enchant_verified' and audit['normal_close_verified'] is True
        and audit['final_step']=='root_failed_current' and report['status']=='failed'
        and report['failure']==dict(type='AssertionError',message='Protected asset list changed'), 'Exact audited876 tail required')
    last=unique(report,'root_failed_current');entry=unique(report,'refined_recovered')
    require(last['world']['inventory']==entry['world']['inventory'],'876 final inventory changed after recovery')
    anchor=raw_anchor(report,ROOT/'var/t1176-prepared02/packets.ndjson',entry,'refined_recovery_raw')
    result=compare_fresh(last,entry,fresh,anchor_68_received_ms=anchor,
        historical_intervals=[dict(start=report['observed_start_utc'],end=report['observed_end_utc'],source='audited876_prepared02')],
        current_start=current_start,current_fresh=current_fresh)
    result['source_raw_sha256']=report['raw_sha256']
    return result

def from_acquisition(report,audit,fresh,*,current_start,current_fresh):
    require(report['status']=='observed_refined_acquire_requires_root_review' and report['normal_close_verified'] is True
        and report['source_hashes_stable'] is True and audit['status']=='root_acquisition_verified'
        and report['refined_profile_id']=='refined-evasion-stone-877-v1'
        and report['refined_phase']=='acquisition','Reviewed completed877 acquisition required')
    last=unique(report,'refined_before_close');entry=unique(report,'refined_fresh')
    records=report['refined_attack_receipts']
    require([r['receipt']['item'] for r in records]==[201,877] and all(r['kind']=='purchase' for r in records),'Exactly two actual purchases required')
    from refined_attack_assets import asset_observation
    observed=asset_observation(entry,entry,last,records,mode='acquisition',profile_id='refined-evasion-stone-877-v1')
    require(observed==audit['acquisition_assets'],'Whole audited acquisition assets differ')
    selected=flow.refined_selection(fresh,profile_id='refined-evasion-stone-877-v1')
    for item,field in ((201,'expected_target'),(877,'expected_material')):
        record=next(r for r in records if r['receipt']['item']==item);slot=record['receipt']['slot']
        require(strict_equal(selected[field],record['after']['world']['inventory']['pocket'][str(slot)]),'Fresh source differs from actual purchase slot/full record')
    owners=[v for v in last['latest'] if v['slot']==0]
    require(len(owners)==1 and owners[0]['position_valid'] is True and not owners[0].get('position_requires_resync')
        and owners[0]['cell']==owners[0]['target']==audit['saved_endpoint'],'Audited actual75 saved endpoint required')
    # Full acquisition audit must establish last actual75 ownership and endpoint.
    require(audit['movement_raw_verified'] is True,'Independent original movement audit required')
    anchor=raw_anchor(report,ROOT/'var/t1201-acquire01/packets.ndjson',entry,'refined_fresh_raw')
    comparison=deepcopy(last);comparison['world']['player']['cell']=deepcopy(audit['saved_endpoint'])
    result=compare_fresh(comparison,entry,fresh,anchor_68_received_ms=anchor,
        historical_intervals=[dict(start=report['observed_start_utc'],end=report['observed_end_utc'],source='audited877_acquire01')],
        current_start=current_start,current_fresh=current_fresh)
    result.update(source_raw_sha256=report['raw_sha256'],actual_purchase_mapping=selected,
        saved_endpoint=deepcopy(audit['saved_endpoint']),old_cached_player_cell=deepcopy(last['world']['player']['cell']),
        position_normalization='comparison copy uses separately audited final authoritative75 endpoint')
    return result
