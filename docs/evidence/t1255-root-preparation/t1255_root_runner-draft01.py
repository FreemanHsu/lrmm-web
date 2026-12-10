"""Root-owned finite blessed1027 composition. No action on import."""
from copy import deepcopy
from functools import partial
from pathlib import Path
from types import SimpleNamespace
import datetime as dt
import hashlib, importlib.util, json, subprocess, sys, uuid
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
prior=module('t1255_prior_envelope','var/t1201_root_runner01.py')
m=prior.m;m.SLOT=0;m.CHARACTER='arlen1707';m.CHARACTER_PROFILE='slot0-blessed-synergy-upgrade'
from live_owned_session import OwnedSession,source_hashes,require,ORIGIN
from pet_summon_session import strict_equal
from synergy_upgrade import synergy_capability,synergy_capabilities
import test_equipment_enchant_live as flow
import test_quest2_return_submit_live as recovery
from quickbar_member_item_flow import packet_rows
SELF='var/t1255_root_runner.py';ENVELOPE=prior.ENVELOPE;META=prior.META;CROSS=prior.CROSS
DEPLOY=ROOT/'var/t1255-deployment01.json';DEPLOY_PURPOSE='T1255 load reviewed blessed1027 synergy; own loopback only'
MATERIAL_ITEM=1027
EQUIPMENT_SLOT=2
CONFIG='docs/evidence/t1243-current-configuration01/t1243-current-configuration01.json'
PINS={'var/t1227-actual01/report.json': '1cc49355b9f2d6320d62a530879e3297c619e76439f5a634e94812fb79348874', 'var/t1227-actual01/root-audit.json': '4448925944404dfb5ab6ca6c531615b3547971bd74ed1c35086b276a5978d5ab', 'var/t1227-actual01/packets.ndjson': '4ba363c109526b7762951525c9d4d13c8b1450e84f8fff1661f1a54e1133ded1', 'docs/evidence/t1235-synergy-actual-review/audit.json': '2d4967e3df8d2fab69252517f30644883a8da894a7d4edf9e36960ecc1617a93', 'docs/evidence/t1239-selected-save01/t1239-selected-save01.json': '0afa21be588867f779ef9fd4a614fd2b118b92c9ed3385e3b8fb447835b0abb0', 'docs/evidence/t1243-current-configuration01/t1243-current-configuration01.json': '052a7984fb58375dd20148206d0048216d12f642de4b3e5b6afd2425c9658e65', 'var/t1227-actual01-lease.json': 'b673e89ae09b4b7508125ec68e04b06783af95a5a7e9080d2244a17fef86427d', 'var/t1239-selected-save01-lease.json': '24c27ae2d7ba4acf1d472d99ca0ee4c0c61ec072723503583ceab5c964335d44', 'var/t1243-current-configuration01-lease.json': '68c31dee9901771797f9b85a2422852632a399278845813aa0af605ce346169d', 'var/t1243-current-configuration01-offline-after.json': '2f8596a97751f767192dfd2e895882cbcfd33a50ba0a3e9300072c94f3f6a023', 'docs/evidence/t1227-synergy-actual01/execution-sources.tar.gz': '875664f75877b51eec8955876e24bcbcd1361193cd2b3e372842a229016075bd'}
sha,read,put,json_equal=prior.sha,prior.read,prior.put,prior.json_equal
def config():
    prefix='var/t1255-actual01'
    return SimpleNamespace(runtime=ROOT/(prefix+'-runtime.json'),lease=ROOT/(prefix+'-lease-active.json'),out=ROOT/prefix,
      purpose='T1255 slot0 one blessed1027; one unequip, one upgrade, one re-equip and one completed resync; no movement',
      budget=dict(max_logins=1,max_moves=0,max_gp=0,max_return=0,max_buy=0,max_unequip=1,max_synergy=1,max_equip=1,max_resync=1,max_seconds=600))
