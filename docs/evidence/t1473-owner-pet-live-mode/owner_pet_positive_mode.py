# T1473 append-only candidate for test_self_effect_family_live.py.
# Not a standalone driver; no main, login, recovery, close or default mode.
OWNER_PET_POSITIVE_POSTS = ('/api/login', '/api/characters/select',
                          '/api/skill/owner-pet-positive', '/api/logout')
OWNER_PET_POSITIVE_EXTRA = (
    __file__, 'gateway/owner_pet_positive_intent.py',
    'tests/browser/test_pet_target_live.py', 'tests/browser/counter_learning_assets.py',
    'tests/browser/dye807_assets.py', 'docs/tasks/T1468-owner-pet-positive-contract.md')


def owner_pet_positive_equal(left, right):
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


def owner_pet_positive_http_budget(requests, *, cast=False, final=False):
    wanted = 4 if final else 3 if cast else 2
    require(type(requests) is list and len(requests) == wanted
            and [r['path'] for r in requests] == list(OWNER_PET_POSITIVE_POSTS[:wanted])
            and all(type(r.get('http_status')) is int and r['http_status'] == 200 for r in requests),
            'Only original login/select, one owner-pet cast and root normal logout')
    require(owner_pet_positive_equal(requests[0]['body'], {'select_character': True}), 'Exact owned login')
    selected = requests[1]['body']
    require(set(selected) == {'epoch', 'selection_id', 'slot', 'name'}
            and type(selected['slot']) is int and selected['slot'] == 0
            and selected['name'] == 'arlen1707'
            and all(type(selected[k]) is int and selected[k] > 0 for k in ('epoch', 'selection_id')),
            'Root must have selected the exact owned slot0')
    if final: require(requests[-1]['body'] == {}, 'Normal empty logout body')


def owner_pet_positive_target(state):
    from owner_pet_positive_intent import PROFILE as owned_profile
    from test_pet_target_live import origin_bytes
    w = state.get('world') or {}; p = w.get('player') or {}
    require(state.get('phase') == 'online' and state.get('ready') is True
            and state.get('connected') is True and state.get('pending') is None
            and type(state.get('epoch')) is int and state['epoch'] > 0
            and type(state.get('entry_generation')) is int and state['entry_generation'] > 0,
            'Complete current entry required')
    require(w.get('map') == '057' and p.get('name') == 'arlen1707'
            and type(p.get('type')) is int and p['type'] == 0
            and type(p.get('entity_id')) is int and 0 <= p['entity_id'] <= 1023,
            'Exact owned slot0/057 role required')
    require(all(w.get(k) is True for k in ('pets_snapshot_complete', 'skills_snapshot_complete',
            'quests_snapshot_complete', 'synthesis_techniques_complete')) and len(w['pets']) == 8,
            'Complete eight-pet and asset sections required')
    require(owner_pet_positive_equal(state.get('owner_pet_positive_capability'), owned_profile),
            'Exact trusted current owner2/7 own-pet capability required')
    require([r for r in w['skills'] if r['skill'] == 2] == [dict(skill=2, level=7, allocated_sp=60)],
            'Exact already learned2/7; no learning or allocation')
    require(type(p.get('stats')) is list and len(p['stats']) == 14
            and all(type(v) is int and 0 <= v <= 65535 for v in p['stats'])
            and 0 < p['hp'] == p['stats'][10] <= p['max_hp'] == p['stats'][12]
            and 0 <= p['stats'][11] <= p['stats'][13], 'Full living owner stats')
    require(not w['pickup_pending'] and not w['combat']['target'], 'Peaceful idle only')
    require({k for k,v in w['pets'].items() if v['storage'] == 0} == {'0:0','0:1','0:2'},
            'Existing three active pets; no summon/recall substitution')
    pet = w['pets']['0:0']; origin_bytes(pet)
    require(type(pet['storage']) is int and pet['storage'] == 0
            and type(pet['slot']) is int and pet['slot'] == 0
            and type(pet['resource']) is int and pet['resource'] == 543
            and type(pet['level']) is int and pet['level'] == 200
            and type(pet['generation']) is int and pet['generation'] > 0
            and pet['stats_current'] is True and type(pet['variant']) is int and pet['variant'] == 0
            and len(pet['stats']) == 14 and all(type(v) is int and 0 <= v <= 65535 for v in pet['stats'])
            and 0 < pet['hp'] == pet['stats'][10] <= pet['max_hp'] == pet['stats'][12]
            and 0 <= pet['stats'][11] <= pet['stats'][13], 'Same current living active0/543')
    positions = []
    for slot, generation in ((0,0),(1,pet['generation'])):
        found = [m for m in state['latest'] if type(m.get('slot')) is int and m['slot'] == slot]
        require(len(found) == 1, 'Unique current owner/target motion')
        m = found[0]
        require(type(m.get('generation')) is int and m['generation'] == generation
                and m.get('position_valid') is True and not m.get('position_requires_resync',False),
                'Current untainted owner/target position')
        for cell in (m['cell'],m['target']):
            require(type(cell) is list and len(cell) == 2
                    and all(type(v) is int and 0 <= v <= 255 for v in cell), 'Exact current grid coordinates')
        require(m['cell'] == m['target'], 'No skill while owner or target is moving')
        positions.append(m['cell'])
    require(max(abs(a-b) for a,b in zip(*positions)) <= 8, 'Current target beyond skill distance')
    return dict(kind=0, id=p['entity_id'], entry_generation=state['entry_generation'],
                generation=pet['generation'], resource=543, level=200)


