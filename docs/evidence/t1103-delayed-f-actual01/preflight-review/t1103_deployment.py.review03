"""Read-only refreshed static attestation; preserve original T1091 startup binding."""
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import urllib.request
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('loading',ROOT/'var/t1082_observe_slot2.py')
loading=importlib.util.module_from_spec(spec);spec.loader.exec_module(loading)
PURPOSE='T1103 delayed F4376 static refresh; unchanged T1091 backend; own loopback only'
SOURCE=ROOT/'var/t1091-deployment01.json'
OUT=ROOT/'var/t1103-deployment01.json'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    assert sys.argv[1:]==['--attest'] and not OUT.exists()
    r=json.loads(SOURCE.read_text());old=dict(r['http_sha256'])
    startup=json.loads((ROOT/'var/t1091-startup01.json').read_text())
    assert all(r[k]==startup[k] for k in ('source_commit','source_sha256','manifest_sha256','assets'))
    for p,h in r['source_sha256'].items():
        assert hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest()==h
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    paths=sorted(set(old)|{'pet-stat-item-ui.js','play-shell.css','shop-ui.js','inventory-drag-ui.js','inventory-transfer-ui.js'})
    current={}
    for p in paths:
        disk=sha(ROOT/'web'/p)
        if p in r['assets']:
            assert disk==r['assets'][p]['sha256'] and (ROOT/'web'/p).stat().st_size==r['assets'][p]['bytes']
        else:
            assert hashlib.sha256(subprocess.check_output(['git','show',head+':web/'+p],cwd=ROOT)).hexdigest()==disk
        assert hashlib.sha256(urllib.request.urlopen(loading.d.ORIGIN+'/'+p,timeout=10).read()).hexdigest()==disk
        current[p]=disk
    r.update(purpose=PURPOSE,http_sha256=current,static_source_commit=head,backend_startup_commit=r['source_commit'],
        predecessor_deployment_sha256=sha(SOURCE),startup_record_sha256=sha(ROOT/'var/t1091-startup01.json'),
        static_changes={p:dict(before=old.get(p),after=h) for p,h in current.items() if old.get(p)!=h},
        attestation_script_sha256=sha(__file__))
    s=loading.local(r,expected_purpose=PURPOSE)
    assert s['transport']['last_close']['complete'] is True
    r.update(offline_state=s,attested_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    OUT.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(status='attested',offline_epoch=s['epoch'],backend_files=len(r['source_sha256']),cache_files=len(r['assets']),http_files=len(current),game_POSTs=0)))
if __name__=='__main__':main()