def sources():
    import synergy_upgrade_assets as assets
    extra=tuple(str(p.relative_to(ROOT)) for p in (ROOT/'tests/browser').glob('*.py'))+tuple(flow.SYNERGY_EXTRA)+tuple(assets.EXTRA)+(SELF,META,ENVELOPE,CROSS,
      'var/t1201_root_runner01.py',prior.loading.ENVELOPE,'var/t1082_observe_slot2.py',m.AUTH,m.FILTER,
      'docs/tasks/T1224-synergy-live-contract.md','docs/tasks/T1249-blessed-synergy-live-contract.md',*PINS)
    return extra,source_hashes(extra)
def attest(r):
    state=prior.loading.local(r,expected_purpose=DEPLOY_PURPOSE)
    for kind,fragment in (('gateway','gateway/standalone.py'),('ssh','ssh -fNT -M -S /tmp/lrmm-web-ssh.')):
        argv=subprocess.check_output(['ps','-p',str(r[kind+'_pid']),'-o','command='],text=True)
        require(fragment in argv,'Known owned runtime only')
    listeners=subprocess.check_output(['lsof','-nP','-a','-p',str(r['ssh_pid']),'-iTCP','-sTCP:LISTEN'],text=True).splitlines()
    require(len(listeners)==5 and all(any(f'127.0.0.1:{port} (LISTEN)' in line for line in listeners[1:]) for port in (34005,33286,33167,33168)),'Exact own loopback forwards')
    require(strict_equal(state['synergy_upgrade_capability'],synergy_capability()) and strict_equal(state.get('synergy_upgrade_capabilities'),synergy_capabilities()),'Loaded exact old and blessed capabilities')
    return state
def predecessor():
    require(all(sha(ROOT/p)==h for p,h in PINS.items()),'Pinned reviewed1018 result/save/configuration changed')
    require(all(read(ROOT/p)['status']=='released' for p in PINS if p.endswith('-lease.json')),'Prior game and console ownership must be released')
    report=read(ROOT/'var/t1227-actual01/report.json');audit=read(ROOT/'var/t1227-actual01/root-audit.json')
    independent=read(ROOT/'docs/evidence/t1235-synergy-actual-review/audit.json')
    saved=read(ROOT/'docs/evidence/t1239-selected-save01/t1239-selected-save01.json');configuration=read(ROOT/CONFIG)
    require(report['status']=='failed' and report['failure']==dict(type='AssertionError',message='Unexpected economic/stat/effect packet in recovery entry')
      and report['normal_close_verified'] is True and report['ended_offline'] is True and report['root_action_required'] is False
      and report['source_hashes_stable'] is True and audit['status']=='root_synergy_upgrade_verified' and audit['outcome']=='upgraded'
      and audit['report_sha256']==independent['report_sha256']==PINS['var/t1227-actual01/report.json']
      and audit['raw_sha256']==independent['raw_sha256']==report['raw_sha256']==PINS['var/t1227-actual01/packets.ndjson'],'Reviewed first1018 original failure and independent acceptance required')
    require(all(saved[k] is True for k in ('complete','selected_fields_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged'))
      and all(configuration[k] is True for k in ('complete','console_logged_out','source_hashes_stable','evidence_stable','configuration_matched','offline_unchanged')),'Actual selected save/current configuration incomplete')
    return report,audit
def cross_fresh(state,start):
    report,audit=predecessor();cross=module('t1255_cross',CROSS)
    entry=cross.unique(report,'synergy_recovered');last=cross.unique(report,'root_failed_current')
    anchor=cross.raw_anchor(report,ROOT/'var/t1227-actual01/packets.ndjson',entry,'synergy_upgrade_recovery_raw')
    result=cross.compare_fresh(last,entry,state,anchor_68_received_ms=anchor,
      historical_intervals=[dict(start=report['observed_start_utc'],end=report['observed_end_utc'],source='audited1018_actual01')],
      current_start=start,current_fresh=cross.clock())
    # The last full snapshot precedes an actual BD. Audit its bounded tail separately;
    # never fabricate a newer complete snapshot or conceal it as before_close.
    import synergy_upgrade_assets as assets
    rows=[json.loads(line) for line in (ROOT/'var/t1227-actual01/packets.ndjson').read_text().splitlines() if line.strip()]
    tail=[r for r in rows if r['received_ms']>last['bridge_ms']];role=deepcopy(last['world']['player'])
    for row in tail:
        require(row['epoch']==last['epoch'] and row['received_ms']<=report['terminal_state']['bridge_ms'],'Bounded actual close tail required')
        assets._bd(role,bytes.fromhex(row['data']))
    require(strict_equal(audit['close_tail'],dict(raw=tail,derived_player_after_raw=role,actual_snapshot_after_tail_available=False)),'Pinned actual BD close tail changed')
    require(all(role['stats'][i]<=state['world']['player']['stats'][i]<=state['world']['player']['stats'][i+2] for i in (10,11)),'Fresh owner vital below actual last raw tail')
    result.update(reference_sha256=deepcopy(PINS),selected_sql_verified_separately=True,wire_serial_verified=False,
      last_complete_snapshot='root_failed_current',actual_tail_vital_floor=dict(hp=role['stats'][10],mp=role['stats'][11]),
      actual_complete_snapshot_after_tail=False)
    return result

