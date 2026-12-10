"""Root-only bounded envelope around existing OwnedSession and T1060 flow.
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
import uuid
from urllib.parse import urlsplit

ROOT=Path('/Users/jun/Repos/lrmm-web')
CHARACTER='1707120702'
SLOT=2
CHARACTER_PROFILE='slot2-pocket6'
AUTH='docs/evidence/t1033-subset-actual03/execution-script.py'
AUTH_SHA='2308a6d4beb4e3229ab90b0686ebad72c27a1d74bef3939085997635c2b76cc1'
# Exact archived root filter, including its narrowly proved inert startup event.
FILTER='docs/evidence/t1039-loading01/execution-script.py'
FILTER_SHA='1df1d63020f73d96b9a3fb826205d3c38464fde23caa4091203ad490e9df4909'
PATHS={'/api/login','/api/characters/select','/api/characters/cancel','/api/move',
       '/api/pets/recall','/api/quests/npc300-guidance','/api/npc/open','/api/npc/select','/api/resync','/api/logout'}
ROUTE={'017':(102,(26,30,132,143),'003'),'003':(103,(19,21,179,187),'057'),
       '111':(151,(159,173,21,25),'113'),'113':(151,(117,130,230,234),'111')}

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

def preparation_baseline(ref,offline):
    require(type(ref) is dict and set(ref) in ({'report_path','report_sha256','audit_path','audit_sha256'},{'report_path','report_sha256','audit_path','audit_sha256','route'}), 'Root-reviewed preparation reference required')
    report_path=(ROOT/ref['report_path']).resolve();audit_path=(ROOT/ref['audit_path']).resolve()
    require(report_path.parent.parent==ROOT/'var' and report_path.parent.name.startswith('t1068-preparation')
        and report_path.name=='report.json' and audit_path.parent==report_path.parent and audit_path.name=='root-audit.json', 'Fixed preparation originals required')
    require(sha(report_path)==ref['report_sha256'] and sha(audit_path)==ref['audit_sha256'], 'Preparation evidence changed')
    prepared,audit=read(report_path),read(audit_path)
    require(prepared['status']=='observed_recall_preparation' and prepared['phase']=='preparation'
        and prepared['character_profile']=='slot0-pocket8' and prepared['normal_close_verified'] is True
        and prepared['source_hashes_stable'] is True and not prepared['errors'] and not prepared['root_action_required']
        and audit['status']=='root_preparation_verified' and audit['report_sha256']==ref['report_sha256']
        and audit['raw_sha256']==prepared['raw_sha256'] and audit['all_recalls_verified'] is True
        and audit['unclassified_asset_changes']==[] and audit['normal_close_verified'] is True,
        'Complete independent preparation result required')
    require(all(q['path'] in ('/api/login','/api/characters/select','/api/pets/recall','/api/logout') for q in prepared['requests']), 'Preparation contains another action')
    terminal=prepared['terminal_state']
    require(prepared.get('ended_offline') is True and terminal['mode']=='standalone' and terminal['phase']=='offline'
        and terminal['world'] is None and terminal['pending'] is None and terminal['connected'] is False
        and terminal['ready'] is False and terminal['latest']==[], 'Preparation must end in complete normal offline state')
    states=[q['state'] for q in prepared['steps'] if q['step']=='preparation_ready_for_close']
    require(len(states)==1 and len(states[0]['world']['pets'])==8
        and all(p['storage']==1 for p in states[0]['world']['pets'].values()), 'One exact prepared eight-pocket terminal required')
    state=states[0]
    if 'route' in ref:
        link=ref['route'];require(type(link) is dict and set(link)=={'report_path','report_sha256','audit_path','audit_sha256'}, 'Exact reviewed route prefix link required')
        rp=(ROOT/link['report_path']).resolve();ap=(ROOT/link['audit_path']).resolve()
        require(rp==ROOT/'var/t1068-route01/report.json' and ap==rp.parent/'root-audit.json'
            and sha(rp)==link['report_sha256'] and sha(ap)==link['audit_sha256'], 'Route prefix materials changed')
        route,review=read(rp),read(ap)
        require(route['status']=='failed' and route['failure']=={'type':'AssertionError','message':'Unknown or unbounded item timer'}
            and route['phase']=='route' and route['character_profile']=='slot0-pocket8' and route['source_hashes_stable'] is True
            and route['normal_close_verified'] is True and route['ended_offline'] is True and not route['root_action_required'] and not route['errors']
            and review['status']=='root_route_prefix_verified' and review['report_sha256']==link['report_sha256']
            and review['raw_sha256']==route['raw_sha256'] and review['preparation_report_sha256']==ref['report_sha256']
            and review['moves']==4 and review['npc_requests']==0 and review['unclassified_asset_changes']==[]
            and review['normal_close_verified'] is True, 'Only fully reviewed no-NPC original route prefix may continue')
        require([q['path'] for q in route['requests']]==['/api/login','/api/characters/select',*(['/api/move']*4),'/api/logout']
            and route['preparation_entry_mapping']['reference']=={k:v for k,v in ref.items() if k!='route'}, 'No NPC/business replay or different preparation')
        fresh=[q['state'] for q in route['steps'] if q['step']=='npc300_fresh'];last=[q['state'] for q in route['steps'] if q['step']=='root_failed_current']
        require(len(fresh)==len(last)==1 and fresh[0]['epoch']==terminal['epoch']+1
            and fresh[0]['world']['map']==state['world']['map']=='003' and fresh[0]['retry']==terminal['retry']
            and fresh[0]['transport']['last_close']==terminal['transport']['last_close']
            and last[0]['epoch']==fresh[0]['epoch']+1 and last[0]['world']['map']=='057', 'Exact003 to057 route prefix required')
        from tree_handoff_flow import asset_observation
        asset_observation(state,state,fresh[0]);asset_observation(fresh[0],fresh[0],last[0])
        state=last[0];terminal=route['terminal_state']
        require(terminal['epoch']==state['epoch']+1 and terminal['mode']=='standalone' and terminal['phase']=='offline'
            and terminal['world'] is None and terminal['pending'] is None and terminal['connected'] is False
            and terminal['ready'] is False and terminal['latest']==[], 'Route prefix must end in full normal offline')
    require(all(terminal[k]==offline[k] for k in ('mode','phase','epoch','retry','world','pending','transport','connected','ready','latest')), 'Fresh route must immediately follow the last proved normal close')
    return state

def partial_preparation_baseline(ref,offline):
    require(type(ref) is dict and set(ref) in ({'report_path','report_sha256','audit_path','audit_sha256'},{'report_path','report_sha256','audit_path','audit_sha256','loading'}), 'Reviewed partial preparation reference required')
    report_path=(ROOT/ref['report_path']).resolve();audit_path=(ROOT/ref['audit_path']).resolve()
    require(report_path==ROOT/'var/t1068-preparation01/report.json' and audit_path==report_path.parent/'root-partial-audit.json', 'Only the actual first confirmed partial preparation may resume')
    require(sha(report_path)==ref['report_sha256'] and sha(audit_path)==ref['audit_sha256'], 'Partial original or audit changed')
    r,audit=read(report_path),read(audit_path)
    require(r['status']=='failed' and r['failure']=={'type':'AssertionError','message':'Pet vitality decreased; unresolved HPMP debt is not normal recall'}
        and r['phase']=='preparation' and r['character_profile']=='slot0-pocket8' and r['source_hashes_stable'] is True
        and r['normal_close_verified'] is True and r['ended_offline'] is True and not r['root_action_required'] and not r['errors']
        and audit['status']=='root_partial_preparation_verified' and audit['report_sha256']==ref['report_sha256']
        and audit['raw_sha256']==r['raw_sha256'] and audit['confirmed_active_slots']==[0]
        and audit['unclassified_economic_changes']==[] and audit['normal_close_verified'] is True
        and audit['all_recalls_verified'] is False and audit['vital_persistence_verified'] is False, 'Exact confirmed partial result required; no ambiguous retry')
    require([q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/recall','/api/logout']
        and r['requests'][2]['body']['active_slot']==0, 'Only one prior source0 conversion')
    end=r['terminal_state']
    require(end['phase']=='offline' and end['world'] is None and end['pending'] is None and end['latest']==[]
        and end['connected'] is False and end['ready'] is False, 'Partial preparation must have normal offline terminal')
    rows=[q['state'] for q in r['steps'] if q['step']=='root_failed_current'];require(len(rows)==1,'One final partial online observation required')
    state=rows[0];op=state['world']['pet_operation'];body=r['requests'][2]['body']
    require(op['status']=='confirmed' and op['kind']=='pet_recall' and op['request_id']==body['request_id']
        and op['active_slot']==0 and op['pocket_slot']==0 and op['source_generation']==body['expected_source']['generation']
        and len(state['world']['pets'])==8 and '0:0' not in state['world']['pets'] and state['world']['pets']['1:0']['resource']==543, 'Source0 is completed and must never be replayed')
    if 'loading' in ref:
        link=ref['loading'];require(type(link) is dict and set(link)=={'report_path','report_sha256','audit_path','audit_sha256'}, 'Exact zero-business loading link required')
        lp=(ROOT/link['report_path']).resolve();ap=(ROOT/link['audit_path']).resolve()
        require(lp==ROOT/'var/t1068-preparation02/report.json' and ap==lp.parent/'root-audit.json'
            and sha(lp)==link['report_sha256'] and sha(ap)==link['audit_sha256'], 'Fixed zero-business loading originals changed')
        loaded,review=read(lp),read(ap)
        require(loaded['status']=='failed' and loaded['failure']=={'type':'AssertionError','message':'Completed pocket source or existing pocket raw changed'}
            and loaded['normal_close_verified'] is True and loaded['ended_offline'] is True and loaded['source_hashes_stable'] is True
            and not loaded['root_action_required'] and not loaded['errors']
            and [q['path'] for q in loaded['requests']]==['/api/login','/api/characters/select','/api/logout']
            and loaded['requests'][1]['body']['slot']==0 and loaded['requests'][1]['body']['name']=='arlen1707'
            and review['status']=='root_zero_business_loading_verified' and review['report_sha256']==link['report_sha256']
            and review['raw_sha256']==loaded['raw_sha256'] and review['source_report_sha256']==ref['report_sha256']
            and review['no_business'] is True and review['unclassified_economic_changes']==[]
            and review['normal_close_verified'] is True and review['vital_persistence_verified'] is False,
            'Loading link must be completely verified and contain zero business')
        observed=[q['state'] for q in loaded['steps'] if q['step']=='root_failed_current'];require(len(observed)==1,'One complete loading observation required')
        fresh=observed[0]
        require(fresh['epoch']==end['epoch']+1 and fresh['retry']==end['retry'] and fresh['world']['map']==state['world']['map']=='003'
            and fresh['transport']['last_close']==end['transport']['last_close'], 'Loading link must directly follow partial close')
        from quickbar_member_item_flow import asset_observation
        from storage_pet import matches_transfer_record
        checked=asset_observation(state,state,fresh,None,consumed=False,max_seconds=3600)
        require(checked['protected_differences']==[] and '0:0' not in fresh['world']['pets'], 'Loading changed protected assets or revived completed source0')
        for key,pet in state['world']['pets'].items():
            if pet['storage']==1:require(matches_transfer_record(pet['record_hex'],fresh['world']['pets'][key]['record_hex']), 'Loading pocket changed outside proved local wire fields')
        state=fresh;end=loaded['terminal_state'];audit=deepcopy(audit)
        require(end['epoch']==fresh['epoch']+1 and end['phase']=='offline' and end['connected'] is False and end['ready'] is False
            and end['world'] is None and end['pending'] is None and end['latest']==[], 'Loading must end in complete normal offline')
        audit['raw_replayed_last_pet_stats']=review['raw_replayed_last_pet_stats']
    require(all(end[k]==offline[k] for k in ('mode','phase','epoch','retry','world','pending','connected','ready','latest','transport')), 'Resume must immediately follow exact last reviewed normal close')
    return state,audit

def make_session(base,auth,auth_filter,recovery,a,runtime,lease):
    class RootOwned(base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs)
            require(self.source==runtime['driver_source_sha256'],'Complete driver source differs')
            self.root_offline=deepcopy(runtime['offline_state']);self.context=None
            self.journal=ROOT/'var/standalone-events.ndjson';self.auth_offset=complete_offset(self.journal)
            self.confirmed_recalls=[];self.preparation=deepcopy(runtime.get('preparation'));self.prior_route_moves=4 if self.preparation and 'route' in self.preparation else 0;self.resume=deepcopy(runtime.get('preparation_resume'));self.recovery=None;self.last_move=None;self.last_move_before=None;self.last_npc=None;self.last_npc_before=None;self.selections=[];self.resync_stages=set()
            self.report.update(root_scope=f'{CHARACTER_PROFILE} {lease.get("phase","route")} bounded root actions',
                root_lease_sha256=a.lease_sha256,root_runtime_sha256=a.runtime_sha256,root_script_sha256=sha(__file__),authentication_journal_offset=self.auth_offset,prior_route_moves=self.prior_route_moves)
        def preparation_state(self):
            return preparation_baseline(self.preparation,self.root_offline)
        def exact(self,s,ready=True):
            c=self.context
            require(c is not None and s['mode']=='standalone' and s['epoch']==c['epoch'] and s['retry']==c['retry']
                    and s['transport']==c['transport'],'Owned public/attempt/transport context changed')
            require(s['connected'] and s['phase']=='online' and s.get('world',{}).get('player',{}).get('name')==CHARACTER
                    and s['world']['player']['type']==0 and s['world']['map']==c['map']
                    and s['world']['player']['entity_id']==c['entity_id'] and s['entry_generation']==c['entry_generation'],'Exact selected owned online world required')
            if ready:require(s['ready'],'Current world not ready')
        def initial_auth(self,s,cleanup=False):
            rows=auth_filter.root_auth_rows(auth,self.journal,self.auth_offset,self.root_offline,s)
            proof=auth.auth_boundary(self.root_offline,s,self.report['requests'],rows,cleanup=cleanup,known=self.selections)
            if not self.selections or self.selections[-1]!=proof:self.selections.append(deepcopy(proof))
            self.report['authentication_boundaries']=deepcopy(self.selections);self.save();return proof
        def adopt(self,s,attempt):
            self.context=dict(epoch=s['epoch'],attempt=attempt,retry=s['retry'],map=s['world']['map'],entity_id=s['world']['player']['entity_id'],entry_generation=s['entry_generation'],transport=deepcopy(s['transport']))
        def transition(self,before,after):
            self.exact(before)
            source=before['world']['map']
            if source=='057':
                target='111';body=self.last_npc
                require(body is not None and body.get('epoch')==before['epoch'] and body.get('expected_resource')==283
                    and body.get('choice')==2 and self.last_npc_before is not None
                    and self.last_npc_before['epoch']==before['epoch'], 'Current explicit NPC283 transfer missing')
            else:
                require(source in ROUTE,'Unreviewed gate source')
                _,bounds,target=ROUTE[source];move=self.last_move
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
                    extra_available=True,expected_map=r['before']['world']['map'],expected_character=CHARACTER)
                r['latest_proof']=proof;r['latest_state']=deepcopy(s)
                self.report.setdefault('recovery_observations',[]).append(dict(epoch=s['epoch'],retry=s['retry'],phase=s['phase'],last_event_id=s['last_event_id'],transport=deepcopy(s['transport']),proof=deepcopy(proof)))
                require(len(self.report['recovery_observations'])<=2000,'Recovery polling budget exceeded');self.save()
            return s
        def npc300_boundary(self,stage,before,after):
            if stage=='fresh':
                require(self.selections and sum(q['path']=='/api/characters/select' for q in self.report['requests'])==1,'Fresh selected identity missing')
                proof=self.selections[-1];t=configured_transport(after)
                require(after['epoch']==proof['context']['epoch'] and after['retry']==proof['context']['retry']
                        and t['last_close']==proof['context']['last_close'] and t['zone_connections']==1 and not t['handoffs']
                        and after['ready'] and after['world']['player']['name']==CHARACTER and after['world']['player']['type']==0,'Initial own zone identity differs')
                self.adopt(after,proof['context']['epoch'])
                if lease['phase']=='preparation' and self.resume is not None:
                    from quickbar_member_item_flow import asset_observation
                    from npc300_recall_preparation import TIMERS
                    from storage_pet import matches_transfer_record
                    prior,audit=partial_preparation_baseline(self.resume,self.root_offline)
                    require(after['world']['map']==prior['world']['map']=='003', 'Partial preparation map changed')
                    classified=asset_observation(prior,prior,after,None,consumed=False,max_seconds=3600)
                    require(classified['protected_differences']==[] and all(TIMERS.get((q['group'],str(q['slot'])))==prior['world']['inventory'][q['group']][str(q['slot'])]['item'] for q in classified['timers']), 'Unclassified partial preparation fresh assets')
                    for key,pet in prior['world']['pets'].items():
                        if pet['storage']==1:require(matches_transfer_record(pet['record_hex'],after['world']['pets'][key]['record_hex']), 'Pocket changed outside proved local wire fields')
                    require('0:0' not in after['world']['pets'], 'Completed source0 cannot be repeated')
                    self.report['partial_preparation_entry_mapping']=dict(reference=deepcopy(self.resume),prior_epoch=prior['epoch'],fresh_epoch=after['epoch'],classified=classified,prior_raw_tail_pet_stats=audit['raw_replayed_last_pet_stats'],raw_tail_cross_entry_vitals=[dict(actor=k,before_tail=v[10:14],fresh=after['world']['pets'][k]['stats'][10:14],decreased=any(after['world']['pets'][k]['stats'][i]<v[i] for i in (10,11)),classification='raw_tail_to_fresh_observation_not_persistence_verified') for k,v in audit['raw_replayed_last_pet_stats'].items()],vital_persistence_verified=False)
                    self.save()
                if lease['phase']=='route' and CHARACTER_PROFILE=='slot0-pocket8':
                    from tree_handoff_flow import asset_observation
                    prepared=self.preparation_state()
                    require(after['world']['map']==prepared['world']['map'] and prepared['world']['map'] in ('003','057'), 'Fresh route preparation or reviewed prefix map differs')
                    checked=asset_observation(prepared,prepared,after)
                    self.report['preparation_entry_mapping']=dict(reference=deepcopy(self.preparation),prepared_epoch=prepared['epoch'],fresh_epoch=after['epoch'],classified=checked)
                    self.save()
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
        def recall_preparation_boundary(self,stage,before,after):
            require(lease['phase']=='preparation' and CHARACTER_PROFILE=='slot0-pocket8', 'Recall preparation lease required')
            if stage=='fresh':self.npc300_boundary('fresh',None,after)
            elif stage=='confirm_before':self.npc300_boundary('confirm_before',before,after)
            elif stage=='confirmed':
                self.exact(before);self.exact(after)
                require(before['epoch']==after['epoch'] and before['entry_generation']==after['entry_generation'], 'Recall preparation entry changed')
                requests=[q for q in self.report['requests'] if q['path']=='/api/pets/recall']
                require(len(requests)==len(self.confirmed_recalls)+1 and [q['body']['request_id'] for q in requests[:-1]]==self.confirmed_recalls, 'One new dispatched recall confirmation required')
                body=requests[-1]['body'];op=after['world'].get('pet_operation')
                require(op and op.get('status')=='confirmed' and op.get('kind')=='pet_recall'
                    and op.get('request_id')==body['request_id'] and op.get('active_slot')==body['active_slot']
                    and op.get('source_generation')==body['expected_source']['generation'] and op.get('epoch')==after['epoch']
                    and not op.get('prior_session'), 'Current dispatched recall must be confirmed before next source')
                self.confirmed_recalls.append(body['request_id'])
            else:raise AssertionError('Unknown recall preparation boundary')
            self.report.setdefault('recall_root_boundaries',[]).append(dict(stage=stage,epoch=after['epoch'],entry_generation=after['entry_generation']))
            self.save();return True
        def prewrite(self,path,body,s,*,dispatch=False):
            require(path in PATHS,'Out-of-scope POST')
            if lease['phase']=='preparation':
                if self.resume is not None and path not in ('/api/logout','/api/characters/cancel'):partial_preparation_baseline(self.resume,self.root_offline)
                require(path in ('/api/login','/api/characters/select','/api/characters/cancel','/api/pets/recall','/api/logout'), 'Preparation forbids route or other business')
            else:
                require(path!='/api/pets/recall', 'Route starts from a fresh pocket roster; no recall')
                if CHARACTER_PROFILE=='slot0-pocket8' and path not in ('/api/logout','/api/characters/cancel'):
                    self.preparation_state()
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
                if path.endswith('/select'):wanted.update(slot=SLOT,name=CHARACTER)
                require(body==wanted,'Exact current own selection required')
                if path.endswith('/cancel'):self.closing=dict(public=s['epoch'],attempt=s['epoch'],retry=s['retry'],roles=['login','manager'])
            else:
                self.exact(s,ready=path!='/api/logout')
                if path=='/api/pets/recall':
                    from pet_summon_session import strict_equal
                    require(lease['phase']=='preparation' and CHARACTER_PROFILE=='slot0-pocket8'
                        and s['world']['map']=='003' and s['world']['player']['level']==200
                        and set(body)=={'epoch','active_slot','expected_source'}|({'request_id'} if dispatch else set())
                        and body['epoch']==s['epoch'] and type(body['active_slot']) is int and body['active_slot'] in (0,1,2), 'Exact bounded slot0 recall source')
                    from test_map113_live import current
                    current(s,{'003':None},CHARACTER)
                    require(not s['npc_session']['pending'] and not s['npc_session']['uncertain'], 'No unresolved NPC state during preparation')
                    require(all(row.get('position_valid') is True and not row.get('position_requires_resync')
                        and row['cell']==row['target'] and not row.get('attack') for row in s['latest']), 'Whole preparation party must be authoritatively stationary')
                    def unresolved(value):
                        if isinstance(value,dict):
                            if value.get('prior_session') is True:return False
                            if value.get('status') in ('pending','unconfirmed','conflict'):return True
                            return any(unresolved(v) for v in value.values())
                        if isinstance(value,list):return any(unresolved(v) for v in value)
                        return False
                    require(not unresolved(s), 'Current unresolved operation permits close only')
                    slot=body['active_slot'];pet=s['world']['pets'].get(f'0:{slot}')
                    prior=[q for q in self.report['requests'] if q['path']==path]
                    require([q['body']['request_id'] for q in prior]==self.confirmed_recalls, 'Previous recall lacks root confirmed boundary')
                    if prior:
                        op=s['world'].get('pet_operation');last=prior[-1]['body']
                        require(op and op.get('request_id')==last['request_id'] and op.get('status')=='confirmed'
                            and op.get('kind')=='pet_recall' and op.get('epoch')==s['epoch'], 'Previous current receipt changed')
                    require(len(prior)<3 and all(q['body']['active_slot']!=slot for q in prior)
                        and len(s['world']['pets'])==8 and pet is not None
                        and strict_equal(pet,body['expected_source'])
                        and any(f'1:{i}' not in s['world']['pets'] for i in range(20)), 'Current full source, empty pocket and one recall per slot')
                    motion=[row for row in s['latest'] if row['slot']==slot+1]
                    require(len(motion)==1 and motion[0].get('generation')==pet['generation'], 'Current active source generation required')
                    require(not s['world']['combat']['events'] and not s['world']['combat']['target']
                        and s['world']['player']['hp']>0 and all(not row.get('attack') for row in s['latest']), 'Peaceful live preparation only')
                    if dispatch:require(str(uuid.UUID(body['request_id']))==body['request_id'], 'Fresh canonical recall UUID')
                elif path=='/api/move':
                    require(counts[path]+self.prior_route_moves<140 and type(body) is dict and set(body)=={'epoch','actors'}
                            and body['epoch']==s['epoch'] and len(body['actors'])==1 and body['actors'][0]['slot']==0,'Bounded owner-only reviewed route')
                    if dispatch:self.last_move=deepcopy(body);self.last_move_before=deepcopy(s)
                elif path in ('/api/npc/open','/api/npc/select'):
                    from live_owned_session import npc
                    resource=body.get('expected_resource');choice=1 if path.endswith('/open') else body.get('choice')
                    require((resource,choice) in ((283,1),(283,2),(300,1),(300,12)), 'Only reviewed read/transfer choices')
                    require(s['world']['map']==('057' if resource==283 else '113'), 'Reviewed NPC map required')
                    n=npc(s,resource,near=True)
                    wanted={'epoch','npc_key','expected_resource'}|({'choice','revision'} if path.endswith('/select') else set())
                    require(set(body)==wanted|({'request_id'} if dispatch else set()) and body['epoch']==s['epoch'] and body['npc_key']==n['key'], 'Complete current NPC request')
                    previous=[q for q in self.report['requests'] if q['path']==path and q['body'].get('expected_resource')==resource and q['body'].get('choice',1)==choice]
                    require(not previous, 'Each reviewed NPC menu/transfer only once')
                    if path.endswith('/select'):
                        d=s['npc_session']['dialog']
                        require(d and d['resource']==resource and d['npc']==n['id'] and d['revision']==body['revision']
                            and sum(o['id']==choice for o in d['options'])==1, 'Exact current original option required')
                    if resource==283:require(s['world']['player']['level']<201, 'Original NPC283 level condition')
                    if resource==300 and choice==12:
                        op=s['npc300_guidance']['operation']
                        require(op and op['status']=='reply_observed' and op['branch']=='no_pass' and op['epoch']==s['epoch'] and not op.get('prior_session'), 'Actual no-pass continuation only')
                    if dispatch:
                        require(str(uuid.UUID(body['request_id']))==body['request_id'], 'Fresh canonical NPC UUID required')
                        self.last_npc=deepcopy(body);self.last_npc_before=deepcopy(s)
                elif path=='/api/quests/npc300-guidance':
                    from pet_summon_session import strict_equal
                    wanted={'epoch','npc_key','expected_resource','revision','action','expected'}
                    require(set(body)==wanted|({'request_id'} if dispatch else set()), 'Complete guidance intent')
                    candidate={k:v for k,v in body.items() if k!='request_id'}
                    previous=[q['body']['action'] for q in self.report['requests'] if q['path']==path]
                    require(body['action'] in ('check_passage','ask_guidance') and body['action'] not in previous
                        and (body['action']=='check_passage' and not previous or body['action']=='ask_guidance' and previous==['check_passage'])
                        and s['world']['map']=='113' and strict_equal(candidate,s['npc300_guidance']['candidate']), 'Exactly one current operation per guidance stage')
                    if dispatch:require(str(uuid.UUID(body['request_id']))==body['request_id'], 'Fresh canonical guidance UUID required')
                elif path=='/api/resync':
                    require(body=={'epoch':s['epoch']} and counts[path]<2,'Bounded exact resync only')
                    stage='post_resync' if counts['/api/quests/npc300-guidance'] else 'pre_resync'
                    require(self.recovery is None,'Recovery already dispatched')
                    require(stage not in self.resync_stages,'One resync per stage')
                    if dispatch:
                        require(stage not in self.resync_stages,'One resync per stage')
                        if stage=='pre_resync':
                            require(s['world']['map']=='113' and s['latest'][0]['cell']!=s['latest'][0]['target'] and not any(q['body'].get('expected_resource')==300 for q in self.report['requests']), 'One NPC300-position pre-resync only before every300 request')
                        else:
                            op=s['npc300_guidance']['operation'];require(op and op['epoch']==s['epoch'] and op['status'] in ('confirmed','reply_observed') and not op.get('prior_session'), 'Only terminal guidance may enter post-resync')
                        self.resync_stages.add(stage)
                        self.recovery=dict(stage=stage,before=deepcopy(s),offset=complete_offset(self.journal),closes={},origin_close=dict(epoch=self.context['attempt'],complete=True,roles=['login','manager']+['zone']*s['transport']['zone_connections']))
                else:
                    require(body=={},'Normal exact logout only')
                    self.closing=dict(public=s['epoch'],attempt=self.context['attempt'],retry=s['retry'],roles=['login','manager']+['zone']*s['transport']['zone_connections'])
        def write(self,path,body,action,*,fresh=False):
            # UI owns UUID generation, so validate its full envelope at dispatch.
            if fresh and path=='/api/quests/npc300-guidance':
                require(set(body)=={'epoch','npc_key','expected_resource','revision','action','expected'},'Frozen handoff candidate shape')
                checked=body
            else:checked=body
            self.prewrite(path,checked,self.state());return super().write(path,body,action,fresh=fresh)
        def guard(self,route):
            if route.request.method!='POST':return super().guard(route)
            fields=('recovery','resync_stages','last_move','last_move_before','last_npc','last_npc_before','closing')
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
                if self.context is None:self.npc300_boundary('fresh',None,s)
                elif self.recovery is not None and self.recovery.get('latest_proof',{}).get('accepted'):
                    self.npc300_boundary(self.recovery['stage'],self.recovery['before'],s)
                elif s['epoch']==self.context['epoch']+1:
                    if self.context['map']=='057':
                        require(self.last_npc_before is not None and self.last_npc is not None
                            and self.last_npc_before['epoch']==self.context['epoch']
                            and self.last_npc.get('epoch')==self.context['epoch']
                            and self.last_npc.get('expected_resource')==283
                            and self.last_npc.get('choice')==2 and s['world']['map']=='111',
                            'Cleanup requires current dispatched NPC283 transition')
                        self.transition(self.last_npc_before,s)
                    elif self.last_move_before is not None:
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
    extra=tuple(str(p.relative_to(ROOT)) for p in (ROOT/'tests/browser').glob('*.py'))+(AUTH,FILTER,'var/t1060_root_runner.py','var/t1060-deployment01/report.json')
    return extra,source_hashes(extra)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight-only',action='store_true');mode.add_argument('--execute',action='store_true')
    for name in ('runtime','runtime-sha256','lease','lease-sha256','output'):p.add_argument('--'+name,required=True)
    p.add_argument('--phase',choices=('preparation','route'),default='route')
    p.add_argument('--character-profile',choices=('slot2-pocket6','slot0-pocket8'),default='slot2-pocket6')
    a=p.parse_args(argv)
    global CHARACTER,SLOT,CHARACTER_PROFILE
    CHARACTER_PROFILE=a.character_profile
    SLOT,CHARACTER=(0,'arlen1707') if CHARACTER_PROFILE=='slot0-pocket8' else (2,'1707120702')
    require(a.phase=='route' or CHARACTER_PROFILE=='slot0-pocket8', 'Only strong-role preparation permitted')
    require(sha(a.runtime)==a.runtime_sha256 and sha(a.lease)==a.lease_sha256,'Frozen root inputs differ')
    runtime,lease=read(a.runtime),read(a.lease)
    deployment_path=ROOT/'var/t1060-deployment01/report.json';deployment=read(deployment_path)
    observation=runtime['npc300_observation']
    require(set(observation)=={'map','resource','cell','source_sha256'} and observation['map']=='113' and observation['resource']==300
        and observation['source_sha256']==sha(deployment_path) and deployment['status']=='passed' and deployment['all_deployed_lua_equal'] is True
        and all(row['console_logged_out'] is True for row in deployment['observations'])
        and [2,300,51,113,*observation['cell']] in deployment['observations'][2]['tabular_rows'], 'Fresh root-bound deployment placement required')
    sys.dont_write_bytecode=True;sys.path.insert(0,str(ROOT/'tests/browser'));sys.path.insert(0,str(ROOT/'gateway'))
    from live_owned_session import OwnedSession,ORIGIN
    import npc300_guidance_flow as flow
    import test_quest2_return_submit_live as recovery
    from test_pet_heal_live import complete
    auth=load('t1060_archived_auth',AUTH,AUTH_SHA);auth_filter=load('t1060_archived_filter',FILTER,FILTER_SHA)
    extra,source=sources()
    require(source==runtime['driver_source_sha256'],'Full flow/envelope source changed')
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    require(head==runtime['source_commit']==lease['source_commit'],'Frozen current integration differs')
    startup_path=ROOT/'var/t1060-startup.json';process_path=ROOT/'var/t1060-runtime01.json'
    require(sha(startup_path)==runtime['backend_startup_record_sha256'] and sha(process_path)==runtime['backend_process_record_sha256'], 'Original loaded process records changed')
    startup,process=read(startup_path),read(process_path)
    loaded={k:v for k,v in startup['source_sha256'].items() if k.startswith('gateway/')}
    require(loaded==runtime['source_sha256'] and process['gateway_pid']==runtime['gateway_pid'] and process['ssh_pid']==runtime['ssh_pid']
        and startup['source_commit']==process['source_commit']==runtime['startup_commit'] and runtime['backend_unchanged'] is True,
        'Current process must retain exact original backend; current static cache is separately pinned')
    for path,h in loaded.items():
        require(hashlib.sha256(subprocess.check_output(['git','show',startup['source_commit']+':'+path],cwd=ROOT)).hexdigest()==h,'Loaded backend commit differs')
    require(lease['owner']=='root' and lease['status']=='active' and lease['character']==CHARACTER
        and lease['slot']==SLOT and lease['phase']==a.phase and lease['character_profile']==CHARACTER_PROFILE
        and lease['purpose']=='T1068 bounded NPC300 '+a.phase
        and lease['max_check_passage']==(1 if a.phase=='route' else 0) and lease['max_ask_guidance']==(1 if a.phase=='route' else 0)
        and lease['max_moves']==(140 if a.phase=='route' else 0) and lease['max_seconds']==(1800 if a.phase=='route' else 180)
        and lease['max_recalls']==(3 if a.phase=='preparation' else 0)
        and lease['script_sha256']==sha(__file__) and lease['runtime_sha256']==a.runtime_sha256,'Exclusive bounded root lease required')
    if a.phase=='route' and (runtime.get('preparation') or {}).get('route'):
        prior=read(ROOT/runtime['preparation']['route']['report_path'])
        duration=(dt.datetime.fromisoformat(prior['observed_end_utc'])-dt.datetime.fromisoformat(prior['observed_start_utc'])).total_seconds()
        require(0<duration<1800 and lease['prior_route_elapsed_seconds']==duration
            and (dt.datetime.fromisoformat(lease['expires_at_utc'])-dt.datetime.fromisoformat(lease['issued_at_utc'])).total_seconds()<=1800-duration+0.000001, 'Continuation must retain total1800-second active execution budget')
    now=dt.datetime.now(dt.timezone.utc)
    require(0<=(now-dt.datetime.fromisoformat(runtime['attested_at_utc'])).total_seconds()<=120
        and now<dt.datetime.fromisoformat(lease['expires_at_utc'])
        and 0<(dt.datetime.fromisoformat(lease['expires_at_utc'])-now).total_seconds()<=(2100 if a.phase=='route' else 300),'Fresh runtime/finite lease required')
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
    if a.phase=='route' and CHARACTER_PROFILE=='slot0-pocket8':preparation_baseline(runtime.get('preparation'),runtime['offline_state'])
    if a.phase=='preparation' and runtime.get('preparation_resume') is not None:partial_preparation_baseline(runtime['preparation_resume'],runtime['offline_state'])
    gateway=runtime['gateway_pid']
    require('127.0.0.1:18800 (LISTEN)' in subprocess.check_output(['lsof','-nP','-a','-p',str(gateway),'-iTCP:18800','-sTCP:LISTEN'],text=True)
        and '\nn'+str(ROOT)+'\n' in subprocess.check_output(['lsof','-a','-p',str(gateway),'-d','cwd','-Fn'],text=True),'Owned process differs')
    out=(ROOT/a.output).resolve()
    require(out.parent==ROOT/'var' and out.name.startswith('t1068-'+a.phase) and not out.exists(),'New exclusive output required')
    raw=ROOT/'var/transition-packets.ndjson';require(raw.is_file() and not raw.is_symlink(),'Original RX capture missing');offset=complete_offset(raw)
    if a.preflight_only:
        print(json.dumps(dict(status='preflight_passed',game_POSTs=0,output_created=False)));return 0
    out.mkdir()
    report=dict(tool='T1068',phase=a.phase,character_profile=CHARACTER_PROFILE,status='running',actual_game_server=True,synthetic_events=False,
        source_commit=head,gateway_pid_attested=gateway,ended_offline=False,normal_close_verified=False,
        observed_start_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        limits=(['At most one normal recall per current active0/1/2; <=3 recalls/180s; zero movement/NPC/resync.',
                 'Preparation closes normally; a separate fresh entry is required before any route.'] if a.phase=='preparation' else
                ['One check_passage and optional original no-pass ask_guidance, <=140 moves/1800s, no active pets.',
                 'A7-only reply does not prove quest write or save; original42 and selected SQL observations remain separate.']))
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
            x.page.wait_for_function('()=>window.worldPreview?.live && window.npc300GuidanceUI',timeout=20000)
            x.select_owned_character(SLOT,CHARACTER)
            x.wait(complete)
            if a.phase=='preparation':
                from npc300_recall_preparation import prepare_slot0_pocket_roster
                prepared=prepare_slot0_pocket_roster(x.page,x,report,raw_path=raw,entry_offset=offset)
                x.snapshot('preparation_ready_for_close',prepared)
                report['status']='observed_recall_preparation'
            else:
                flow.Npc300GuidanceFlow(x.page,x,report,raw_path=raw,entry_offset=offset,allow_pre_write_resync=True,npc300_observation=observation,character_profile=CHARACTER_PROFILE).run()
                report['status']='observed_guidance_public_recovery'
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
    return 0 if report['status']==('observed_recall_preparation' if a.phase=='preparation' else 'observed_guidance_public_recovery') and report['normal_close_verified'] and report['source_hashes_stable'] else 1

if __name__=='__main__':raise SystemExit(main())
