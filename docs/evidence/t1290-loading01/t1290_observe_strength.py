"""Root wrapper of existing zero-business observer: fresh load, reload, one resync."""
from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
from functools import partial
import datetime as dt,hashlib,importlib.util,json,subprocess,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
prior=module('t1290_prior','var/t1279_root_runner.py');m=prior.m
import observe_owned_session as d
from live_owned_session import OwnedSession,require,source_hashes
from tree_handoff_flow import asset_observation
from quickbar_member_item_flow import packet_rows
import test_equipment_enchant_live as flow
cross=module('t1290_cross',prior.CROSS)
SELF='var/t1290_observe_strength.py';OUT='var/t1290-loading01'
RUNTIME=ROOT/'var/t1290-runtime01.json';LEASE=ROOT/'var/t1290-lease01-active.json'
P=ROOT/'var/t1279-prepared01';PURPOSE='T1290 zero-business878 loading refresh and one recovery'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def put(p,v):
 require(not p.exists(),'Exclusive output required');p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
FILES=('var/t1279-prepared01/report.json','var/t1279-prepared01/packets.ndjson','var/t1279-prepared01/root-audit.json',
 'var/t1279-prepared01-lease.json','docs/evidence/t1279-prepared01/execution-sources.tar.gz')
d.EXTRA=prior.sources('prepared')[0]+FILES+(SELF,'tests/browser/observe_owned_session.py')
def predecessor():
 r,a=read(P/'report.json'),read(P/'root-audit.json');l=read(ROOT/'var/t1279-prepared01-lease.json')
 require(r['status']=='failed' and r['failure']==dict(type='Error',message='') and r['errors']==[dict(type='browser_pageerror')]
  and a['status']=='root_prepared_enchant_partial_verified' and a['outcome']=='confirmed_8_1'
  and a['report_sha256']==l['report_sha256']==sha(P/'report.json') and a['raw_sha256']==l['raw_sha256']==sha(P/'packets.ndjson')
  and r['normal_close_verified'] is True and r['source_hashes_stable'] is True and l['status']=='released','Reviewed one actual878 and normal release required')
 return r,a,{p:sha(ROOT/p) for p in FILES}