def build_session(runtime,lease,cfg):
    import synergy_upgrade_assets as assets
    a=SimpleNamespace(lease=cfg.lease,lease_sha256=sha(cfg.lease),runtime_sha256=sha(cfg.runtime))
    auth=m.load('t1255_auth',m.AUTH,m.AUTH_SHA);filt=m.load('t1255_filter',m.FILTER,m.FILTER_SHA)
    Base=m.make_session(OwnedSession,auth,filt,recovery,a,runtime,lease)
    class SynergyOwned(Base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.initial=None;self.previous=None;self.receipts=[]
            self.ownership_anchor=None;self.auto_cleanup=None;self.cleanup_only=False
            self.raw_offset=self.report['raw_offset'];self.report.update(root_scope=cfg.purpose,root_script_sha256=sha(ROOT/SELF))
        def rows(self):return packet_rows(ROOT/'var/transition-packets.ndjson',self.raw_offset,m.complete_offset(ROOT/'var/transition-packets.ndjson'))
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
                    proof=recovery.auth_progress(s,rows,auto['closes'],start_epoch=before['epoch']+1,start_retry=before['retry']+1,
                      origin_close=anchor['origin_close'],extra_available=True,expected_map=before['world']['map'],expected_character=m.CHARACTER)
                    auto['proof']=deepcopy(proof)
                    if proof['accepted']:
                        require(s['entry_generation']>before['entry_generation'],'Automatic recovery needs new entry');self.adopt(s,proof['epoch']);auto['accepted']=True
                    self.report['automatic_recovery_cleanup']=deepcopy(auto);self.save()
            return s
        def asset_gate(self,state,label):
            if self.initial is None:return
            if label.startswith(('arm_','dispatch_')):self.report.setdefault('root_write_preimages',[]).append(dict(stage=label,state=deepcopy(state)))
            proof=assets.synergy_asset_observation(self.initial,self.previous,state,self.receipts,self.rows(),material_item=MATERIAL_ITEM)
            self.report.setdefault('root_assets',[]).append(dict(stage=label,evidence=proof));self.previous=deepcopy(state);self.save()
        def synergy_upgrade_boundary(self,stage,before,after):
            if stage=='fresh':
                require(self.initial is None,'Only one fresh entry');super().npc300_boundary('fresh',None,after);self.anchor(after)
                flow.refined_current(after,maps=('057',));assets.synergy_selection(after,material_item=MATERIAL_ITEM)
                self.report['root_fresh_raw']=flow.refined_entry_proof(self.rows(),after)
                self.report['predecessor_fresh_mapping']=cross_fresh(after,self.report['clock_start'])
                self.initial=deepcopy(after);self.previous=deepcopy(after)
            elif stage=='recovered':
                require(len(self.receipts)==3,'Only complete three-operation recovery');super().npc300_boundary('post_resync',before,after);self.anchor(after)
                self.report['root_recovery_raw']=flow.refined_entry_proof(self.rows(),after)
            else:require(stage in ('unequip_confirmed','cancelled','synergy_confirmed','synergy_rejected','equip_confirmed','reloaded','before_resync','before_close'),'Known finite boundary')
            self.exact(after)
            entries=self.report.get('synergy_upgrade_receipts',[])
            require(json_equal(entries[:len(self.receipts)],self.receipts),'Completed receipts changed')
            kind={'unequip_confirmed':'unequip','synergy_confirmed':'synergy_upgrade','synergy_rejected':'synergy_upgrade','equip_confirmed':'equip'}.get(stage)
            new=entries[len(self.receipts):];require(len(new)==(1 if kind else 0),'One complete receipt per transaction boundary')
            if kind:
                e=new[0];op=e['receipt'];path='/api/inventory/synergy-upgrade' if kind=='synergy_upgrade' else '/api/equipment/'+kind
                current=after['world'].get('inventory_operation') if kind=='synergy_upgrade' else after.get('equipment_operation')
                requests=[q for q in self.report['requests'] if q['path']==path and q['body'].get('request_id')==op['request_id']]
                require(e['kind']==kind and json_equal(e['before'],before) and json_equal(e['after'],after) and strict_equal(op,current)
                  and op['status']==('rejected' if stage=='synergy_rejected' else 'confirmed') and not op.get('prior_session')
                  and len(requests)==1 and strict_equal(e['body'],requests[0]['body']),'Actual exact full-body/UUID current receipt')
                proof=(assets.synergy_upgrade_proof(before,after,e['body'],self.rows(),material_item=MATERIAL_ITEM) if kind=='synergy_upgrade'
                  else assets.synergy_equipment_proof(before,after,e['body'],self.rows(),kind,material_item=MATERIAL_ITEM))
                self.report.setdefault('root_transaction_raw',[]).append(dict(kind=kind,request_id=op['request_id'],proof=proof));self.receipts=deepcopy(entries)
            self.asset_gate(after,stage);self.anchor(after);return True
        def npc300_boundary(self,stage,before,after):
            if stage in ('fresh','post_resync'):
                result=super().npc300_boundary(stage,before,after);self.anchor(after);return result
            raise AssertionError('No NPC business')
        def close(self):
            if not self.owned:return
            self.state()
            if self.recovery is not None and not self.recovery.get('latest_proof',{}).get('accepted'):
                OwnedSession.wait(self,lambda s:self.recovery is not None and self.recovery.get('latest_proof',{}).get('accepted') is True,timeout=40)
            if self.auto_cleanup is not None and not self.auto_cleanup['accepted']:OwnedSession.wait(self,lambda s:self.auto_cleanup['accepted'],timeout=40)
            if self.auto_cleanup is not None and self.auto_cleanup['accepted']:self.ownership_anchor=None
            return super().close()
        def prewrite(self,path,body,state,*,dispatch=False):
            require(sha(ROOT/SELF)==lease['wrapper_sha256'] and sha(cfg.lease)==a.lease_sha256,'Frozen root wrapper/lease changed')
            caps={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,
              '/api/equipment/unequip':1,'/api/inventory/synergy-upgrade':1,'/api/equipment/equip':1,'/api/resync':1}
            count=lambda p:sum(q['path']==p for q in self.report['requests'])
            require(path in caps and count(path)<caps[path] and not count('/api/logout') and not count('/api/characters/cancel'),'Finite exactly-once scope')
            require(not self.cleanup_only or path in ('/api/logout','/api/characters/cancel'),'Automatic recovery permits only cleanup')
            if path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/logout'):return super().prewrite(path,body,state,dispatch=dispatch)
            require(dt.datetime.now(dt.timezone.utc)<dt.datetime.fromisoformat(lease['expires_at_utc']) and not self.report['errors'] and self.recovery is None,'Expired/uncertain; close only')
            self.exact(state);flow.refined_current(state,maps=('057',));require(self.initial is not None,'Fresh baseline required')
            self.asset_gate(state,('dispatch_' if dispatch else 'arm_')+path)
            clean={k:v for k,v in body.items() if k!='request_id'}
            if path!='/api/resync':
                require(set(body)==set(clean)|({'request_id'} if dispatch else set()),'Exact UUID envelope')
                if dispatch:require(type(body['request_id']) is str and str(uuid.UUID(body['request_id']))==body['request_id'],'Normal UI UUID')
            pocket=state['world']['inventory']['pocket'];equipment=state['world']['inventory']['equipment']
            if path=='/api/equipment/unequip':
                selected=assets.synergy_selection(state,material_item=MATERIAL_ITEM)
                wanted=dict(epoch=state['epoch'],equipment_slot=EQUIPMENT_SLOT,expected_item=selected['expected_equipment'])
                require(not self.receipts and strict_equal(clean,wanted),'One original full9003 unequip')
            elif path=='/api/inventory/synergy-upgrade':
                require([r['kind'] for r in self.receipts]==['unequip'] and count('/api/equipment/unequip')==1,'Upgrade only after reviewed unequip')
                e=self.receipts[0];op=e['receipt'];target=pocket.get(str(op['pocket_slot']))
                selection=assets.synergy_selection(self.initial,material_item=MATERIAL_ITEM);ms=selection['material_slot'];material=pocket.get(str(ms))
                require(strict_equal(target,dict(e['before']['world']['inventory']['equipment'][str(EQUIPMENT_SLOT)],slot=op['pocket_slot'])) and strict_equal(material,selection['expected_material']) and str(EQUIPMENT_SLOT) not in equipment,'Exact mapped full source/target')
                require(strict_equal(clean,dict(epoch=state['epoch'],material_slot=ms,expected_material=material,target_slot=op['pocket_slot'],expected_target=target)),'One exact normal1027 intent')
            elif path=='/api/equipment/equip':
                require([r['kind'] for r in self.receipts]==['unequip','synergy_upgrade'] and count('/api/inventory/synergy-upgrade')==1,'Re-equip only after reviewed final1027 result')
                op=self.receipts[-1]['receipt'];target=op['expected_after']['target'];slot=op['target_slot']
                require(op['status'] in ('confirmed','rejected') and target is not None and strict_equal(pocket.get(str(slot)),target) and str(EQUIPMENT_SLOT) not in equipment,'Only actual confirmed/rejected complete target may be re-equipped')
                require(strict_equal(clean,dict(epoch=state['epoch'],pocket_slot=slot,equipment_slot=EQUIPMENT_SLOT,expected_item=target)),'One exact normal actual9003 re-equip')
            else:
                require([r['kind'] for r in self.receipts]==['unequip','synergy_upgrade','equip'] and count('/api/equipment/equip')==1 and not self.resync_stages and strict_equal(body,dict(epoch=state['epoch'])),'One fully completed recovery')
                if dispatch:
                    self.resync_stages.add('post_resync');self.recovery=dict(stage='post_resync',before=deepcopy(state),offset=m.complete_offset(self.journal),closes={},
                      origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*state['transport']['zone_connections']))
    return SynergyOwned

