"""Opt-in one original11/lv1 cast; shared login/move/snapshot/logout transport.
No retries for random outcomes or attempts to manufacture a multi-target sample.
"""
import argparse
from copy import deepcopy
import hashlib,json,subprocess,sys
from live_owned_session import ROOT,ORIGIN,OwnedSession,require,stable_assets,source_hashes
from test_pet_heal_live import complete,writes
from test_fireball_live import prepare_monster_target,differences
EXTRA=(__file__,'tests/browser/test_fireball_live.py','tests/browser/test_pet_heal_live.py','docs/evidence/t774-area-stun-config-01.json')
PROFILE=dict(skill=11,level=1,target='monster',mp_cost=110,max_distance=4,target_range=4,cooldown_ms=6000,duration_ms=4500)
NO_CENTER='No fresh stationary area center in range; no cast'

def recoverable_selection(error):
    return str(error)==NO_CENTER

def assets(world):
    result=stable_assets(world)
    result['initial_44']=deepcopy(world['initial_sections']['0x44'])
    result['synthesis_techniques']=deepcopy(world['synthesis_techniques'])
    return result

def check_cast_counts(before,after):
    require(after['epoch']==before['epoch'],'Original cast entry lost; unique actual98 unverified')
    expected=writes(before);expected['zone:send:152']=expected.get('zone:send:152',0)+1
    require(writes(after)==expected,'Actual cast writes differ from exactly one98')

def select(s):
    require(complete(s) and s.get('area_stun_capability')==PROFILE,'Fresh fixed area capability required')
    w=s['world'];owner=next(u for u in s['latest'] if u['slot']==0)
    require(owner.get('position_valid') is True and owner['cell']==owner['target'] and not owner.get('position_requires_resync'),'Fresh stationary owner required')
    require(any(r['skill']==11 and r['level']==1 for r in w['skills']) and w['player']['stats'][11]>=110,'Current learned skill and MP required')
    # This is a test-scope guard, not a replacement for the original PK mask.
    require(not any(e.get('kind') in (0,1,2,3) and e.get('id')!=w['player']['entity_id'] for e in w['entities'].values()),'Other players or their pets visible; do not area cast')
    living=[e for e in w['entities'].values() if e.get('kind')==4 and e.get('status')!=1 and e.get('hp',0)>0]
    require(not any(4 in (m.get('skill_observations')or{}).get('active_skills',[]) or (m.get('area_skill_observations')or{}).get('reported_success') for m in living),'Existing observed effect; do not reset observations to select a center')
    rows=[]
    for e in living:
        if not 0<=e['id']<=1023 or ('target' in e and e['target']!=e['cell']) or ('target' not in e and 'deadline' in e):continue
        distance=max(abs(a-b) for a,b in zip(owner['cell'],e['cell']))
        if distance>4:continue
        nearby=[m for m in living if all(c-4<=v<c+4 for c,v in zip(e['cell'],m['cell']))]
        if any(4 in (m.get('skill_observations')or{}).get('active_skills',[]) or (m.get('area_skill_observations')or{}).get('reported_success') for m in nearby):continue
        rows.append((-len(nearby),distance,e['id'],e))
    require(rows,NO_CENTER)
    return min(rows,key=lambda r:r[:3])[3]

def proofs(rows,epoch,source,target,before_mp):
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from area_skill import area_stun_result
        from skill_effects import skill_effects
        result=[];debits=[];ends=[];last=before_mp
        for i,row in enumerate(rows):
            if row['epoch']!=epoch:continue
            b=bytes.fromhex(row['data'])
            if b[0]==0x95:
                a=area_stun_result(b)
                if (a['source_kind'],a['source_id'],a['target_kind'],a['target_id'])==(3,source,4,int(target['key'][2:])):result.append(dict(index=i,parsed=a))
            value=None
            if len(b)==5 and b[:3]==b'\xbd\x03\x0b':value=int.from_bytes(b[3:5],'little')
            elif len(b)==31 and b[:2]==b'\xbc\x03':value=int.from_bytes(b[24:26],'little')
            if value is not None:
                if last-value==110:debits.append(dict(index=i,before=last,after=value))
                last=value
            if b[0]==0x45:
                a=skill_effects(b)
                if a['kind']==4 and a['action']==1 and any(e['skill']==11 for e in a['effects']):ends.append(dict(index=i,parsed=a))
        return dict(area_results=result,adjacent_mp_debits=debits,server_ends=ends)
    finally:sys.path.pop(0)

