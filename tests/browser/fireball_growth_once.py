"""T1618 disabled single growth business segment, no authentication/transport setup.

Root supplies an already-owned complete selected003/023 entry and real assets/motion hooks.
No hook defaults, auth, recovery, pickup, allocation, skill, or explicit movement.
"""
from copy import deepcopy
from live_owned_session import OwnedSession, require
from pet_summon_session import strict_equal
from test_equipment_enchant_live import one_command
from fireball_prerequisite_growth import current_target, settlement_batch, threshold_proof

ROOT_REVIEWED = False
SUMMON='/api/pets/summon'
ATTACK='/api/attack'
RECALL='/api/pets/recall'


class UnsentRecallSourceChanged(AssertionError):
    """Root proved a natural BD update before arming or invoking the UI action."""


def recheck_unsent_recall(owned, current, body, *, dispatch=False):
    """Optional root ARM hook for recall-only. Never call from dispatch.

    The root must first enforce its lease, source, time and operation scope.
    A changed source is eligible only after the existing complete raw/assets/
    motion ledger accepts it. This exception does not authorize a new HTTP.
    """
    if dispatch or not owned.growth.recall_only:
        return
    previous=owned.growth.previous
    source=current['world']['pets'].get('0:0')
    if strict_equal(body.get('expected_source'),source):
        return
    require(owned.armed is None and not owned.report['errors']
            and not any(q['path']==RECALL for q in owned.report['requests'])
            and not owned.report.get('dispatch_business'),
            'Source refresh requires no armed, attempted or dispatched recall')
    old=previous['world']['pets']['0:0']
    require(strict_equal(body,dict(epoch=previous['epoch'],active_slot=0,expected_source=old)),
            'Source refresh requires the last fully accepted recall intent')
    context(current,previous,map_id='023')
    require(_recall_source(old) and _recall_source(source), 'Living current recall source required')
    require(old.get('provenance')in ('packet','stat_delta') and source.get('provenance')=='stat_delta',
            'Source refresh requires the original lifecycle BD provenance')
    excluded={'hp','stats','projection_revision','provenance'}
    require(strict_equal({k:v for k,v in old.items()if k not in excluded},
                         {k:v for k,v in source.items()if k not in excluded}),
            'Source refresh cannot change pet identity or other fields')
    require(strict_equal(old['stats'][:10]+old['stats'][12:],source['stats'][:10]+source['stats'][12:])
            and all(a<=b for a,b in zip(old['stats'][10:12],source['stats'][10:12]))
            and old['stats'][10:12]!=source['stats'][10:12]
            and type(old['projection_revision'])is int and type(source['projection_revision'])is int
            and source['projection_revision']>old['projection_revision'],
            'Only monotone HP/MP with a new projection can refresh')
    proof=owned.hooks.check('recall_eligibility',current,current)
    require(proof.get('full_assets_verified')is True and proof.get('motion',{}).get('full_motion_verified')is True,
            'Source refresh requires full current raw assets and motion proof')
    owned.report.setdefault('unsent_recall_source_refreshes',[]).append(
        dict(before=deepcopy(previous),current=deepcopy(current),body=deepcopy(body),proof=deepcopy(proof)))
    owned.save()
    raise UnsentRecallSourceChanged('Natural BD source changed before ARM; no UI action or HTTP invoked')

