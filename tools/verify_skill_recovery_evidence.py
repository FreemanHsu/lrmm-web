"""Offline root audit of the fixed T439 recovery02; never retries game actions."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tests/browser'))
import test_skill_allocation_recovery as driver


def need(value, reason):
    if not value:
        raise ValueError(reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    folder = ROOT/('docs/evidence' if args.check_only else 'var')/'t439-recovery-02'
    files = {name:driver.first.base.read_regular(folder/name) for name in ('report.json','events.ndjson','cut.json')}
    r = json.loads(files['report.json'])
    need(r['status']=='passed' and r['allocation_attempted'] and r['allocation_sends']==1
         and r['ended_offline'] and r['normal_close_verified'] and not r['root_action_required']
         and r['actual_game_server'] and not r['synthetic_events'] and not r['real_browser'], 'Incomplete real recovery')
    need(r['source_hashes_stable'] and r['source_sha256_start']==r['source_sha256_end']
         and r['commit_start']==r['commit_end'], 'Source drift')
    if not args.check_only:
        for path, expected in r['source_sha256_start'].items():
            blob = subprocess.run(['git','show',r['commit_start']+':'+path], cwd=ROOT, capture_output=True)
            raw = blob.stdout if blob.returncode==0 else driver.first.base.read_regular(ROOT/path)
            need(hashlib.sha256(raw).hexdigest()==expected, 'Frozen source mismatch: '+path)
    cut = json.loads(files['cut.json'])
    need(cut==r['cut'] and cut['opcode']==0x46 and cut['epoch']==85 and cut['allocation_sends']==1, 'Wrong actual boundary')
    intent = r['intent']; op = cut['operation']
    need(intent==dict(epoch=85,request_id=op['request_id'],skill=1,points=1,expected=driver.EXPECTED), 'Wrong intent')
    need(op['status']=='pending' and op['observed']==dict(skill_points=1,result=None)
         and cut['skills']==[driver.BEFORE] and cut['skill_points']==1 and cut['gold']==9000, 'Not isolated MP-free SP boundary')
    steps = r['steps']; names=[x['step'] for x in steps]
    need(names==['before_allocation','automatic_recovery_saved_assets_no_backfill','late_timers_remain_inert','before_normal_close','final_offline'], 'Unexpected stages')
    reference,_=driver.baseline()
    need(steps[0]['selected_public']==reference and steps[0]['epoch']==85, 'Wrong baseline')
    after=deepcopy(reference);after.update(skills=[driver.AFTER],skill_points=1)
    historical=deepcopy(op);historical['status']='unconfirmed'
    for row in steps[1:4]:
        need(row['epoch']==86 and row['phase']=='online' and row['ready'] and row['complete']
             and row['selected_public']==after and row['last_operation']==historical
             and row['operation']==dict(historical,prior_session=True), 'Recovery or old receipt changed')
    need(steps[1]['last_connection_close']==dict(epoch=85,complete=True,roles=['login','manager','zone']), 'Old connection not fully closed')
    need(steps[-1]['epoch']==87 and steps[-1]['phase']=='offline' and not steps[-1]['ready']
         and r['close']==dict(epoch=86,complete=True,roles=['login','manager','zone']), 'Final close incomplete')
    need(r['send_epochs']==[85] and r['zone_sends']=={'105':2,'72':1}
         and len(r['selections'])==2 and not r['selections'][0]['automatic'] and r['selections'][1]['automatic']
         and all(x['selected']==driver.IDENTITY and x['protected_full_rows_unchanged'] for x in r['selections']), 'Replay/owner changed')
    events=[json.loads(line) for line in files['events.ndjson'].splitlines()]
    need(any(e['type']=='phase' and e.get('phase')=='reconnecting' and e.get('retry')==1 for e in events), 'No actual recovery phase')
    need(not any(e['type']=='skill_allocation_operation' and e['operation']['status']=='confirmed' for e in events), 'Partial receipt backfilled')
    result=dict(scope='Actual46-first SP allocation interruption and automatic saved reentry; no browser/SQL/crash claim',
        source_commit=r['commit_start'], sources=len(r['source_sha256_start']), request_id=intent['request_id'],
        files={name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()},
        cut_epoch=85,recovery_epoch=86,final_offline_epoch=87,one_send=True,old_partial_retained=True,
        final=dict(character='1707120702',gold=9000,skill_points=1,skills=[driver.AFTER]), other_selected_assets_unchanged=True)
    dest=ROOT/'docs/evidence/t439-recovery-02'
    if not args.check_only:
        dest.mkdir(exist_ok=False)
        for name,raw in files.items():(dest/name).write_bytes(raw)
    output=ROOT/'docs/evidence/t439-root-verification.json'
    if args.check_only:need(json.loads(output.read_text())==result,'Summary changed')
    else:output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
