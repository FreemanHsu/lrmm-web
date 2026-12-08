"""T649 root-only normal UI read-only C1/C2 query; import/help/digest are offline.
No movement, A0, economic action or query retry. Root archives actual raw packets.
"""
import argparse
import base64
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_pet_revive_payment_live as paid
q, t, old, route = paid.q, paid.t, paid.old, paid.route
ROOT, FIELDS, ORIGIN = paid.ROOT, paid.FIELDS, paid.ORIGIN
require, digest, sha, read, head, safe_error = paid.require, paid.digest, paid.sha, paid.read, paid.head, paid.safe_error
adapted, offline = paid.adapted, paid.offline
LOGIN, SELECT, RESYNC, LOGOUT = paid.LOGIN, paid.SELECT, paid.RESYNC, paid.LOGOUT
OPEN, QUERY, CLOSE = ('/api/pets/synthesis/'+x for x in ('open','query','close'))
POSTS = {LOGIN, SELECT, OPEN, QUERY, CLOSE, RESYNC, LOGOUT}
ORDER = (LOGIN, SELECT, OPEN, QUERY, CLOSE, RESYNC)
MAPS = ('057',)
collision = adapted(paid.collision, MAPS=MAPS)
REPORT = 'docs/evidence/t644-paid-revive-recovery-actual01/report.json'
PROOF = 'docs/evidence/t644-root-verification-01.json'
BASE_COMMIT = 'f28cde41a107f466c2669ee8cd9638e8bcb8f567'
PINS = {REPORT:'1c73e05c7c7a1c36422d9445e5216b2cdbff9752ac516490e4c16e3093b00a44',
        PROOF:'d5ef09a04f8cc5a70329c701adb1b4754435c337d5cf3aa51f186310c33e824b'}
RAW_FIELDS = ('effective_rate','skill_level','base_rate','min_loss','loss_span')


def assets(reference, s, *, cross_entry=False):
    w=s['world']; a=deepcopy(reference); b={k:deepcopy(w[k]) for k in FIELDS}
    require(w['map']=='057' and w['player']['cell']==[130,97] and all(w[k] is True for k in FIELDS[-3:])
        and len(s['latest'])==1 and s['latest'][0]['slot']==0 and not w['pickup_pending']
        and not w['combat']['target'] and w['quests']=={'1':2,'2':2}, 'Complete peaceful stationary057 assets required')
    owner='3:'+str(w['player']['entity_id'])
    require(not any(owner in (e.get('source'),e.get('target')) for e in w['combat'].get('events',[])), 'Owner combat stops run')
    require(s['quest_action']==dict(operation=None,candidate=None) and not s['npc_session']['dialog']
        and not s['npc_session']['pending'] and not s['npc_session'].get('uncertain'), 'No NPC251/task operation')
    require(all(w.get(k) is None for k in ('skill_operation','shop_operation','pet_operation','inventory_operation')), 'No economic operation')
    for key in ('inventory_previous',):
        v=w.get(key); require(v is None or v['operation']['status']=='unconfirmed', 'Old receipt cannot gain ACK')
    op=s.get('pet_revive_operation')
    require(op is None or op.get('prior_session') is True and op.get('status')=='unconfirmed', 'Historical payment must remain unconfirmed')
    if cross_entry:
        q.cross_entry_pets(a['pets'],b['pets']); a['pets']=deepcopy(b['pets'])
    for v in (a,b): v['player'].pop('entity_id')
    require(digest(a)==digest(b), 'Protected complete assets changed')
    return w