CANDIDATE="key=>{const w=window.worldPreview,l=w.live,c=w.memberContext(),selection=window.memberSelectionUI.snapshot(),bytes=Uint8Array.from(atob(w.liveWorld.map_collision.metadata_b64),c=>c.charCodeAt(0));if(bytes.length!==131072||!c.ready)return {candidates:[]};const dv=new DataView(bytes.buffer),inside=p=>p.x>=0&&p.y>=0&&p.x<256&&p.y<256&&dv.getUint16(2*(p.x*256+p.y),true)<100,a=w.sim.pets.find(a=>a.serverSlot===1),motion=l.motion.get(1);if(!a||!motion||a.generation!==motion.generation||selection.mode!=='single'||JSON.stringify(selection.actors)!==JSON.stringify([{slot:1,generation:a.generation}]))return {selection,candidates:[]};\nconst entities=Object.values(w.liveWorld.entities).filter(e=>e.kind===4&&Number.isInteger(e.id)&&e.id>=0&&e.id<=1023&&e.key===`4:${e.id}`&&Number.isInteger(e.resource)&&e.resource>0&&Number.isInteger(e.entry_generation)&&e.entry_generation>0&&e.hp>0&&e.status!==1&&e.cell&&(!key||e.key===key));\nconst candidates=entities.map(e=>{const goals=[e.cell,...(e.target?[e.target]:[])].map(p=>({x:p[0],y:p[1]})),distances=[Math.max(Math.abs(a.cell.x-e.cell[0]),Math.abs(a.cell.y-e.cell[1]))],paths=goals.flatMap(g=>[a.cell,{x:motion.cell[0],y:motion.cell[1]}].map(start=>w.nav.findNative(start,g,1)));return {entity:e,distances,paths};}).filter(e=>e.distances.every(d=>d<=24)&&e.paths.every(p=>p.status==='ok'&&p.path.length>0&&p.path.length<=25&&p.path.every(inside))).sort((a,b)=>a.distances[0]-b.distances[0]||a.entity.id-b.entity.id);return {selection,actors:[{slot:1,generation:a.generation,cell:a.cell,action:a.action,route:a.route,segment:a.segment}],candidates};}"


def candidate_for(map_id='003', *, max_distance=None):
    """Root arm/dispatch must use the SAME explicit selection policy.

    A distance limit is a finite-driver choice, not a server attack range.
    When supplied, both current and destination cells must be near both
    local and reported pet positions. Existing default selection is retained.
    """
    require(type(map_id)is str and map_id in ('003','023'),'Explicit supported growth map')
    require(max_distance is None or type(max_distance)is int and 1<=max_distance<=24,
            'Explicit candidate distance1..24 or unchanged default')
    candidate=CANDIDATE
    if max_distance is not None:
        candidate=candidate.replace(
            'distances=[Math.max(Math.abs(a.cell.x-e.cell[0]),Math.abs(a.cell.y-e.cell[1]))]',
            'distances=goals.flatMap(g=>[a.cell,{x:motion.cell[0],y:motion.cell[1]}].map(start=>Math.max(Math.abs(start.x-g.x),Math.abs(start.y-g.y))))',1
        ).replace('e.distances.every(d=>d<=24)',f'e.distances.every(d=>Number.isFinite(d)&&d<={max_distance})',1)
    if map_id=='023':
        candidate=candidate.replace('const entities=',
            "if(w.liveWorld.map!=='023')return {candidates:[]};const entities=",1).replace(
            'e.resource>0&&','e.resource===197&&',1)
    return candidate


