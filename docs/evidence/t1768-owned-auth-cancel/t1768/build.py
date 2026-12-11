from pathlib import Path
import hashlib,json
R=Path.cwd();D=R/'docs/evidence/t1767-fresh-visibility-boundary';mapping=json.loads((D/'SOURCE-MAPPING.json').read_text())
original=dict(report='var/t1767-growth01/report.json',raw='var/t1767-growth01/packets.ndjson',archive='var/t1767-growth01/execution-sources.tar.gz',audit='var/t1767/root-audit.json',proof='var/t1767/later-entry-proof.json',lease='var/t1767-lease01.json')
files={k:str((D/next(n for n,v in mapping.items()if v['source']==p)).relative_to(R))for k,p in original.items()};(R/'var/t1768/zero-reference.json').write_text(json.dumps(dict(files=files,pins={p:hashlib.sha256((R/p).read_bytes()).hexdigest()for p in files.values()}),indent=2)+'\n')
# Keep the accepted972 asset reference: actual974 was independently verified
# equal with zero business; never pretend the failed first974 candidate passed.
(R/'var/t1768/reference.json').write_bytes((R/'var/t1767/reference.json').read_bytes())
s=(R/'var/t1767/reentry_assets.py').read_text().replace('t1767','t1768')
s+='''\nimport importlib.util
from test_storage_expansion_recovery import utc_seconds
from live_owned_session import require
_zspec=importlib.util.spec_from_file_location('_t1768_zero_business',Path(__file__).parent/'zero_business.py')
zero=importlib.util.module_from_spec(_zspec);_zspec.loader.exec_module(zero)
PINS={**PINS,**zero.PINS};EXTRA=(*EXTRA,*zero.EXTRA);OPAQUE_EVIDENCE=(*OPAQUE_EVIDENCE,*zero.OPAQUE_EVIDENCE)
def load_reference():
 ref=REFERENCE.load_reference();continued=zero.verify(REFERENCE)
 ref['zero_business_continuation']=continued
 return ref
def compare_fresh(fresh,rows,*,current_start,current_fresh):
 continued=zero.verify(REFERENCE)
 require(fresh['epoch']>continued['offline_epoch']and utc_seconds(current_start['utc'])>=utc_seconds(continued['clock_end']['utc']),'Fresh after latest actual974 normal close, no implicit adoption')
 proof=REFERENCE.compare_fresh(fresh,rows,current_start=current_start,current_fresh=current_fresh)
 proof['zero_business_continuation_epoch']=continued['epoch'];return proof
'''
(R/'var/t1768/reentry_assets.py').write_text(s)
s=(R/'var/t1767/growth_root.py').read_text().replace('t1767','t1768').replace('T1767','T1768')
s=s.replace(next(l for l in s.splitlines()if l.startswith('ROOT_REVIEWED=')),'ROOT_REVIEWED=False # Pending zero-business974 continuation and bounded aligned entry review.')
a=s.index('def predecessor_offline(s):');b=s.index('\ndef attest(',a)
s=s[:a]+'''def predecessor_offline(s):
 prior_reference();continued=reference.zero.verify(reference.REFERENCE);terminal=continued['terminal']
 require(all(reference.equal(s[k],terminal[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Exact latest offline975/closed974 after proved zero-business continuation')
 return s
''' +s[b:]
a=s.index('def run_growth(x,raw):')
s=s[:a]+'''def aligned_fresh(x,state):
 # T1593 bounded read-only readiness pattern, extended only to the observed
 # visibility generation publication boundary. Never rewrite raw or state.
 if not complete(state):return False
 x.page.wait_for_timeout(25)
 try:reference.entry(state,x.rows())
 except AssertionError as error:
  if str(error)not in('Actual lifecycle prefix differs from frozen current pets; no write','Exact current visibility generation'):raise
  attempts=x.report.setdefault('fresh_read_boundaries',[]);attempts.append(dict(state=deepcopy(state),reason=str(error)));x.save()
  require(len(attempts)<20,'Fresh projection never aligned within bounded read-only wait')
  return False
 return True

''' +s[a:]
s=s.replace("x.snapshot('fresh_entry',x.wait(complete,timeout=20))","x.snapshot('fresh_entry',x.wait(lambda state:aligned_fresh(x,state),timeout=20))")
(R/'var/t1768/growth_root.py').write_text(s)
s=(R/'var/t1767/inspect_closure.py').read_text().replace('t1767','t1768');(R/'var/t1768/inspect_closure.py').write_text(s)