def historical():
    require(all(sha(ROOT/p)==v for p,v in PINS.items()), 'Frozen T644 evidence changed')
    r,p=read(ROOT/REPORT),read(ROOT/PROOF)
    require(r['tool']=='T644' and r['status']=='passed' and r['source_commit']==BASE_COMMIT
        and r['actual_game_server'] is True and r['synthetic_events'] is False
        and all(r[k] is True for k in ('normal_close_verified','ended_offline','recovery_verified','protected_assets_verified','old_receipt_not_upgraded'))
        and p['report_sha256']==PINS[REPORT] and p['source_commit']==BASE_COMMIT
        and p['status']=='verified_actual_paid_revive_BE_recovery' and p['normal_close'] is True
        and p['new_entry_target2_alive'] is True and p['full_other_assets_verified'] is True, 'Verified T644 recovery baseline required')
    offline(r['terminal_state'],267,attempt=266,zones=1,retry=1)
    rows=[x['state'] for x in r['steps'] if x['step']=='before_normal_close']; require(len(rows)==1, 'Unique T644 before close required')
    s=rows[0]; w=s['world']
    require(s['epoch']==266 and w['player']['name']=='1707120702' and w['player']['type']==0
        and w['player']['gold']==1717867 and len(w['inventory']['pocket'])==12 and len(w['pets'])==6
        and all(w['pets']['1:'+str(i)]['sex']==0 and w['pets']['1:'+str(i)]['variant']==(0 if i<3 else 1) for i in range(6))
        and all(w['pets']['1:'+str(i)]['resource']==208 for i in range(3)), 'Exact saved target and six pets required')
    ref={k:deepcopy(w[k]) for k in FIELDS}; assets(ref,s); return ref


def npc(s):
    require(s['world']['map']=='057', 'Only current057')
    cap=s['pet_synthesis_capabilities'].get('28',{})
    require(all(cap.get(k)==v for k,v in dict(map='057',open=True,query=True,read_only=True).items()), 'Read-only synthesis capability required')
    rows=[e for e in s['world']['entities'].values() if e.get('kind')==5 and e.get('resource')==28]
    require(len(rows)==1, 'Current resource28 absent/ambiguous: stop without movement')
    n=rows[0]
    require(type(n['id']) is int and 0<=n['id']<=63 and n['key']=='5:'+str(n['id'])
        and type(n['entry_generation']) is int and n['entry_generation']>0, 'Fresh keyed NPC required')
    require(q.reported_near(s['latest'][0],n['cell'],16,base64.b64decode(collision(s)['flags_b64']),256,256), 'Current reported distance16 required; do not move')
    return n


def service(s):
    f=s['pet_synthesis_service']; v=f['service']; n=npc(s)
    require(v and v['service']=='pet_synthesis' and v['mode']==1 and v['npc']==n['id'] and v['resource']==28
        and type(v['revision']) is int and v['revision']>0 and type(v['tax_ratio_raw']) is int
        and 0<=v['tax_ratio_raw']<=255 and f['pending'] is None and not f['uncertain'], 'Current accepted mode1 service required')
    return v


def expected_post(path,s,epoch,body,plan=None,choice=None,level=None):
    require(path in POSTS, 'Forbidden business POST')
    if path in (LOGIN,SELECT,RESYNC,LOGOUT): return t.expected_post(path,s,epoch,body,level=level)
    require(s['epoch']==epoch and s['ready'] is True and s['phase']=='online', 'Current entry required')
    f=s['pet_synthesis_service']
    if path==CLOSE: return dict(epoch=epoch,request_id=service(s)['request_id'])
    require(type(body.get('request_id')) is str and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id']), 'Normal UI UUID required')
    n=npc(s)
    if path==OPEN:
        require(f['service'] is None and f['pending'] is None and f['result'] is None and not f['uncertain'], 'Fresh service required')
        return dict(epoch=epoch,request_id=body['request_id'],npc_key=n['key'],expected_resource=28)
    v=service(s); pets=s['world']['pets']; main,sub=pets['1:0'],pets['1:1']
    require(f['result'] is None and all(p['variant']==0 and p['stats_current'] is True and p['sex']==0
        and p['resource']==208 for p in (main,sub)), 'Exact complete living0/1 query sources required')
    return dict(epoch=epoch,request_id=body['request_id'],expected_service=deepcopy(v),main_slot=0,sub_slot=1,
        expected_main=deepcopy(main),expected_sub=deepcopy(sub))


class Budget:
    def __init__(self): self.counts={}; self.poisoned=False; self.ids=set()
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and digest(body)==digest(expected) and not self.counts.get(LOGOUT), 'Unarmed/changed/closed POST')
            if path==LOGOUT: require(self.counts.get(LOGIN)==1 and body=={}, 'Only own login may close')
            else:
                require(not self.poisoned and len(self.counts)<len(ORDER) and path==ORDER[len(self.counts)], 'Single ordered query; unknown result cleanup only')
                if path in (OPEN,QUERY):
                    require(body['request_id'] not in self.ids, 'UUID reuse forbidden'); self.ids.add(body['request_id'])
            self.counts[path]=1
        except Exception: self.poisoned=True; raise


