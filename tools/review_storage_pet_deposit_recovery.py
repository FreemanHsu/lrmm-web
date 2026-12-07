"""Offline review of the fixed actual T535 destination-only pet recovery."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
COMMIT = '5dbab574181f07916b2d84d46945868c1c54f69d'
PINS = {'report.json':'21d0199830dda0184a4fa75ca51107055efa2bf20b8505a2b546a88c44cc54a9',
        'cut.json':'887d4e2f38ae887a9cb0e742346bd58e3ec6d7e10d4a2c1010ed7b4806d95cf6',
        'events.ndjson':'5003560d52e96cc8cbfe57eab805fb8e7f129b70f67b21a2c16c8e63d8008a6c'}


def review(directory, current=False):
    sha = lambda b: hashlib.sha256(b).hexdigest()
    raw = {name:(directory/name).read_bytes() for name in PINS}
    assert {name:sha(b) for name,b in raw.items()} == PINS
    r, cut = json.loads(raw['report.json']), json.loads(raw['cut.json'])
    events = [json.loads(line) for line in raw['events.ndjson'].splitlines()]
    assert r['tool'] == 'T535' and r['status'] == 'passed' and r['cut'] == cut
    assert r['actual_game_server'] is True and r['synthetic_events'] is False and r['real_browser'] is False
    assert all(r[k] is True for k in ('ended_offline','normal_close_verified','source_hashes_stable','final_budget_verified','attempted'))
    assert r['boundary_failure'] is None and r['root_action_required'] is False
    assert r['commit_start'] == r['commit_end'] == COMMIT
    sources = r['source_sha256_start']
    assert sources == r['source_sha256_end']
    assert sha(json.dumps(sources,sort_keys=True,separators=(',',':')).encode()) == r['source_digest']
    for name,digest in sources.items():
        assert sha(subprocess.check_output(['git','show',COMMIT+':'+name],cwd=ROOT)) == digest, name
        if current: assert sha((ROOT/name).read_bytes()) == digest, name
    op, intent = cut['operation'], r['intent']
    assert intent == cut['source_intent']
    assert intent['request_id'] == op['request_id'] == '229c2845-c4ff-4129-833d-1eda82d91a66'
    assert intent['request_id'] not in r['prior_t527_t531_request_ids']
    assert op['direction'] == intent['direction'] == 'deposit' and op['source_slot'] == 5 and op['target_slot'] == 0
    assert op['source_observed'] is False and op['destination_observed'] is True
    assert op['status'] == 'pending' and op['reason'] is None and op['raw_result'] is None
    for key in ('epoch','session_id','generation','revision'): assert op[key] == intent[key]
    source = intent['expected_source']['record_hex']
    assert op['expected_source_record_hex'] == op['destination_record_hex'] == source
    assert cut['body_hex'] == 'f8070100'+source and source[:4] == '0105'
    assert cut['epoch'] == 140 and cut['receive_sequence'] == 19
    assert cut['receive_sequence_before'] == cut['write_barrier'] == 18
    assert cut['boundary'] == 'post_production_apply_before_next_buffered_frame'
    assert cut['public'] == cut['source_public']
    assert cut['storage']['state']['complete'] is False and cut['storage']['state']['invalid_reason'] == 'pet_update'
    assert cut['storage']['state']['catalog']['pets'] == {}
    steps = {s['step']:s for s in r['steps']}
    old = dict(op,status='unconfirmed',reason='incomplete_evidence',prior_session=True)
    for label in ('recovery68_before_catalog','current_store0_old_receipt_unconfirmed','late_timers_inert','before_normal_close'):
        step = steps[label]; state = step['state']; world = state['world']
        assert state['epoch'] == 141 and state['retry'] == 1 and state['ready'] is True
        assert step['operation'] == old and step['operations'] == []
        a, b = deepcopy(cut['public']), {k:deepcopy(world[k]) for k in cut['public']}
        del a['pets']['1:5']
        for key in a['pets']:
            assert a['pets'][key]['record_hex'] == b['pets'][key]['record_hex']
            assert a['pets'][key]['raw_hash'] == b['pets'][key]['raw_hash']
        for projection in (a,b):
            projection['player'].pop('entity_id')
            for pet in projection['pets'].values():
                for key in ('generation','projection_revision','provenance','origin'): pet.pop(key,None)
        assert a == b  # Actual owner MP also unchanged; no masking of asset values.
        if label != 'recovery68_before_catalog':
            store = state['storage_session']['state']; catalog = store['catalog']
            assert store['complete'] is True and set(catalog['pets']) == {'0'} and catalog['items'] == {}
            assert catalog['stored_gold'] == 4199999900 and catalog['pet_capacity'] == catalog['item_capacity'] == 60
            assert store['pet_details']['0']['record_hex'] == '0200'+source[4:]
    assert steps['late_timers_inert']['state']['bridge_ms']-steps['current_store0_old_receipt_unconfirmed']['state']['bridge_ms'] >= 3200
    for epoch,count in ((140,6),(141,5)):
        packets = [p for p in r['entry_packets'] if p['epoch'] == epoch]
        assert [p['opcode'] for p in packets] == [102,*([103]*count),104]
        assert [len(bytes.fromhex(p['body_hex'])) for p in packets] == [120,*([121]*count),159]
    assert [(p['epoch'],p['body_hex'][:4]) for p in r['observed_packets']] == [(140,'f809'),(140,'f807'),(141,'f809'),(141,'f807')]
    assert r['observed_packets'][-1]['body_hex'] == 'f80708000200'+source[4:]
    ops = [event['operation'] for event in events if event['type'] == 'storage_pet_operation']
    assert ops == [dict(op,destination_observed=False,destination_record_hex=None),op,
                   dict(op,status='unconfirmed',reason='incomplete_evidence'),old]
    assert r['f7_writes'] == r['f7_completed_sends'] == dict(open=2,deposit=1,pet_detail=1)
    assert r['read_attempts'] == dict(open=2,pet_detail=1) and r['zone_sends'] == {'105':2,'247':4}
    assert r['send_epochs'] == [140] and r['deposit_retry'] == 0
    assert r['selections'] == [dict(epoch=e,automatic=e==141,protected_full_rows_unchanged=True,
        selected=dict(slot=2,name='1707120702')) for e in (140,141)]
    terminal = r['terminal_state']; close = dict(epoch=141,complete=True,roles=['login','manager','zone'])
    assert r['close'] == terminal['transport']['last_close'] == close
    assert terminal['epoch'] == 142 and terminal['phase'] == 'offline' and terminal['retry'] == 1
    assert terminal['world'] is None and not terminal['ready'] and not terminal['connected']
    assert terminal['transport']['zone_connections'] == 0
    return dict(status='verified_single_pet_deposit_recovery',source_commit=COMMIT,files_sha256=PINS,
        source_count=len(sources),source_git_verified=True,source_current_verified=current,
        request_id=intent['request_id'],entry_epochs=[140,141],offline_epoch=142,normal_close=close,
        source_observed=False,destination_observed=True,old_receipt='unconfirmed/prior_session',
        remaining_five_pet_raw_exact=True,non_target_public_assets_equal=True,owner_mp_also_equal=True,
        stored_detail_nonaddress118bytes_equal=True,carried_gold=9100,stored_gold=4199999900,
        final_pocket_slots=list(range(5)),final_store_slots=[0],sql_save_verified=False,
        permanent_serial_continuity_verified=False,actual_browser=False,crash_atomicity_verified=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--current-sources',action='store_true')
    args = parser.parse_args()
    print(json.dumps(review(args.directory,args.current_sources),ensure_ascii=False,indent=2))