def main():
 require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit root mode')
 m.metadata=partial(prior.module('t1290_meta',prior.META).metadata,max_bytes=16*1024*1024)
 actual,audit,pins=predecessor();source=source_hashes(d.EXTRA);head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 deploy=read(prior.DEPLOY);s=prior.attest(deploy)
 require(all(prior.json_equal(s[k],actual['terminal_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')),'Immediate actual normal-close predecessor')
 require(subprocess.call(['git','diff','--quiet',deploy['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Unchanged loaded product')
 now=dt.datetime.now(dt.timezone.utc)
 if sys.argv[1:] == ['--prepare']:
  require(not (ROOT/OUT).exists() and not RUNTIME.exists() and not LEASE.exists(),'Fresh observer only')
  deploy.update(offline_state=s,attested_at_utc=now.isoformat(),driver_source_sha256=source,observer_sha256=sha(ROOT/SELF),
   deployment_sha256=sha(prior.DEPLOY),prior_pins=pins,execution_source_commit=head)
  put(RUNTIME,deploy);put(LEASE,dict(owner='root',status='active',character='arlen1707',slot=0,phase='observation',purpose=PURPOSE,
   max_logins=1,max_business=0,max_resync=1,max_seconds=600,script_sha256=sha(ROOT/prior.ENVELOPE),observer_sha256=sha(ROOT/SELF),
   runtime_sha256=sha(RUNTIME),issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),
   before_offline_epoch=s['epoch'],before_last_close=s['transport']['last_close'],gateway_pid=deploy['gateway_pid'],
   expected_end='One fresh load, hard reload zero POST, one explicit recovery, exact normal close; no purchase/enchant/move/item/skill/pet'))
  print(json.dumps(dict(status='prepared',offline_epoch=s['epoch'],game_POSTs=0)));return 0
 runtime,lease=read(RUNTIME),read(LEASE)
 require(not (ROOT/OUT).exists() and lease['owner']=='root' and lease['status']=='active' and lease['purpose']==PURPOSE
  and lease['character']=='arlen1707' and type(lease['slot']) is int and lease['slot']==0 and lease['phase']=='observation'
  and all(type(lease[k]) is int for k in ('max_logins','max_business','max_resync','max_seconds','gateway_pid','before_offline_epoch'))
  and (lease['max_logins'],lease['max_business'],lease['max_resync'],lease['max_seconds'])==(1,0,1,600),'Exact observer lease')
 require(runtime['driver_source_sha256']==source and runtime['prior_pins']==pins and runtime['execution_source_commit']==head
  and runtime['deployment_sha256']==sha(prior.DEPLOY) and lease['observer_sha256']==runtime['observer_sha256']==sha(ROOT/SELF)
  and lease['runtime_sha256']==sha(RUNTIME) and lease['script_sha256']==sha(ROOT/prior.ENVELOPE),'Frozen observer sources')
 issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
 require(issued.utcoffset()==expires.utcoffset()==dt.timedelta(0) and (expires-issued).total_seconds()==600
  and 0<=(now-issued).total_seconds()<120 and now<expires and lease['issued_at_utc']==runtime['attested_at_utc'],'Fresh finite observer')
 require(all(prior.json_equal(s[k],runtime['offline_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport'))
  and lease['before_offline_epoch']==s['epoch'] and lease['before_last_close']==s['transport']['last_close']
  and lease['gateway_pid']==runtime['gateway_pid'],'Owned offline context')
 args=SimpleNamespace(lease=LEASE,lease_sha256=sha(LEASE),runtime_sha256=sha(RUNTIME))
 auth=m.load('t1290_auth',m.AUTH,m.AUTH_SHA);filt=m.load('t1290_filter',m.FILTER,m.FILTER_SHA)
 Base=m.make_session(OwnedSession,auth,filt,prior.recovery,args,runtime,lease)
 class ObserveOnly(Base):
  def __init__(self,*a,**kw):
   super().__init__(*a,**kw);self.initial=None;self.previous=None;self.ownership_anchor=None;self.auto_cleanup=None;self.cleanup_only=False;self.raw=ROOT/'var/transition-packets.ndjson';self.offset=m.complete_offset(self.raw)
   self.report.update(root_scope=PURPOSE,observer_sha256=sha(ROOT/SELF),clock_start=cross.clock(),observed_start_utc=dt.datetime.now(dt.timezone.utc).isoformat(),raw_offset=self.offset)
  def anchor(self,s):
   self.ownership_anchor=dict(before=deepcopy(s),offset=m.complete_offset(self.journal),
    origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
  def state(self):
   s=super().state();anchor=self.ownership_anchor
   if anchor and self.recovery is None and not any(q['path']=='/api/logout' for q in self.report['requests']):
    before=anchor['before']
    if s['retry']!=before['retry'] or s['phase']!='online' or self.auto_cleanup is not None:
     if self.auto_cleanup is None:
      self.auto_cleanup=dict(closes={},accepted=False);self.cleanup_only=True
      self.report['errors'].append(dict(type='AutomaticRecoveryCleanupOnly'))
     auto=self.auto_cleanup;rows=m.metadata(self.journal,anchor['offset'],before['last_event_id'],s)
     proof=prior.recovery.auth_progress(s,rows,auto['closes'],start_epoch=before['epoch']+1,start_retry=before['retry']+1,
      origin_close=anchor['origin_close'],extra_available=True,expected_map=before['world']['map'],expected_character=m.CHARACTER)
     auto['proof']=deepcopy(proof)
     if proof['accepted']:
      require(s['entry_generation']>before['entry_generation'],'Automatic recovery needs new entry');self.adopt(s,proof['epoch']);auto['accepted']=True
     self.report['automatic_recovery_cleanup']=deepcopy(auto);self.save()
   return s
  def rows(self):return packet_rows(self.raw,self.offset,m.complete_offset(self.raw))
  def protect(self,s,label):
   if self.initial is None:return
   owner=s['world']['player'];base=self.initial['world']['player'];latest=[v for v in s['latest'] if v['slot']==0]
   require(s['world']['map']==self.initial['world']['map']=='057' and owner['cell']==base['cell']
    and type(owner['budget']) is int and owner['budget']==base['budget'] and len(latest)==1
    and type(latest[0]['budget']) is int and latest[0]['budget']==owner['budget'] and latest[0]['position_valid'] is True
    and not latest[0].get('position_requires_resync') and latest[0]['cell']==latest[0]['target']==base['cell'],
    'Zero movement retains exact map/cell/budget and authoritative static owner')
   proof=asset_observation(self.initial,self.previous,s);self.previous=deepcopy(s)
   self.report.setdefault('root_assets',[]).append(dict(label=label,state=deepcopy(s),proof=proof));self.save()
  def snapshot(self,label,state=None):
   s=super().snapshot(label,state)
   if label=='fresh_entry':
    super().npc300_boundary('fresh',None,s);self.anchor(s)
    self.report['fresh_raw']=flow.refined_entry_proof(self.rows(),s)
    old=cross.unique(actual,'root_failed_current');entry=cross.unique(actual,'refined_fresh')
    anchor=cross.raw_anchor(actual,P/'packets.ndjson',entry,'refined_fresh_raw')
    mapped=cross.compare_fresh(old,entry,s,anchor_68_received_ms=anchor,
     historical_intervals=[dict(start=actual['observed_start_utc'],end=actual['observed_end_utc'],source='audited878_partial_actual')],
     current_start=self.report['clock_start'],current_fresh=cross.clock())
    mapped['actual_tail_vital_floor']=prior.tail_floor(actual,audit,P/'packets.ndjson',old,s)
    self.report['predecessor_fresh_mapping']=mapped;self.initial=deepcopy(s);self.previous=deepcopy(s)
    posted=len(self.report['requests']);before=self.state();self.protect(before,'before_reload')
    self.page.reload(wait_until='domcontentloaded')
    self.page.wait_for_function('()=>window.worldPreview?.live?.ready&&window.equipmentEnchantUI',timeout=20000)
    after=self.state();super().snapshot('hard_reloaded',after);self.exact(after);self.protect(after,'hard_reloaded')
    require(len(self.report['requests'])==posted and flow.writes(after)==flow.writes(before)
     and prior.json_equal(after['world']['inventory_operation'],before['world']['inventory_operation']) and not self.report['errors'],'Hard reload must not send or change operation')
    self.report['hard_refresh_no_replay']=True;self.save()
   elif label=='recovered':
    before=deepcopy(self.recovery['before']);super().npc300_boundary('post_resync',before,s);self.anchor(s)
    self.report['recovery_raw']=flow.refined_entry_proof(self.rows(),s)
    require(flow.writes(s)=={'zone:send:100':1,'zone:send:105':1} and s['world']['inventory_operation'] is None,'Recovery has authentication only')
    self.protect(s,'recovered')
   elif label=='final_assets':self.exact(s);self.protect(s,label)
   self.save();return s
  def prewrite(self,path,body,s,*,dispatch=False):
   require(sha(ROOT/SELF)==lease['observer_sha256'] and sha(LEASE)==args.lease_sha256,'Observer/lease changed')
   require(path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/resync','/api/logout'),'Zero business observer')
   require(not self.cleanup_only or path in ('/api/logout','/api/characters/cancel'),'Automatic recovery is cleanup only')
   if path!='/api/resync':return super().prewrite(path,body,s,dispatch=dispatch)
   require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']) and not self.report['errors']
    and not any(q['path'] in ('/api/resync','/api/logout','/api/characters/cancel') for q in self.report['requests'])
    and self.initial is not None and self.report.get('hard_refresh_no_replay') is True and self.recovery is None
    and prior.json_equal(body,dict(epoch=s['epoch'])),'One post-load recovery only')
   self.exact(s);flow.refined_current(s,maps=('057',));self.protect(s,'dispatch_resync' if dispatch else 'arm_resync')
   if dispatch:
    self.resync_stages.add('post_resync');self.recovery=dict(stage='post_resync',before=deepcopy(s),offset=m.complete_offset(self.journal),closes={},
     origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
  def close(self):
   if self.owned and self.recovery is not None and not self.recovery.get('latest_proof',{}).get('accepted'):
    OwnedSession.wait(self,lambda s:self.recovery.get('latest_proof',{}).get('accepted') is True,timeout=40)
   if self.owned and self.auto_cleanup is not None and not self.auto_cleanup['accepted']:
    OwnedSession.wait(self,lambda s:self.auto_cleanup['accepted'],timeout=40)
   if self.auto_cleanup is not None and self.auto_cleanup['accepted']:self.ownership_anchor=None
   result=super().close()
   if self.report.get("normal_close_verified"):
    self.report.setdefault("observed_end_utc",dt.datetime.now(dt.timezone.utc).isoformat());self.save()
   return result
 d.OwnedSession=ObserveOnly
 sys.argv=[d.__file__,'--execute','--slot','0','--gateway-pid',str(runtime['gateway_pid']),'--output',OUT,'--resync']
 return d.main()
if __name__=='__main__':raise SystemExit(main())
