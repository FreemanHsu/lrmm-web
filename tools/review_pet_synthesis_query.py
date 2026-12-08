"""Offline root review of actual normal-UI synthesis query and recovery."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
import test_pet_synthesis_query_live as d
from entry import map_entry,entity_entry
from gameplay import inventory_entry
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from pet_synthesis import parse_synthesis_service,parse_synthesis_result,synthesis_query_request
from quest_state import parse_quest_snapshot
FOLDER=ROOT/'docs/evidence/t649-pet-synthesis-query-actual01'


def review():
    r=d.read(FOLDER/'report.json');terminal=d.read(ROOT/'docs/evidence/t649-offline-final-state-01.json')
    assert r['status']=='passed' and r['tool']=='T649' and not r['errors']
    assert all(r[k] for k in ('actual_game_server','real_browser','ended_offline','normal_close_verified',
        'protected_assets_verified','query_verified','cancel_zero_POST','same_session_refresh_zero_POST',
        'source_hashes_stable','recovery_verified'))
    assert not any(r[k] for k in ('synthetic_events','root_action_required','selected_sql_save_verified','actual_A0_verified'))
    assert r['source_digest']==d.digest(r['source_sha256'])
    tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=ROOT,text=True).splitlines())
    def frozen(path):
        return hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+path],cwd=ROOT)).hexdigest() if path in tracked else d.sha(ROOT/path)
    for path,value in r['source_sha256'].items():assert frozen(path)==value,path
    for path,value in r['static_sha256'].items():assert frozen('web/'+path)==value,path
    manifest=d.read(FOLDER/'archive-manifest.json')
    for path,value in manifest.items():assert d.sha(FOLDER/path)==value,path
    for shot in r['screenshots']:assert manifest[shot['file']]==shot['sha256']
    states={v['step']:v['state'] for v in r['steps']}
    before,after=r['query']['before'],r['query']['after'];body=r['query']['body'];result=r['query']['result']
    assert before==states['before_query'] and after==states['after_query'] and before['epoch']==after['epoch']==268
    assert body==d.expected_post(d.QUERY,before,268,body)
    assert result==d.query_result(after,body) and result['effective_rate']==0
    reference=d.historical()
    for name,s in states.items():
        if s.get('world') is not None:d.assets(reference,s,cross_entry=True)
    assert [v['path'] for v in r['requests']]==[d.LOGIN,d.SELECT,d.OPEN,d.QUERY,d.CLOSE,d.RESYNC,d.LOGOUT]
    assert r['budget']['counts']=={p:1 for p in d.POSTS} and not r['budget']['poisoned']
    assert [v['path'] for v in r['responses']]==[v['path'] for v in r['requests']]
    assert all(v['status']==200 for v in r['responses'])
    assert r['requests'][3]['body']==body
    service=body['expected_service'];assert service==before['pet_synthesis_service']['service']
    assert states['after_local_cancel']['packet_counts'].get('zone:send:193',0)==0
    assert after['packet_counts']['zone:send:193']==after['packet_counts']['zone:receive:194']==1
    assert states['before_refresh']['pet_synthesis_service']==states['after_refresh']['pet_synthesis_service']
    for name in ('after_service_close','entry_269','after_owned_recovery','before_normal_close'):
        f=states[name]['pet_synthesis_service'];assert f['pending'] is f['service'] is f['result'] is None and not f['uncertain']
    assert states['entry_269']['packet_counts'].get('zone:send:193',0)==0
    rows=[json.loads(v) for v in (FOLDER/'transition-packets.ndjson').read_text().splitlines()]
    models={e:PetLifecycle(e) for e in (268,269)};counts={};seen_service=seen_result=None;npcs={}
    for seq,row in enumerate(rows,1):
        e=row['epoch'];b=bytes.fromhex(row['data']);op=b[0];assert e in models
        assert op in (0x66,0x67,0x68,0x43,0x6a,0x9c,0xc2)
        counts[e,op]=counts.get((e,op),0)+1;w=states['entry_'+str(e)]['world']
        if op==0x66:
            entry=map_entry(b,row['received_ms']);p=entry['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12])
            assert p==w['player'] and entry['map']==w['map']=='057'
        elif op==0x67:models[e].apply(b,e,seq)
        elif op==0x68:assert inventory_entry(b)==w['inventory']
        elif op==0x43:assert parse_quest_snapshot(b)==w['quests']=={'1':2,'2':2}
        elif op==0x6a:
            entity=entity_entry(b)
            if entity.get('kind')==5 and entity.get('resource')==28:npcs[e]=entity
        elif op==0x9c:
            assert e==268 and seen_service is None;seen_service=parse_synthesis_service(b)
            assert all(service[k]==v for k,v in seen_service.items())
        elif op==0xc2:
            assert e==268 and seen_service and seen_result is None;seen_result=parse_synthesis_result(b)
            assert seen_result==r['query']['raw_fields']=={k:result[k] for k in d.RAW_FIELDS}
    for e,model in models.items():
        assert counts[e,0x66]==counts[e,0x68]==counts[e,0x43]==1 and counts[e,0x67]==6
        assert _rows(model.snapshot()['records'])==states['entry_'+str(e)]['world']['pets']
        assert npcs[e]['resource']==28 and npcs[e]['cell']==[119,108]
    assert npcs[268]['id']==service['npc'] and counts[268,0x9c]==counts[268,0xc2]==1
    assert synthesis_query_request(service['npc'],0,1)==bytes.fromhex('c10600015050')
    # Codec + actual send count are evidence of intent; no raw outgoing capture claim.
    matching=[e for e in r['events'] if e.get('type')=='pet_synthesis_service' and e.get('epoch')==268 and e.get('state',{}).get('result')==result]
    assert matching and r['query']['sse']==matching
    assert r['recovery']['no_old_POST_replay'] and r['recovery']['no_old_service_selection_or_result']
    assert r['close_identity']==dict(attempt=269,public=269,zones=1,retry=1)
    d.offline(terminal,270,attempt=269,zones=1,retry=1)
    strip=lambda s:{k:v for k,v in s.items() if k!='bridge_ms'}
    assert strip(terminal)==strip(r['terminal_state'])
    return dict(status='verified_actual_normal_synthesis_query_recovery',source_commit=r['source_commit'],
        report_sha256=d.sha(FOLDER/'report.json'),source_files_verified=len(r['source_sha256']),
        raw_packets=len(rows),raw_sha256=d.sha(FOLDER/'transition-packets.ndjson'),
        actual_C2=seen_result,normal_UI_query=True,cancel_refresh_zero_POST=True,
        full_assets_unchanged=True,recovery_no_old_query=True,normal_close=True,offline_epoch=270,retry=1,
        gold=states['before_normal_close']['world']['player']['gold'],
        screenshots={p:h for p,h in manifest.items() if p.endswith('.png')},
        limits=['Only readonly query; no A0, random synthesis success/failure, fees or new pet outcome.',
            'Actual C2 zero does not distinguish all failed prerequisites.',
            'C1 supported by production API/codec/send counter, not raw outgoing capture.',
            'Recovery is explicit production API resync, not a nonexistent UI button; no SQL.'])


if __name__=='__main__':
    assert sys.argv[1:] in ([],['--write-proof'])
    proof=review()
    if sys.argv[1:]:(ROOT/'docs/evidence/t649-root-verification-01.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
    print(proof['status'])
