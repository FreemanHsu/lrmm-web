"""Root-owned single fixed877 SELECT; no game action or retry."""
from pathlib import Path
from types import SimpleNamespace
import datetime, hashlib, importlib.util, json, subprocess, sys
ROOT=Path('/Users/jun/Repos/lrmm-web')
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'tools'))
import check_enchant_result_save as check
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,value):
    assert not p.exists()
    p.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
    prefix=ROOT/'var/t1215-selected-save01'
    result=Path(str(prefix)+'.json');active=Path(str(prefix)+'-lease-active.json');released=Path(str(prefix)+'-lease.json')
    assert not any(p.exists() for p in (result,active,released))
    assert digest(ROOT/'tools/check_enchant_result_save.py')=='b4715cc0a24383cda04216ba1e4ec59fd89899568f37e4148ceea4f66068fe4b'
    src=ROOT/'var/t1201-prepared01/report.json'
    expected,report,files=check.evasion_expectation(src)
    spec=importlib.util.spec_from_file_location('t1215_attest',ROOT/'var/t1201_root_runner01.py')
    observer=importlib.util.module_from_spec(spec);spec.loader.exec_module(observer)
    deploy=observer.read(observer.DEPLOY);before=observer.attest(deploy)
    assert before['epoch']==811 and before['transport']['last_close']==dict(epoch=810,complete=True,roles=['login','manager','zone'])
    lease=dict(owner='root',status='active',purpose='T1215 one fixed19 four-row read-only selected877 save',character='arlen1707',slot=0,
        game_actions=False,maximum_console_sessions=1,retries=0,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        tool_sha256=digest(ROOT/'tools/check_enchant_result_save.py'),wrapper_sha256=digest(__file__),query_sha256=hashlib.sha256(check.EVASION_QUERY.encode()).hexdigest(),
        expected=expected,evidence_sha256=files,before=before,gateway_pid=deploy['gateway_pid'],ssh_pid=deploy['ssh_pid'],issued_at_utc=now(),
        expected_end='console logged out, source/evidence stable and same offline811; no business replay')
    write(active,lease)
    code=check.evasion_main(SimpleNamespace(setup_doc=Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc')),src,result)
    after=observer.attest(deploy);write(Path(str(prefix)+'-offline-after.json'),after)
    observed=json.loads(result.read_text())
    same=all(before[k]==after[k] for k in ('epoch','phase','ready','connected','world','pending','latest','transport'))
    assert observed['console_logged_out'] is True and same
    lease.update(status='released',console_logged_out=True,offline_unchanged=True,result_sha256=digest(result),ended_utc=now())
    write(released,lease)
    assert code==0 and observed['complete'] is True
    print(json.dumps(dict(status='root_selected877_save_verified',rows=len(observed['rows']),offline_epoch=after['epoch'],lease='released')))
if __name__=='__main__':main()