def run(x,raw):
    p=x.page;s=prepare_monster_target(x,select,recoverable_selection=recoverable_selection);require(p.evaluate('!!window.areaStunUI'),'Normal area UI missing')
    target=select(s);p.locator('#monster-list').select_option(target['key']);x.panel('skills')
    count=len(x.report['requests']);cancel_counts=writes(s);p.locator('#area-stun-select').click();x.shot('preview');p.locator('#area-stun-cancel').click()
    require(len(x.report['requests'])==count and writes(x.state())==cancel_counts,'Cancel sent a command');x.report['cancel_zero_POST']=True
    s=x.snapshot('before_cast');before=deepcopy(s);entry=s['epoch'];target=select(s);identity={k:target[k] for k in ('key','resource','entry_generation')};mp=s['world']['player']['stats'][11]
    p.locator('#monster-list').select_option(target['key']);p.locator('#area-stun-select').click();require(p.evaluate('areaStunUI.preview?.mp')==mp,'Preview changed; no cast retry')
    offset=raw.stat().st_size
    x.click('#area-stun-confirm','/api/skill/area-stun',dict(epoch=entry,expected=dict(skill=11,level=1,mp=mp),target=identity),fresh=True)
    request_id=next(q['body']['request_id'] for q in reversed(x.report['requests']) if q['path']=='/api/skill/area-stun')
    def terminal(s):
        op=(s.get('world')or{}).get('skill_operation')or{}
        return op.get('kind')=='area_stun' and op.get('request_id')==request_id and op.get('status')in('confirmed','rejected','unconfirmed','conflict')
    s=x.wait(terminal,timeout=15)
    op=deepcopy(s['world']['skill_operation']);x.report['cast_receipt']=op;x.snapshot('cast_result',s);x.shot('result')
    check_cast_counts(before,s);x.report['unique_actual98']=True
    require(op['epoch']==entry and op['target']==identity and op['expected']==dict(mp=mp,cost=110),'Receipt context or expected MP mismatch')
    if op['status']=='confirmed':
        associated=[r['target'] for r in op['results'] if r['raw_result']==1 and r.get('target')]
        def ended(s):
            if s['epoch']!=entry:return False
            for target in associated:
                e=(s.get('world')or{}).get('entities',{}).get(target['key'],{});o=e.get('area_skill_observations')or{}
                if e.get('entry_generation')!=target['entry_generation'] or o.get('target')!=target or not o.get('end_observed'):return False
            return True
        # No retry/extra cast if a previous longer server effect prevents a new end.
        try:
            s=x.wait(ended,timeout=12);x.report['associated_ends_observed']=len(associated)
        except AssertionError as error:
            if str(error)!='Timed out; result unknown; no resend':raise
            s=x.state();x.report['end_observation_incomplete']=True
        x.snapshot('end_observation',s);x.shot('ends')
    with raw.open('rb') as f:f.seek(offset);rows=[json.loads(line) for line in f if line.strip()]
    x.report['raw_proofs']=proofs(rows,entry,before['world']['player']['entity_id'],identity,mp);x.save()
    if op['status']=='confirmed':
        require(op['mp_observed'] and op['area_observed'] and op['raw_result']==1,'Receipt missing MP/95 flags')
        receipts=[{k:r[k] for k in ('kind','id','raw_result')} for r in op['results']]
        require(x.report['raw_proofs']['adjacent_mp_debits'] and any(r['parsed']['raw_result']==1 and r['parsed']['results']==receipts for r in x.report['raw_proofs']['area_results']),'Actual MP/95 list proof absent')
    check_cast_counts(before,s)
    if s['epoch']==entry and s['ready']:x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s=x.wait(lambda s:complete(s) and s['epoch']>entry,timeout=60);x.snapshot('recovered',s)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Recovery replayed a command')
    require(len([q for q in x.report['requests'] if q['path']=='/api/skill/area-stun'])==1,'More than one cast')
    require(all(not (e.get('area_skill_observations')or{}).get('reported_success') and not (e.get('area_skill_observations')or{}).get('end_observed') for e in s['world']['entities'].values()),'New entry inherited reports')
    x.report['recovery_no_replay']=True;x.shot('recovered');final=x.snapshot('pre_logout');x.report['asset_differences']=differences(assets(before['world']),assets(final['world']))
    x.report['owner_mp']={'before':mp,'cast_result':x.report['raw_proofs']['adjacent_mp_debits'],'recovered':final['world']['player']['stats'][11],'recovered_max':final['world']['player']['stats'][13]}
    x.close()
    require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser errors or source drift')
    x.report.update(status='observed_'+op['status']+'_requires_asset_review',source_hashes_stable=True);x.save()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--output',required=True);p.add_argument('--gateway-pid',type=int,required=True);a=p.parse_args()
    require(a.execute and a.gateway_pid>0,'Explicit root-owned execution required');out=(ROOT/a.output).resolve();require(out.parent==ROOT/'var' and out.name.startswith('t774-area-stun-actual'),'Fresh dedicated output');out.mkdir(exist_ok=False)
    r=dict(status='running',actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,ended_offline=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),limits=['Exactly one cast, no random-outcome retry.','Returned success is not proof of effect refresh; missing ends are explicit.','Full asset differences require root review; no SQL/Windows/PK proof.'])
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size if raw.exists()else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);r['browser']=browser.version;x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1050}),out,r,extra_sources=EXTRA)
        try:run(x,raw)
        except Exception as e:
            r.update(status='failed',failure={'type':type(e).__name__,'message':str(e)[:200] if type(e)is AssertionError else ''})
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as e:r['cleanup_error']=type(e).__name__
            if raw.exists():
                with raw.open('rb')as f:f.seek(offset);data=f.read()
                (out/'packets.ndjson').write_bytes(data);r['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save();browser.close()
    print(json.dumps({k:r.get(k)for k in('status','failure','ended_offline','cleanup_error')},ensure_ascii=False));return 0 if r['status'].startswith('observed_')else 1
if __name__=='__main__':raise SystemExit(main())
