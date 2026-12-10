"""Offline, filtered native journal only. No transport, credentials or TX decoding.
Root supplies A/B connection ids, A exit click monotonic time and W1 active67 records.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'gateway'))
from entry import pet_entry
from pet_control import parse_pet_control
from pet_view import PetView

def need(ok,reason):
    if not ok:raise ValueError(reason)
def integer(v):return type(v)is int and v>=0
def clock(v):return type(v)in(int,float)and math.isfinite(v)and v>=0

def analyze(rows,plan):
    need(set(plan)=={'a','b','a_exit_at_ms','w1_records'},'plan_shape')
    need(integer(plan['a'])and integer(plan['b'])and plan['a']!=plan['b']and clock(plan['a_exit_at_ms']),'plan_identity')
    need(set(plan['w1_records'])=={'0','1','2'},'three_w1_active_records_required')
    expected={int(k):PetView.from_packet(b'\x67'+bytes.fromhex(v)).public() for k,v in plan['w1_records'].items()}
    # W1 summons may retain a pocket67 origin; root binds each confirmed
    # source to its actual active slot. Never manufacture an active67.
    need(all(v['view']['storage']in(0,1) for v in expected.values()),'w1_source_addresses')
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
                    view=PetView.from_packet(body).public();old=expected[slot];raw=bytes.fromhex(view['origin']['record_hex']);base=bytes.fromhex(old['origin']['record_hex'])
                    # Only explicitly observed vital/synergy and known entry-clock bytes
                    # are comparison subjects; equipment durations remain strict here.
                    observed={0,1}|set(range(62,90))|set(range(96,101))
                    need(all(raw[i]==base[i]for i in range(120)if i not in observed),'identity_or_timer_difference_requires_root_review')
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
    gates=[k for k,p in results['A']['pets'].items()if p['gate']is not None]
    comparison={k:dict(resource=results['A']['pets'][k]['identity']['view']['resource'],a_last=results['A']['pets'][k]['events'][-1],b_first_bc=next(e for e in results['B']['pets'][k]['events']if e['opcode']==0xbc),b_first67=next(e for e in results['B']['pets'][k]['events']if e['opcode']==0x67),b_last=results['B']['pets'][k]['events'][-1])for k in gates}
    return dict(status='bounded_observation_ready_for_root_review'if gates else 'no_discriminating_natural_sample',entries=results,gate_slots=gates,comparison=comparison,authentication_verified=False,persistence='not_observed',tx='opaque; no B2 inference',limits='Strict equipment durations; any identity/timer unknown stops. UI normal342, wall limits and full W1/W2 assets require root evidence. Pre67 BC remains unattributed at its original event time.')

def main():
    p=argparse.ArgumentParser();p.add_argument('journal',type=Path);p.add_argument('plan',type=Path);args=p.parse_args()
    try:
        data=args.journal.read_bytes();need(0<len(data)<=16*1024*1024 and data.endswith(b'\n'),'journal_size_or_truncation')
        rows=[json.loads(line)for line in data.splitlines()];result=analyze(rows,json.loads(args.plan.read_text()));result['journal_sha256']=hashlib.sha256(data).hexdigest()
    except Exception:
        print(json.dumps(dict(status='unresolved_stop',reason='Input, identity, sequence, timing or close proof failed; inspect offline source privately, do not retry game.')));return 1
    print(json.dumps(result,ensure_ascii=False,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
