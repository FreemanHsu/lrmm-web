"""Read-only archived T452-03 acceptance; no network, replay or journal access."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PINS={'report.json':'e305ce8502375f46b47751d7b2c05a942bb75c01d9321fa77a1e80d00e50e81e',
      'cut.json':'a53defc267bf855b45eecbfdba0d717aa144621897faef8447b479a2b591b4d3',
      'events.ndjson':'6d934c7428efaf622da097cd14cd1ad3a354c4e511a52499a5511c9e5ffe6eae'}
SPEC=importlib.util.spec_from_file_location('recovery',ROOT/'tests/browser/test_self_evasion_recovery.py')
d=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(d)

def need(value):
    if not value:raise ValueError('Archived recovery acceptance differs')

def audit():
    folder=ROOT/'docs/evidence/t452-recovery-03'
    for name,h in PINS.items():need(d.sha(folder/name)==h)
    r=d.read_json(folder/'report.json');cut=d.read_json(folder/'cut.json')
    need(r['status']=='passed' and r['actual_game_server'] and not r['synthetic_events'] and not r['real_browser'])
    need(r['cut']==cut and r['source_hashes_stable'] and r['source_sha256_start']==r['source_sha256_end'])
    need(r['commit_start']==r['commit_end']=='cdb3f5dd7fd563490415ac41692d799bc3a7b551')
    need(r['cast_sends']==1 and r['send_epochs']==[98] and r['cast_retry']==1
         and r['zone_sends']=={'105':2,'152':1} and r['single_send_budget_verified'] and r['final_budget_verified'])
    need(cut['opcode']==189 and cut['mp_evidence']==dict(before=7,after=0,sequence=31)
         and cut['stats'][11]==0 and cut['epoch']==98 and cut['operation']['status']=='pending'
         and cut['operation']['mp_observed'] and not cut['operation']['success_observed'] and not cut['operation']['effect_observed'])
    need(r['intent']==dict(epoch=98,request_id='a32f41ef-2777-496f-9e5b-ed18532f6d27',expected=dict(skill=1,level=1,mp=7)))
    rows={x['step']:x for x in r['steps']}
    before=rows['before_cast']['selected_public']
    reference,protected=d.baseline(ROOT/'docs/evidence/t451-evasion-02/report.json',r['prior_report_sha256'])
    d.stable(before,reference);need(r['protected_full_rows']==protected)
    expected=dict(cut['operation'],status='unconfirmed',prior_session=True)
    for key in ('automatic_recovery_current_effects_no_backfill','late_timers_remain_inert','before_normal_close'):
        row=rows[key];need(row['complete'] and row['epoch']==99 and row['operation']==expected)
        d.stable(row['selected_public'],before)
    need(rows['automatic_recovery_current_effects_no_backfill']['effects']['effects']==[dict(skill=1,effect=1)])
    need(rows['late_timers_remain_inert']['effects']['effects']==[])
    need(rows['before_normal_close']['selected_public']['player']['stats'][11]==2)
    state=r['terminal_state'];need(r['ended_offline'] and r['normal_close_verified'] and state['epoch']==100
        and state['phase']=='offline' and not state['connected'] and state['world'] is None
        and r['close']==dict(epoch=99,complete=True,roles=['login','manager','zone']))
    events=[json.loads(x) for x in (folder/'events.ndjson').read_text().splitlines()]
    operations=[x['operation'] for x in events if x['type']=='skill_operation']
    need(operations and all(x['request_id']==r['intent']['request_id'] and x['status']!='confirmed' for x in operations))
    tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['commit_start']],cwd=ROOT).decode().splitlines())
    for name,h in r['source_sha256_start'].items():
        raw=(subprocess.check_output(['git','show',r['commit_start']+':'+name],cwd=ROOT)
             if name in tracked else (ROOT/name).read_bytes())
        need(hashlib.sha256(raw).hexdigest()==h)
    return dict(status='verified',source=r['commit_start'],sources=len(r['source_sha256_start']),
        report_sha256=PINS['report.json'],one_cast=True,actual_cut_mp=[7,0],epoch_before=98,epoch_recovered=99,
        final_offline_epoch=100,final_mp_observed=2,other_selected_assets_unchanged=True,
        prior_receipt_unconfirmed=True,current_effect_restored_and_ended=True,
        limits=['No SQL or crash durability','ACK may already be buffered; cut stops later parse/apply',
                'Growth observed before cast and after recovery, not between send and debit in this run',
                'No browser or Windows/audio comparison in this recovery probe'])

if __name__=='__main__':print(json.dumps(audit(),ensure_ascii=False,indent=2))