def owner_pet_positive_proof(before, after, body, rows):
    """Independent same-entry raw double proof; full other assets need the guard.

    Replay ordinals are local, never gateway RX sequence or protocol ACK IDs.
    Owner nonvitals/points/budget stay exact; natural increases remain observed.
    """
    import uuid
    from counter_learning_assets import prefix, clock
    from owner_pet_positive_intent import OwnerPetPositive
    target = owner_pet_positive_target(before)
    require(owner_pet_positive_equal(owner_pet_positive_target(after),target)
            and after['epoch'] == before['epoch'] and after['retry'] == before['retry']
            and 0 <= clock(after['bridge_ms'])-clock(before['bridge_ms']) <= 180000,
            'Same owner/target generation and bounded actual interval required')
    require(type(body) is dict and set(body) == {'epoch','request_id','expected','target'}, 'Exact operation body')
    rid = body['request_id']; require(type(rid) is str and str(uuid.UUID(rid)) == rid, 'Canonical request UUID')
    mp = before['world']['player']['stats'][11]
    require(owner_pet_positive_equal(body, dict(epoch=before['epoch'],request_id=rid,
            expected=dict(skill=2,level=7,mp=mp),target=target)), 'Actual request bound to complete preimage')
    old = prefix(before,rows); selected = prefix(after,rows)
    require(owner_pet_positive_equal(selected[:len(old)],old), 'Previously captured RX prefix changed')
    operation = OwnerPetPositive(rid,target,0,mp=mp,max_mp=before['world']['player']['stats'][13])
    role = deepcopy(before['world']['player']); deltas=[]; alarms=[]
    interval = [r for r in selected if r['received_ms'] > before['bridge_ms']]
    for ordinal,row in enumerate(interval,1):
        b = bytes.fromhex(row['data'])
        if b[0] in (0xbc,0xbd) and len(b)>1 and b[1] == 3:
            prior = deepcopy(role['stats'])
            if b[0] == 0xbc:
                parsed = haste_bc(b)
                require(parsed['free_points'] == role['free_points'] and parsed['budget'] == role['budget'],
                        'Owner BC free points/budget changed')
                values = parsed['stats']
            else:
                require(len(b) == 5 and b[2] < 14, 'Exact owner BD required')
                values=deepcopy(prior); values[b[2]]=int.from_bytes(b[3:],'little')
            require(all(values[i] == prior[i] for i in range(14) if i not in (10,11))
                    and prior[10] <= values[10] <= values[12], 'Owner nonvitals or HP changed unexpectedly')
            decreased = values[11] < prior[11]
            if decreased:
                require(prior[11]-values[11] == 60 and not any(d['debit'] for d in deltas),
                        'Only one adjacent owner60MP debit')
            require(0 <= values[11] <= values[13], 'Owner MP exceeds actual maximum')
            operation.observe_stats(dict(enumerate(values)),ordinal)
            role['stats']=values;role['hp']=values[10]
            if 'mp' in role:role['mp']=values[11]
            deltas.append(dict(replay_sequence=ordinal,raw=deepcopy(row),before=prior,after=deepcopy(values),debit=decreased))
        elif b[0] == 0x99:
            parsed = skill_alarm(b)
            require(not alarms and owner_pet_positive_equal(parsed,dict(caster_kind=3,target_kind=0,
                    target_id=target['id'],skill=2,raw_result=1)), 'Unique matching successful99 required')
            operation.observe_alarm(parsed,ordinal)
            alarms.append(dict(replay_sequence=ordinal,raw=deepcopy(row),parsed=parsed))
        else:
            operation.observe_other(ordinal)  # No45/petMP/current67 can supply this proof.
    expected = operation.public(); actual = after['world'].get('skill_operation') or {}
    require(expected['status'] == 'result_observed' and len(alarms) == 1
            and sum(d['debit'] for d in deltas) == 1, 'Actual owner MP and success99 both required')
    require(set(actual) <= set(expected)|{'epoch','started_ms','prior_session'}
            and owner_pet_positive_equal({k:actual.get(k) for k in expected},expected)
            and type(actual.get('epoch')) is int and actual['epoch'] == before['epoch']
            and actual.get('prior_session',False) is False, 'Exact current public double receipt')
    require(owner_pet_positive_equal(role['stats'],after['world']['player']['stats'])
            and role['free_points'] == after['world']['player']['free_points']
            and role['budget'] == after['world']['player']['budget'], 'Final owner fields not explained by original interval')
    return dict(before=deepcopy(before),after=deepcopy(after),body=deepcopy(body),receipt=deepcopy(actual),
                raw=dict(owner_deltas=deltas,success99=alarms,sequence_kind='local_replay_only',effect_observed=False))


