"""Offline, filtered native journal only. No transport, credentials or TX decoding.
Root supplies A/B connection ids, A exit click monotonic time and W1 active67 records.
"""
import argparse,ast,hashlib,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from entry import pet_entry
from pet_control import parse_pet_control
from pet_view import PetView
from test_pet_target_live import origin_bytes
from test_storage_expansion_recovery import interval_budget,utc_seconds

def need(ok,reason):
    if not ok:raise ValueError(reason)
def integer(v):return type(v)is int and v>=0
def clock(v):return type(v)in(int,float)and math.isfinite(v)and v>=0

def analyze(rows,plan):
    need(set(plan)=={'a','b','a_exit_at_ms','w1_pets','timer_clocks','online_intervals'},'plan_shape')
    need(integer(plan['a'])and integer(plan['b'])and plan['a']!=plan['b']and clock(plan['a_exit_at_ms']),'plan_identity')
    need(set(plan['w1_pets'])=={'0','1','2'},'three_w1_active_views_required')
    expected={int(k):v for k,v in plan['w1_pets'].items()};origins={}
    for slot,p in expected.items():
        need(all(type(p[k])is int for k in ('storage','slot','resource','level','variant','sex','budget','equipment_slots')) and p['storage']==0 and p['slot']==slot and p['resource']==(543,2035,2034)[slot],'w1_current_active_binding')
        need(type(p['stats'])is list and len(p['stats'])==14 and all(type(v)is int and 0<=v<=65535 for v in p['stats']) and type(p['equipment_items'])is list and len(p['equipment_items'])==3 and all(type(v)is int and 0<=v<=65535 for v in p['equipment_items']),'w1_complete_view')
        origins[slot]=origin_bytes(p) # Real current view plus original pocket/active67, never encode a fake67.
        need(type(p['equipment_durations'])is list and len(p['equipment_durations'])==3 and all(integer(v)and v<2**32 for v in p['equipment_durations']),'w1_duration_values')
    need(type(plan['timer_clocks'])is dict and set(plan['timer_clocks'])=={'start','end'},'root_actual_clock_pair')
    start,end=(plan['timer_clocks'][k]for k in ('start','end'))
    need(all(type(v)is dict and set(v)=={'utc','monotonic_ms'}and clock(v['monotonic_ms'])for v in (start,end)),'root_clock_shape')
    wall=utc_seconds(end['utc'])-utc_seconds(start['utc']);mono=(end['monotonic_ms']-start['monotonic_ms'])/1000
    need(0<wall<=900 and 0<mono<=900 and abs(wall-mono)<=1,'bounded_real_utc_monotonic_window')
    intervals=plan['online_intervals']
    need(type(intervals)is list and 2<=len(intervals)<=4 and all(type(v)is dict and set(v)=={'start','end','source'} and type(v['source'])is str and v['source']for v in intervals),'reviewed_online_intervals')
    need(all(utc_seconds(start['utc'])<=utc_seconds(v['start'])<=utc_seconds(v['end'])<=utc_seconds(end['utc'])for v in intervals),'online_outside_clock_window')
    budget=interval_budget(intervals,monotonic_seconds=mono)
    need(budget['online_seconds']<=904 and budget['wall_seconds']<=901,'online_budget_limit')
    need(all(start['monotonic_ms']<=r['at_ms']<=end['monotonic_ms']for r in rows if 'at_ms'in r),'journal_outside_actual_clock_window')
    timer_evidence=[];budget_evidence=[]
    dependency=Path(__file__).with_name('duration-source.py');payload=dependency.read_bytes()
    pin=json.loads(Path(__file__).with_name('duration-source.json').read_text())
    need(hashlib.sha256(payload).hexdigest()==pin['sha256'],'frozen_duration_source_changed')
    tree=ast.parse(payload);fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='_duration')
    env={'require':need,'equal':lambda a,b:json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True),'integer':lambda v,low=0,high=2**53-1:type(v)is int and low<=v<=high,'math':math}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(dependency),'exec'),env);duration=env['_duration']
    allowed={'capture_listening','connection_opening','frame','vitals','identity','finished','relay_eof','relay_writer_close_started','relay_writer_wait_started','relay_writer_closed','relay_closed','capture_stopped'}
    need(all(type(r)is dict and r.get('type')in allowed and ('data'not in r or r['type']=='vitals')for r in rows),'unknown_event_or_payload')
    stops=[r for r in rows if r.get('type')=='capture_stopped'];need(len(stops)==1 and rows[-1]is stops[0],'complete_capture_stop_required')
    end=stops[0]
    need(end.get('journal_failure')is None and all(type(end.get(k))is int and end[k]==0 for k in ('observation_failures','connection_errors','connections_cancelled','listener_close_failures','listener_wait_failures')),'capture_failure')
    need(end.get('connections')==end.get('connections_completed'),'unclosed_connections')
    opened=[r for r in rows if r.get('type')=='connection_opening']
    zone=[r['connection_id']for r in opened if r['port']in(20167,20168)]
    need(zone==[plan['a'],plan['b']],'extra_or_wrong_zone_connection')
    need(len({r['connection_id']for r in opened})==len(opened),'duplicate_connection_id')
    for op in opened:
        close=[r for r in rows if r.get('type')=='relay_closed'and r.get('connection_id')==op['connection_id']]
        need(len(close)==1,'missing_unique_relay_close');c=close[0]
        need(c.get('termination')=='both_eof'and c.get('normal_transport_close')is True and c.get('forced_cancel')is False,'abnormal_transport_close')
        need(all(c['directions'][d]['eof']is True and c['directions'][d]['stop']=='eof'for d in ('rx','tx')),'missing_dual_eof')
        need(all(c['writers'][w]['close']==c['writers'][w]['wait_closed']=='ok'for w in ('client','server')),'writer_close_failure')
        need(c['observation']['stopped']is False and c['observation']['failure']is None,'recording_failure')
    results={}
    for label,cid in (('A',plan['a']),('B',plan['b'])):
        ev=[r for r in rows if r.get('connection_id')==cid];last=-1;frames={};sequences={'rx':0,'tx':0};pets={k:dict(events=[],identity=None,stats=None,synergy=None,low_max=None,gate=None)for k in range(3)}
        c=next(r for r in ev if r['type']=='relay_closed');s=c['observation']['summary']
        need(s['complete']is True and s['early_anchor']is True and s['stopped']is False and s['persistence']=='not_observed','observer_incomplete')
        need(all(s['directions'][d]['finished']is True and s['directions'][d]['residual_bytes']==0 for d in ('rx','tx')),'residual_or_missing_finish')
        for r in ev:
            if 'at_ms'in r:need(clock(r['at_ms'])and r['at_ms']>=last,'time_reversed');last=r['at_ms']
            typ=r['type'];need(typ not in ('incomplete','connection_error','connection_cancelled','relay_direction_error'),'event_failure')
            if typ=='frame':
                d=r['direction'];need(d in sequences and type(r['sequence'])is int and r['sequence']==sequences[d]+1,'frame_sequence');sequences[d]+=1;frames[(d,r['sequence'])]=r
            elif typ=='vitals':
                need(r['direction']=='rx'and integer(r['sequence']),'vitals_direction');f=frames.get(('rx',r['sequence']));need(f is not None and f['at_ms']==r['at_ms'],'vitals_frame_binding')
                body=bytes.fromhex(r['data']);need(len(body)==f['bytes']and body[0]==r['opcode'],'body_metadata')
                parsed=pet_entry(body)if body[0]==0x67 else parse_pet_control(body)
                slot=parsed['slot']if body[0]==0x67 else parsed['active_slot'];need(slot in pets and slot==r['active_slot'],'slot_mismatch');p=pets[slot]
                need(not p['events']or r['sequence']>p['events'][-1]['sequence'],'duplicate_vitals_sequence')
                if body[0]==0x67:
                    need(parsed['storage']==0 and p['identity']is None,'replacement_or_duplicate67')
                    need(r.get('stats')==parsed['stats'],'67_metadata')
                    view=PetView.from_packet(body).public();old=expected[slot];raw=bytes.fromhex(view['origin']['record_hex']);base=origins[slot]
                    current=view['view']
                    known_budget=(base[0]==1 and raw[0]==0 and base[61]==3 and old['budget']==3 and current['budget']==0 and raw[61]==0)
                    dynamic={'storage','slot','stats','hp','max_hp','synergy','equipment_durations'}
                    if known_budget:dynamic.add('budget')
                    need(all(json.dumps(current[k],sort_keys=True)==json.dumps(old[k],sort_keys=True)for k in current if k not in dynamic),'current_view_identity_or_equipment_changed')
                    checks=[];duration(old,current,budget['online_seconds'],checks)
                    if label=='B':duration(results['A']['pets'][slot]['identity']['view'],current,budget['online_seconds'],checks)
                    timer_evidence.append(dict(entry=label,slot=slot,before=old['equipment_durations'],after=current['equipment_durations'],checks=checks,sequence=r['sequence'],at_ms=r['at_ms']))
                    # Only explicitly observed vital/synergy and known entry-clock bytes
                    # are comparison subjects; equipment durations remain strict here.
                    observed={0,1}|set(range(62,90))|set(range(96,101))|set(range(104,108))|set(range(110,114))|set(range(116,120))
                    if known_budget:observed.add(61)
                    need(all(raw[i]==base[i]for i in range(120)if i not in observed),'unknown_origin_identity_difference')
                    if known_budget:
                        budget_evidence.append(dict(entry=label,active_slot=slot,sequence=r['sequence'],at_ms=r['at_ms'],origin_storage=1,native_storage=0,origin_budget=base[61],w1_current_budget=old['budget'],native_budget=current['budget'],offset=61,classification='confirmed_pocket_origin3_to_active67_static0',evidence=['docs/tasks/T618-current-history.md:16','docs/tasks/T270-pet-recall-confirmation.md:21','docs/tasks/T129-pet-actor-integration.md:30','docs/tasks/T622-preparation-review.md']))
                    p['identity']=view;p['stats']=list(parsed['stats']);p['synergy']=view['view']['synergy']
                    identity=[q for q in ev if q.get('type')=='identity'and q.get('sequence')==r['sequence']]
                    need(len(identity)==1 and all(identity[0].get(k)==parsed[k]for k in ('resource','name','level'))and identity[0].get('active_slot')==slot,'identity_metadata')
                elif body[0]==0xbc:
                    need(r.get('stats')==list(parsed['stats'])and r.get('synergy')==parsed['synergy'],'bc_metadata')
                    p['stats']=list(parsed['stats']);p['synergy']=parsed['synergy'];m=p['stats'][13];p['low_max']=m if p['low_max']is None else min(m,p['low_max'])
                else:
                    need(p['stats']is not None,'bd_without_complete_stats')
                    need(r.get('index')==parsed['index']and r.get('value')==parsed['value'],'bd_metadata')
                    p['stats'][parsed['index']]=parsed['value']
                event=dict(sequence=r['sequence'],at_ms=r['at_ms'],opcode=body[0],stats=list(p['stats']),synergy=p['synergy'],identity_known_at_event=p['identity']is not None)
                p['events'].append(event)
                if label=='A'and r['at_ms']<=plan['a_exit_at_ms']and p['identity']is not None and p['identity']['view']['resource']in(2035,2034)and p['low_max']is not None and p['stats'][11]>p['low_max']:
                    p['gate']=dict(event,observed_low_max_mp=p['low_max'])
        need(all(sequences[d]==s['directions'][d]['frames']for d in sequences),'frame_totals')
        bodies=[r for r in ev if r['type']=='vitals']
        need(len(bodies)==s['body_records'] and sum(len(bytes.fromhex(r['data']))for r in bodies)==s['body_bytes'],'body_totals')
        need(len([r for r in ev if r['type']=='identity'])==3,'identity_totals')
        need(all(sum(f['bytes']+3 for (side,seq),f in frames.items()if side==d)==s['directions'][d]['bytes']for d in sequences),'byte_totals')
        need(all(p['identity']is not None and any(e['opcode']==0xbc for e in p['events'])for p in pets.values()),'missing_full_three_identities_or_bc')
        results[label]=dict(connection_id=cid,pets=pets,close=c)
    need(results['A']['close']['at_ms']<next(r['at_ms']for r in opened if r['connection_id']==plan['b']),'B_before_A_closed')
    need(next(r['at_ms']for r in opened if r['connection_id']==plan['a'])<=plan['a_exit_at_ms']<=results['A']['close']['at_ms'],'A_exit_marker_outside_connection')
    gates=[k for k,p in results['A']['pets'].items()if p['gate']is not None]
    comparison={k:dict(resource=results['A']['pets'][k]['identity']['view']['resource'],a_last=results['A']['pets'][k]['events'][-1],b_first_bc=next(e for e in results['B']['pets'][k]['events']if e['opcode']==0xbc),b_first67=next(e for e in results['B']['pets'][k]['events']if e['opcode']==0x67),b_last=results['B']['pets'][k]['events'][-1])for k in gates}
    return dict(status='bounded_observation_ready_for_root_review'if gates else 'no_discriminating_natural_sample',entries=results,gate_slots=gates,comparison=comparison,timer_budget=budget,timer_evidence=timer_evidence,budget_evidence=budget_evidence,authentication_verified=False,persistence='not_observed',tx='opaque; no B2 inference',limits='Only fixed543/three3709 positive monotonic durations under actual root clock/online envelopes; other equipment exact. Unknown identity/timer stops. UI normal342, wall limits and full W1/W2 assets require root evidence. Pre67 BC remains unattributed at its original event time.')

def main():
    p=argparse.ArgumentParser();p.add_argument('journal',type=Path);p.add_argument('plan',type=Path);args=p.parse_args()
    try:
        data=args.journal.read_bytes();need(0<len(data)<=16*1024*1024 and data.endswith(b'\n'),'journal_size_or_truncation')
        rows=[json.loads(line)for line in data.splitlines()];result=analyze(rows,json.loads(args.plan.read_text()));result['journal_sha256']=hashlib.sha256(data).hexdigest()
    except Exception:
        print(json.dumps(dict(status='unresolved_stop',reason='Input, identity, sequence, timing or close proof failed; inspect offline source privately, do not retry game.')));return 1
    print(json.dumps(result,ensure_ascii=False,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
