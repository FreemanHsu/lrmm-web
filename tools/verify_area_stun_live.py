"""Read-only root evidence audit for the finite skill11/lv1 live milestone."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_area_stun_live import assets,check_cast_counts,differences,proofs,writes

def audit(folder):
    report=json.loads((folder/'report.json').read_text())
    raw=(folder/'packets.ndjson').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==report['raw_sha256']
    rows=[json.loads(line)for line in raw.splitlines()]
    for name,digest in report['source_sha256'].items():
        assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest,name
    states={x['step']:x['state']for x in report['steps']}
    before,after=states['before_cast'],states['pre_logout']
    op=report['cast_receipt'];epoch=before['epoch'];target=op['target']
    assert op['status']=='confirmed' and op['epoch']==epoch and op['skill']==11 and op['level']==1
    assert op['expected']=={'mp':before['world']['player']['stats'][11],'cost':110}
    assert op['mp_observed'] and op['area_observed'] and op['raw_result']==1
    for name in ('cast_result','end_observation'):check_cast_counts(before,states[name])
    assert after['epoch']>epoch and writes(after)=={'zone:send:100':1,'zone:send:105':1}
    paths=[x['path']for x in report['requests']]
    assert paths.count('/api/skill/area-stun')==1 and all(x['http_status']==200 for x in report['requests'])
    assert report['cancel_zero_POST'] and report['normal_close_verified'] and report['ended_offline'] and not report['errors']
    final=report['terminal_state']
    assert final['phase']=='offline' and final['world'] is None and not final['connected'] and final['transport']['zone_connections']==0
    evidence=proofs(rows,epoch,before['world']['player']['entity_id'],target,op['expected']['mp'])
    candidates=evidence['area_results'];assert len(candidates)==1 and evidence['adjacent_mp_debits']
    area=rows[candidates[0]['index']];parsed=candidates[0]['parsed']
    assert parsed['results']==[{k:r[k]for k in ('kind','id','raw_result')}for r in op['results']]
    assert area['redactions']==[dict(offset=15+6*i,length=2,reason='value_not_exposed_for_area_stun') for i in range(len(op['results']))]
    ends=[]
    for result in op['results']:
        if result['raw_result']!=1 or not result.get('target'):continue
        identity=result['target'];e=states['end_observation']['world']['entities'][identity['key']]
        assert {k:e[k]for k in identity}==identity
        assert e['area_skill_observations']['target']==identity and e['area_skill_observations']['end_observed']
        end=next(row for row in evidence['server_ends'] if row['parsed']['entity']==result['id'])
        ends.append(dict(target=identity,elapsed_ms=rows[end['index']]['received_ms']-area['received_ms']))
    assert all(not (e.get('area_skill_observations')or{}).get('reported_success') and not (e.get('area_skill_observations')or{}).get('end_observed')for e in after['world']['entities'].values())
    delta=differences(assets(before['world']),assets(after['world']))
    # Preserve every timer difference, rather than dropping duration fields.
    assert delta==report['asset_differences']
    assert all(d['path'].startswith(('/inventory/equipment/','/inventory/pocket/')) and d['path'].endswith('/duration') and type(d['before'])is int and 0<=d['after']<=d['before'] for d in delta)
    entries=[r for r in rows if bytes.fromhex(r['data'])[0]==0x68]
    mp=[dict(epoch=r['epoch'],value=int.from_bytes(bytes.fromhex(r['data'])[3:5],'little')) for r in rows if bytes.fromhex(r['data'])[:3]==b'\xbd\x03\x0b']
    assert mp[-1]['value']==after['world']['player']['stats'][11]
    w=after['world'];p=w['player']
    return dict(status='finite_one_target_cast_and_recovery_accepted',actual_source_commit=report['source_commit'],source_files_verified=len(report['source_sha256']),raw_rows=len(rows),raw_sha256=report['raw_sha256'],receipt=op,server_ends=ends,mp_updates=mp,entry68_interval_ms=entries[-1]['received_ms']-entries[0]['received_ms'],duration_differences=delta,other_full_assets_equal=True,recovery_epoch=after['epoch'],normal_offline_epoch=final['epoch'],final=dict(name=p['name'],map=w['map'],cell=p['cell'],level=p['level'],hp=p['hp'],mp=p['stats'][11],gold=p['gold'],skill_points=w['skill_points'],pocket_slots=len(w['inventory']['pocket']),equipment_slots=len(w['inventory']['equipment']),pets=len(w['pets'])),limits=['One returned target only; no multi-target, random resistance, empty list or PK claim.','Timer deltas are retained; exact SQL expiry instant not checked.','No SQL, original Windows visual, pending-send interruption or random-outcome acceptance.'])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    assert not a.output.exists()
    r=audit(a.input);r['verifier_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:r[k]for k in ('status','source_files_verified','raw_rows','server_ends','normal_offline_epoch')},ensure_ascii=False))
if __name__=='__main__':main()