def prepare_growth_attack(x,hooks,summoned,initial,checked,record,result,candidate,*,map_id):
    """Observe/select within the existing five seconds; never reserve or send.

    A moving monster can leave the native-path predicate while the normal UI
    selection and full snapshot checks run. Reobserve it before creating the
    single attack reservation. ARM/dispatch still perform their own checks.
    """
    p=x.page;deadline=hooks.clock()+5000;floor=len(x.report['requests'])
    for poll in range(51):
        if poll and hooks.clock()>=deadline:break
        state=x.state();record('candidate_wait',state)
        checked('recall_eligibility',summoned,state)
        require(len(x.report['requests'])==floor,'Candidate observation must send zero HTTP intents')
        diagnostic=p.evaluate(candidate,None)
        result.setdefault('candidate_wait',[]).append(dict(poll=poll,state=deepcopy(state),
            diagnostic=deepcopy(diagnostic),observed_ms=hooks.clock()))
        result['candidate_geometry']=deepcopy(diagnostic);x.save()
        require(len(x.report['requests'])==floor,'Candidate geometry must send zero HTTP intents')
        require(all(not a['action'] and not a['route'] and a['segment'] is None for a in diagnostic.get('actors',[])),
                'Selected active0 must be locally idle before candidate selection')
        if hooks.clock()>=deadline:
            result['candidate_wait_expired']=True;x.save();break
        if diagnostic.get('candidates'):
            target=deepcopy(diagnostic['candidates'][0]['entity'])
            p.locator('#monster-list').select_option(target['key'])
            before=x.state();context(before,initial,map_id=map_id)
            binding=current_target(before,target['key'],map_id=map_id)
            require(all(strict_equal(binding['entity'][k],target[k]) for k in ('resource','entry_generation')),
                    'Candidate identity changed before attack')
            require(before['world']['pets']['0:0']['resource']==208
                    and before['world']['pets']['0:0']['generation']==summoned['world']['pets']['0:0']['generation'],
                    'Current summoned208 generation required')
            body=dict(epoch=before['epoch'],target=target['key'],expected_target={k:target[k] for k in ('resource','entry_generation')},
                actor=0,generation=before['world']['pets']['0:0']['generation'])
            record('candidate_selected',before);checked('recall_eligibility',summoned,before)
            diagnostic=p.evaluate(candidate,target['key'])
            result.setdefault('candidate_rechecks',[]).append(dict(poll=poll,state=deepcopy(before),
                target=deepcopy(target),diagnostic=deepcopy(diagnostic),observed_ms=hooks.clock()))
            x.save()
            require(len(x.report['requests'])==floor and not getattr(x,'armed',None),
                    'Unreserved candidate recheck must send no HTTP or arm an intent')
            candidates=diagnostic.get('candidates',[])
            require(type(candidates)is list and len(candidates)<=1,'Selected candidate predicate must be unique')
            if hooks.clock()>=deadline:
                result['candidate_wait_expired']=True;x.save();break
            if candidates:
                require(all(strict_equal(candidates[0]['entity'][k],target[k]) for k in ('key','resource','entry_generation')),
                        'Selected native-path identity changed')
                require(all(not a['action'] and not a['route'] and a['segment'] is None for a in diagnostic.get('actors',[])),
                        'Selected active0 must remain locally idle')
                return before,body,binding,diagnostic
        remaining=deadline-hooks.clock()
        if remaining<=0:break
        p.wait_for_timeout(min(100,remaining))
    return None


def context(s, initial, *, map_id='003'):
    require(type(map_id)is str and map_id in ('003','023'),'Explicit supported growth map')
    require(type(s['epoch']) is int and s['epoch']==initial['epoch']
            and type(s['entry_generation']) is int and s['entry_generation']==initial['entry_generation']
            and s['phase']=='online' and s['ready'] is True and s['connected'] is True
            and s['world']['map']==initial['world']['map']==map_id and s['world']['player']['name']=='1707120702'
            and type(s['world']['player']['type']) is int and s['world']['player']['type']==0,
            'Same owned slot2 selected-map complete entry required')
    require(s['world']['pets_snapshot_complete'] is True and len(s['world']['pets'])==6,
            'Exactly six complete current pets required')


def _recall_source(p, *, storage=0, slot=0):
    """Closed recovery scope, not a battle health policy or save proof."""
    stats=p.get('stats')
    return (type(stats)is list and len(stats)==14 and all(type(v)is int and 0<=v<=65535 for v in stats)
        and all(type(p.get(k))is int for k in ('resource','variant','level','storage','slot','hp','max_hp'))
        and (p['resource'],p['variant'],p['storage'],p['slot'])==(208,0,storage,slot)
        and 20<=p['level']<=22 and p.get('stats_current')is True
        and 0<p['hp']==stats[10]<=p['max_hp']==stats[12] and 0<=stats[11]<=stats[13])


