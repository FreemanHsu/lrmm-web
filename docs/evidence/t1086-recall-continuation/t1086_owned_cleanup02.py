"""One exact own logout after read-only recovery proof; no gameplay or resync."""
import importlib.util,json,hashlib,datetime as dt,subprocess,urllib.request
from copy import deepcopy
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web')
spec=importlib.util.spec_from_file_location('t1086_cleanup_existing',ROOT/'var/t1086_recall_continuation.py');w=importlib.util.module_from_spec(spec);spec.loader.exec_module(w)
d=w.d
runtime=w.read(w.RUNTIME);lease=w.read(w.LEASE)
report_path=ROOT/w.REPORT.replace('actual01','actual02');previous=w.read(report_path)
assert previous['actual_outcome']=='recall_confirmed' and not previous['ended_offline']
assert [q['path'] for q in previous['requests']]==['/api/login','/api/characters/select','/api/pets/recall','/api/resync']
assert all(q['http_status']==200 for q in previous['requests']) and previous['failure']['message']=='Recovery metadata bound exceeded'
assert w.sha(w.RUNTIME)==lease['runtime_sha256'] and d.source_hashes(w.ALL_EXTRA)==runtime['driver_source_sha256']
assert lease['owner']=='root' and lease['status']=='active' and lease['purpose']==w.PURPOSE
assert dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])
for key in ('gateway','ssh'):
 assert subprocess.check_output(['ps','-p',str(runtime[key+'_pid']),'-o','lstart='],text=True).strip()==runtime[key+'_lstart']
current=json.load(urllib.request.urlopen(d.ORIGIN+'/api/state',timeout=10))
before=next(z['state'] for z in previous['steps'] if z['step']=='recall_result')
assert before['epoch']==765 and current['epoch']==766 and current['retry']==before['retry']+1
assert current['entry_generation']>before['entry_generation'] and set(current['world']['pets'])=={'1:'+str(i) for i in range(6)}
assert current['pending'] is None and not current['world']['combat']['target']
journal=ROOT/'var/standalone-events.ndjson';offset=previous['authentication_journal_offset'];end=journal.stat().st_size
assert 0<=offset<=end and end-offset<=16*1024*1024
with journal.open('rb') as f:f.seek(offset);data=f.read(end-offset)
assert data.endswith(b'\n')
rows=[]
for line in data.splitlines():
 r=json.loads(line)
 if before['last_event_id']<r['id']<=current['last_event_id'] and r['type'] in ('phase','protocol','login_status'):
  assert r['bridge_ms']<=current['bridge_ms']
  rows.append({k:r[k] for k in ('id','type','epoch','bridge_ms','phase','retry','reason','attempt','stage','shape','result','direction','role','opcode','bytes') if k in r})
origin=dict(epoch=765,complete=True,roles=['login','manager','zone'])
proof=w.w.recovery.auth_progress(current,rows,{},start_epoch=766,start_retry=1,origin_close=origin,extra_available=False,expected_map='057',expected_character=w.m.CHARACTER)
assert proof['accepted'] and proof['epoch']==766
out=ROOT/'var/t1086-owned-cleanup02';out.mkdir(exist_ok=False)
(out/'recovery-metadata.json').write_text(json.dumps(rows,indent=2)+'\n')
(out/'recovery-state.json').write_text(json.dumps(current,ensure_ascii=False,indent=2)+'\n')
r=dict(status='cleanup_running',actual_game_server=True,synthetic_events=False,continuation_of=str(report_path.relative_to(ROOT)),
 previous_report_sha256=w.sha(report_path),recovery_proof=proof,metadata_bounds=dict(start=offset,end=end,bytes=end-offset,limit=16*1024*1024),
 cleanup_script_sha256=w.sha(__file__),no_repeated_business=True)
Base=w.build_session(runtime,lease)
class CleanupOnly(Base):
 def prewrite(self,path,body,s,*,dispatch=False):
  assert path=='/api/logout' and body=={} and w.sha(__file__)==r['cleanup_script_sha256']
  return super().prewrite(path,body,s,dispatch=dispatch)
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
 x=CleanupOnly(browser.new_page(viewport={'width':1440,'height':1000}),out,r,extra_sources=w.ALL_EXTRA)
 x.report['requests']=deepcopy(previous['requests']);x.report['resumed_prior_request_count']=4
 x.owned=True;x.adopt(current,proof['epoch']);x.save()
 try:
  x.page.goto(d.ORIGIN+'/',wait_until='domcontentloaded');x.page.wait_for_function('!!window.worldPreview?.live')
  x.page.evaluate('()=>worldPreview.live.attach()')
  x.page.wait_for_function('worldPreview.live.mode==="standalone" && worldPreview.live.ready')
  s=x.state();x.exact(s);assert w.m.binding(s)==w.m.binding(current)
  x.snapshot('before_exact_cleanup',s);x.close();r['status']='normal_close_verified'
 finally:
  x.save();browser.close()
print(json.dumps({k:r.get(k) for k in ('status','ended_offline','normal_close_verified','no_repeated_business')}))
