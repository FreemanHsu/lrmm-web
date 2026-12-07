"""T312 root-only one cancel of the retry chain from fixed failed T308-01.

Never logs in/selects a character or retries a write. Token stays in memory.
The fixed root exclusive-ownership attestation is required at execution.
"""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import urllib.request
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
FAILURE = ROOT/'var/t308/pet-pocket-swap-reentry-01/report.json'
FAILURE_SHA = '2fcbacb9a8501b2fa2188c22fa07de279fcff067c03330594b3dfaa110df8776'
OUT = ROOT/'var/t312-close-retry-lobby-01.json'


def validate(s, old_hash, p):
    assert s['mode']=='standalone' and s['phase']=='selecting' and s['connected'] is True
    assert s['ready'] is False and s['world'] is None and s['latest']==[]
    assert type(s['retry']) is int and 1 <= s['retry'] <= 5
    assert type(s['epoch']) is int and s['epoch']==21+s['retry']
    tr=s['transport'];assert tr['zone_connections']==0 and tr['manager_login_result'] in (1,2)
    assert tr['last_close']==dict(epoch=s['epoch']-1,complete=True,roles=['login','manager'])
    lobby=s['character_selection'];assert lobby['epoch']==s['epoch'] and lobby['status']=='waiting'
    assert type(lobby['selection_id']) is int and lobby['selection_id']>0
    rows=lobby['characters'];assert len(rows)==2 and p['digest'](rows[0])==old_hash
    assert [{k:r[k] for k in ('slot','name','type','level')} for r in rows]==[p['creation'].TARGET,p['creation'].NEW]
    assert not any(k.startswith('zone:') or k in ('manager:send:5','manager:send:6') for k in s['packet_counts'])
    return dict(epoch=s['epoch'],selection_id=lobby['selection_id'])


def main():
    assert sys.argv[1:]==['--exclusive-root-lease','--cancel-owned-retry-lobby']
    assert not OUT.exists()
    raw=FAILURE.read_bytes();assert hashlib.sha256(raw).hexdigest()==FAILURE_SHA
    failed=json.loads(raw);assert failed['status']=='failed' and failed['failed_stage']=='login'
    assert [r['path'] for r in failed['requests'] if r['method']=='POST']==['/api/login']
    p=runpy.run_path(str(ROOT/'tests/browser/test_pet_pocket_swap_reentry_live.py'))
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),p['helper'].NoRedirect())
    origin=p['ORIGIN'];report=dict(tool='T312',status='running',root_exclusive_lease=True,
        failure_sha256=FAILURE_SHA,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        started_utc=datetime.now(timezone.utc).isoformat(),post_dispatched=False)
    def get(path):
        with opener.open(origin+path,timeout=5) as response:
            assert response.status==200 and response.geturl()==origin+path
            data=response.read(4*1024*1024+1);assert len(data)<=4*1024*1024
        return json.loads(data,object_pairs_hook=p['creation'].unique_pairs)
    def journal(epoch):
        data=p['creation'].read_regular(p['observe'].JOURNAL,1024*1024)
        op=p['base'].journal_operation(json.loads(data,object_pairs_hook=p['creation'].unique_pairs),epoch)
        assert p['digest'](op)==p['OPERATION_SHA']
        return dict(journal_sha256=hashlib.sha256(data).hexdigest(),operation_sha256=p['digest'](op))
    try:
        before=get('/api/state');identity=validate(before,failed['protected_full_public_row_sha256'],p)
        report.update(before=before,identity=identity,journal_before=journal(before['epoch']))
        token=get('/api/config')['token'];assert type(token) is str and token
        latest=get('/api/state');assert validate(latest,failed['protected_full_public_row_sha256'],p)==identity
        assert latest['retry']==before['retry'] and latest['character_selection']==before['character_selection']
        report['before_dispatch']=latest;report['post_dispatched']=True
        OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        request=urllib.request.Request(origin+'/api/characters/cancel',data=json.dumps(identity).encode(),
            headers={'Content-Type':'application/json','X-Bridge-Token':token},method='POST')
        with opener.open(request,timeout=15) as response:
            assert response.status==200 and response.geturl()==origin+'/api/characters/cancel';response.read(4096)
        after=get('/api/state');report['after']=after
        close=p['reward'].validate_closed(after,identity['epoch'],identity['epoch'],0)
        report.update(status='closed',close=close,journal_after=journal(after['epoch']))
    except BaseException as error:
        report.update(status='failed',error_type=type(error).__name__)
        raise
    finally:
        report['finished_utc']=datetime.now(timezone.utc).isoformat()
        OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('status','identity','close','post_dispatched')}))

if __name__=='__main__':main()