def fresh_scope(s, *, prepared_active=False, checkpoint=False, map_id='003', recall_only=False, wounded023_growth=False, recovery_only=False):
    require(type(prepared_active)is bool,"Explicit prepared_active boolean")
    require(type(recovery_only)is bool and (not recovery_only or map_id=='023' and prepared_active is False and checkpoint is False and recall_only is False and wounded023_growth is False),'Recovery-only requires separate six-pocket023 scope')
    require(type(wounded023_growth)is bool and (not wounded023_growth or map_id=='023' and prepared_active is False and recall_only is False), 'Wounded growth requires explicit six-pocket023 without recall-only')
    require(type(checkpoint)is bool and not(checkpoint and prepared_active),"Explicit six-pocket checkpoint only")
    require(type(recall_only)is bool and (not recall_only or prepared_active is True and map_id=='023' and not checkpoint),'Recall-only requires prepared023 without checkpoint')
    context(s,s,map_id=map_id);w=s['world'];p=w['player']
    require(recall_only or map_id!='023' or not prepared_active,'023 starts from proved six pockets only')
    wanted={f'1:{i}' for i in range(6)}
    if prepared_active:wanted.remove('1:1');wanted.add('0:0')
    require(set(w['pets'])==wanted and s['pending'] is None
            and not w['combat']['target'] and not w['pickup_pending'], 'Peaceful six-pocket start required')
    pet=w['pets']['0:0' if prepared_active else '1:1']
    if prepared_active:
        require(pet['storage']==0 and pet['slot']==0 and (_recall_source(pet) if recall_only else pet['hp']==182 and pet['stats'][11]==58),'Prepared actual active208 HP182/MP58')
    require(type(p['level']) is int and type(w['skill_points']) is int
            and ((p['level'],w['skill_points']) in ((20,3),(21,4)) if checkpoint or map_id=='023' else p['level']==20 and w['skill_points']==3),
            'Only initial20/SP3 or explicit proved checkpoint20/SP3,21/SP4')
    pet_level=(type(pet['level']) is int and 20<=pet['level']<=65535) if map_id=='023' else ((type(pet['level']) is int and 1<=pet['level']<=65535) if checkpoint else pet['level']==20)
    if (checkpoint or map_id=='023') and not recall_only:
        require(type(pet['storage']) is int and pet['storage']==1 and type(pet['slot']) is int and pet['slot']==1,'Checkpoint current pocket1 address')
    normal_source=(pet['resource']==208 and pet_level and pet['variant']==0
            and pet['stats_current'] is True and type(pet['generation']) is int and pet['generation']>0
            and (type(pet['hp'])is int and type(pet['max_hp'])is int and 0<pet['hp']<=pet['max_hp'] and 2*pet['hp']>pet['max_hp'] if wounded023_growth else (0<pet['hp']<=pet['max_hp'] if recall_only else pet['hp']==pet['max_hp']>0))
            and (_recall_source(pet) if recall_only else pet['stats'][11]==pet['stats'][13]))
    require((_recall_source(pet,storage=1,slot=1) and type(pet['generation'])is int and pet['generation']>0)
            if recovery_only else normal_source, 'Fresh complete ordinary pocket1/208 source for explicit scope required')
    if recall_only:
        require(_recall_source(pet) and (p['level'],w['skill_points'])in((20,3),(21,4)),'Living208 recall-only source and owner20/SP3 or21/SP4')
    require(p['hp']==p['max_hp']>0 and p.get('status')!=1,'Fresh owner fullHP required')
    return s


def terminal(state,binding,*,map_id='003'):
    target=state['world']['entities'].get(binding['entity']['key'])
    if target is None:return 'removed'
    current_target(state,binding['entity']['key'],binding,alive=False,map_id=map_id)
    return 'dead' if target.get('status')==1 or target['hp']==0 else None


def _recover_before_attack(x, hooks, summoned, checked, record, result, *, timeout_ms=150000):
    """Read real snapshots only; the existing full prefix proof owns health safety.

    A timeout skips the attack and returns to the normal recall path. Invalid
    assets/history still raise, so healing cannot erase an earlier health stop.
    """
    require(type(timeout_ms)is int and timeout_ms in (150000,240000),'Closed passive recovery observation budget')
    started=hooks.clock();request_floor=len(x.report['requests']);previous=None
    while True:
        current=x.state();record('passive_recovery',current)
        checked('recall_eligibility',summoned,current)
        require(len(x.report['requests'])==request_floor,'Passive recovery must send zero HTTP intents')
        elapsed=hooks.clock()-started
        require(elapsed>=0,'Passive recovery clock regressed')
        pet=current['world']['pets']['0:0'];vitals=pet['stats'][10:14]
        if vitals!=previous:
            result.setdefault('passive_recovery_observations',[]).append(dict(state=deepcopy(current),elapsed_ms=elapsed))
            previous=deepcopy(vitals);x.save()
        full=pet['hp']==pet['max_hp'] and vitals[1]==vitals[3]
        if elapsed>timeout_ms or not full and elapsed==timeout_ms:
            result['passive_recovery_status']='deadline_without_attack';x.save();return False
        if full:
            result['passive_recovery_status']='full_from_server';x.save();return True
        x.page.wait_for_timeout(min(1000,timeout_ms-elapsed))


