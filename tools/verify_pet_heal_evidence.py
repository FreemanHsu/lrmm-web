"""Read-only audit of T716's one real cast; never rewrites its failed report.
Duration differences stay explicit and require their separate original-rule review.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests/browser'))
from live_owned_session import stable_assets
sys.path.pop(0)

def audit(folder):
    r=json.loads((folder/'report.json').read_text());steps={x['step']:x['state'] for x in r['steps']}
    before,cast,after=(steps[k] for k in ('before_cast','cast_result','recovered'))
    assert r['actual_game_server'] is True and r['synthetic_events'] is False
    op=cast['world']['skill_operation'];target=op['target'];slot=target['slot'];mp=op['expected']['mp'];hp=op['expected']['hp']
    posts=[x for x in r['requests'] if x['path']=='/api/skill/heal-pet'];assert len(posts)==1 and posts[0]['http_status']==200
    assert op['request_id']==posts[0]['body']['request_id'] and op['epoch']==before['epoch']==cast['epoch']
    assert target==posts[0]['body']['target'] and op['status']=='confirmed' and op['raw_result']==1 and all(op[k] for k in ('hp_observed','mp_observed','success_observed'))
    assert posts[0]['body']['expected']==dict(skill=6,level=5,mp=mp,hp=hp,max_hp=hp)
    rows=[json.loads(x) for x in (folder/'packets.ndjson').read_text().splitlines()]
    assert hashlib.sha256((folder/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
    packets=[bytes.fromhex(x['data']) for x in rows if x['epoch']==before['epoch'] and x['received_ms']>=op['started_ms']]
    expected_hp=bytes([0xbd,slot,10])+struct.pack('<H',hp)
    expected_mp=b'\xbd\x03\x0b'+struct.pack('<H',mp-70)
    expected99=struct.pack('<BHBHH',0x99,(3<<13)|(slot<<10)|before['world']['player']['entity_id'],1,6,0)
    assert all(p in packets for p in (expected_hp,expected_mp,expected99))
    writes=lambda s:{k:v for k,v in s['packet_counts'].items() if k.startswith('zone:send:') and k!='zone:send:None' and v}
    expected=writes(before);expected['zone:send:152']=expected.get('zone:send:152',0)+1
    assert writes(cast)==expected and writes(after)=={'zone:send:100':1,'zone:send:105':1}
    assert after['epoch']>before['epoch'] and after['world']['skill_operation']==dict(op,prior_session=True)
    assert r['cancel_zero_POST'] and r['ended_offline'] and r['normal_close_verified']
    assert r['terminal_state']['phase']=='offline' and r['terminal_state']['transport']['zone_connections']==0 and r['terminal_state']['transport']['last_close']['complete']
    assets0,assets1=(stable_assets(s['world']) for s in (before,after));diffs=[]
    for name in ('pocket','equipment'):
        assert set(assets0['inventory'][name])==set(assets1['inventory'][name])
        for key,p in assets0['inventory'][name].items():
            q=assets1['inventory'][name][key]
            if p['duration']!=q['duration']:
                diffs.append(dict(storage=name,slot=int(key),item=p['item'],before=p['duration'],after=q['duration']))
                q['duration']=p['duration']
    assert assets0==assets1,'Non-duration protected asset mismatch'
    for k in ('synthesis_techniques','synthesis_techniques_complete'):
        assert before['world'][k]==after['world'][k]
    assert before['world']['initial_sections']['0x44']==after['world']['initial_sections']['0x44']
    return dict(status='observed_success_with_explicit_duration_differences',original_report_status=r['status'],
        original_failure=r.get('failure'),source_commit=r['source_commit'],source_hashes_still_match={k:hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v for k,v in r['source_sha256'].items()},
        report_sha256=hashlib.sha256((folder/'report.json').read_bytes()).hexdigest(),raw_sha256=r['raw_sha256'],
        entry=before['epoch'],recovered=after['epoch'],offline=r['terminal_state']['epoch'],target=target,
        actual_packets=dict(pet_hp=expected_hp.hex(),owner_mp=expected_mp.hex(),success99=expected99.hex()),
        mp=dict(before=mp,consumed=mp-70,recovered=after['world']['player']['stats'][11]),
        one_cast=True,cancel_zero_POST=True,recovery_no_replay=True,normal_close=True,
        all_non_duration_assets_equal=True,full44_equal=True,duration_differences=diffs,
        limits=['Failed original report remains unchanged.','Duration semantics require T718 review.','No SQL/exact HP-MP persistence, rejection, partial cut, damaged target, Windows or all-skill claim.'])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder');p.add_argument('--output',required=True);a=p.parse_args()
    result=audit((ROOT/a.folder).resolve());out=(ROOT/a.output).resolve()
    assert out.is_relative_to(ROOT/'docs/evidence') or out.is_relative_to(ROOT/'var')
    assert not out.exists();out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('status','entry','recovered','offline','one_cast','recovery_no_replay')},ensure_ascii=False))
if __name__=='__main__':main()
