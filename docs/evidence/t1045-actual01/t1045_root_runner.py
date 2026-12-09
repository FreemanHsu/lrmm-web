"""Root-only bounded envelope around existing OwnedSession and T1045 flow.
Import/help never contacts the gateway. No credentials or auth payloads recorded.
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
CHARACTER='1707120702'
AUTH='docs/evidence/t1033-subset-actual03/execution-script.py'
AUTH_SHA='2308a6d4beb4e3229ab90b0686ebad72c27a1d74bef3939085997635c2b76cc1'
# Exact archived root filter, including its narrowly proved inert startup event.
FILTER='docs/evidence/t1039-loading01/execution-script.py'
FILTER_SHA='1df1d63020f73d96b9a3fb826205d3c38464fde23caa4091203ad490e9df4909'
PATHS={'/api/login','/api/characters/select','/api/characters/cancel','/api/move',
       '/api/quests/tree-handoff','/api/resync','/api/logout'}
ROUTE={'003':(102,(69,78,27,30),'006'),'006':(101,(230,234,182,193),'023'),
       '023':(101,(228,233,63,70),'059'),'059':(102,(71,78,232,233),'017')}

def require(ok,message):
    if not ok:raise AssertionError(message)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def load(name,path,expected):
    require(sha(ROOT/path)==expected,'Archived authentication source changed')
    spec=importlib.util.spec_from_file_location(name,ROOT/path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def complete_offset(path):
    size=path.stat().st_size
    if size:
        with path.open('rb') as stream:
            stream.seek(size-1);require(stream.read(1)==b'\n','Metadata journal boundary is incomplete')
    return size

def binding(s):
    player=(s.get('world') or {}).get('player') or {}
    return {**{k:s.get(k) for k in ('mode','epoch','retry','phase','ready','connected','entry_generation','transport')},
            'map':(s.get('world') or {}).get('map'),
            'player':{k:player.get(k) for k in ('name','type','entity_id')}}

def metadata(path,offset,after_id,current):
    size=path.stat().st_size
    require(0<=offset<=size and size-offset<=2*1024*1024,'Recovery metadata bound exceeded')
    with path.open('rb') as stream:stream.seek(offset);data=stream.read(size-offset)
    rows=[]
    for line in data[:data.rfind(b'\n')+1].splitlines():
        row=json.loads(line)
        if after_id<row['id']<=current['last_event_id'] and row['type'] in ('phase','protocol','login_status'):
            require(row['bridge_ms']<=current['bridge_ms'],'Metadata exceeds current snapshot')
            rows.append({k:row[k] for k in ('id','type','epoch','bridge_ms','phase','retry','reason','attempt','stage','shape','result','direction','role','opcode','bytes') if k in row})
    return rows

def configured_transport(state):
    t=state['transport'];h=t['handoffs']
    require(type(t['zone_connections']) is int and 1<=t['zone_connections']<=5
            and len(h)==t['zone_connections']-1 and t['zone_port'] in (20167,20168),'Configured bounded zone chain required')
    for i,row in enumerate(h):
        require(set(row)=={'from_port','to_port','received_ms','authenticated_ms'}
                and {row['from_port'],row['to_port']}=={20167,20168}
                and all(type(row[k]) in (int,float) and 0<row[k]<float('inf') for k in ('received_ms','authenticated_ms'))
                and row['received_ms']<=row['authenticated_ms']
                and (i==0 or row['from_port']==h[i-1]['to_port'] and row['received_ms']>=h[i-1]['authenticated_ms']),
                'Original ordered zone authentication chain required')
    require(not h or h[-1]['to_port']==t['zone_port'],'Current zone port differs from handoff')
    return t

def make_session(base,auth,auth_filter,recovery,a,runtime,lease):
    class RootOwned(base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            require(self.source==runtime['driver_source_sha256'],'Complete driver source differs')
            self.root_offline=deepcopy(runtime['offline_state']);self.context=None
            self.journal=ROOT/'var/standalone-events.ndjson';self.auth_offset=complete_offset(self.journal)
            self.recovery=None;self.last_move=None;self.last_move_before=None;self.selections=[];self.resync_stages=set()
            self.report.update(root_scope='slot2 bounded route and one explicit tree handoff; no other business',
                root_lease_sha256=a.lease_sha256,root_runtime_sha256=a.runtime_sha256,root_script_sha256=sha(__file__),authentication_journal_offset=self.auth_offset)
        def exact(self,s,ready=True):
            c=self.context
            require(c is not None and s['mode']=='standalone' and s['epoch']==c['epoch'] and s['retry']==c['retry']
                    and s['transport']==c['transport'],'Owned public/attempt/transport context changed')
            require(s['connected'] and s['phase']=='online' and s.get('world',{}).get('player',{}).get('name')==CHARACTER
                    and s['world']['player']['type']==0 and s['world']['map']==c['map'],'Exact selected slot2 online world required')
            if ready:require(s['ready'],'Current world not ready')
        def initial_auth(self,s,cleanup=False):
            rows=auth_filter.root_auth_rows(auth,self.journal,self.auth_offset,self.root_offline,s)
            proof=auth.auth_boundary(self.root_offline,s,self.report['requests'],rows,cleanup=cleanup,known=self.selections)
            if not self.selections or self.selections[-1]!=proof:self.selections.append(deepcopy(proof))
            self.report['authentication_boundaries']=deepcopy(self.selections);self.save();return proof
        def adopt(self,s,attempt):
            self.context=dict(epoch=s['epoch'],attempt=attempt,retry=s['retry'],map=s['world']['map'],transport=deepcopy(s['transport']))
        def transition(self,before,after):
            self.exact(before)
            require(before['world']['map'] in ROUTE,'Unreviewed gate source')
            _,bounds,target=ROUTE[before['world']['map']]
            move=self.last_move
            require(move is not None and move['epoch']==before['epoch'] and len(move['actors'])==1,'Current root-owned gate move missing')
            point=move['actors'][0]['target'];require(bounds[0]<=point[0]<=bounds[1] and bounds[2]<=point[1]<=bounds[3],'Last intended move did not target declared gate')
            old,new=configured_transport(before),configured_transport(after)
            delta=lambda key:after['packet_counts'].get(key,0)-before['packet_counts'].get(key,0)
            b1=delta('zone:receive:177')
            require(after['world']['map']==target and after['epoch']==before['epoch']+1 and after['retry']==before['retry']
                    and delta('zone:receive:176')==1 and b1 in (0,1)
                    and all(delta(k)==1 for k in ('zone:receive:102','zone:receive:104','zone:receive:67','zone:send:105'))
                    and delta('zone:receive:103')==len(after['world']['pets'])
                    and delta('zone:send:100')==b1 and delta('zone:receive:101')==b1
                    and new['last_close']==old['last_close'] and new['zone_connections']==old['zone_connections']+b1
                    and new['handoffs'][:len(old['handoffs'])]==old['handoffs'] and len(new['handoffs'])==len(old['handoffs'])+b1,
                    'Original root gate/entry/authentication barrier differs')
            require((b1 and new['handoffs'][-1]['from_port']==old['zone_port'] and new['zone_port']!=old['zone_port'])
                    or (not b1 and new['zone_port']==old['zone_port']),'Zone change lacks matching B1')
            require(after['world']['player']['name']==CHARACTER and after['world']['player']['type']==0
                    and after['entry_generation']>before['entry_generation'],'Fresh current role entry required')
            proof=dict(stage='transition',before_epoch=before['epoch'],after_epoch=after['epoch'],from_map=before['world']['map'],to_map=target,b1=b1,transport=deepcopy(new))
            self.report.setdefault('root_boundaries',[]).append(proof);self.adopt(after,self.context['attempt']);self.save()
        def state(self):
            s=super().state()
            if self.recovery is not None:
                r=self.recovery
                rows=metadata(self.journal,r['offset'],r['before']['last_event_id'],s)
                proof=recovery.auth_progress(s,rows,r['closes'],start_epoch=r['before']['epoch']+1,
                    start_retry=r['before']['retry']+1,goal='online',origin_close=r['origin_close'],
                    extra_available=True,expected_map=r['before']['world']['map'])
                r['latest_proof']=proof;r['latest_state']=deepcopy(s)
                self.report.setdefault('recovery_observations',[]).append(dict(epoch=s['epoch'],retry=s['retry'],phase=s['phase'],last_event_id=s['last_event_id'],transport=deepcopy(s['transport']),proof=deepcopy(proof)))
                require(len(self.report['recovery_observations'])<=2000,'Recovery polling budget exceeded');self.save()
            return s
        def handoff_boundary(self,stage,before,after):
            if stage=='fresh':
                require(self.selections and sum(q['path']=='/api/characters/select' for q in self.report['requests'])==1,'Fresh selected identity missing')
                proof=self.selections[-1];t=configured_transport(after)
                require(after['epoch']==proof['context']['epoch'] and after['retry']==proof['context']['retry']
                        and t['last_close']==proof['context']['last_close'] and t['zone_connections']==1 and not t['handoffs']
                        and after['ready'] and after['world']['player']['name']==CHARACTER and after['world']['player']['type']==0,'Initial own zone identity differs')
                self.adopt(after,proof['context']['epoch'])
            elif stage in ('confirm_before','pre_resync_before','post_resync_before'):
                self.exact(before);self.exact(after)
                require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc'])
                        and not self.report['errors'],'Lease ended or error before action')
                if stage.endswith('_resync_before'):
                    require(stage.removesuffix('_before') not in self.resync_stages and self.recovery is None,
                            'Recovery stage already used')
            elif stage=='transition':self.transition(before,after)
            elif stage in ('pre_resync','post_resync'):
                r=self.recovery;require(r is not None and r['stage']==stage and r['latest_proof']['accepted']
                    and binding(r['latest_state'])==binding(after) and r['latest_state']['last_event_id']<=after['last_event_id'],'Recovery lacks independently observed auth/close proof')
                require(before['epoch']==r['before']['epoch'] and after['entry_generation']>before['entry_generation'],'Recovery source changed')
                self.report.setdefault('root_boundaries',[]).append(dict(stage=stage,proof=deepcopy(r['latest_proof']),origin_close=deepcopy(r['origin_close'])))
                self.adopt(after,after['epoch']);self.recovery=None
            else:raise AssertionError('Unknown root boundary stage')
            self.exact(after);self.save();return True
        def prewrite(self,path,body,s,*,dispatch=False):
            require(path in PATHS,'Out-of-scope POST')
            require(sha(__file__)==lease['script_sha256'] and sha(a.lease)==a.lease_sha256,'Root envelope or lease changed')
            counts={p:sum(q['path']==p for q in self.report['requests']) for p in PATHS}
            require(not counts['/api/logout'] and not counts['/api/characters/cancel'],'Close already attempted, no resend')
            if path not in ('/api/logout','/api/characters/cancel'):
                require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']) and not self.report['errors'],'Finite lease ended or error; exact close only')
            if path=='/api/login':
                require(not any(counts.values()) and body=={'select_character':True}
                    and all(s[k]==self.root_offline[k] for k in ('mode','epoch','retry','phase','ready','connected','world','pending','transport')),'Fresh exclusive offline changed')
            elif path in ('/api/characters/select','/api/characters/cancel'):
                proof=self.initial_auth(s,path.endswith('/cancel'));wanted=dict(epoch=s['epoch'],selection_id=proof['selection_id'])
                if path.endswith('/select'):wanted.update(slot=2,name=CHARACTER)
                require(body==wanted,'Exact current own selection required')
                if path.endswith('/cancel'):self.closing=dict(public=s['epoch'],attempt=s['epoch'],retry=s['retry'],roles=['login','manager'])
            else:
                self.exact(s,ready=path!='/api/logout')
                if path=='/api/move':
                    require(counts[path]<140 and not counts['/api/quests/tree-handoff'] and type(body) is dict and set(body)=={'epoch','actors'}
                            and body['epoch']==s['epoch'] and len(body['actors'])==1 and body['actors'][0]['slot']==0,'Bounded owner-only pre-handoff route')
                    if dispatch:self.last_move=deepcopy(body);self.last_move_before=deepcopy(s)
                elif path=='/api/quests/tree-handoff':
                    from quest_handoff_session import envelope
                    from pet_summon_session import strict_equal
                    if dispatch:envelope(body)
                    candidate={k:v for k,v in body.items() if k!='request_id'}
                    require(not counts[path] and s['world']['map']=='017'
                            and any(strict_equal(candidate,row) for row in s['quest_handoff']['candidates']),
                            'Exactly one current explicit handoff candidate')
                elif path=='/api/resync':
                    require(body=={'epoch':s['epoch']} and counts[path]<2,'Bounded exact resync only')
                    stage='post_resync' if counts['/api/quests/tree-handoff'] else 'pre_resync'
                    require(self.recovery is None,'Recovery already dispatched')
                    require(stage not in self.resync_stages,'One resync per stage')
                    if dispatch:
                        require(stage not in self.resync_stages,'One resync per stage')
                        if stage=='pre_resync':require(s['latest'][0]['cell']!=s['latest'][0]['target'],'Pre-resync only for authoritative C/T premise')
                        self.resync_stages.add(stage)
                        self.recovery=dict(stage=stage,before=deepcopy(s),offset=complete_offset(self.journal),closes={},origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
                else:
                    require(body=={},'Normal exact logout only')
                    self.closing=dict(public=s['epoch'],attempt=self.context['attempt'],retry=s['retry'],roles=['login','manager']+['zone']*s['transport']['zone_connections'])
        def write(self,path,body,action,*,fresh=False):
            # UI owns UUID generation, so validate its full envelope at dispatch.
            if fresh and path=='/api/quests/tree-handoff':
                require(set(body)=={'epoch','npc_key','expected_resource','revision','baseline_digest'},'Frozen handoff candidate shape')
                checked=body
            else:checked=body
            self.prewrite(path,checked,self.state());return super().write(path,body,action,fresh=fresh)
        def guard(self,route):
            if route.request.method!='POST':return super().guard(route)
            fields=('recovery','resync_stages','last_move','last_move_before','closing')
            previous={k:deepcopy(getattr(self,k,None)) for k in fields}
            continued=False
            class Dispatch:
                request=route.request
                def continue_(proxy,*args,**kwargs):
                    nonlocal continued
                    # Entering continue_ is conservatively a possible dispatch,
                    # including a later transport exception. Never roll it back.
                    continued=True;return route.continue_(*args,**kwargs)
                def abort(proxy,*args,**kwargs):return route.abort(*args,**kwargs)
            try:
                try:self.prewrite(urlsplit(route.request.url).path,route.request.post_data_json,self.state(),dispatch=True)
                except Exception as error:
                    self.armed=None;self.report['errors'].append(dict(type='RootOwnershipRejected',reason=str(error) if isinstance(error,AssertionError) else type(error).__name__));self.save();route.abort();return
                return super().guard(Dispatch())
            finally:
                if not continued:
                    for key,value in previous.items():setattr(self,key,value)
        def close(self):
            if not self.owned:return
            require(not any(q['path'] in ('/api/logout','/api/characters/cancel') for q in self.report['requests']),'Close already attempted, no retry')
            self.armed=None;s=self.state()
            if s['phase']=='selecting' and self.context is None:
                proof=self.initial_auth(s,True);body=dict(epoch=s['epoch'],selection_id=proof['selection_id'])
                self.write('/api/characters/cancel',body,lambda:self.page.evaluate('b=>worldPreview.live.disconnect(b)',body))
            else:
                # Cleanup may complete an already proved owned boundary even
                # when the flow stopped on assets before adopting it. No new
                # movement, recovery or handoff is dispatched by this path.
                if self.context is None:self.handoff_boundary('fresh',None,s)
                elif self.recovery is not None and self.recovery.get('latest_proof',{}).get('accepted'):
                    self.handoff_boundary(self.recovery['stage'],self.recovery['before'],s)
                elif s['epoch']==self.context['epoch']+1 and self.last_move_before is not None:
                    self.transition(self.last_move_before,s)
                self.exact(s,False);self.write('/api/logout',{},lambda:self.page.evaluate('()=>worldPreview.live.disconnect()'))
            s=self.wait(lambda q:q['phase']=='offline' and not q['connected']);c=self.closing
            self.report['terminal_state']=deepcopy(s);self.save()
            require(s['epoch']==c['public']+1 and s['retry']==c['retry'] and s['world'] is None and s['latest']==[]
                    and not s['ready'] and s['pending'] is None and s['transport']['zone_connections']==0 and not s['transport']['handoffs']
                    and s['transport']['last_close']==dict(epoch=c['attempt'],complete=True,roles=c['roles']),'Owned complete normal close proof missing')
            self.owned=False;self.report.update(ended_offline=True,normal_close_verified=True);self.save()
    return RootOwned

def sources():
    from live_owned_session import source_hashes
    extra=tuple(str(p.relative_to(ROOT)) for p in (ROOT/'tests/browser').glob('*.py'))+(AUTH,FILTER,'var/t1045_root_runner.py')
    return extra,source_hashes(extra)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight-only',action='store_true');mode.add_argument('--execute',action='store_true')
    for name in ('runtime','runtime-sha256','lease','lease-sha256','output'):p.add_argument('--'+name,required=True)
    a=p.parse_args(argv)
    require(sha(a.runtime)==a.runtime_sha256 and sha(a.lease)==a.lease_sha256,'Frozen root inputs differ')
    runtime,lease=read(a.runtime),read(a.lease)
    sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'tests/browser'));sys.path.insert(0,str(ROOT/'gateway'))
    from live_owned_session import OwnedSession,ORIGIN
    import tree_handoff_flow as flow
    import test_quest2_return_submit_live as recovery
    from test_pet_heal_live import complete
    auth=load('t1045_archived_auth',AUTH,AUTH_SHA);auth_filter=load('t1045_archived_filter',FILTER,FILTER_SHA)
    extra,source=sources()
    require(source==runtime['driver_source_sha256'],'Full flow/envelope source changed')
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    require(head==runtime['source_commit']==runtime['startup_commit']==lease['source_commit'],'Loaded frozen integration differs')
    require(lease['owner']=='root' and lease['status']=='active' and lease['character']==CHARACTER
        and lease['slot']==2 and lease['purpose']=='T1045 one tree handoff'
        and lease['max_handoff']==1 and lease['max_moves']==140 and lease['max_seconds']==1800
        and lease['script_sha256']==sha(__file__) and lease['runtime_sha256']==a.runtime_sha256,'Exclusive bounded root lease required')
    now=dt.datetime.now(dt.timezone.utc)
    require(0<=(now-dt.datetime.fromisoformat(runtime['attested_at_utc'])).total_seconds()<=120
        and now<dt.datetime.fromisoformat(lease['expires_at_utc'])
        and 0<(dt.datetime.fromisoformat(lease['expires_at_utc'])-now).total_seconds()<=2100,'Fresh runtime/finite lease required')
    for path,h in runtime['source_sha256'].items():require(sha(ROOT/path)==h,'Loaded backend changed')
    require(sha(ROOT/'assets-manifest.json')==runtime['manifest_sha256'],'Manifest changed')
    for path,item in runtime['assets'].items():require(sha(ROOT/'web'/path)==item['sha256'] and (ROOT/'web'/path).stat().st_size==item['bytes'],'Cache changed')
    import urllib.request
    for path,h in runtime['http_sha256'].items():require(hashlib.sha256(urllib.request.urlopen(ORIGIN+'/'+path,timeout=10).read()).hexdigest()==h,'HTTP source changed')
    state=json.load(urllib.request.urlopen(ORIGIN+'/api/state',timeout=10))
    require(all(state[k]==runtime['offline_state'][k] for k in ('mode','epoch','retry','phase','ready','connected','world','pending','transport'))
        and state['phase']=='offline' and state['world'] is None and not state['ready'] and not state['connected']
        and state['pending'] is None and state['transport']['zone_connections']==0
        and not state['transport']['handoffs'],'Fresh exclusive offline differs')
    require(lease['before_offline_epoch']==state['epoch'] and lease['before_last_close']==state['transport']['last_close'],'Lease predecessor differs')
    gateway=runtime['gateway_pid']
    require('127.0.0.1:18800 (LISTEN)' in subprocess.check_output(['lsof','-nP','-a','-p',str(gateway),'-iTCP:18800','-sTCP:LISTEN'],text=True)
        and '\nn'+str(ROOT)+'\n' in subprocess.check_output(['lsof','-a','-p',str(gateway),'-d','cwd','-Fn'],text=True),'Owned process differs')
    out=(ROOT/a.output).resolve()
    require(out.parent==ROOT/'var' and out.name.startswith('t1045-actual') and not out.exists(),'New exclusive output required')
    raw=ROOT/'var/transition-packets.ndjson';require(raw.is_file() and not raw.is_symlink(),'Original RX capture missing');offset=complete_offset(raw)
    if a.preflight_only:
        print(json.dumps(dict(status='preflight_passed',game_POSTs=0,output_created=False)));return 0
    out.mkdir()
    report=dict(tool='T1045',status='running',actual_game_server=True,synthetic_events=False,
        source_commit=head,gateway_pid_attested=gateway,ended_offline=False,normal_close_verified=False,
        observed_start_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        limits=['One explicit NPC251 handoff, <=140 moves/1800s, no active pets.',
                'A7 does not prove hidden write/save; independent selected SQL observations remain separate.'])
    RootOwned=make_session(OwnedSession,auth,auth_filter,recovery,a,runtime,lease)
    class TimedOwned(RootOwned):
        def guard(self,route):
            is_post=route.request.method=='POST'
            if is_post:
                window=dict(path=urlsplit(route.request.url).path,
                    started_utc=dt.datetime.now(dt.timezone.utc).isoformat(),requests_before=len(self.report['requests']))
                self.report.setdefault('http_dispatch_windows',[]).append(window)
                self.save()
            try:return super().guard(route)
            finally:
                if is_post:
                    window.update(ended_utc=dt.datetime.now(dt.timezone.utc).isoformat(),requests_after=len(self.report['requests']))
                    self.save()
        def snapshot(self,label,state=None):
            started=dt.datetime.now(dt.timezone.utc).isoformat()
            result=super().snapshot(label,state)
            self.report.setdefault('snapshot_utc',[]).append(dict(label=label,started_utc=started,
                ended_utc=dt.datetime.now(dt.timezone.utc).isoformat(),bridge_ms=result['bridge_ms'],last_event_id=result['last_event_id'],supplied_state=state is not None))
            self.save();return result
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        report['browser']=browser.version
        x=TimedOwned(browser.new_page(viewport={'width':1440,'height':1100}),out,report,extra_sources=extra)
        try:
            x.page.goto(ORIGIN,wait_until='domcontentloaded')
            x.page.wait_for_function('()=>window.worldPreview?.live && window.questHandoffUI',timeout=20000)
            x.select_owned_character(2,CHARACTER)
            x.wait(complete)
            flow.run(x,raw)
            report['status']='observed_handoff_public_recovery'
        except Exception as error:
            report.update(status='failed',failure=dict(type=type(error).__name__,message=str(error)[:500] if isinstance(error,AssertionError) else ''))
            try:x.snapshot('root_failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as error:
                report.update(status='failed_cleanup',cleanup_error=dict(type=type(error).__name__,message=str(error)[:500] if isinstance(error,AssertionError) else ''))
            report['root_action_required']=not report.get('normal_close_verified',False)
            report['observed_end_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
            try:
                x.save()  # Persist close/failure ownership before fallible archival.
                try:
                    require(raw.stat().st_size>=offset and raw.stat().st_size-offset<=32*1024*1024,'Bounded untruncated RX archive required')
                    with raw.open('rb') as stream:stream.seek(offset);data=stream.read()
                    (out/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest()
                except Exception as error:
                    report.update(status='failed_archive',archive_error=type(error).__name__)
                try:report['source_hashes_stable']=sources()[1]==source
                except Exception as error:
                    report.update(status='failed_source_audit',source_hashes_stable=False,source_audit_error=type(error).__name__)
                x.save()
            finally:browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False))
    return 0 if report['status']=='observed_handoff_public_recovery' and report['normal_close_verified'] and report['source_hashes_stable'] else 1

if __name__=='__main__':raise SystemExit(main())
