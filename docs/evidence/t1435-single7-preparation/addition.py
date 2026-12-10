# T1435: explicit slot2 single7 scenario; historical functions remain unchanged.
SINGLE7_PROFILE = dict(skill=7,level=1,target='self',mp_cost=10,effect=5,cooldown_ms=3000,duration_ms=3300)
SINGLE7_POSTS = ('/api/login','/api/characters/select','/api/skills/allocate',
                '/api/skill/self-effect','/api/resync','/api/logout')
SINGLE7_EXTRA = (__file__,'tests/unit/test_single7_live_driver.py',
                 'tests/browser/single7_assets.py','tests/unit/test_single7_assets.py',
                 'tests/browser/counter_learning_assets.py',
                 'docs/tasks/T1433-single7-allocation-self-cast.md',
                 'docs/evidence/t697-current-config-02.json','docs/evidence/t412-skill-allocation-configuration-01.json')


def single7_http_budget(requests, *, final=False):
    paths=tuple(r['path'] for r in requests)
    require(paths==SINGLE7_POSTS[:len(paths)] and len(paths)<=6 and (not final or len(paths)==6),
            'Only single7 allocation/cast/completed recovery and normal close permitted')


def single7_rows(raw, offset):
    require(type(offset)is int and offset>=0 and raw.is_file() and raw.stat().st_size>=offset,
            'Original non-authentication RX capture required')
    with raw.open('rb') as f:f.seek(offset);data=f.read(32*1024*1024+1)
    require(len(data)<=32*1024*1024 and (not data or data.endswith(b'\n')),'Bounded complete RX lines required')
    return [json.loads(line) for line in data.splitlines() if line.strip()]


def single7_packet_interval(state, rows, before):
    from counter_learning_assets import prefix
    return [bytes.fromhex(r['data'])for r in prefix(state,rows)if r['received_ms']>before['bridge_ms']]


def single7_allocation_intent(s):
    require([v for v in s['world']['skills'] if v['skill']==7]==[dict(skill=7,level=0,allocated_sp=0)]
            and type(s['world']['skill_points'])is int and s['world']['skill_points']>=5
            and s['skill_allocation_capabilities']['skills']['7']==dict(skill=7,max_level=5,thresholds=[5,12,22,35,50]),
            'Fresh learned7lv0/current trusted allocation profile required')
    require(SINGLE7_PROFILE in s['self_effect_capabilities']['profiles'],'Exact trusted self7lv1 profile required')
    return dict(epoch=s['epoch'],skill=7,points=5,
                expected=dict(level=0,allocated_sp=0,skill_points=s['world']['skill_points']))


