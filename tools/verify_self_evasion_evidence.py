"""Read-only audit of archived T451 single cast; never connects or repeats it."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import check_self_evasion_live as d

ROOT = Path(__file__).resolve().parents[1]
PINS = {'01':'f45aeb6201dd0a0845b4914f5f1ddbb39c817c801bd44f1de76b880a6c17afad',
        '02':'22dd0a80e784daf6880c5ff1f0c574b8e6d300b07e8ba778fd7f2c4bdec8e9aa'}


def need(condition, message):
    if not condition:raise ValueError(message)


def audit(check_sources=False):
    reports={}
    for run,pin in PINS.items():
        raw=(ROOT/f'docs/evidence/t451-evasion-{run}/report.json').read_bytes()
        need(hashlib.sha256(raw).hexdigest()==pin,'Original report changed')
        reports[run]=json.loads(raw)
    failed,r=reports['01'],reports['02']
    need(failed['status']=='failed' and failed['failed_stage']=='preview'
         and failed.get('intent') is None and failed['final_packet_counts'].get('zone:send:152',0)==0
         and failed['ended_offline'] and failed['closes']==[dict(epoch=88,complete=True,roles=['login','manager','zone'])], 'First failure not proven zero-cast')
    need(r['status']=='observed' and r['actual_game_server'] and not r['synthetic_events']
         and r['ended_offline'] and not r['errors'] and r['cancel_zero_post']
         and r['refresh_zero_action'] and r['refresh_same_epoch'], 'Incomplete actual normal result')
    need(r['source_hashes_stable'] and r['assets_stable']
         and r['source_sha256_start']==r['source_sha256_end']
         and r['commit_start']==r['commit_end']=='075a49ef41d7fa81fa8efc0319f4e92060f37c4e'
         and r['loaded_gateway_commit']=='498d7beb9dfe7013bf3cac14da2eba412a108833', 'Wrong actual source')
    intent=r['intent'];need(intent==dict(epoch=90,request_id='9c122ef1-da21-4d50-80a6-79c52f1d50ac',expected=dict(skill=1,level=1,mp=15)), 'Wrong one-time intent')
    budget=d.Budget()
    for path in d.POSTS:budget.claim(path)
    counts=r['final_packet_counts'];d.audit(dict(packet_counts=counts),budget)
    need([x['path'] for x in r['requests']]==list(d.POSTS)
         and counts['zone:send:152']==counts['zone:receive:153']==1
         and counts['zone:receive:69']==2,'Actual final budget differs')
    actor=r['entry_public']['player']['entity_id']
    effect=d.evidence(r['observed_events'],intent,actor,r['event_barrier'])
    need(effect==r['effect_evidence'] and effect['receipt']==r['receipt'],'Evidence or receipt differs')
    need(effect['start']['id']==173 and effect['end']['id']==176,'Actual effect window changed')
    need(r['entry_public']==r['cast_public'],'Before-send state changed')
    before,after=d.copy(r['entry_public']),d.copy(r['after_public'])
    need(before['player']['stats'][11]==15 and after['player']['stats'][11]==9,'Actual MP snapshots changed')
    d.stable(before,after);need(after==r['last_public'],'Final public differs')
    reference,protected=d.prior();d.stable(d.selected(after),reference)
    need(r['protected_full_rows']==protected,'Other listed characters changed')
    need(r['closes']==[dict(epoch=90,complete=True,roles=['login','manager','zone'])]
         and r['last_terminal_state']['phase']=='offline' and r['last_terminal_state']['epoch']==91
         and not r['last_terminal_state']['connected'],'Final close differs')
    presentation=r['presentation']
    need(presentation['request_id']==intent['request_id'] and presentation['current'] is not None
         and presentation['pose']['action']==3 and presentation['pose']['direction']==0
         and presentation['seen']==[intent['request_id']] and presentation['audio_playing'] is False,'Actual presentation observation changed')
    need(r['assets']['/evasion/0088.wav']=='076a03932244b78d123afdbcc84b1e45890dc8fd2ef3cb9a01005037e1232f93','Original sound asset missing')
    folder=ROOT/'docs/evidence/t451-evasion-02'
    for shot in r['screenshots']:
        need(hashlib.sha256((folder/shot['file']).read_bytes()).hexdigest()==shot['sha256'],'Screenshot changed')
    if check_sources:
        for name,expected in r['source_sha256_start'].items():
            raw=(subprocess.check_output(['git','show',r['commit_start']+':'+name],cwd=ROOT)
                 if name in r['tool_tracked_tree_sha256'] else (ROOT/name).read_bytes())
            need(hashlib.sha256(raw).hexdigest()==expected,'Source changed: '+name)
        for name,expected in r['loaded_gateway_sha256'].items():
            raw=subprocess.check_output(['git','show',r['loaded_gateway_commit']+':'+name],cwd=ROOT)
            need(hashlib.sha256(raw).hexdigest()==expected,'Loaded gateway source differs')
    return dict(status='verified',source=r['commit_start'],loaded=r['loaded_gateway_commit'],report_sha256=PINS['02'],
        sources=len(r['source_sha256_start']),http_assets=len(r['assets']),request_id=intent['request_id'],epoch=90,
        mp_receipt=[15,8],mp_final_observed=9,observed_effect_interval_ms=effect['observed_elapsed_ms'],
        final_offline_epoch=91,one_cast=True,assets_unchanged_except_mp=True,
        visual='actual pose and original effect observed',audio='original WAV loaded; playing not observed at sample',
        limits=['Gateway observation interval, not server internal timer precision','No actual disconnect, reentry, SQL, crash or Windows comparison'])


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check-sources',action='store_true');args=parser.parse_args()
    print(json.dumps(audit(args.check_sources),ensure_ascii=False))


if __name__=='__main__':main()
