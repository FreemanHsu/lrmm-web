"""Offline root review of T660 actual08. No network or game operations."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests/browser'))
import test_synthesis_core_live as d
sys.path.insert(0,str(ROOT/'gateway'))
from gameplay import ground_entry


def main():
    folder=ROOT/'docs/evidence/t660-core-actual08'
    report=d.read(folder/'report.json');commit=report['source_commit']
    assert commit=='03d9e703171f88181bed2c28d2be82ed4f576e23'
    assert report['status']=='passed' and report['actual_game_server'] and not report['synthetic_events']
    assert report['recovery_verified'] and report['normal_close_verified'] and not report['errors']
    tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',commit],cwd=ROOT,text=True).splitlines())
    for name,digest in report['source_sha256'].items():
        raw=subprocess.check_output(['git','show',commit+':'+name],cwd=ROOT) if name in tracked else (ROOT/name).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest,name
    manifest=json.loads(subprocess.check_output(['git','show',commit+':assets-manifest.json'],cwd=ROOT))['files']
    for name,digest in report['static_sha256'].items():
        path='web/'+name
        if path in tracked:
            assert hashlib.sha256(subprocess.check_output(['git','show',commit+':'+path],cwd=ROOT)).hexdigest()==digest
        else:
            assert manifest[name]['sha256']==digest and d.sha(ROOT/path)==digest
    for shot in report['screenshots']:assert d.sha(folder/shot['file'])==shot['sha256']
    rows=[json.loads(line) for line in (folder/'transition-packets.ndjson').read_text().splitlines()]
    assert {x['epoch'] for x in rows}=={289,290}
    fight=report['fights'][0];assert len(report['fights'])==1
    d.battle_assets(fight['before'],fight['after'],report['events'],fight['settlement_batch'])
    cores,_=d.attributed_core(fight['before'],fight['after'],fight['target'],report['events'])
    acquired=report['acquisition'];drop=acquired['receipt']['drop'];assert cores==[drop]
    rawdrop=[x for x in rows if x['epoch']==289 and x['data'].startswith('70') and ground_entry(bytes.fromhex(x['data']))=={k:v for k,v in drop.items() if k!='generation'}]
    assert len(rawdrop)==1
    pet=acquired['new_pet'];assert pet['resource']==21 and pet['sex']==1 and pet['level']==9
    rawpet=[x for x in rows if x['epoch']==289 and x['data']=='67'+pet['record_hex']];assert len(rawpet)==1
    player=fight['before']['world']['player']['entity_id']
    rawpickup=[x for x in rows if x['epoch']==289 and x['data']=='87'+struct.pack('<HH',3<<13|player,drop['id']).hex()]
    assert len(rawpickup)==1 and rawdrop[0]['received_ms']<rawpet[0]['received_ms']<=rawpickup[0]['received_ms']
    before=next(x['state'] for x in report['steps'] if x['step']=='before_resync')
    recovered=next(x['state'] for x in report['steps'] if x['step']=='recovered')
    d.peaceful(before['world'],recovered,cross_entry=True)
    assert recovered['world']['pets']['1:1']['sex']==1
    assert recovered['packet_counts'].get('zone:send:129',0)==0
    assert [x['data'] for x in rows if x['data'].startswith('44')]==['440a'+'0000'*10]*2
    assert sum(x['path']==d.CORE for x in report['requests'])==1
    final=d.read(ROOT/'docs/evidence/t660-offline-final-state-08.json')
    d.offline(final,291,attempt=290,zones=1,retry=1)
    result=dict(status='verified_natural_core_pickup_and_recovery',source_commit=commit,
        report_sha256=d.sha(folder/'report.json'),raw_sha256=d.sha(folder/'transition-packets.ndjson'),
        source_files_verified=len(report['source_sha256']),static_files_verified=len(report['static_sha256']),screenshots_verified=len(report['screenshots']),
        raw_packets=len(rows),actual_owned_death=True,actual_new70=rawdrop[0],actual_new67=rawpet[0],actual_own87=rawpickup[0],
        one_pickup_no_replay=True,full_assets_recovered=True,actual44_both_entries=True,
        normal_offline_epoch=291,close_attempt=290,new_pet={k:pet[k] for k in ('resource','level','sex','variant','hp','max_hp','slot','storage')},
        final_map=recovered['world']['map'],final_cell=recovered['world']['player']['cell'],
        final_gold=recovered['world']['player']['gold'],
        limitation='Natural core acquisition accepted. Variant1 still requires original revival rules before synthesis; no actual A0, synthesis RNG or selected SQL save claim. Owner XP absent from66 is not verified.')
    (ROOT/'docs/evidence/t660-root-verification-08.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('status','source_files_verified','raw_packets','normal_offline_epoch','new_pet')}))


if __name__=='__main__':main()
