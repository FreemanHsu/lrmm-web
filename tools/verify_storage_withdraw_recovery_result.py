"""Read-only reproducible checks for the fixed T482 real withdrawal artifacts."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
SOURCE='44b812fb2d3de519bd503ca5399ec388ac6999e8'
def sha(b):return hashlib.sha256(b).hexdigest()
def check(folder):
    r=json.loads((folder/'report.json').read_text()); cut=json.loads((folder/'cut.json').read_text())
    events=[json.loads(s) for s in (folder/'events.ndjson').read_text().splitlines()]
    assert r['status']=='passed' and r['actual_game_server'] and not r['synthetic_events']
    assert r['commit_start']==r['commit_end']==SOURCE and r['source_hashes_stable']
    assert r['source_sha256_start']==r['source_sha256_end']
    for name,digest in r['source_sha256_start'].items():
        assert sha(subprocess.check_output(['git','show',SOURCE+':'+name],cwd=ROOT))==digest,name
    assert cut==r['cut'] and cut['opcode']==0x85 and cut['epoch']==110
    op=cut['operation']; assert op['status']=='pending' and op['destination_observed'] and not op['source_observed']
    assert op['direction']=='withdraw' and op['source_slot']==0 and op['target_slot']==3 and op['quantity']==1
    assert op['request_id']=='404882a1-6245-45e8-8345-832d849229f5'
    assert cut['storage']['state']['catalog']['items']=={'0':{'slot':0,'item':5904,'count':1}}
    assert cut['inventory']['pocket']['3']['item']==5904
    steps={s['step']:s for s in r['steps']}; before=steps['before_withdraw']['public']
    expected=deepcopy(before);expected['inventory']['pocket']['3']=dict(op['expected_source'],slot=3)
    for name in ('complete_recovery68_before_catalog','current_assets_item_in_pocket_old_receipt_unconfirmed','late_timers_inert','before_normal_close'):
        step=steps[name];assert step['epoch']==111 and step['public']==expected,name
        assert step['operation']==dict(op,status='unconfirmed',prior_session=True)
    catalog=steps['before_normal_close']['storage']['state']['catalog']
    assert catalog==dict(cut['storage']['state']['catalog'],items={})
    assert r['f7_writes']==r['f7_completed_sends']=={'open':2,'detail':1,'withdraw':1}
    assert r['zone_sends']=={'105':2,'247':4} and r['send_epochs']==[110] and r['withdraw_retry']==0
    assert r['entry_packets']==[dict(opcode=opcode,epoch=epoch,entry_generation=g) for epoch,g in ((110,4),(111,8)) for opcode in (102,104)]
    ops=[e for e in events if e['type']=='storage_operation'];assert len(ops)==3
    assert ops[0]['operation']==r['withdraw_response'] and ops[1]['operation']==op and ops[2]['operation']==dict(op,status='unconfirmed')
    catalog_events=[e for e in events if e['type']=='storage_session' and e['epoch']==111 and (e.get('state') or {}).get('state') and e['state']['state'].get('catalog')==catalog]
    assert catalog_events and events[-1]['bridge_ms']-catalog_events[0]['bridge_ms']>=3200
    assert r['normal_close_verified'] and r['ended_offline'] and r['final_budget_verified']
    assert r['close']==dict(epoch=111,complete=True,roles=['login','manager','zone'])
    final=r['terminal_state'];assert final['epoch']==112 and final['phase']=='offline' and final['world'] is None and not final['connected'] and not final['ready'] and final['retry']==1
    return dict(tool='T482-root-verification',status='verified_single_withdrawal_recovery',source_commit=SOURCE,source_count=len(r['source_sha256_start']),report_sha256=sha((folder/'report.json').read_bytes()),cut_sha256=sha((folder/'cut.json').read_bytes()),events_sha256=sha((folder/'events.ndjson').read_bytes()),request_id=op['request_id'],cut_epoch=110,recovery_epoch=111,offline_epoch=112,normal_close=r['close'],one_withdrawal=True,prior_receipt_unconfirmed=True,current_assets_verified=True,full_public_exact_except_added_item=True,f7_classification=r['f7_writes'],late_timer_rechecked=True,final_item_location=r['final_item_location'],gold=expected['player']['gold'],stored_gold=catalog['stored_gold'],limits=r['limits'])
if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1])),ensure_ascii=False,indent=2))
