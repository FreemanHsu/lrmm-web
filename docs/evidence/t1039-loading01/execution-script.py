"""Finite root envelope for the existing9 moving-target prepared driver.
Import/help is inert; --execute requires fresh frozen runtime and exclusive lease.
No new game driver or protocol. Authentication proof is reused from T1033.
"""
import argparse
from copy import deepcopy
import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit

ROOT=Path('/Users/jun/Repos/lrmm-web')
AUTH_SOURCE=ROOT/'docs/evidence/t1033-subset-actual03/execution-script.py'
AUTH_SHA='2308a6d4beb4e3229ab90b0686ebad72c27a1d74bef3939085997635c2b76cc1'
PATHS=('/api/login','/api/characters/select','/api/skill/owner-weaken','/api/logout','/api/characters/cancel')

def require(ok,message):
    if not ok:raise AssertionError(message)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def modules(observe=False):
    require(sha(AUTH_SOURCE)==AUTH_SHA,'Frozen original root auth helper changed')
    spec=importlib.util.spec_from_file_location('t1033_auth_reuse',AUTH_SOURCE);auth=importlib.util.module_from_spec(spec);spec.loader.exec_module(auth)
    sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'tests/browser'))
    if observe:
        import observe_owned_session as driver
        driver.CHARACTER=driver.OWNED[0]
    else:
        import test_owner_weaken_live as driver
    driver.EXTRA=driver.EXTRA+(str(AUTH_SOURCE.relative_to(ROOT)),'var/t1039_root_runner.py')
    return driver,auth

def root_auth_rows(auth,path,offset,initial,current):
    # First publish after a fresh process start is inert, not a revival action.
    # Preserve the old authentication parser and its complete protocol proof.
    import io
    from types import SimpleNamespace
    size=path.stat().st_size
    require(0<=offset<=size and size-offset<=2*1024*1024,'Authentication journal bound exceeded')
    with path.open('rb')as f:f.seek(offset);data=f.read(size-offset)
    lines=[];idle=[];phase_login=None;protocol_seen=False
    for line in data[:data.rfind(b'\n')+1].splitlines():
        q=json.loads(line)
        if not initial['last_event_id']<q['id']<=current['last_event_id']:continue
        require(q['bridge_ms']<=current['bridge_ms'],'Authentication row beyond snapshot')
        if q['type']=='phase'and q.get('phase')=='login':phase_login=q
        if q['type']=='protocol':protocol_seen=True
        if q['type']=='hero_revival':
            require(not idle and not protocol_seen and phase_login is not None
                and q['epoch']==phase_login['epoch']==initial['epoch']+1
                and q['id']==phase_login['id']+1
                and q['state']=={'eligible':False,'death_revision':0,'operation':None}
                and q['state']['eligible'] is False
                and type(q['state']['death_revision']) is int
                and q['state']['operation'] is None,
                'Only first-start inert hero notification allowed')
            idle.append(q);continue
        lines.append(line)
    payload=b'\n'.join(lines)+b'\n'
    class MemoryJournal:
        def stat(self):return SimpleNamespace(st_size=len(payload))
        def open(self,mode):return io.BytesIO(payload)
    return auth.auth_journal_rows(MemoryJournal(),0,initial,current)

