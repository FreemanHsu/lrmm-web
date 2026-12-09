"""Execute candidate --execute envelope and real positive_main until output mkdir; offline mocks only."""
import sys,importlib.util,datetime,json,re,hashlib
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
OUT=Path(__file__).parent;ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('t1098_entry',OUT/'t1098_recall_continuation.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
s,sources=c.baseline();s=deepcopy(s);s.update(mode='standalone',phase='offline',epoch=770)
real_read_bytes=Path.read_bytes
# Model root's future copy and patch without writing main repository.
def candidate_read(path):
 if path==ROOT/c.SELF:return real_read_bytes(OUT/'t1098_recall_continuation.py')
 if path==ROOT/'tests/browser/test_pet_target_live.py':return real_read_bytes(OUT/'patched_driver.py')
 if path==ROOT/'tests/unit/test_pet_positive_self_live_driver.py':return real_read_bytes(OUT/'patched_tests.py')
 return real_read_bytes(path)
with patch.object(Path,'read_bytes',candidate_read):
 expected=c.d.source_hashes(c.ALL_EXTRA)
 actual=c.d.source_hashes(c.d.EXTRA+c.d.POSITIVE_EXTRA+c.d.POSITIVE_OTHER_EXTRA+sources)
 assert expected==actual,(set(actual)-set(expected),set(expected)-set(actual))
r=dict(offline_state=s,metadata_max_bytes=c.METADATA_CAP,metadata_sha256='h',continuation_sha256='h',deployment_sha256='h',gateway_pid=123,
       attested_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),driver_source_sha256=expected)
lease=dict(owner='root',status='active',character=c.m.CHARACTER,slot=2,purpose=c.PURPOSE,gateway_pid=123,
 max_logins=1,max_recall=1,max_resync=1,max_cast=0,max_summon=0,max_move=0,max_revive=0,
 script_sha256='h',wrapper_sha256='h',continuation_sha256='h',runtime_sha256='h',metadata_sha256='h',metadata_max_bytes=c.METADATA_CAP,
 expires_at_utc='2999-01-01T00:00:00+00:00',before_offline_epoch=770,before_last_close=s['transport']['last_close'],
 owner_cell=s['world']['player']['cell'],baseline_state_sha256=c.d.positive_digest(c.baseline()[0]))
real_baseline=c.baseline; captured={}
class ReachedOutput(Exception):pass
def mkdir(path,*a,**kw):
 assert path==ROOT/c.OUT and kw=={'exist_ok':False};captured['positive_main_output_validated']=str(path);raise ReachedOutput()
def run_entry():
 args=c.d.positive_arguments();captured['argv']=sys.argv[1:]
 assert args.other_pet and not args.self_pet and not args.revive_first
 return real_positive_main()
real_positive_main=c.d.positive_main
with patch.object(c,'sha',return_value='h'),patch.object(c,'read',side_effect=lambda p:r if p==c.RUNTIME else lease),\
 patch.object(c,'baseline',side_effect=real_baseline),patch.object(c,'build_session',return_value=object),\
 patch.object(c.loading,'local',return_value=deepcopy(s)) as local,patch.object(c.d,'source_hashes',return_value=expected),\
 patch.object(c.d,'positive_main',side_effect=run_entry),patch.object(Path,'mkdir',mkdir),patch.object(sys,'argv',[c.SELF,'--execute']):
 # Baseline proof uses real read+sha; main's injected baseline returns its independently checked value.
 c.baseline.side_effect=None
 # Restore value computed before changing envelope reads.
 c.baseline.return_value=(next(q['state'] for q in json.loads((ROOT/c.REPORT).read_text())['steps'] if q['step']=='failed_current'),sources)
 try:c.main()
 except ReachedOutput:pass
 else:raise AssertionError('Real entry did not reach checked output boundary')
 local.assert_called_once_with(r,expected_purpose=c.DEPLOYMENT_PURPOSE)
 assert c.m.metadata.keywords=={'max_bytes':16*1024*1024}
captured.update(source_count=len(expected),exact_source_maps_equal=True,shared_metadata_max_bytes=16*1024*1024,
 network_calls=0,chrome_launches=0,output_created=False)
print(json.dumps(captured,indent=2))