def run_growth_once(x, *, hooks, enabled=False, prepared_active=False, cycle_index=None, checkpoint=False, map_id='003', recall_only=False, wounded023_growth=False, candidate_max_distance=None, recovery_only=False):
    """hooks.check(stage,before,after,body), rows(s), events(s), settle(...), clock().

    check must prove complete prefix/assets/owner+pet motion and health history.
    settle(before,after,body,rows,events) must prove raw/SSE/receipt/full assets.
    Both return evidence dicts or raise. The host's real prewrite must re-run
    current target/body/geometry/asset gates at BOTH arm and dispatch.
    Exceptions do not invoke another business action or automatic cleanup here.
    """
    require(ROOT_REVIEWED is True and enabled is True,'Disabled until root explicitly reviews/enables')
    for name in ('check','rows','events','settle','clock','wait_idle'):
        require(callable(getattr(hooks,name,None)), 'Required root proof hook: '+name)
    require(type(checkpoint)is bool,'Explicit checkpoint boolean')
    require(not checkpoint or type(cycle_index)is int and 1<=cycle_index<=2 and prepared_active is False,
            'Checkpoint requires a later six-pocket cycle')
    if cycle_index is None:
        require('growth_once' not in x.report and 'growth_cycles' not in x.report,
                'Business segment cannot repeat or mix report modes')
    else:
        require(type(cycle_index)is int and 0<=cycle_index<=2,'Explicit cycle index0..2')
        cycles=x.report.get('growth_cycles')
        require('growth_once' not in x.report and type(cycles)is list and len(cycles)==cycle_index+1
                and type(cycles[cycle_index])is dict and not cycles[cycle_index]
                and all(type(v)is dict and v.get('status')=='business_segment_observed' for v in cycles[:cycle_index]),
                'Root pre-registered empty current cycle after completed predecessors required')
    candidate=candidate_for(map_id,max_distance=candidate_max_distance)
    p=x.page; started=hooks.clock(); initial=x.state();fresh_scope(initial,prepared_active=prepared_active,checkpoint=checkpoint,map_id=map_id,recall_only=recall_only,wounded023_growth=wounded023_growth,recovery_only=recovery_only)
    initial_result=dict(status='started',attack_count=0,explicit_moves=0,
        resync_count=0,source_pocket=1,active_slot=0,root_cleanup_required=False)
    if cycle_index is None:
        x.report['growth_once']=initial_result;result=x.report['growth_once']
    else:
        result=cycles[cycle_index];result.update(initial_result)
        result.update(cycle_index=cycle_index,checkpoint=checkpoint)
    if prepared_active:result['prepared_active']=True
    if recall_only:result['recall_only']=True
    if wounded023_growth:result['wounded023_growth']=True
    if recovery_only:result['recovery_only']=True
    if candidate_max_distance is not None:result['candidate_max_distance']=candidate_max_distance
    request_floor=len(x.report['requests']);x.save()

    def checked(stage,before,after,body=None):
        require(0<=hooks.clock()-started<600000,'Whole growth segment600-second limit')
        context(after,initial,map_id=map_id)
        evidence=hooks.check(stage,deepcopy(before),deepcopy(after),deepcopy(body))
        require(type(evidence) is dict,'Root full-assets/motion proof must return evidence')
        if map_id=='023' and stage=='fresh':
            require(evidence.get('full_assets_verified') is True and evidence.get('motion',{}).get('full_motion_verified') is True,
                    '023 requires actual full entry/assets and motion callback proof')
        result.setdefault('checks',[]).append(dict(stage=stage,evidence=deepcopy(evidence)));x.save()
        return after

    def record(label,state):
        # Bypass any subclass validation to preserve the REAL candidate first.
        return OwnedSession.snapshot(x,('growth_once_' if cycle_index is None else 'growth_cycle_'+str(cycle_index)+'_')+label+'_candidate_unvalidated',state)

    def wait_operation(kind,body,before,timeout=12):
        end=hooks.clock()+timeout*1000
        while True:
            s=x.state();op=(s.get('world') or {}).get('pet_operation')
            if op and op.get('request_id')==body['request_id'] and op.get('status')!='pending':
                record(kind,s);context(s,initial,map_id=map_id)
                expected=dict(kind='pet_'+kind,request_id=body['request_id'],epoch=before['epoch'],
                    pocket_slot=1,active_slot=0,source_generation=body['expected_source']['generation'],status='confirmed')
                require(strict_equal(op,expected),'Unconfirmed/partial pet transaction; never retry')
                one_command(before,s,0x8d if kind=='summon' else 0x8c)
                checked(kind,before,s,body)
                return s
            if hooks.clock()>=end:
                record(kind+'_timeout',s);raise AssertionError('Pet result unknown; no retry')
            context(s,initial,map_id=map_id);p.wait_for_timeout(100)

    def pet_action_attempt(kind,before):
        require(not recall_only or kind=='recall','Recall-only rejects non-recall action')
        # Preserve the original observation before UI work; never reuse it as
        # the request source after panel/select/preview may have received BD.
        record('before_'+kind+'_ui_prepare',before)
        x.panel('pets')
        if kind=='summon':
            p.locator('#pet-summon-source').select_option('1');p.locator('#pet-summon-target').select_option('0')
            selector,path='#pet-summon-confirm',SUMMON
        else:
            p.locator('#pet-recall-source').select_option('0')
            require('当前首空口袋槽 1' in p.locator('#pet-recall-preview').text_content(),'Current normal first-empty preview required')
            selector,path='#pet-recall-confirm',RECALL
        before=x.state()
        record('before_'+kind,before)
        context(before,initial,map_id=map_id)
        if kind=='summon':
            expected=dict(epoch=before['epoch'],pocket_slot=1,active_slot=0,
                expected_source=deepcopy(before['world']['pets']['1:1']),expected_target=None)
        else:
            require(next(i for i in range(20) if '1:'+str(i) not in before['world']['pets'])==1,
                    'Current first empty pocket must be1')
            require(not before['world']['combat']['target'] and before['pending'] is None,
                    'No recall while combat/movement unresolved')
            expected=dict(epoch=before['epoch'],active_slot=0,expected_source=deepcopy(before['world']['pets']['0:0']))
        checked('before_'+kind,before,before,expected)
        count=len(x.report['requests'])
        reply=x.click(selector,path,expected,fresh=True)
        require(len(x.report['requests'])==count+1,'Exactly one pet HTTP intent required')
        request=x.report['requests'][-1];body=deepcopy(request['body'])
        require(request['path']==path and type(request.get('http_status')) is int and request['http_status']==200
                and strict_equal({k:v for k,v in body.items() if k!='request_id'},expected), 'One exact current pet HTTP200')
        result[kind]=dict(before=deepcopy(before),body=body,reply=deepcopy(reply));x.save()
        after=wait_operation(kind,body,before);result[kind]['after']=deepcopy(after);x.save();return after

    def pet_action(kind,before):
        for attempt in range(3):
            count=len(x.report['requests'])
            refreshes=len(x.report.get('unsent_recall_source_refreshes',[]))
            try:
                return pet_action_attempt(kind,before)
            except UnsentRecallSourceChanged:
                require(recall_only and kind=='recall' and x.armed is None
                        and len(x.report['requests'])==count and not x.report['errors']
                        and not x.report.get('dispatch_business') and 'recall'not in result,
                        'Cannot refresh an armed, attempted or uncertain recall')
                require(len(x.report.get('unsent_recall_source_refreshes',[]))==refreshes+1,
                        'Only a recorded full root proof permits an unsent preparation')
                require(attempt<2,'Natural BD source did not stabilize in three unsent preparations')
                before=x.state()
                # Rebuild from normal UI and a new complete proof; never change
                # the recorded old body or reuse an operation ID.

    try:
        record('fresh',initial);checked('fresh',initial,initial)
        summoned=initial if prepared_active else pet_action('summon',initial)
        ready_for_attack=(not (wounded023_growth or recovery_only) or _recover_before_attack(
            x,hooks,summoned,checked,record,result,timeout_ms=240000 if recovery_only else 150000))
        if not recall_only and not recovery_only and ready_for_attack:
            x.panel('battle')
            p.locator('#member-selection [aria-label="选择移动与普通攻击成员"] button').nth(2).click()
            prepared=prepare_growth_attack(x,hooks,summoned,initial,checked,record,result,candidate,map_id=map_id)
            if prepared is not None:
                before,body,binding,diagnostic=prepared
                record('before_attack',before);checked('before_attack',before,before,body)
                result['attack']=dict(before=deepcopy(before),body=deepcopy(body),binding=deepcopy(binding),geometry=deepcopy(diagnostic))
                x.save();count=len(x.report['requests']);reply=x.click('#battle-attack',ATTACK,body)
                require(len(x.report['requests'])==count+1 and x.report['requests'][-1]['path']==ATTACK
                        and strict_equal(x.report['requests'][-1]['body'],body)
                        and type(x.report['requests'][-1].get('http_status')) is int and x.report['requests'][-1]['http_status']==200
                        and type(reply) is dict and reply.get('sent') is True,'Unique current attack HTTP200/senttrue required')
                result['attack_count']=1;result['attack']['reply']=deepcopy(reply);x.save()
                deadline=hooks.clock()+20000
                while True:
                    after=x.state();record('attack_poll',after);checked('attack_observation',before,after,body)
                    events=hooks.events(after)
                    batch=settlement_batch(after,events,binding=binding,floor=before['last_event_id'],
                        initial_gold=before['world']['player']['gold'],initial_sp=before['world']['skill_points'],map_id=map_id)
                    owner_b6=any(e['epoch']==before['epoch'] and before['last_event_id']<e['id']<=after['last_event_id']
                        and e['type']=='player_growth' and 'experience' in e for e in events)
                    pet_b6=any(e['epoch']==before['epoch'] and before['last_event_id']<e['id']<=after['last_event_id']
                        and e['type']=='owner_pets' and e.get('opcode')==0xb6 for e in events)
                    if terminal(after,binding,map_id=map_id) and batch and batch['complete'] and owner_b6 and pet_b6:
                        rows=hooks.rows(after);one_command(before,after,0x7a)
                        progression=threshold_proof(before,after,rows,map_id=map_id)
                        proof=hooks.settle(deepcopy(before),deepcopy(after),deepcopy(body),deepcopy(rows),deepcopy(events))
                        require(type(proof) is dict,'Complete root settlement/assets proof required')
                        result['attack'].update(after=deepcopy(after),batch=batch,progression=progression,proof=proof);x.save()
                        checked('settled',before,after,body);break
                    if hooks.clock()>=deadline:
                        raise AssertionError('20-second settlement unknown/incomplete; no resend or recall')
                    p.wait_for_timeout(100)
            else:
                result['no_current_reachable_target']=True;x.save()
        hooks.wait_idle()  # Actual UI observation; never a server-arrival assertion.
        before=x.state();record('before_recall_observation',before)
        checked('recall_eligibility',summoned,before)
        recalled=pet_action('recall',before)
        require(set(recalled['world']['pets'])=={f'1:{i}' for i in range(6)},'Six pockets restored by real recall only')
        checked('complete',initial,recalled)
        actual=x.report['requests'][request_floor:]
        require([r['path'] for r in actual]==(([] if prepared_active else [SUMMON])+([ATTACK] if result['attack_count'] else [])+[RECALL]),
                'Only reviewed summon/singleattack/recall intents')
        result.update(status='business_segment_observed',normal_logout_owned_by_root=True,persistence_verified=False)
        x.save();return deepcopy(result)
    except Exception as error:
        result.update(status='failed_no_retry',root_cleanup_required=True,error_type=type(error).__name__)
        # No automatic business cleanup: root owns normal logout/unknown outcome.
        x.save();raise
