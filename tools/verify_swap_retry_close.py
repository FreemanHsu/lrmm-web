"""T312 read-only supplement: a nonzero cumulative retry does not undo closure."""
import hashlib,json,runpy,sys,urllib.request
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]

def main():
    assert sys.argv[1:]==['--observe-only']
    out=ROOT/'var/t312-close-observation-01.json';assert not out.exists()
    previous=ROOT/'var/t312-close-retry-lobby-01.json';raw=previous.read_bytes();r=json.loads(raw)
    assert r['status']=='failed' and r['post_dispatched'] is True and r['identity']=={'epoch':24,'selection_id':7}
    p=runpy.run_path(str(ROOT/'tests/browser/test_pet_pocket_swap_reentry_live.py'))
    def validate(s):
        assert s['mode']=='standalone' and s['phase']=='offline' and s['epoch']==25 and s['retry']==3
        assert s['connected'] is False and s['ready'] is False and s['world'] is None and s['character_selection'] is None
        assert s['transport']['last_close']==dict(epoch=24,complete=True,roles=['login','manager'])
        assert s['transport']['zone_connections']==0
    validate(r['after'])
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),p['helper'].NoRedirect())
    url=p['ORIGIN']+'/api/state'
    with opener.open(url,timeout=5) as response:
        assert response.status==200 and response.geturl()==url
        data=response.read(4*1024*1024+1);assert len(data)<=4*1024*1024
    s=json.loads(data,object_pairs_hook=p['creation'].unique_pairs);validate(s)
    journal=p['creation'].read_regular(p['observe'].JOURNAL,1024*1024)
    op=p['base'].journal_operation(json.loads(journal,object_pairs_hook=p['creation'].unique_pairs),25)
    assert p['digest'](op)==p['OPERATION_SHA']==r['journal_before']['operation_sha256']
    result=dict(tool='T312 read-only closure supplement',observed_utc=datetime.now(timezone.utc).isoformat(),
        status='owned_lobby_closed',post_count=0,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        original_close_report_sha256=hashlib.sha256(raw).hexdigest(),state=s,
        journal_after_sha256=hashlib.sha256(journal).hexdigest(),original_operation_sha256=p['digest'](op),
        limitation='Original failed report retained; actual cancel succeeded, retry counter persisted. No game entry or asset/save observation.')
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('status','observed_utc','post_count','original_close_report_sha256')}))

if __name__=='__main__':main()
