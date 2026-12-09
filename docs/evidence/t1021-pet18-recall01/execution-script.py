"""Root one-time current278 recall, reusing existing session/asset/lifecycle code."""
import argparse,datetime,hashlib,json,subprocess,sys,urllib.request
from pathlib import Path
from copy import deepcopy
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
import test_pet_target_live as d
from urllib.parse import urlsplit

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def get(name):return urllib.request.urlopen(d.ORIGIN+'/'+name,timeout=10).read()

class RecallSession(d.PositiveOwnedSession):
 def exact_owned(self,s,context,*,online=True):
  d.require(s['mode']=='standalone'and s['epoch']==context['epoch']and s['retry']==context['retry']and
   s['transport']['last_close']==context['last_close']and not s['transport']['handoffs'],'Owned epoch/retry/predecessor changed')
  if online:d.require(d.ready(s)and s['connected']and s['world']['player']['name']==d.CHARACTER and s['world']['player']['type']==0 and s['transport']['zone_connections']==1,'Exact owned online character required')
 def guard(self,route):
  if route.request.method=='POST':
   path=urlsplit(route.request.url).path
   try:
    d.require(path in ('/api/login','/api/characters/select','/api/pets/recall','/api/resync','/api/logout')and not any(x['path']==path for x in self.report['requests']),'Recall-only path or duplicate rejected')
    state=self.state()
    if path=='/api/login':
     d.require(all(state[k]==self.root_offline[k]for k in ('mode','epoch','retry','phase','connected','ready','world','pending'))and state['transport']==self.root_offline['transport'],'Actual login no longer matches fresh offline')
     self.owned_context=dict(epoch=state['epoch']+1,retry=state['retry'],last_close=deepcopy(state['transport']['last_close']))
    elif path=='/api/characters/select':
     self.exact_owned(state,self.owned_context,online=False)
     d.require(state['phase']=='selecting'and state['connected']and state['world']is None and state['transport']['zone_connections']==0 and state['transport']['manager_login_result']==1,'Exact first authentication required; no automatic extra attempt accepted')
    elif path=='/api/logout':
     self.exact_owned(state,self.owned_context)
     self.closing_context=dict(epoch=state['epoch'],retry=state['retry'])
    else:
     self.exact_owned(state,self.owned_context)
     if path=='/api/resync':self.recovery_context=dict(epoch=state['epoch']+1,retry=state['retry']+1,last_close=dict(epoch=state['epoch'],complete=True,roles=['login','manager','zone']))
   except Exception as e:
    self.armed=None;self.report['errors'].append({'type':'RecallOwnershipRejected','reason':str(e)if isinstance(e,AssertionError)else type(e).__name__});self.save();route.abort();return
  return super().guard(route)
 def accept_recovery(self,s):
  self.exact_owned(s,self.recovery_context);self.owned_context=deepcopy(self.recovery_context)
 def close(self):
  if not self.owned:return
  self.report['exact_close_verified']=False
  super().close();s=self.report['terminal_state'];c=self.closing_context
  self.report['normal_close_verified']=False;self.save()
  d.require(s['epoch']==c['epoch']+1 and s['retry']==c['retry']and s['world']is None and s['pending']is None and not s['ready']and
   s['transport']['last_close']==dict(epoch=c['epoch'],complete=True,roles=['login','manager','zone'])and not s['transport']['handoffs'],'Exact final owned close mismatch')
  self.report.update(exact_close_verified=True,normal_close_verified=True);self.save()

