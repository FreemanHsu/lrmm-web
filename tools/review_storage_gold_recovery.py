"""Offline replay of the fixed T517 actual evidence; no game/SQL access."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
COMMIT = 'bd05fd5edf7aed3ab0e48108e1144098423a3c94'
PINS = {'report.json': '5b8cc272bc8fea3d57e457589ce2ee821cbab7d72c0ccca5799d238e31e00a89',
        'cut.json': 'c2d06f987c081ad272c31b2df62d39eff306f760eb32efa3bfa565da4a3dfab0',
        'events.ndjson': '653325a49c921c9796ec6ce332d09d4950b5179497741d6b1583e979610a6d47'}


def review(directory, current=False):
    def sha(raw): return hashlib.sha256(raw).hexdigest()
    raw = {n: (directory/n).read_bytes() for n in PINS}
    assert {n: sha(v) for n,v in raw.items()} == PINS
    r, cut = json.loads(raw['report.json']), json.loads(raw['cut.json'])
    events = [json.loads(line) for line in raw['events.ndjson'].splitlines()]
    assert r['tool'] == 'T517' and r['status'] == 'passed'
    assert r['actual_game_server'] and not r['synthetic_events'] and not r['real_browser']
    assert all(r[k] is True for k in ('attempted','ended_offline','normal_close_verified','source_hashes_stable','final_budget_verified'))
    assert r['boundary_failure'] is None and r['root_action_required'] is False
    assert r['commit_start'] == r['commit_end'] == COMMIT
    sources = r['source_sha256_start']
    assert sources == r['source_sha256_end'] and len(sources) == 130
    for n, digest in sources.items():
        assert sha(subprocess.check_output(['git','show',COMMIT+':'+n],cwd=ROOT)) == digest, n
        if current: assert sha((ROOT/n).read_bytes()) == digest, n
    assert sha(json.dumps(sources,sort_keys=True,separators=(',',':')).encode()) == r['source_digest']
    assert cut == r['cut'] and cut['body_hex'] == 'be8c230000'
    assert cut['receive_sequence'] == 19 and cut['receive_sequence_before'] == cut['write_barrier'] == 18
    assert cut['boundary'] == 'post_production_apply_before_next_buffered_frame'
    intent, receipt = r['intent'], cut['operation']
    assert intent['request_id'] == receipt['request_id'] == '4790068c-ef5f-4eda-8a56-5186f0368686'
    assert intent['request_id'] not in r['prior_t514_request_ids']
    assert intent['direction'] == receipt['direction'] == 'withdraw' and intent['amount'] == receipt['amount'] == 100
    assert receipt['gold_observed'] is True and receipt['stored_gold_observed'] is False
    assert receipt['status'] == 'pending' and receipt['reason'] is None and receipt['raw_result'] is None
    assert (receipt['gold_before'],receipt['stored_gold_before']) == (9000,4200000000)
    assert (receipt['expected_gold_after'],receipt['expected_stored_gold_after']) == (9100,4199999900)
    for k in ('epoch','session_id','generation','revision'): assert receipt[k] == intent[k]
    assert cut['gold'] == 9100 and cut['epoch'] == 132
    assert cut['storage']['state']['catalog']['stored_gold'] == 4200000000
    steps = {s['step']:s for s in r['steps']}
    before = steps['before_withdraw']['public']
    after = deepcopy(before); after['player']['gold'] = 9100
    assert cut['public'] == after and cut['inventory'] == before['inventory']
    assert steps['complete_entry']['public'] == before
    old = dict(receipt,status='unconfirmed',reason='incomplete_evidence',prior_session=True)
    for name in ('complete_recovery68_before_catalog','current_two_balances_old_receipt_unconfirmed','late_timers_inert','before_normal_close'):
        s = steps[name]
        assert s['epoch'] == 133 and s['public'] == after
        assert s['operation'] == old and s['operations'] == []
        if name != 'complete_recovery68_before_catalog':
            catalog = s['storage']['state']['catalog']
            assert catalog == dict(unowned=0,pet_capacity=60,pets={},item_capacity=60,items={},stored_gold=4199999900)
    assert r['final_balances'] == dict(carried=9100,stored=4199999900,total=4200009000)
    assert r['f7_writes'] == r['f7_completed_sends'] == dict(open=2,withdraw=1)
    assert r['read_attempts'] == dict(open=2) and r['zone_sends'] == {'105':2,'247':3}
    assert r['send_epochs'] == [132] and r['withdraw_retry'] == 0
    assert r['selections'] == [dict(epoch=e,automatic=e==133,protected_full_rows_unchanged=True,
                                  selected=dict(slot=2,name='1707120702')) for e in (132,133)]
    for e in (132,133):
        packets = [p for p in r['entry_packets'] if p['epoch'] == e]
        assert [p['opcode'] for p in packets] == [102,*([103]*6),104]
        assert [len(bytes.fromhex(p['body_hex'])) for p in packets] == [120,*([121]*6),159]
    gold = [e for e in events if e['type'] == 'storage_gold_operation']
    assert len(gold) == 4
    assert gold[0]['operation'] == dict(receipt,gold_observed=False)
    assert gold[1]['operation'] == receipt
    assert gold[2]['operation'] == dict(receipt,status='unconfirmed',reason='incomplete_evidence')
    assert gold[3]['operation'] == old and gold[3]['epoch'] == 133
    close = dict(epoch=133,complete=True,roles=['login','manager','zone'])
    t = r['terminal_state']
    assert r['close'] == t['transport']['last_close'] == close
    assert t['phase'] == 'offline' and t['epoch'] == 134 and t['retry'] == 1
    assert t['world'] is None and t['connected'] is False and t['ready'] is False
    assert t['transport']['zone_connections'] == 0
    return dict(status='verified_single_gold_withdraw_recovery',source_commit=COMMIT,
        files_sha256=PINS,source_git_verified=True,source_current_verified=current,source_count=130,
        request_id=intent['request_id'],entry_epochs=[132,133],offline_epoch=134,normal_close=close,
        balances=r['final_balances'],full_public_only_gold_changed=True,pet_raw_exact=True,
        old_receipt='unconfirmed/prior_session',gold_observed=True,stored_gold_observed=False,
        actual_browser=False,sql_save_verified=False,crash_atomicity_verified=False)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--current-sources',action='store_true')
    a = p.parse_args()
    print(json.dumps(review(a.directory,a.current_sources),indent=2,ensure_ascii=False))
