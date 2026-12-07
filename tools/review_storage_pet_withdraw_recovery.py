"""Fixed T539 actual withdrawal-recovery review; no game/SQL/network."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
COMMIT='f157f6275ac801614994bb879012f9e4992050b8'
PINS={'report.json':'ea1a3029ccfb0111e68bbfb8b65675d27629f51384b5c25119e0b2d516042f4b',
      'cut.json':'7d732aea572a214039b189b16564a0b2ca26db6177385158c3c86b779baf0aa5',
      'events.ndjson':'a05b973f4efa91f096906c74928fe71ad5468a790d473c81f8d6e6fcb7b4f000'}


def review(directory,current=False):
    sha=lambda raw:hashlib.sha256(raw).hexdigest()
    raw={name:(directory/name).read_bytes() for name in PINS}
    assert {n:sha(v) for n,v in raw.items()}==PINS
    r,cut=json.loads(raw['report.json']),json.loads(raw['cut.json'])
    events=[json.loads(line) for line in raw['events.ndjson'].splitlines()]
    assert r['tool']=='T539' and r['status']=='passed' and r['cut']==cut
    assert r['actual_game_server'] is True and r['synthetic_events'] is False and r['real_browser'] is False
    assert all(r[k] is True for k in ('ended_offline','normal_close_verified','source_hashes_stable','final_budget_verified','attempted'))
    assert r['boundary_failure'] is None and r['root_action_required'] is False
    assert r['commit_start']==r['commit_end']==COMMIT
    sources=r['source_sha256_start'];assert sources==r['source_sha256_end']
    assert sha(json.dumps(sources,sort_keys=True,separators=(',',':')).encode())==r['source_digest']
    for name,digest in sources.items():
        assert sha(subprocess.check_output(['git','show',COMMIT+':'+name],cwd=ROOT))==digest,name
        if current:assert sha((ROOT/name).read_bytes())==digest,name
    op,intent=cut['operation'],r['intent'];source=intent['expected_source']['record_hex']
    assert intent==cut['source_intent'] and source[:4]=='0200'
    assert sha(bytes.fromhex(source))==intent['expected_source']['raw_hash']
    assert intent['request_id']==op['request_id']=='baad66be-c3e4-4e75-b9e8-7831e691ba6e'
    assert intent['request_id'] not in r['prior_request_ids']
    assert op['direction']==intent['direction']=='withdraw' and op['source_slot']==0 and op['target_slot']==5
    assert op['source_observed'] is False and op['destination_observed'] is True
    assert op['status']=='pending' and op['reason'] is None and op['raw_result'] is None
    for key in ('epoch','session_id','generation','revision'):assert op[key]==intent[key]
    assert op['expected_source_record_hex']==source and cut['body_hex']=='67'+op['destination_record_hex']
    dest=bytes.fromhex(op['destination_record_hex']);original=bytes.fromhex(source)
    assert dest[:2]==b'\x01\x05' and [i for i in range(120) if dest[i]!=original[i]]==[0,1,96]
    assert dest[96:100]==b'\x28\0\0\0' and original[96:100]==b'\0'*4
    assert cut['epoch']==143 and cut['receive_sequence']==19 and cut['receive_sequence_before']==cut['write_barrier']==18
    assert cut['boundary']=='post_production_apply_before_next_buffered_frame'
    assert cut['storage']['state']==cut['source_storage_state']
    assert set(cut['storage']['state']['catalog']['pets'])=={'0'}
    before=deepcopy(cut['source_public']);at_cut=deepcopy(cut['public']);new=at_cut['pets'].pop('1:5')
    assert before==at_cut and new['record_hex']==op['destination_record_hex']
    steps={s['step']:s for s in r['steps']};old=dict(op,status='unconfirmed',reason='incomplete_evidence',prior_session=True)
    owner_before=json.loads((ROOT/'docs/evidence/t535-pet-deposit-recovery-01/cut.json').read_bytes())['source_public']['pets']['1:5']
    for name in ('recovery68_before_catalog','pocket5_old_receipt_unconfirmed','late_timers_inert','before_normal_close'):
        step=steps[name];state=step['state'];assert state['epoch']==144 and state['retry']==1 and state['ready'] is True
        assert step['operation']==old and step['operations']==[]
        actual={k:deepcopy(state['world'][k]) for k in before};target=actual['pets'].pop('1:5')
        assert actual==before  # Every non-target field including actual MP and five complete pet rows.
        assert target['record_hex']=='0105'+source[4:] and sha(bytes.fromhex(target['record_hex']))==target['raw_hash']
        a,b=deepcopy(owner_before),deepcopy(target)
        for row in (a,b):
            for k in ('generation','projection_revision','provenance','origin'):row.pop(k,None)
        assert a==b  # Reentry target time returns0; full raw/business equal to original owner record.
        if name!='recovery68_before_catalog':
            store=state['storage_session']['state'];assert store['complete'] is True
            assert store['catalog']==dict(unowned=0,pet_capacity=60,pets={},item_capacity=60,items={},stored_gold=4199999900)
    assert steps['late_timers_inert']['state']['bridge_ms']-steps['pocket5_old_receipt_unconfirmed']['state']['bridge_ms']>=3200
    for epoch,count in ((143,5),(144,6)):
        packets=[p for p in r['entry_packets'] if p['epoch']==epoch]
        assert [p['opcode'] for p in packets]==[102,*([103]*count),104]
        assert all(p['phase']=='entry' for p in packets)
    assert len(r['operation_packets'])==1 and r['operation_packets'][0]['body_hex']==cut['body_hex']
    assert r['operation_packets'][0]['phase']=='operation'
    for p in r['observed_packets']:
        assert ('body_hex' in p)==(p['opcode'] in (102,103,104,248,145))
        assert not p.get('body_hex','').startswith('f80700')
    detail=[p for p in r['observed_packets'] if p.get('body_hex','').startswith('f8070800')]
    assert len(detail)==1 and detail[0]['epoch']==143 and detail[0]['body_hex']=='f8070800'+source
    ops=[event['operation'] for event in events if event['type']=='storage_pet_operation']
    assert ops==[dict(op,destination_observed=False,destination_record_hex=None),op,
                 dict(op,status='unconfirmed',reason='incomplete_evidence'),old]
    assert r['f7_writes']==r['f7_completed_sends']==dict(open=2,withdraw=1,pet_detail=1)
    assert r['read_attempts']==dict(open=2,pet_detail=1) and r['zone_sends']=={'105':2,'247':4}
    assert r['send_epochs']==[143] and r['withdraw_retry']==0
    assert r['selections']==[dict(epoch=e,automatic=e==144,protected_full_rows_unchanged=True,
        selected=dict(slot=2,name='1707120702')) for e in (143,144)]
    terminal=r['terminal_state'];close=dict(epoch=144,complete=True,roles=['login','manager','zone'])
    assert r['close']==terminal['transport']['last_close']==close
    assert terminal['epoch']==145 and terminal['retry']==1 and terminal['phase']=='offline'
    assert terminal['world'] is None and terminal['ready'] is False and terminal['connected'] is False
    assert terminal['transport']['zone_connections']==0
    return dict(status='verified_single_pet_withdraw_recovery',source_commit=COMMIT,files_sha256=PINS,
        source_count=len(sources),source_git_verified=True,source_current_verified=current,
        request_id=intent['request_id'],entry_epochs=[143,144],offline_epoch=145,normal_close=close,
        source_observed=False,destination_observed=True,old_receipt='unconfirmed/prior_session',
        non_target_public_assets_exact=True,remaining_five_full_pet_rows_exact=True,
        target_cut_differing_offsets=[0,1,96],target_reentry_nonaddress118bytes_equal=True,
        final_pocket_slots=list(range(6)),final_store_slots=[],carried_gold=9100,stored_gold=4199999900,
        raw_diagnostics_whitelist_verified=True,sql_save_verified=False,permanent_serial_continuity_verified=False,
        actual_browser=False,crash_atomicity_verified=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    parser.add_argument('--current-sources',action='store_true');args=parser.parse_args()
    print(json.dumps(review(args.directory,args.current_sources),ensure_ascii=False,indent=2))