def run_owner_pet_positive(x, raw, *, assets):
    """Root has already selected/adopted slot0. Return final; root owns close.

    REQUIRED dependency: independently reviewed full same-entry asset guard.
    No default guard, historical866 bridge, login, resync, close or CLI here.
    """
    import time
    from dye807_assets import command_writes, heartbeat_count, heartbeat_progress
    require(assets is not None and callable(getattr(assets,'observe',None))
            and callable(getattr(assets,'cast_proof',None)), 'Reviewed complete asset guard required before all actions')
    require(not getattr(x,'_owner_pet_positive_mode_started',False), 'Owner-pet mode cannot be replayed')
    x._owner_pet_positive_mode_started=True
    require(type(x.report.get('raw_offset')) is int and x.report['raw_offset'] >= 0,
            'Root must freeze the complete pre-entry original RX offset')
    offset=x.report['raw_offset'];started=time.monotonic();cast=False;p=x.page
    def remaining():
        left=180-(time.monotonic()-started);require(left>0,'One-shot180s mode budget exhausted');return left
    def wait_ui(expr,**kwargs):return p.wait_for_function(expr,timeout=min(15000,remaining()*1000),**kwargs)
    first=x.snapshot('owner_pet_positive_fresh');entry=first['epoch'];target=owner_pet_positive_target(first)
    counts=command_writes(first);heartbeat_count(first,limit=7)
    require(counts=={'zone:send:100':1,'zone:send:105':1},'Fresh entry must have no business writes')
    previous=first
    def check(state):
        nonlocal previous
        remaining();require(not x.report['errors'],'Browser/guard error; no continuation')
        owner_pet_positive_http_budget(x.report['requests'],cast=cast)
        require(state['epoch']==entry and state['retry']==first['retry']
                and owner_pet_positive_equal(owner_pet_positive_target(state),target), 'No unexpected recovery/target change')
        expected=dict(counts)
        if cast:expected['zone:send:152']=1
        require(command_writes(state)==expected,'Only one actual98 permitted')
        heartbeat_progress(previous,state,limit=7)
        observation=assets.observe(state,single7_rows(raw,offset),requests=x.report['requests'])
        require(type(observation)is dict and type(observation.get('epoch'))is int
                and observation['epoch']==entry and observation.get('full_assets_verified')is True,
                'Independent full asset observation required')
        x.report.setdefault('owner_pet_positive_assets',[]).append(deepcopy(observation));x.save()
        previous=deepcopy(state);return state
    check(first)
    x.panel('skills');wait_ui('() => !!window.ownerPetPositiveUI')
    p.locator('#owner-pet-positive-target').select_option('0')
    p.locator('#owner-pet-positive-select').click();x.shot('owner-pet-positive-preview')
    posts=len(x.report['requests']);p.locator('#owner-pet-positive-cancel').click()
    require(len(x.report['requests'])==posts,'Preview cancellation sent a POST')
    check(x.snapshot('owner_pet_positive_cancelled'));x.report['owner_pet_positive_cancel_zero_POST']=True
    p.locator('#owner-pet-positive-select').click()
    before=check(x.snapshot('owner_pet_positive_before_cast'));mp=before['world']['player']['stats'][11]
    require(mp>=60,'Current ownerMP cannot fund60; no retry')
    body=dict(epoch=entry,expected=dict(skill=2,level=7,mp=mp),target=target)
    wait_ui('() => !document.getElementById("owner-pet-positive-confirm").disabled')
    x.click('#owner-pet-positive-confirm','/api/skill/owner-pet-positive',body,fresh=True)
    cast=True;request=deepcopy(x.report['requests'][-1]['body'])
    def done(s):
        op=(s.get('world')or{}).get('skill_operation')or{}
        return s['epoch']!=entry or (op.get('request_id')==request['request_id']
                and op.get('status')in('result_observed','unconfirmed','conflict'))
    result=x.wait(done,timeout=min(15,remaining()))
    x.snapshot('owner_pet_positive_result_candidate',result)  # Persist before validating.
    proof=owner_pet_positive_proof(before,result,request,single7_rows(raw,offset))
    independent=assets.cast_proof(before,result,request,single7_rows(raw,offset))
    require(owner_pet_positive_equal(independent,proof),'Independent full receipt proof differs')
    assets.cast=deepcopy(proof)
    x.report['owner_pet_positive_receipt']=deepcopy(proof);check(result)
    wait_ui('id => window.ownerPetPositiveUI.operation?.request_id===id && window.ownerPetPositiveUI.operation.status==="result_observed"',arg=request['request_id'])
    x.shot('owner-pet-positive-result-observed')
    final=check(x.snapshot('owner_pet_positive_before_root_close'))
    x.report.update(owner_pet_positive_observed=True,owner_pet_positive_effect_verified=False,
                    owner_pet_positive_persistence_verified=False)
    x.save();return final
