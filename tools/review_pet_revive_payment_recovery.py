"""Root's offline review of actual T644 BE-only cut and authoritative recovery."""
from copy import copy, deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'gateway'), str(ROOT/'tests/browser')]
import test_pet_revive_payment_recovery as d
from entry import map_entry
from gameplay import inventory_entry
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from pet_revive_intent import PetReviveIntent
from quest_state import parse_quest_snapshot
from shop import gold_update

FOLDER = ROOT/'docs/evidence/t644-paid-revive-recovery-actual01'


def review():
    r = d.read(FOLDER/'report.json')
    assert r['tool'] == 'T644' and r['status'] == 'passed'
    assert not any(r[k] for k in ('synthetic_events', 'normal_ui_initiated',
        'root_action_required', 'unresolved_result', 'selected_sql_save_verified'))
    assert all(r[k] for k in ('actual_game_server', 'real_browser', 'source_hashes_stable',
        'protected_assets_verified', 'recovery_verified', 'old_receipt_not_upgraded',
        'ended_offline', 'normal_close_verified'))
    assert r['source_digest'] == d.digest(r['source_sha256'])
    tracked = set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
    def frozen(path):
        return (hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+path],cwd=ROOT)).hexdigest()
            if path in tracked else d.sha(ROOT/path))
    for path, value in r['source_sha256'].items(): assert frozen(path) == value, path
    for path, value in r['recovery_ui']['static_sha256'].items(): assert frozen('web/'+path) == value, path
    archive = d.read(FOLDER/'archive-manifest.json')
    for path, value in archive.items(): assert d.sha(FOLDER/path) == value, path
    assert d.read(FOLDER/'history-view.json') == r['recovery_ui']
    assert d.read(FOLDER/'cut.json') == r['cut']
    assert [json.loads(v) for v in (FOLDER/'events.ndjson').read_text().splitlines()] == r['events']
    ref, history = d.historical()
    assert history == r['historical_baseline']
    states = {x['step']:x['state'] for x in r['steps']}
    before = states['before_payment']
    after = states['automatic_recovery_current_assets_and_prior_history']
    cut, body = r['cut'], r['payment_body']
    epoch, recovered = before['epoch'], after['epoch']
    assert epoch == 265 and recovered > epoch
    d.assets(ref, before, cross_entry=True)
    assert body == d.payment_body(before, body['request_id'])
    fee, gold = body['expected_fee'], body['expected_gold']
    assert fee > 0 and gold == 1718891
    assert r['guard_approved'] == 1 and r['payment_sends'] in (0,1)
    assert r['send_epochs'] == [epoch]*r['payment_sends']
    assert r['zone_sends'].get('159',0) == r['payment_sends']
    assert set(r['zone_sends']) <= {'105','155','159'} and r['zone_sends']['155'] == 1
    assert r['write_evidence']['epoch'] == epoch
    assert r['write_evidence']['payload_hex'] == bytes((0x9f,body['expected_service']['npc'],
        body['expected_service']['tax_ratio_raw'],2)).hex()
    ref = {k:deepcopy(before['world'][k]) for k in d.live.FIELDS}
    ref['player']['gold'] -= fee
    d.assets(ref, cut['state'])
    assert cut['epoch'] == epoch and cut['opcode'] == 0xbe
    assert cut['gold_observed'] and not cut['a4_observed'] and cut['write_started']
    assert cut['operation']['status'] == 'pending'
    ref['pets']['1:2'] = d.live.scroll.revived_row(ref['pets']['1:2'])
    for name in ('automatic_recovery_current_assets_and_prior_history', 'before_normal_close'):
        s = states[name]
        d.assets(ref, s, cross_entry=True)
        assert s['pet_revive_operation'] == dict(r['prior_intent_evidence'], prior_session=True)
        assert s['pet_revive_operation']['status'] == 'unconfirmed'
        assert s['pet_revive_operations'] == []
    assert [x['path'] for x in r['requests']] == [d.LOGIN,d.SELECT,d.OPEN,d.PAY,d.LOGOUT]
    assert r['requests'][3]['body'] == body
    assert r['budget'] == dict(counts={k:1 for k in (d.LOGIN,d.SELECT,d.OPEN,d.PAY,d.LOGOUT)},poisoned=False)
    events = [e for e in r['events'] if e['type'] == 'pet_revive_operation' and e['operation']['request_id'] == body['request_id']]
    assert [e['operation']['status'] for e in events] == ['pending','unconfirmed']
    rows = [json.loads(v) for v in (FOLDER/'raw-packets.ndjson').read_text().splitlines()]
    assert d.sha(FOLDER/'raw-packets.ndjson') == r['raw_packets_sha256']
    models = {e:PetLifecycle(e) for e in (epoch,recovered)}
    counts = {}; intent = None; service = body['expected_service']
    for seq, row in enumerate(rows, 1):
        e, raw = row['epoch'], bytes.fromhex(row['data'])
        op = raw[0]
        assert e in models and row['direction'] == 'receive' and row['opcode'] == op
        assert op in (0x66,0x67,0x68,0x43,0x9c,0xbe)  # No A4 was delivered to the cut client.
        counts[e,op] = counts.get((e,op),0)+1
        w = (before if e == epoch else after)['world']
        if op == 0x66:
            entry = map_entry(raw,row['received_ms']); p = entry['player']
            p.update(hp=p['stats'][10],max_hp=p['stats'][12])
            assert p == w['player'] and entry['map'] == w['map'] == '057'
        elif op == 0x67: models[e].apply(raw,e,seq)
        elif op == 0x68: assert inventory_entry(raw) == w['inventory']
        elif op == 0x43: assert parse_quest_snapshot(raw) == w['quests'] == {'1':2,'2':2}
        elif op == 0x9c:
            assert e == epoch and raw == bytes((0x9c,service['npc'],0,service['tax_ratio_raw']))
        elif op == 0xbe:
            assert e == epoch and intent is None and row['data'] == cut['raw']
            model = models[e]
            intent = PetReviveIntent(body['request_id'],2,model,
                expected_source=model.snapshot()['records']['1:2'],service=service,expected_service=service,
                fee=fee,gold=gold,sequence=seq-1)
            assert intent.payload == bytes((0x9f,service['npc'],service['tax_ratio_raw'],2))
            assert intent.observe(raw,model,copy(model),e,seq,gold_before=gold,gold_after=gold_update(raw)) is None
            assert gold_update(raw) == gold-fee and intent._gold_observed and intent._state is None
    for e in models:
        assert counts[e,0x66] == counts[e,0x68] == counts[e,0x43] == 1 and counts[e,0x67] == 6
        assert _rows(models[e].snapshot()['records']) == (before if e == epoch else after)['world']['pets']
    assert counts[epoch,0x9c] == counts[epoch,0xbe] == 1
    assert counts.get((recovered,0x9c),0) == counts.get((recovered,0xbe),0) == 0
    intent.finish_unconfirmed()
    assert intent._state == 'unconfirmed'
    ui = r['recovery_ui']
    assert ui['status'] == 'passed' and ui['real_browser'] and ui['browser_read_only'] and ui['cleanup_complete']
    assert not any(ui[k] for k in ('errors','denied'))
    assert not any(ui['http_audit'][k] for k in ('posts','denied','errors'))
    assert [v['step'] for v in ui['steps']] == ['initial','refresh','reload']
    for v in ui['steps']:
        assert v['epoch'] == recovered and v['history'] == after['pet_revive_operation']
        assert v['pets'] == after['world']['pets'] and v['gold'] == gold-fee and v['disabled']
        assert all(v[k] is None for k in ('operation','flight','request','choice'))
        assert all(x in v['status'] for x in ('上次操作记录','未确认','不会自动重发','此记录不确认当前操作'))
    identity = r['close_identity']
    assert identity['attempt'] == identity['public'] == recovered
    d.t.offline(r['terminal_state'],recovered+1,attempt=recovered,zones=identity['zones'],retry=identity['retry'])
    return dict(status='verified_actual_paid_revive_BE_recovery',source_commit=r['source_commit'],
        report_sha256=d.sha(FOLDER/'report.json'),source_files_verified=len(r['source_sha256']),
        raw_packets=len(rows),raw_sha256=r['raw_packets_sha256'],fee=fee,gold=gold-fee,
        guarded_payment_intents=1,completed_drain_traces=r['payment_sends'],
        actual_BE_only_pending_cut=True,new_entry_target2_alive=True,full_other_assets_verified=True,
        old_receipt_status='unconfirmed',readonly_chrome_refresh_reload=True,normal_close=True,
        offline_epoch=recovered+1,retry=identity['retry'],
        screenshots={p:h for p,h in archive.items() if p.endswith('.png')},
        limits=['Production API initiation; normal UI payment belongs to T641.',
                'No raw outgoing9F capture. New entry assets never upgrade the old receipt.',
                'No SQL, permanent pet identity, atomic save or crash durability claim.'])


if __name__ == '__main__':
    assert sys.argv[1:] in ([],['--write-proof'])
    proof = review()
    if sys.argv[1:]:
        (ROOT/'docs/evidence/t644-root-verification-01.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
    print(proof['status'])
