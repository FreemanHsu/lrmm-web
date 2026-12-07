"""T429 offline root evidence audit. No network, credentials or source journal writes.

Archives only the three fixed sanitized reports/screenshots and a strict private
journal copy. Re-run with --check-only to verify existing immutable copies;
that mode does not re-attest a subsequently changed checkout, cache or runtime.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import check_beginner_reward as driver
sys.path.insert(0,str(ROOT/'gateway'))
from starter_reward_journal import _validate_character, CharacterStarterRewardJournal
from starter_reward_registry import _validate_registry, _key
from durable_json_store import _unique_pairs, _reject_constant

NAMES = ('t429-grant-01', 't429-grant-02', 't429-reentry-01')
LEGACY_SHA = '5686f870df5799bb204aad8871b368974d57a716e517b4c657d3ed3a0fafe32d'
PRIVATE = ROOT/'var/milestone-archives/t429'


def sha(raw): return hashlib.sha256(raw).hexdigest()
def load(raw): return json.loads(raw, object_pairs_hook=_unique_pairs, parse_constant=_reject_constant)
def read(p): return driver.base.read_regular(p)
def check(ok, reason):
    if not ok: raise ValueError(reason)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check-only',action='store_true');args=parser.parse_args()
    result={'scope':'Actual T429 reward, normal reentry and local durable-byte audit; not SQL/crash/complete original-rule coverage', 'reports':{}}
    reports={}
    for name in NAMES:
        folder=ROOT/'var'/name; raw=read(folder/'report.json');r=load(raw);reports[name]=r
        check(r['source_hashes_stable'] and r['assets_stable'] and r['ended_offline'] and not r['errors'],'Incomplete actual report')
        for path,expected in (r['source_sha256_start'].items() if not args.check_only else []):
            blob=subprocess.run(['git','show',r['commit_start']+':'+path],cwd=ROOT,capture_output=True)
            data=blob.stdout if blob.returncode==0 else read(ROOT/path)
            check(sha(data)==expected,'Frozen source mismatch: '+path)
        for path,expected in (r['assets'].items() if not args.check_only else []):
            check(sha(read(ROOT/('web/index.html' if path=='/' else 'web/'+path.lstrip('/'))))==expected,'HTTP source mismatch')
        files={'report.json':raw}
        for shot in r['screenshots']:
            data=read(folder/shot['file']);check(sha(data)==shot['sha256'],'Screenshot changed');files[shot['file']]=data
        dest=ROOT/'docs/evidence'/name
        if not args.check_only: dest.mkdir(exist_ok=False)
        for filename,data in files.items():
            if not args.check_only:(dest/filename).write_bytes(data)
            check(read(dest/filename)==data,'Archive bytes differ')
        result['reports'][name]={'status':r['status'],'sha256':sha(raw),'source_commit':r['commit_start'],
            'loaded_gateway_commit':r['loaded_gateway_commit'],'sources':len(r['source_sha256_start']),
            'http_assets':len(r['assets']),'screenshots':len(r['screenshots'])}
    failed,grant,reentry=(reports[n] for n in NAMES)
    check([r['path'] for r in failed['requests']]==[driver.LOGIN,driver.SELECT,driver.LOGOUT] and failed['status']=='failed','Original failure had a business send')
    driver.read_grant(ROOT/'var/t429-grant-02/report.json',result['reports']['t429-grant-02']['sha256'],driver.load_starter_configuration()['manifest'])
    check(reentry['status']=='observed' and reentry['selected_assets_saved'] and [r['path'] for r in reentry['requests']]==[driver.LOGIN,driver.SELECT,driver.LOGOUT],'Passive reentry differs')
    driver.saved_reward(grant['after_public'],reentry['after_public'])
    identity=driver.IDENTITY;key=_key(identity);directory=ROOT/'var/starter-reward-characters'
    raw=read(PRIVATE/'character-journal.json' if args.check_only else directory/(key+'.json'))
    registry_raw=read(PRIVATE/'registry.json' if args.check_only else directory/'registry.json');legacy_raw=read(ROOT/'var/starter-reward-journal.json')
    journal=_validate_character(load(raw),identity);registry=_validate_registry(load(registry_raw))
    check(sha(legacy_raw)==LEGACY_SHA==registry['legacy_digest'],'Legacy tombstone bytes changed')
    check(registry['epoch_state']=='ready' and registry['characters']=={key:{'identity':identity,'state':'ready'}},'Namespace differs')
    check(journal['epoch_high_water']==registry['epoch_high_water'] and len(journal['operations'])==1,'Journal continuity differs')
    intent=grant['reward_intent'];check(journal['tombstone']==intent['request_id'],'Unique tombstone differs')
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp).resolve()/'copy.json';p.write_bytes(raw);receipt=CharacterStarterRewardJournal(p,identity).get(intent['request_id'])
        for stage,report in [('destination_entry',grant),('reentry',reentry)]:
            public_receipt=report['destination_receipt' if stage=='destination_entry' else 'reentry_receipt']
            check(receipt['postcondition'][stage]==public_receipt['postcondition'][stage],'Durable/public postcondition differs')
            snapshot=journal['operations'][0]['postcondition'][stage]['snapshot'];value=report['after_public']
            check(snapshot['identity']==identity and snapshot['epoch']==value['epoch'] and snapshot['complete'],'Stored snapshot ownership differs')
            for field,actual in snapshot['world'].items():
                expected={k:value[field][k] for k in actual} if field=='player' else value[field]
                check(actual==expected,'Stored/public asset difference: '+field)
        check(receipt['stored_delivery']=={'state':'may_have_sent','reason':None} and receipt['prevents_profile_repeat'] and not receipt['blocks_actions'],'Durable receipt differs')
    if not args.check_only: PRIVATE.mkdir(parents=True,exist_ok=False,mode=0o700)
    for filename,data in [('character-journal.json',raw),('registry.json',registry_raw)]:
        if not args.check_only:(PRIVATE/filename).write_bytes(data)
        check(read(PRIVATE/filename)==data,'Private archive changed')
    if not args.check_only:
        check(read(directory/(key+'.json'))==raw and read(directory/'registry.json')==registry_raw and read(ROOT/'var/starter-reward-journal.json')==legacy_raw,'Runtime files changed during audit')
    result['journal']={'identity':identity,'request_id':intent['request_id'],'sha256':sha(raw),'registry_sha256':sha(registry_raw),'legacy_sha256_unchanged':LEGACY_SHA,
        'epoch_high_water':journal['epoch_high_water'],'destination_and_reentry_equal_public':True,'full_stored_world_equal_actual_reports':True,'private_archive':str(PRIVATE.relative_to(ROOT))}
    output=ROOT/'docs/evidence/t429-root-verification.json'
    if not args.check_only:output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    else:check(load(read(output))==result,'Audit summary differs')
    print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':main()
