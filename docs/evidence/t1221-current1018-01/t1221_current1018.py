"""One fixed1018 configuration SELECT, with owned offline/process continuity."""
from pathlib import Path
from types import SimpleNamespace
import ast, datetime, hashlib, importlib.util, json, subprocess, sys, urllib.request
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'tools'))
from owned_console_query import run_fixed_query
from check_enchant_result_save import load_credentials
DESIGN='docs/evidence/t1216-current1018-design/'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,v):
    assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def main():
    out=ROOT/'var/t1221-current1018-01.json';active=ROOT/'var/t1221-current1018-01-lease-active.json'
    released=ROOT/'var/t1221-current1018-01-lease.json'
    assert not any(p.exists() for p in (out,active,released))
    assert sha(ROOT/(DESIGN+'matcher_design.py'))=='b7c523c0ab74ee4295b91c745fdfa80135d3f8bed9c14bd2d154c9cfa56db06d'
    spec=importlib.util.spec_from_file_location('fixed1018',ROOT/(DESIGN+'matcher_design.py'))
    fixed=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixed)
    assert hashlib.sha256(fixed.QUERY.encode()).hexdigest()=='ebb762aa7243441f64b6899a5feb731fa318844755b2ce4751cc5c66cdf635fb'
    design=read(ROOT/(DESIGN+'query-design.json'))
    assert sha(ROOT/(DESIGN+'query-design.json'))=='8cd1c96b4ac64fadc43231a9fd26c4dd7731ea609cd4154770ef1d84dc254720'
    assert design['query']==fixed.QUERY and design['fields']==list(fixed.FIELDS) and design['expected_rows']==[list(fixed.EXPECTED_ROW)]
    assert sha(ROOT/'docs/evidence/t1213-synergy-source/source-evidence.json')=='b09ce0a9f8ca235f7ffb6a3005fe2d92a1d37f2b7decdcef8ea1890997e0125d'
    deploy=read(ROOT/'var/t1199-deployment01.json')
    assert deploy['purpose']=='T1199 load reviewed refined evasion877 profile; own loopback only'
    # Disk development is distinct from the still-owned old loaded process.
    # Recheck original committed bytes against deployment; allow exactly these
    # explicit uncommitted files to differ on disk, and freeze their current SHA.
    disk={p:sha(ROOT/p) for p in deploy['source_sha256']}
    changed={p for p,h in disk.items() if h!=deploy['source_sha256'][p]}
    assert changed=={'gateway/standalone.py','gateway/inventory_history.py'}
    for p in changed:
        old=subprocess.check_output(['git','show','eb73db8c:'+p],cwd=ROOT)
        assert hashlib.sha256(old).hexdigest()==deploy['source_sha256'][p]
    # Reuse only the established read-only process/asset/HTTP/offline checker.
    tree=ast.parse((ROOT/'var/t1082_observe_slot2.py').read_text())
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='local')
    ns=dict(ROOT=ROOT,sha=sha,subprocess=subprocess,hashlib=hashlib,urllib=__import__('urllib'),json=json,d=SimpleNamespace(ORIGIN='http://127.0.0.1:18800'))
    exec(compile(ast.Module(body=[node],type_ignores=[]),'read-only-local-attestation','exec'),ns)
    disk_deploy=dict(deploy,source_sha256=disk)
    def attest():
        s=ns['local'](disk_deploy,expected_purpose=deploy['purpose'])
        for key,fragment in [('gateway','gateway/standalone.py'),('ssh','ssh -fNT -M -S /tmp/lrmm-web-ssh.')]:
            assert fragment in subprocess.check_output(['ps','-p',str(deploy[key+'_pid']),'-o','command='],text=True)
        assert s['epoch']==811 and s['transport']['last_close']==dict(epoch=810,complete=True,roles=['login','manager','zone'])
        return s
    before=attest()
    names=[str(Path(__file__).relative_to(ROOT)), 'var/t1082_observe_slot2.py','var/t1199-deployment01.json','tools/owned_console_query.py','tools/check_enchant_result_save.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py','gateway/synergy_upgrade_session.py','docs/evidence/t1213-synergy-source/source-evidence.json']
    names += [str(p.relative_to(ROOT)) for p in (ROOT/DESIGN).iterdir() if p.is_file()]
    hashes={p:sha(ROOT/p) for p in names}
    lease=dict(owner='root',status='active',purpose='T1221 one fixed1018 configuration SELECT',game_actions=False,maximum_console_sessions=1,retries=0,
      before=before,gateway_pid=deploy['gateway_pid'],ssh_pid=deploy['ssh_pid'],source_sha256=hashes,disk_source_sha256=disk,
      loaded_source_sha256=deploy['source_sha256'],development_changed_files=sorted(changed),issued_at_utc=now(),expected_end='console normal logout and same owned offline811')
    put(active,lease)
    result=dict(read_only=True,actual_game_server=False,profile_id='ordinary-synergy-upgrade-1018-v1',material_item=1018,
      source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256_start=hashes,
      query=fixed.QUERY,query_sha256=hashlib.sha256(fixed.QUERY.encode()).hexdigest(),fields=fixed.FIELDS,expected_original=[list(fixed.EXPECTED_ROW)],
      complete=False,configuration_matched=False,console_logged_out=False,observed_start_utc=now(),lease_sha256=sha(active),
      limits=['Only current1018 configuration; no game, random result, assets or save acceptance.','9004 uses existing T387 verified provider, not newly queried.','Old gateway process continuity; modified disk files are not claimed loaded.'])
    after=None
    try:
        reply=run_fixed_query(load_credentials(Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc')),fixed.QUERY,allowed_queries=(fixed.QUERY,))
        result.update(rows=reply.get('tabular_rows'),console_logged_out=reply.get('console_logged_out'),configuration_matched=fixed.matches(reply.get('tabular_rows')))
    except Exception as error:result['error_type']=type(error).__name__
    finally:
        try:after=attest()
        except Exception as error:result['offline_error_type']=type(error).__name__
    result.update(source_sha256_end={p:sha(ROOT/p) for p in names},observed_end_utc=now())
    result['source_hashes_stable']=result['source_sha256_start']==result['source_sha256_end']
    result['offline_unchanged']=after is not None and all(before[k]==after[k] for k in ('mode','epoch','phase','world','pending','latest','ready','connected','transport'))
    result['complete']=result['configuration_matched'] and result['console_logged_out'] is True and result['source_hashes_stable'] and result['offline_unchanged']
    put(out,result)
    if after is not None:put(ROOT/'var/t1221-current1018-01-offline-after.json',after)
    if result['console_logged_out'] is True and result['offline_unchanged']:
        lease.update(status='released',console_logged_out=True,offline_unchanged=True,result_sha256=sha(out),ended_utc=now());put(released,lease)
    print(json.dumps({k:result[k] for k in ('complete','configuration_matched','console_logged_out','source_hashes_stable','offline_unchanged')}))
    return 0 if result['complete'] else 1
if __name__=='__main__':raise SystemExit(main())