def main():
 p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');a=p.parse_args();d.require(a.execute,'Explicit root execution only')
 src=R/'var/t1021-pet18-actual01/report.json';reviewpath=src.parent/'root-review.json';prior=json.loads(src.read_text());proof=json.loads(reviewpath.read_text())
 d.require(sha(src)=='d75868296df00dc3ecdff0664186f95897d671fff3b450e9502116e1219fe9d5'and sha(reviewpath)=='34c69c2b9a5b25bd81c50741a19da65f6810d94df33e88ff3d3187070e491740'and proof['status']=='verified_first_real_pet18_result0_after_revive_and_summon'and proof['source_commit']==prior['source_commit']and sha(src)==proof['report_sha256']and proof['full_other_assets_verified']and proof['normal_close_verified']and proof['cast']['raw_result']==0,'Root-reviewed resolved prior result required')
 selected=[x['state']for x in prior['steps']if x['step']=='failed_current'];d.require(len(selected)==1,'Unique selected baseline required');reference=selected[0];d.positive_scope(reference,active=True)
 runtime=json.loads((R/'var/t1026-loaded-runtime.json').read_text())
 for name,h in runtime['source_sha256'].items():d.require(sha(R/name)==h,'Backend changed')
 for name,m in runtime['assets'].items():d.require(sha(R/'web'/name)==m['sha256']and (R/'web'/name).stat().st_size==m['bytes'],'Cache changed')
 for name,h in runtime['http_sha256'].items():d.require(hashlib.sha256(get(name)).hexdigest()==h,'HTTP changed')
 fresh=json.loads(get('api/state'));d.require(fresh['phase']=='offline'and fresh['epoch']==700 and fresh['world']is None and fresh['pending']is None and fresh['transport']['zone_connections']==0,'Fresh offline700 required')
 d.require(json.loads((R/'var/t1021-root-lease01.json').read_text())['status']=='released','Prior lease active')
 out=R/'var/t1021-pet18-recall01';out.mkdir(exist_ok=False);head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();now=datetime.datetime.now(datetime.timezone.utc).isoformat()
 lease=dict(owner='root',status='active',character=d.CHARACTER,slot=2,purpose='Only current278 recall and read-only refresh/recovery; no revive/summon/skill/movement/combat',source_commit=head,gateway_pid=70750,ssh_pid=70749,session=61457,before_offline_epoch=700,before_owned_close=fresh['transport']['last_close'],started_at_utc=now,before=dict(owner_level=20,owner_xp='67300',gold=8004676,active0=dict(resource=278,level=35,variant=0,vitals=[610,65,610,65]),revive_scroll_count=7),expected_end='At most1recall/1resync/normal logout, max480business+120cleanup; zero18/revival/summon')
 leasepath=R/'var/t1021-recall-lease01.json';write(leasepath,lease);write(R/'var/t1021-recall-lease01-active.json',lease);write(out/'offline-before.json',fresh)
 runtime.update(source_commit=head,attested_commit=head,epoch=700,attested_at_utc=now);write(out/'runtime.json',runtime)
 report=dict(status='running',mode='root_current278_recall_only',actual_game_server=True,synthetic_events=False,source_commit=head,baseline_report_sha256=sha(src),baseline_root_review_sha256=sha(reviewpath),ended_offline=False,save_claim=False,limits='One recall/resync/logout only; no skill, revive, summon, movement or combat')
 raw=R/'var/transition-packets.ndjson';offset=raw.stat().st_size
 from playwright.sync_api import sync_playwright
 with sync_playwright()as pw:
  browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
  x=RecallSession(browser.new_page(viewport={'width':1440,'height':1100}),out,report,extra_sources=d.EXTRA+d.POSITIVE_EXTRA+(str(Path(__file__).relative_to(R)),str(src.relative_to(R)),str(reviewpath.relative_to(R)),str(leasepath.relative_to(R))))
  x.root_offline=deepcopy(fresh)
  try:
   x.page.goto(d.ORIGIN+'/',wait_until='domcontentloaded');x.page.wait_for_function('() => !!window.worldPreview?.live?.get && !!window.petUI && !!window.petPositiveUI',timeout=15000)
   x.select_owned_character(2,d.CHARACTER);s=x.wait(d.ready);x.snapshot('fresh_active',s);d.positive_scope(s,active=True);x.exact_owned(s,x.owned_context);d.require(d.writes(s)=={'zone:send:100':1,'zone:send:105':1},'Fresh entry contains business write')
   d.positive_compare(x,reference,s,'fresh_active',before_key='0:0',after_key='0:0');baseline=deepcopy(s)
   report['prior_receipt']=deepcopy(s.get('pet_positive_operation'));op=report['prior_receipt'];d.require(op is None or op.get('prior_session')is True,'Old18 is not historical')
   count=len(report['requests']);counts=d.writes(s);epoch=s['epoch'];x.page.reload(wait_until='domcontentloaded');x.page.wait_for_function('() => !!window.worldPreview?.live?.get && !!window.petUI && !!window.petPositiveUI',timeout=15000);s=x.wait(d.ready)
   d.require(len(report['requests'])==count and s['epoch']==epoch and d.writes(s)==counts and s.get('pet_positive_operation')==op,'Read-only refresh changed context/receipt or wrote');d.positive_compare(x,baseline,s,'hard_refreshed',before_key='0:0',after_key='0:0');report['hard_refresh_zero_POST']=True;x.snapshot('hard_refreshed',s)
   x.panel('pets');x.page.locator('#pet-recall-source').select_option('0');before=x.snapshot('before_recall');pet=d.positive_scope(before,active=True);d.positive_compare(x,baseline,before,'before_recall',before_key='0:0',after_key='0:0')
   d.require(next(i for i in range(20)if '1:'+str(i)not in before['world']['pets'])==5,'First empty pocket is not5')
   body=dict(epoch=before['epoch'],active_slot=0,expected_source=pet);life=d.preparation_lifecycle(before,d.read_rows(raw,offset));recall_offset=raw.stat().st_size
   d.positive_once(x,'/api/pets/recall',body,'#pet-recall-confirm');rid=report['requests'][-1]['body']['request_id'];s=x.wait(lambda v:d.pet_terminal(v,rid),timeout=15);x.snapshot('recall_result',s)
   report['recall_proof']=d.positive_lifecycle(before,s,body,rid,life,d.read_rows(raw,recall_offset),summon=False);d.positive_scope(s);d.positive_compare(x,baseline,s,'recalled',before_key='0:0',after_key='1:5')
   s=d.positive_resync(x,s,'recovered');x.accept_recovery(s);d.positive_scope(s);d.positive_compare(x,baseline,s,'recovered',before_key='0:0',after_key='1:5');x.snapshot('final_assets',s)
   d.require(d.source_hashes(x.extra_sources)==x.source and not report['errors'],'Source changed/browser error');report['source_hashes_stable']=True;x.close();report['status']='completed_recall_requires_root_review'
  except Exception as e:
   report.update(status='failed',failure=d.safe_failure(e))
   try:x.snapshot('failed_current')
   except Exception:pass
  finally:
   try:
    if x.owned and report['requests']and report['requests'][-1]['path']=='/api/logout':report['cleanup_error']='SentLogoutUnverifiedNoRetry'
    else:x.close()
   except Exception as e:report['cleanup_error']=type(e).__name__
   data=''.join(json.dumps(v,ensure_ascii=False)+'\n'for v in d.read_rows(raw,offset)).encode();(out/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest();x.save();browser.close()
 print(json.dumps({k:report.get(k)for k in ('status','failure','ended_offline','cleanup_error','hard_refresh_zero_POST')}));return 0 if report['status'].startswith('completed_')and report['ended_offline']else 1
if __name__=='__main__':raise SystemExit(main())