def query_result(s,body):
    f=s['pet_synthesis_service']; v=service(s); r=f['result']
    expected=dict(request_id=body['request_id'],main_slot=0,sub_slot=1,
        main_generation=body['expected_main']['generation'],sub_generation=body['expected_sub']['generation'],
        service_revision=body['expected_service']['revision'])
    require(v==body['expected_service'] and s['epoch']==body['epoch'] and r is not None
        and set(r)==set(expected)|set(RAW_FIELDS) and all(r.get(k)==x for k,x in expected.items())
        and all(type(r[k]) is int and 0<=r[k]<=255 for k in RAW_FIELDS), 'Exact current C2 fields and source binding required')
    require(r['effective_rate']==0, 'Expected unavailable pair; unexpected result stops, never execute A0')
    require(s['world']['pets']['1:0']==body['expected_main'] and s['world']['pets']['1:1']==body['expected_sub'], 'C2 cannot rebind changed sources')
    return deepcopy(r)


def hashes():
    paths=set((ROOT/'gateway').glob('*.py'))|set((ROOT/'web').rglob('*.js'))|set((ROOT/'web').glob('*.css'))
    paths|=set((ROOT/'web').glob('*.json'))|set((ROOT/'web').glob('maps/*/world.json'))|set((ROOT/'tests/browser').glob('*.py'))
    paths|={ROOT/p for p in (*PINS,'web/index.html','gateway/cipher-table.json','tools/map-registered-regions.json',
        'tests/unit/test_pet_synthesis_query_live_driver.py','docs/tasks/T649-pet-synthesis-query-live.md','scripts/start.sh')}
    if (ROOT/'assets-manifest.json').is_file(): paths.add(ROOT/'assets-manifest.json')
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}


def preflight(a):
    source=hashes(); current=head(); reference=historical()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current==a.loaded_gateway_commit
        and digest(source)==a.source_digest, 'Frozen loaded source differs')
    require(a.before_epoch==267 and type(a.gateway_pid) is int and a.gateway_pid>1 and a.exclusive_root_lease, 'Fresh267/PID/root lease required')
    for name in ('offline_state','root_lease'): require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'), 'Frozen root input changed')
    offline(read(Path(a.offline_state).resolve()),267); lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',
        source_commit=current,loaded_gateway_commit=current,source_digest=a.source_digest,gateway_pid=a.gateway_pid,
        before_offline_epoch=267,offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',
        baseline_report_sha256=PINS[REPORT],baseline_proof_sha256=PINS[PROOF])
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T649' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']), 'Exact active root lease required')
    return source,reference


