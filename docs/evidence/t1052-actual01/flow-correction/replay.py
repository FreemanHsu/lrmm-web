"""Offline replay of immutable T1052 actual01; never call run(), login or HTTP."""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def main():
    report_path=ROOT/'var/t1052-actual01/report.json';raw_path=ROOT/'var/t1052-actual01/packets.ndjson'
    original_module=ROOT/'tests/browser/quickbar_member_item_flow.py'
    paths=[report_path,raw_path,original_module]
    hashes={str(p):sha(p) for p in paths}
    r=json.loads(report_path.read_text());rows=[json.loads(line) for line in raw_path.read_text().splitlines()]
    assert sha(raw_path)==r['raw_sha256']
    s={row['step']:row['state'] for row in r['steps']}
    initial=s['quick_item_fresh'];item=r['target_item'];before=s['quick_item_before_use'];result=s['quick_item_result']
    original=load('original_finite',original_module);fixed=load('fixed_finite',OUT/'quickbar_member_item_flow.py')
    reproduced=None
    try:original.asset_observation(initial,s['quick_item_before_resync'],s['quick_item_recovered_assets'],item,consumed=True)
    except AssertionError as error:reproduced=str(error)
    assert reproduced=='Non-vital opaque pet bytes changed'
    assert r['status']=='failed' and r['failure']['message']==reproduced
    output=dict(mode='offline_replay_only',new_game_actions=0,source_sha256=hashes,
        original_report_status=r['status'],original_failure=r['failure'],original_failure_reproduced=reproduced,
        fixed_module_sha256=sha(OUT/'quickbar_member_item_flow.py'),observations=[],vital_persistence_verified=False)
    assert fixed.choose(initial)==item
    use=[q for q in r['requests'] if q['path']==fixed.PATH]
    assert len(use)==1
    output['use_proof']=fixed.receipt_proof(before,result,use[0]['body'],rows)
    output['fresh_entry']=fixed.entry_proof(rows,initial)
    output['recovery_entry']=fixed.entry_proof(rows,s['quick_item_recovered'])
    previous=initial
    for label in ('quick_item_before_use','quick_item_confirmed_assets','quick_item_hard_reload',
                  'quick_item_before_resync','quick_item_recovered_assets','root_failed_current'):
        current=s[label]
        audit=fixed.asset_observation(initial,previous,current,item,consumed=label!='quick_item_before_use')
        assert not audit['protected_differences']
        output['observations'].append(dict(label=label,epoch=current['epoch'],**audit));previous=current
    assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select',fixed.PATH,'/api/resync','/api/logout']
    assert r['hard_reload_zero_POST'] is True
    assert fixed.writes(s['quick_item_hard_reload'])==fixed.writes(result)
    assert s['quick_item_hard_reload']['world']['inventory_operation']==result['world']['inventory_operation']
    assert r['ended_offline'] is True and r['normal_close_verified'] is True
    terminal=r['terminal_state']
    assert terminal['epoch']==734 and terminal['phase']=='offline' and not terminal['connected']
    assert terminal['world'] is None and terminal['transport']['zone_connections']==0
    assert terminal['transport']['last_close']['complete'] is True
    assert not r['errors'] and r['source_hashes_stable'] is True
    output.update(replay_status='passed_narrow_non_vital_asset_review',hard_reload_zero_POST=True,
                  actual_use_count=1,actual_resync_count=1,normal_close_epoch=terminal['epoch'],
                  preserved_original_status='failed',limitations=['Existing active-pet vitality/persistence debt remains unresolved.',
                  'Timer classification is a bounded observed-seconds rule, not a save-time claim.',
                  'Original HTTP/raw84 limitation remains: guarded body and send count, RX capture has no raw84.'])
    assert {str(p):sha(p) for p in paths}==hashes
    output['original_files_sha256_unchanged']=True
    (OUT/'replay-report.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:output[k] for k in ('replay_status','actual_use_count','actual_resync_count','normal_close_epoch',
        'preserved_original_status','original_files_sha256_unchanged','vital_persistence_verified')},ensure_ascii=False))

if __name__=='__main__':main()