def run_single7(x, raw):
    """Explicit root-owned slot2 mode; no independent CLI/login/transport stack."""
    import time
    from single7_assets import SingleSevenAssets,allocation_proof,cast_proof
    started=time.monotonic();p=x.page
    require(raw.is_file(),'Original capture must exist before login')
    offset=raw.stat().st_size
    def remaining():
        left=180-(time.monotonic()-started);require(left>0,'Single7 fixed180s exhausted');return left
    def wait(predicate, timeout=40):return x.wait(predicate,timeout=min(timeout,remaining()))
    def wait_ui(expression, **kwargs):
        return p.wait_for_function(expression,timeout=min(20000,remaining()*1000),**kwargs)
    p.goto(ORIGIN+'/',wait_until='domcontentloaded')
    wait_ui('() => window.worldPreview?.live && window.gameplay && window.selfEvasionUI && window.skillAllocationUI')
    x.select_owned_character(2,'1707120702')
    s=wait(existing_ready);x.snapshot('fresh_entry',s)
    guard=SingleSevenAssets(s,single7_rows(raw,offset))
    entry=s['epoch'];actor=s['world']['player']['entity_id'];counts=deepcopy(s['packet_counts'])
    allocated=cast=0
    send_budget({},s,recovered=True);single7_allocation_intent(s)
    x.report.update(single7_profile=deepcopy(SINGLE7_PROFILE),single7_assets=[],single7_fresh_proof=deepcopy(guard.fresh))
    def check(state, *, recovered=False):
        remaining();require(not x.report['errors'],'Browser/guard errors; no continuation')
        single7_http_budget(x.report['requests']);current(state,entry)
        send_budget(counts,state,allocated=allocated,cast=cast,recovered=recovered)
        observation=guard.observe(state,single7_rows(raw,offset),requests=x.report['requests'])
        x.report['single7_assets'].append(deepcopy(observation));x.save();return state
    check(s)
    require(p.locator('#skills-panel').is_hidden(),'Fresh normal skills panel must be closed')
    p.locator('#skills-toggle').focus();p.keyboard.press('i')
    require(p.locator('#skills-panel').is_visible(),'Normal I skills panel missing')
    p.locator('#skill-allocation-select').select_option('7');p.locator('#skill-allocation-points').fill('5')
    wait_ui('() => window.skillAllocationUI.choice?.skill===7 && window.skillAllocationUI.choice.points===5 && !document.getElementById("skill-allocation-confirm").disabled')
    posted=len(x.report['requests']);x.shot('single7-allocation-preview');p.locator('#skill-allocation-cancel').click()
    require(len(x.report['requests'])==posted,'Allocation preview/cancel sent POST')
    check(x.snapshot('single7_allocation_cancelled'));x.report['single7_allocation_cancel_zero_POST']=True
    p.locator('#skill-allocation-select').select_option('7');p.locator('#skill-allocation-points').fill('5')
    before=check(x.snapshot('single7_before_allocation'));body=single7_allocation_intent(before)
    x.click('#skill-allocation-confirm','/api/skills/allocate',body,fresh=True)
    allocated=1;request=deepcopy(x.report['requests'][-1]['body'])
    s=wait(lambda z:z['epoch']!=entry or terminal(z,'skill_allocation_operation') and z['skill_allocation_operation'].get('request_id')==request['request_id'])
    x.snapshot('single7_allocation_result',s);current(s,entry)
    guard.allocation=allocation_proof(before,s,request,single7_rows(raw,offset))
    x.report['single7_allocation_receipt']=deepcopy(guard.allocation);check(s)
    wait_ui('id => window.skillAllocationUI.operation?.request_id===id && window.skillAllocationUI.operation.status==="confirmed" && !window.skillAllocationUI.busy',arg=request['request_id'])
    x.shot('single7-allocation-confirmed')
    p.locator('#self-evasion-choice').select_option('7:1')
    wait_ui('() => window.selfEvasionUI.gate()==="" && !window.selfEvasionUI.busy')
    check(x.state());posted=len(x.report['requests'])
    p.locator('#self-evasion-select').click();x.shot('single7-cast-preview');p.locator('#self-evasion-cancel').click()
    require(len(x.report['requests'])==posted,'Cast preview/cancel sent POST')
    check(x.snapshot('single7_cast_cancelled'));x.report['single7_cast_cancel_zero_POST']=True
    p.locator('#self-evasion-select').click()
    before=check(x.snapshot('single7_before_cast'));mp=before['world']['player']['stats'][11]
    require(type(mp)is int and mp>=10 and p.evaluate('window.selfEvasionUI.preview?.mp')==mp,'Current MP/preview mismatch; no cast')
    cast_before=deepcopy(before)
    x.click('#self-evasion-cast','/api/skill/self-effect',dict(epoch=entry,expected=dict(skill=7,level=1,mp=mp)),fresh=True)
    cast=1;request=deepcopy(x.report['requests'][-1]['body'])
    s=wait(lambda z:z['epoch']!=entry or terminal(z,'skill_operation',world=True) and z['world']['skill_operation'].get('request_id')==request['request_id'])
    x.snapshot('single7_cast_result',s);current(s,entry)
    guard.cast=cast_proof(before,s,request,single7_rows(raw,offset))
    x.report['single7_cast_receipt']=deepcopy(guard.cast)
    rawproof=existing_proofs(single7_packet_interval(s,single7_rows(raw,offset),cast_before),actor,SINGLE7_PROFILE,mp)
    x.report['single7_raw_proofs']=rawproof;check(s)
    wait_ui('id => window.selfEvasionUI.operation?.request_id===id && window.selfEvasionUI.operation.status==="confirmed" && !window.selfEvasionUI.busy',arg=request['request_id'])
    x.shot('single7-cast-confirmed')
    # Deadline only bounds waiting: original current-owner45 action1 must end it.
    s=wait(lambda z:z['epoch']!=entry or 5 in check(z)['world']['skill_effects']['known_absent'],timeout=20)
    x.snapshot('single7_effect_ended',s);check(s)
    rawproof=existing_proofs(single7_packet_interval(s,single7_rows(raw,offset),cast_before),actor,SINGLE7_PROFILE,mp)
    rawproof['end45']=existing_effect(single7_packet_interval(s,single7_rows(raw,offset),cast_before),actor,SINGLE7_PROFILE,1)
    require(rawproof['end45'] and not s['world']['skill_effects']['effects'],'Actual owner45 end missing; no recovery')
    x.report['single7_raw_proofs']=rawproof;x.report['single7_server_effect_end_verified']=True;x.save()
    posted=len(x.report['requests']);p.reload(wait_until='domcontentloaded')
    wait_ui('() => window.worldPreview?.live.ready && window.selfEvasionUI?.bound() && window.skillAllocationUI')
    s=check(x.snapshot('single7_reloaded'))
    require(len(x.report['requests'])==posted,'Hard refresh sent POST')
    require(s['world']['skill_operation']['request_id']==request['request_id'] and s['world']['skill_operation']['status']=='confirmed','Refresh lost exact cast receipt')
    x.report['single7_reload_zero_POST']=True;x.shot('single7-refreshed')
    s=check(x.snapshot('single7_before_recovery'));old=entry
    x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e => window.worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s=wait(lambda z:existing_ready(z) and z['epoch']>old,timeout=60);entry=s['epoch']
    x.snapshot('recovered',s);check(s,recovered=True)
    x.report['single7_recovery_verified']=True;x.shot('single7-recovered')
    check(x.snapshot('single7_before_close'),recovered=True);x.close();single7_http_budget(x.report['requests'],final=True)
    remaining();require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser errors/source drift')
    require(x.report.get('ended_offline')is True and x.report.get('normal_close_verified')is True,'Normal owned close required')
    x.report.update(status='passed',source_hashes_stable=True,protected_assets_verified=True,
                    persistence_verified=False,single7_selected_save_verified=False)
    x.save()