class Run(old.Run):
    def __init__(self,a,source,reference,out):
        q.Run.__init__(self,a,source,reference,out)
        self.budget=Budget(); self.current_map='057'; self.entry_pending=True; self.auth_cleanup_proof=None
        self.gates=0; self.cross_pending=False; self.gate_before=None
        self.end=time.monotonic()+330; self.service_counts={OPEN:0,QUERY:0}
        self.report.update(tool='T649',historical_bindings=PINS,baseline_source_commit=BASE_COMMIT,
            limits=['Normal Chrome UI slot2, stationary057; one mode1 open and one C1 query for pockets0/1.',
                'Cancel/refresh zero POST; explicit production API resync once, no invented UI resync button.',
                'Full assets conserved; C2 is five u8 parameters, not gold quote or A0 outcome.',
                'No movement, A0, economy, SQL, query retry, alternate pair or full synthesis completion claim.'])
    frozen=adapted(old.Run.frozen,hashes=hashes)
    fresh_gateway=adapted(t.Run.fresh_gateway,offline=offline)
    guard=adapted(old.Run.guard,POSTS=POSTS,expected_post=expected_post)
    wait=adapted(old.Run.wait,assets=assets,GATES={})
    view=adapted(route.Run.view,collision=collision)
    observe=paid.Run.observe
    cleanup=adapted(paid.Run.cleanup,offline=offline,transport=paid.transport,GATES={})
    def unresolved(self): return bool(self.budget.counts.get(QUERY) and not self.report.get('query_verified'))
    def response(self,response):
        path=urlsplit(response.url).path
        if path in POSTS:
            row=dict(path=path,status=response.status)
            try: row['body']=response.json()
            except Exception: row['body_unavailable']=True
            self.report['responses'].append(row); self.safe_save()
        if response.status>=400 and path!='/favicon.ico':
            self.budget.poisoned=True; self.report['errors'].append(dict(source='HTTP',path=path,status=response.status))
    def audit(self,s):
        require(s['transport']['zone_connections']==1 and not s['transport']['handoffs'], 'Only one current Zone connection')
        counts=deepcopy(s['packet_counts'])
        for code,path in ((155,OPEN),(156,OPEN),(193,QUERY),(194,QUERY)):
            key='zone:'+('send:' if code in (155,193) else 'receive:')+str(code)
            require(counts.pop(key,0)==self.service_counts[path], 'Exact9B/9C/C1/C2 counts required')
        for code in (133,142,143,145,159,160,163,164,190):
            require(counts.get('zone:receive:'+str(code),0)==0, 'Unexpected economic/pet asset packet')
        adapted(route.audit,transport=paid.transport)(dict(s,packet_counts=counts),moves=0,gates=0)
    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic()<self.end, 'Error/deadline: cleanup only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry
            and s['phase']=='online' and s['ready'] is True and s['connected'] is True and s['pending'] is None, 'Exact owned ready entry required')
        assets(self.reference,s); collision(s); self.audit(s); return s
    def entry(self,s,*,initial=False):
        require(self.entry_pending and s['epoch']==self.epoch, 'Expected new entry only')
        assets(self.reference,s,cross_entry=True); collision(s); self.audit(s)
        m=s['latest'][0]
        require(m['cell']==m['target']==[130,97] and m.get('position_valid') is True
            and not m.get('position_requires_resync') and 'request_id' not in m, 'Fresh stationary66 required')
        f=s['pet_synthesis_service']; require(f['service'] is None and f['pending'] is None and f['result'] is None and not f['uncertain'], 'New entry must clear old service/query')
        self.page.wait_for_function('id=>(window.t609LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000); self.collect()
        self.report.setdefault('entries',[]).append(q.entry_events(s,self.report['events']))
        self.report['pet_packet_local_differences'].append(dict(epoch=s['epoch'],pets=q.cross_entry_pets(self.reference['pets'],s['world']['pets'])))
        self.reference={k:deepcopy(s['world'][k]) for k in FIELDS}; self.entry_pending=False
        self.inspect(s); self.snapshot('entry_'+str(s['epoch']),s); self.view(s); self.shot('entry-'+str(s['epoch']))
    def ui(self,label,*,result=None,empty=False):
        self.panel('pet-synthesis-panel')
        self.page.wait_for_function('()=>!!document.getElementById("pet-synthesis-result")')
        value=self.page.evaluate('''()=>Object.fromEntries(['window','main','sub','result','status','preview','query'].map(k=>{const e=document.getElementById('pet-synthesis-'+k);return [k,{text:e.textContent,value:e.value??null,hidden:e.hidden,disabled:e.disabled??null}]}))''')
        if result is not None:
            require('无法合成' in value['result']['text'] and '0%' in value['result']['text'], 'Visible authoritative zero percent required')
        if empty:
            require(value['main']['value']==value['sub']['value']=='' and not value['result']['text'].strip(), 'No stale selection/result after new entry')
        self.report.setdefault('ui',[]).append(dict(label=label,view=value)); self.save(); self.shot(label)
    def query(self):
        s=self.inspect(self.state()); n=npc(s); self.panel('pet-synthesis-panel')
        self.page.locator('#pet-synthesis-list').select_option(n['key']); self.click('#pet-synthesis-open',OPEN,s)
        s=self.wait(lambda v:bool(v['pet_synthesis_service']['service'])); self.service_counts[OPEN]=1; self.inspect(s); service(s)
        self.page.wait_for_function('()=>!document.getElementById("pet-synthesis-window").hidden')
        for key,slot in (('main','0'),('sub','1')): self.page.locator('#pet-synthesis-'+key).select_option(slot)
        self.page.wait_for_function('()=>!document.getElementById("pet-synthesis-query").disabled')
        count=len(self.report['requests']); before=self.inspect(self.state()); self.page.locator('#pet-synthesis-cancel').click()
        after=self.inspect(self.state())
        require(count==len(self.report['requests']) and q.relevant_counts(before)==q.relevant_counts(after), 'Cancel must send zero POST/packet')
        self.page.wait_for_function('()=>document.getElementById("pet-synthesis-main").value===""&&document.getElementById("pet-synthesis-sub").value===""')
        self.report['cancel_zero_POST']=True; self.snapshot('after_local_cancel',after)
        for key,slot in (('main','0'),('sub','1')): self.page.locator('#pet-synthesis-'+key).select_option(slot)
        self.ui('query-preview'); before=self.inspect(self.state()); self.snapshot('before_query',before)
        self.click('#pet-synthesis-query',QUERY,before)
        body=deepcopy(next(r['body'] for r in self.report['requests'] if r['path']==QUERY))
        self.report['query']=dict(body=body,before=before); self.save()
        after=self.wait(lambda v:v['pet_synthesis_service']['result'] is not None,timeout=10)
        result=query_result(after,body); self.service_counts[QUERY]=1; self.inspect(after)
        self.page.wait_for_function('id=>(window.t609LastSeen||0)>=id',arg=after['last_event_id']); self.collect()
        rows=[e for e in self.report['events'] if e.get('epoch')==body['epoch'] and e.get('id',0)>before['last_event_id']
            and e.get('type')=='pet_synthesis_service' and e.get('state',{}).get('result')==result]
        require(rows, 'Actual current C2 synthesis SSE required')
        self.report['query'].update(after=after,result=result,sse=rows,raw_fields={k:result[k] for k in RAW_FIELDS})
        self.report['query_verified']=True; self.snapshot('after_query',after)
        self.page.wait_for_function('()=>document.getElementById("pet-synthesis-result").textContent.includes("无法合成")&&document.getElementById("pet-synthesis-result").textContent.includes("0%")')
        self.ui('query-result',result=result)
    def refresh(self):
        before=self.inspect(self.state()); self.collect(); count=len(self.report['requests']); self.snapshot('before_refresh',before)
        self.page.reload(wait_until='domcontentloaded'); self.page.wait_for_function('()=>window.worldPreview?.live.ready',timeout=20000)
        self.observe(); after=self.inspect(self.state()); self.view(after)
        result=query_result(after,self.report['query']['body'])
        require(len(self.report['requests'])==count and before['transport']==after['transport']
            and q.relevant_counts(before)==q.relevant_counts(after) and before['pet_synthesis_service']==after['pet_synthesis_service'], 'Refresh zero POST and same bound result required')
        self.ui('query-refreshed',result=result)
        self.page.wait_for_function('()=>document.getElementById("pet-synthesis-main").value===""&&document.getElementById("pet-synthesis-sub").value===""')
        self.report['same_session_refresh_zero_POST']=True; self.snapshot('after_refresh',after)
        self.click('#pet-synthesis-close',CLOSE,after)
        closed=self.inspect(self.wait(lambda v:v['pet_synthesis_service']['service'] is None))
        require(closed['pet_synthesis_service']['result'] is None and closed['pet_synthesis_service']['pending'] is None, 'Explicit close clears result')
        self.snapshot('after_service_close',closed)
    def recover(self):
        before=self.inspect(self.state()); self.collect(); self.snapshot('before_resync',before)
        previous=dict(epoch=self.attempt,complete=True,roles=['login','manager','zone'])
        self.recover_pending=True; count=len(self.report['requests']); self.before=before; self.armed=RESYNC
        result=self.page.evaluate('epoch=>worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch), 'Unknown explicit API resync result')
        s,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=previous)
        require(collision(s)['entry_generation']>collision(before)['entry_generation'], 'New current entry generation required')
        require([r['path'] for r in self.report['requests'][count:]]==[RESYNC], 'No old query replay')
        self.epoch=self.attempt=s['epoch']; self.retry=s['retry']; self.service_counts={OPEN:0,QUERY:0}
        self.recover_pending=False; self.entry_pending=True; self.entry(s)
        self.ui('query-recovered',empty=True)
        self.report['recovery']=dict(method='explicit production /api/resync; no normal UI button exists',
            prior_connection_close=previous,authentication=auth,new_attempt=self.attempt,public_epoch=self.epoch,
            fresh66_six67_68_43=True,no_old_POST_replay=True,no_old_service_selection_or_result=True)
        self.snapshot('after_owned_recovery',s)
    def normal(self):
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.worldPreview&&!!window.gameplay&&!!window.characterSelectionUI&&!!window.petSynthesisUI')
        s=self.state(); self.fresh_gateway(s); self.snapshot('fresh_gateway',s); self.observe()
        self.report['raw_capture_boundary']=dict(path='var/transition-packets.ndjson',before_epoch=s['epoch'],
            first_event_id=s['last_event_id'],gateway_pid=self.args.gateway_pid,source_commit=self.args.source_commit,
            source_digest=digest(self.source),note='Root must archive actual accepted9C/C2 and complete entry packets for the owned epochs; no raw packets synthesized.')
        self.click('#character-login',LOGIN,s)
        s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch']; self.retry=s['retry']; self.snapshot('actual_roster',s)
        expected_post(SELECT,s,self.epoch,{},level=self.reference['player']['level'])
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True)
        self.query(); self.refresh(); self.recover()
        before=self.inspect(self.state()); self.collect(); self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=1,retry=self.retry); self.report['close_identity']=identity
        self.click('#live-disconnect',LOGOUT,before); final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=1,retry=self.retry)
        self.owned=False; self.report.update(ended_offline=True,normal_close_verified=True,terminal_state=final)
        self.report['raw_capture_boundary'].update(terminal_epoch=final['epoch'],last_event_id=final['last_event_id'],
            entry_epochs=[e['epoch'] for e in self.report['entries']],query_epoch=self.report['query']['body']['epoch'])
        require(self.budget.counts=={p:1 for p in POSTS} and not self.report['errors'] and not self.budget.poisoned, 'Exact seven single POSTs required')
        self.frozen(); self.report.update(status='passed',source_hashes_stable=True,protected_assets_verified=True,
            recovery_verified=True,selected_sql_save_verified=False,raw_replay_verified=False,actual_A0_verified=False)


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv); flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)), 'Duplicate options refused')
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-pet-synthesis-query-live','exclusive-root-lease'): p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256')
    for n in (*names,'output'): p.add_argument('--'+n)
    p.add_argument('--before-epoch',type=int,default=267); p.add_argument('--gateway-pid',type=int); a=p.parse_args(argv)
    if a.print_source_digest:
        require(argv==['--print-source-digest'], 'Digest cannot execute'); print(digest(hashes())); return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,'gateway-pid')), 'Complete root attestations required')
    source,reference=preflight(a)
    if a.preflight_only:
        require(not a.execute_pet_synthesis_query_live, 'Preflight cannot execute'); print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source)))); return 0
    require(a.execute_pet_synthesis_query_live and a.output, 'Explicit execution and fresh output required')
    raw=ROOT/a.output; require(not any(p.is_symlink() for p in (raw,*raw.parents)), 'Output symlink refused')
    out=raw.resolve(); require(out.parent==ROOT/'var' and out.name.startswith('t649-') and not out.exists(), 'Fresh var/t649-* output required')
    out.mkdir(parents=True,exist_ok=False); run=Run(a,source,reference,out); run.save(); result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','query_verified','ended_offline','root_action_required','error')})); return result


if __name__=='__main__':
    try: raise SystemExit(main())
    except Exception as e: print(json.dumps(dict(status='failed',stage='preflight',error=safe_error(e)))); raise SystemExit(1)