def session_class(d,auth,a,runtime,lease):
    class RootOwned(d.OwnedSession):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            require(self.source==runtime['driver_source_sha256'],'Root full source binding changed')
            self.root_offline=deepcopy(runtime['offline_state']);self.owned_context=None
            self.auth_journal=ROOT/'var/standalone-events.ndjson';self.auth_offset=self.auth_journal.stat().st_size
            if self.auth_offset:
                with self.auth_journal.open('rb')as f:f.seek(self.auth_offset-1);require(f.read(1)==b'\n','Journal incomplete at root boundary')
            self.report.update(root_runtime_sha256=a.runtime_sha256,root_lease_sha256=a.lease_sha256,
                root_script_sha256=sha(__file__),authentication_journal_offset=self.auth_offset,
                root_scope=('One slot0 zero-business loading observation and exact own close'if getattr(a,'observe_only',False)else 'One slot0 prepared9 moving-monster request; no movement/resync/economic/pet operations; exact own close'))
        def exact(self,s,*,online=True):
            c=self.owned_context;require(c is not None and s['mode']=='standalone'and s['epoch']==c['epoch']and s['retry']==c['retry']and s['transport']['last_close']==c['last_close']and not s['transport']['handoffs'],'Owned context changed')
            if online:require(s['phase']=='online'and s['ready']and s['connected']and s['world']['player']['name']==d.CHARACTER and s['world']['player']['type']==0 and s['transport']['zone_connections']==1,'Exact owned slot0 online world required')
        def online_close(self,s):
            self.exact(s,online=False)
            w=s.get('world');p=w.get('player')if isinstance(w,dict)else None
            require(s['phase']=='online'and s['connected']and isinstance(p,dict)and p.get('name')==d.CHARACTER and p.get('type')==0 and s['transport']['zone_connections']==1,'Exact owned online close identity required')
        def auth(self,s,*,cleanup=False):
            rows=root_auth_rows(auth,self.auth_journal,self.auth_offset,self.root_offline,s)
            proof=auth.auth_boundary(self.root_offline,s,self.report['requests'],rows,cleanup=cleanup,known=self.report.get('authentication_boundaries',[]))
            self.owned_context=deepcopy(proof['context']);known=self.report.setdefault('authentication_boundaries',[])
            if not known or known[-1]['context']!=proof['context']:known.append(proof)
            self.save();return proof
        def prewrite(self,path,body,s):
            require(path in PATHS and not any(q['path']==path for q in self.report['requests']),'Only one of each approved root action')
            require(not getattr(a,'observe_only',False)or path!='/api/skill/owner-weaken','Zero-business loading mode forbids cast')
            require(sha(__file__)==lease['script_sha256']and sha(a.lease)==a.lease_sha256,'Root runner/lease changed')
            if path not in('/api/logout','/api/characters/cancel'):
                require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])and not self.report['errors'],'Lease expired or previous error; only exact close')
            if path=='/api/login':
                require(body=={'select_character':True}and all(s[k]==self.root_offline[k]for k in('mode','epoch','retry','phase','ready','connected','world','pending','transport')),'Root fresh offline changed')
            elif path in('/api/characters/select','/api/characters/cancel'):
                proof=self.auth(s,cleanup=path.endswith('/cancel'))
                expected=dict(epoch=s['epoch'],selection_id=proof['selection_id'])
                if path.endswith('/select'):expected.update(slot=0,name=d.CHARACTER)
                require(body==expected,'Exact owned fresh selection required')
                if path.endswith('/cancel'):
                    require(self.report.get('root_auth_cancel_attempted')is True,'Only explicit cleanup cancel')
                    self.closing=dict(epoch=s['epoch'],retry=s['retry'],roles=['login','manager'])
            elif path=='/api/skill/owner-weaken':
                self.exact(s);require(body.get('epoch')==s['epoch']and body.get('expected',{}).get('skill')==9 and body['expected'].get('level')==1,'Only same-entry prepared9lv1')
            else:
                self.online_close(s);require(body=={},'Normal exact logout only')
                self.closing=dict(epoch=s['epoch'],retry=s['retry'],roles=['login','manager','zone'])
        def write(self,path,body,action,*,fresh=False):
            self.prewrite(path,body,self.state())
            return super().write(path,body,action,fresh=fresh)
        def guard(self,route):
            if route.request.method=='POST':
                try:self.prewrite(urlsplit(route.request.url).path,route.request.post_data_json,self.state())
                except Exception as error:
                    self.armed=None;self.report['errors'].append(dict(type='RootOwnershipRejected',reason=str(error)if isinstance(error,AssertionError)else type(error).__name__));self.save();route.abort();return
            return super().guard(route)
        def close(self):
            if not self.owned:return
            require(not self.report.get('root_auth_cancel_attempted')and not any(q['path']in('/api/logout','/api/characters/cancel')for q in self.report['requests']),'Close already attempted; never retry')
            self.armed=None;s=self.state()
            if s['phase']=='selecting':
                proof=self.auth(s,cleanup=True);body=dict(epoch=s['epoch'],selection_id=proof['selection_id'])
                self.report['root_auth_cancel_attempted']=True;self.save()
                self.write('/api/characters/cancel',body,lambda:self.page.evaluate('b=>worldPreview.live.disconnect(b)',body))
            else:
                self.online_close(s)
                self.write('/api/logout',{},lambda:self.page.evaluate('()=>worldPreview.live.disconnect()'))
            s=self.wait(lambda q:q['phase']=='offline'and not q['connected']);c=self.closing
            self.report['terminal_state']=deepcopy(s);self.save()
            require(s['mode']=='standalone'and not s['transport']['handoffs']and s['latest']==[]and s['epoch']==c['epoch']+1 and s['retry']==c['retry']and s['world']is None and s['pending']is None and not s['ready']and s['transport']['zone_connections']==0 and s['transport']['last_close']==dict(epoch=c['epoch'],complete=True,roles=c['roles']),'Exact normal close proof missing')
            self.report.update(ended_offline=True,normal_close_verified=True,exact_close_verified=True);self.owned=False;self.save()
    return RootOwned

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--observe-only',action='store_true')
    for key in('runtime','runtime-sha256','lease','lease-sha256','output'):p.add_argument('--'+key,required=True)
    a=p.parse_args(argv);require(a.execute,'Explicit root execution required')
    require(sha(a.runtime)==a.runtime_sha256 and sha(a.lease)==a.lease_sha256,'Root pinned input changed')
    runtime,lease=read(a.runtime),read(a.lease);d,auth=modules(a.observe_only)
    require(lease['owner']=='root'and lease['status']=='active'and lease['purpose']==('T1039 zero-business loading'if a.observe_only else 'T1039 one moving-target9')and lease['character']==d.CHARACTER and lease['slot']==0 and lease['max_cast']==(0 if a.observe_only else 1) and lease['script_sha256']==sha(__file__)and lease['runtime_sha256']==a.runtime_sha256,'Exclusive root lease missing')
    now=dt.datetime.now(dt.timezone.utc);require(0<=(now-dt.datetime.fromisoformat(runtime['attested_at_utc'])).total_seconds()<=120 and now<dt.datetime.fromisoformat(lease['expires_at_utc']),'Fresh runtime and finite lease required')
    require(d.source_hashes(d.EXTRA)==runtime['driver_source_sha256'],'Full source hash differs')
    for path,h in runtime['source_sha256'].items():require(sha(ROOT/path)==h,'Loaded backend differs')
    require(sha(ROOT/'assets-manifest.json')==runtime['manifest_sha256'],'Root manifest differs')
    for path,item in runtime['assets'].items():require(sha(ROOT/'web'/path)==item['sha256']and(ROOT/'web'/path).stat().st_size==item['bytes'],'Loaded cache differs')
    import urllib.request
    for path,h in runtime['http_sha256'].items():require(hashlib.sha256(urllib.request.urlopen(d.ORIGIN+'/'+path,timeout=10).read()).hexdigest()==h,'Loaded HTTP differs')
    s=json.load(urllib.request.urlopen(d.ORIGIN+'/api/state',timeout=10));require(all(s[k]==runtime['offline_state'][k]for k in('mode','epoch','retry','phase','ready','connected','world','pending','transport'))and s['phase']=='offline'and s['world']is None and s['transport']['zone_connections']==0,'Fresh exclusive offline differs')
    require(lease['before_offline_epoch']==s['epoch']and lease['before_last_close']==s['transport']['last_close'],'Lease predecessor differs')
    gateway=runtime['gateway_pid'];require('127.0.0.1:18800 (LISTEN)'in subprocess.check_output(['lsof','-nP','-a','-p',str(gateway),'-iTCP:18800','-sTCP:LISTEN'],text=True)and '\nn'+str(ROOT)+'\n'in subprocess.check_output(['lsof','-a','-p',str(gateway),'-d','cwd','-Fn'],text=True),'Owned process source differs')
    d.OwnedSession=session_class(d,auth,a,runtime,lease)
    if a.observe_only:
        previous_argv=sys.argv
        try:
            sys.argv=[d.__file__,'--execute','--slot','0','--gateway-pid',str(gateway),'--output',a.output]
            return d.main()
        finally:sys.argv=previous_argv
    return d.main(['--execute','--gateway-pid',str(gateway),'--output',a.output,'--prepared-cast','--skill','9','--moving-target-prepared'])

if __name__=='__main__':raise SystemExit(main())
