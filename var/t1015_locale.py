"""Reuse original T356 fixed guest, with current offline663 root pre/post checks."""
import sys,json,hashlib,datetime,urllib.request
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path.insert(0,str(ROOT/'tools'))
import check_summon_locale as prior
from check_inventory_save import load_credentials

def offline():
 s=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state'));assert s['phase']=='offline'and s['epoch']==663 and not s['connected']and s['world']is None and s['pending']is None and s['transport']['zone_connections']==0
 return dict(phase='offline',epoch=663,zone_connections=0)
def hashes():return dict(prior.source_fingerprints(),**{'var/t1015_locale.py':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
if __name__=='__main__':
 assert sys.argv[1:]==['--execute'];out=ROOT/'var/t1015-locale01.json';assert not out.exists();r=dict(read_only=True,game_actions=False,database_access=False,process_memory_read=False,guest_files_written=False,loaded_global_verified=False,gateway_pid_attested=4338,loaded_source_commit='7f57b142',source_sha256=hashes(),guest_script_sha256=hashlib.sha256(prior.build_guest().encode('ascii')).hexdigest(),observed_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),before=offline(),complete=False,limits=['Only current disk explicit LOCALE_MODE, not loaded global or summon success','Original fixed guest PIDs4894/4895 validate image SHA before cwd, no discovery or shared process changes'])
 credentials={}
 try:
  credentials=load_credentials(Path('/Users/jun/Documents/lrmm/猎人MM/资料/猎人mm单机版架设教程2017.7.doc'))
  with prior.prior.total_deadline():r['observation']=prior.run_console(credentials)
  result=r['observation'];r['complete']=all(result.get(k)is True for k in('console_logged_in','console_logged_out','read_dispatched'))and'observations'in result
 except Exception as e:r['error_type']=type(e).__name__
 finally:credentials.clear();r['after']=offline();r['source_hashes_stable']=r['source_sha256']==hashes()
 r['complete']=r['complete']and r['source_hashes_stable']and r['before']==r['after'];out.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:r.get(k)for k in('complete','source_hashes_stable','error_type')}));raise SystemExit(not r['complete'])