def main():
    require(sys.argv[1:] in (['--prepare'],['--execute']),'Explicit finite root mode')
    cfg=config();m.metadata=partial(module('t1255_metadata',META).metadata,max_bytes=16*1024*1024)
    extra,source=sources();head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();predecessor()
    if sys.argv[1]=='--prepare':
        require(not cfg.out.exists() and not cfg.runtime.exists() and not cfg.lease.exists(),'Fresh actual phase only')
        runtime=read(DEPLOY);state=attest(runtime)
        require(subprocess.call(['git','diff','--quiet',runtime['source_commit'],head,'--','gateway','web'],cwd=ROOT)==0,'Loaded product changed')
        require(all(json_equal(state[k],runtime['offline_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest')),'Fresh deployment predecessor')
        now=dt.datetime.now(dt.timezone.utc)
        runtime.update(offline_state=state,attested_at_utc=now.isoformat(),driver_source_sha256=source,execution_source_commit=head,deployment_sha256=sha(DEPLOY),predecessor_reference=deepcopy(PINS))
        put(cfg.runtime,runtime);put(cfg.lease,dict(owner='root',status='active',character=m.CHARACTER,slot=0,phase='synergy',purpose=cfg.purpose,**cfg.budget,
          source_commit=head,script_sha256=sha(ROOT/ENVELOPE),wrapper_sha256=sha(ROOT/SELF),runtime_sha256=sha(cfg.runtime),issued_at_utc=now.isoformat(),
          expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat(),before_offline_epoch=state['epoch'],before_last_close=state['transport']['last_close'],gateway_pid=runtime['gateway_pid'],
          expected_end='One finite1027 result, normal re-equip or cleanup only on unknown, exact own normal close; no business replay'))
        print(json.dumps(dict(status='prepared',offline_epoch=state['epoch'],game_POSTs=0)));return 0
    runtime,lease=read(cfg.runtime),read(cfg.lease);now=dt.datetime.now(dt.timezone.utc)
    require(not cfg.out.exists() and lease['owner']=='root' and lease['status']=='active' and lease['purpose']==cfg.purpose and lease['phase']=='synergy' and lease['character']==m.CHARACTER and type(lease['slot']) is int and lease['slot']==0,'Fresh owned lease')
    require(all(type(lease[k]) is int and lease[k]==v for k,v in cfg.budget.items()),'Exact finite budget')
    require(lease['source_commit']==runtime['execution_source_commit']==head and runtime['driver_source_sha256']==source and lease['wrapper_sha256']==sha(ROOT/SELF)
      and lease['script_sha256']==sha(ROOT/ENVELOPE) and lease['runtime_sha256']==sha(cfg.runtime) and runtime['deployment_sha256']==sha(DEPLOY) and runtime['predecessor_reference']==PINS,'Frozen sources/runtime')
    issued=dt.datetime.fromisoformat(lease['issued_at_utc']);expires=dt.datetime.fromisoformat(lease['expires_at_utc'])
    require(lease['issued_at_utc']==runtime['attested_at_utc'] and (expires-issued).total_seconds()==600 and 0<=(now-issued).total_seconds()<120 and now<expires,'Fresh bounded runtime')
    state=attest(runtime);require(all(strict_equal(state[k],runtime['offline_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport')),'Offline predecessor changed')
    raw=ROOT/'var/transition-packets.ndjson';offset=m.complete_offset(raw);cfg.out.mkdir()
    report=dict(clock_start=module('t1255_clock',CROSS).clock(),raw_offset=offset,tool='T1255',status='running',actual_game_server=True,synthetic_events=False,
      source_commit=head,gateway_pid_attested=runtime['gateway_pid'],ended_offline=False,normal_close_verified=False,observed_start_utc=now.isoformat(),limits=cfg.budget)
    Root=build_session(runtime,lease,cfg)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True)
        report['browser']=browser.version;x=Root(browser.new_page(viewport={'width':1440,'height':1100}),cfg.out,report,extra_sources=extra)
        try:
            x.page.goto(ORIGIN,wait_until='domcontentloaded');x.page.wait_for_function('()=>window.worldPreview?.live&&window.synergyUpgradeUI&&window.equipmentUI',timeout=20000)
            x.select_owned_character(0,m.CHARACTER);x.wait(flow.complete)
            flow.run_synergy_upgrade(x,raw,offset,material_item=MATERIAL_ITEM)
            report['status']='observed_synergy_upgrade_requires_root_review'
        except Exception as error:
            report.update(status='failed',failure=dict(type=type(error).__name__,message=str(error)[:500] if isinstance(error,AssertionError) else ''))
            try:x.snapshot('root_failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as error:report.update(status='failed_cleanup',cleanup_error=dict(type=type(error).__name__,message=str(error)[:500] if isinstance(error,AssertionError) else ''))
            report['root_action_required']=not report.get('normal_close_verified',False);report['observed_end_utc']=dt.datetime.now(dt.timezone.utc).isoformat();x.save()
            try:
                end=m.complete_offset(raw);require(offset<=end and end-offset<=32*1024*1024,'Bounded full raw archive')
                with raw.open('rb') as f:f.seek(offset);data=f.read(end-offset)
                (cfg.out/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest();report['source_hashes_stable']=sources()[1]==source;x.save()
            finally:browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False))
    return 0 if report['status']=='observed_synergy_upgrade_requires_root_review' and report['normal_close_verified'] and report['source_hashes_stable'] else 1
if __name__=='__main__':raise SystemExit(main())
