"""Root review of T636 real one-85 cut, raw recovery assets and old receipt."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests/browser'))
import test_inventory_swap_recovery as d
from entry import map_entry
from gameplay import inventory_entry,inventory_delta
from owner_pet_session import _rows
from pet_lifecycle import PetLifecycle
from quest_state import parse_quest_snapshot
FOLDER=ROOT/'docs/evidence/t636-swap-recovery-actual01'


def review():
    r=d.read(FOLDER/'report.json');terminal=d.read(ROOT/'docs/evidence/t636-offline-final-state-01.json')
    assert r['tool']=='T636' and r['status']=='passed' and not r['synthetic_events']
    assert not r['normal_ui_initiated'] and not r['root_action_required'] and not r['unresolved_result']
    assert all(r[k] for k in ('actual_game_server','real_browser','source_hashes_stable',
        'protected_assets_verified','recovery_verified','old_receipt_not_upgraded','ended_offline',
        'normal_close_verified','t634_final_layout_saved_by_new_entry'))
    assert r['source_digest']==d.digest(r['source_sha256'])
    tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
    for path,value in r['source_sha256'].items():
        observed=hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+path],cwd=ROOT)).hexdigest() if path in tracked else d.sha(ROOT/path)
        assert observed==value,path
    for path,value in r['recovery_ui']['static_sha256'].items():assert d.sha(ROOT/'web'/path)==value
    archive=d.read(FOLDER/'archive-manifest.json')
    for path,value in archive.items():assert d.sha(FOLDER/path)==value
    assert d.read(FOLDER/'history-view.json')==r['recovery_ui'] and d.read(FOLDER/'cut.json')==r['cut']
    assert [json.loads(v) for v in (FOLDER/'events.ndjson').read_text().splitlines()]==r['events']
    baseline=ROOT/'docs/evidence/t634-inventory-swap-actual01/report.json'
    tp=ROOT/'docs/evidence/t634-offline-final-state-01.json'
    old=d.read(baseline)
    ref,history=d.baseline_reference(old,d.read(tp),d.read(ROOT/'docs/evidence/t634-root-verification-01.json'),
        report_sha=d.sha(baseline),terminal_sha=d.sha(tp),source_commit=old['source_commit'])
    assert r['historical_baseline']==history
    states={x['step']:x['state'] for x in r['steps']}
    before=states['before_swap'];after=states['automatic_recovery_current_assets_and_prior_history']
    assert before['epoch']==250 and after['epoch']==251
    d.live.assets(ref,before,cross_entry=True)
    ref={k:deepcopy(before['world'][k]) for k in d.t.FIELDS}
    d.live.assets(ref,r['cut']['state'],stage='pending')
    ref['inventory']=d.live.swap_inventory(ref['inventory'])
    d.live.assets(ref,after,cross_entry=True)
    assert states['before_normal_close']['world']['inventory']==after['world']['inventory']
    for label in ('automatic_recovery_current_assets_and_prior_history','before_normal_close'):
        s=states[label];d.live.assets(ref,s,cross_entry=True)
        assert s['world']['player']==after['world']['player'] and s['world']['pets']==after['world']['pets']
    assert [x['path'] for x in r['requests']]==[d.LOGIN,d.SELECT,d.TRANSFER,d.LOGOUT]
    assert r['budget']==dict(counts={k:1 for k in (d.LOGIN,d.SELECT,d.TRANSFER,d.LOGOUT)},poisoned=False)
    request=r['requests'][2]['body'];cut=r['cut'];receipt=after['world']['inventory_previous']
    assert request==d.live.expected_post(d.TRANSFER,before,250,request,plan=before)
    assert cut['epoch']==250 and cut['slot']==3 and cut['source_observed'] and not cut['target_observed']
    assert cut['write_gate_passed'] and cut['operation']['status']=='pending'
    assert receipt=={k:r['prior_intent_evidence'][k] for k in ('original_epoch','prior_session','operation')}
    assert receipt['original_epoch']==250 and receipt['prior_session'] and receipt['operation']['status']=='unconfirmed'
    assert after['world']['inventory_operation'] is None and r['transfer_sends']==1 and r['send_epochs']==[250]
    events=[x for x in r['events'] if x['type']=='inventory_operation' and x['operation']['request_id']==request['request_id']]
    assert [x['operation']['status'] for x in events]==['pending','unconfirmed']
    rows=[json.loads(v) for v in (FOLDER/'raw-packets.ndjson').read_text().splitlines()]
    assert len(rows)==20 and d.sha(FOLDER/'raw-packets.ndjson')==r['raw_packets_sha256']
    models={epoch:PetLifecycle(epoch) for epoch in (250,251)};counts={};bags={};operation=None
    for sequence,row in enumerate(rows,1):
        epoch=row['epoch'];body=bytes.fromhex(row['data']);op=body[0]
        assert epoch in models and op==row['opcode']
        w={250:before,251:after}[epoch]['world']
        if row['direction']=='send':
            assert epoch==250 and body==bytes.fromhex('830003040100') and operation is None
            operation=d.old.InventoryTransfer(request['request_id'],3,4,1,bags[250]['pocket']);continue
        assert row['direction']=='receive' and op in (0x66,0x67,0x68,0x43,0x85)
        counts[(epoch,op)]=counts.get((epoch,op),0)+1
        if op==0x66:
            parsed=map_entry(body,row['received_ms']);p=parsed['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12])
            assert p==w['player'] and parsed['map']==w['map']=='017'
        elif op==0x67:models[epoch].apply(body,epoch,sequence)
        elif op==0x68:bags[epoch]=inventory_entry(body);assert bags[epoch]==w['inventory']
        elif op==0x43:assert parse_quest_snapshot(body)==w['quests']=={'1':2,'2':2}
        elif op==0x85:
            slot,item=inventory_delta(body);assert epoch==250 and slot==3 and item==cut['item']
            assert bags[epoch]['pocket']['3']==cut['before'];bags[epoch]['pocket']['3']=item
            assert bags[epoch]==cut['state']['world']['inventory']
            assert operation.observe(bags[epoch]['pocket'],slot=3) is None
            assert operation._observed=={3} and operation._changed=={'3'}
    for epoch in (250,251):
        assert counts[(epoch,0x66)]==counts[(epoch,0x68)]==counts[(epoch,0x43)]==1 and counts[(epoch,0x67)]==6
        assert _rows(models[epoch].snapshot()['records'])=={250:before,251:after}[epoch]['world']['pets']
    assert counts[(250,0x85)]==1 and counts.get((251,0x85),0)==0
    assert operation.finish('unconfirmed')=='unconfirmed'
    assert operation.observe(bags[251]['pocket'],full=True)=='unconfirmed'
    ui=r['recovery_ui'];assert ui['status']=='passed' and ui['real_browser'] and ui['browser_read_only'] and ui['cleanup_complete']
    assert not ui['errors'] and not ui['denied'] and not ui['http_audit']['posts'] and not ui['http_audit']['errors']
    assert [x['step'] for x in ui['steps']]==['initial','refresh','reload']
    for row in ui['steps']:
        assert row['epoch']==251 and row['inventory']==after['world']['inventory']
        assert row['history']==row['world_history']==receipt and row['disabled']
        assert all(row[k] is None for k in ('operation','flight','source','target','choice'))
        assert d.view.HISTORY_TEXT in row['status']
    d.t.offline(terminal,252,attempt=251,zones=1,retry=1)
    assert terminal==r['terminal_state']
    return dict(status='verified_actual_swap_source85_recovery',source_commit=r['source_commit'],
        report_sha256=d.sha(FOLDER/'report.json'),terminal_sha256=d.sha(ROOT/'docs/evidence/t636-offline-final-state-01.json'),
        source_files_verified=len(r['source_sha256']),raw_packets=len(rows),raw_sha256=r['raw_packets_sha256'],
        actual83=1,actual85=1,cut_pending=True,recovered_full_inventory=True,old_receipt_status='unconfirmed',
        previous_roundtrip_save_observed=True,full_other_assets_verified=True,readonly_chrome_refresh_reload=True,
        normal_close=True,offline_epoch=252,retry=1,gold=after['world']['player']['gold'],
        final_position=after['world']['player']['cell'],final_slots={k:after['world']['inventory']['pocket'][k] for k in ('3','4')},
        screenshots={p:h for p,h in archive.items() if p.endswith('.png')},
        limits=['Production api_post initiation; normal UI success belongs to separate T634 evidence.',
                'Reentry current state is not an ACK for the old partial operation; no automatic resend.',
                'No selected SQL/item serial check or atomic/crash-durability claim.',
                'Other item variants and whole-client completion remain outside this acceptance.'])


if __name__=='__main__':
    proof=review()
    if sys.argv[1:]==['--write-proof']:
        (ROOT/'docs/evidence/t636-root-verification-01.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
    else:assert not sys.argv[1:]
    print(proof['status'])
