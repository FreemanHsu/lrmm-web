"""Root opt-in: one 6/lv5 full-HP own-pet cast, normal UI and completed recovery.
No movement, summoning, combat, item use or automatic business retry.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import subprocess
import sys
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, stable_assets, source_hashes

EXTRA=(__file__, 'tests/unit/test_pet_heal_live_driver.py', 'docs/evidence/t713-pet-heal-config-01.json')

def complete(s):
    w=s.get('world') or {}
    return s.get('ready') and s.get('phase')=='online' and all(w.get(k) is True for k in
        ('pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete'))

def writes(s):
    return {k:v for k,v in s['packet_counts'].items() if k.startswith('zone:send:') and k!='zone:send:None' and v}

def protected_assets(world):
    value=stable_assets(world)
    # Active pets naturally recover HP/MP; all other decoded assets stay exact.
    for row in value['pets'].values():
        if row['storage']==0:row['stats'][10:12]=[None,None]
    return value


def extra_state(reference,state,mp_floor):
    before,w=reference['world'],state['world']
    require(before.get('synthesis_techniques_complete') is True and type(before.get('synthesis_techniques')) is list and
            type(before.get('initial_sections',{}).get('0x44')) is dict and w.get('synthesis_techniques_complete') is True and
            w.get('synthesis_techniques')==before.get('synthesis_techniques') and
            w.get('initial_sections',{}).get('0x44')==before.get('initial_sections',{}).get('0x44'),
            'Full44 techniques differ')
    mp=w['player']['stats'][11];maximum=w['player']['stats'][13]
    require(type(mp) is int and type(maximum) is int and mp_floor<=mp<=maximum,
            'MP outside consumed floor / natural regeneration bound')
    for key,p in before['pets'].items():
        if p['storage']!=0:continue
        q=w['pets'][key]
        require(q['hp']==q['stats'][10] and all(type(q['stats'][i]) is int and
                p['stats'][i]<=q['stats'][i]<=q['stats'][i+2] for i in (10,11)),
                'Active pet vitals decreased or exceeded natural recovery bound')


def choose(s):
    w=s['world'];owner=next(u for u in s['latest'] if u['slot']==0)
    require(owner.get('position_valid') is True and owner['cell']==owner['target'],'Owner must be stationary')
    require(any(r['skill']==6 and r['level']==5 for r in w['skills']) and w['player']['stats'][11]>=70,'Current learned skill and MP required')
    for p in sorted(w['pets'].values(),key=lambda p:(p['storage'],p['slot'])):
        if p['storage']!=0 or not p['stats_current'] or not 0<p['hp']==p['max_hp']:continue
        rows=[u for u in s['latest'] if u['slot']==p['slot']+1 and u['generation']==p['generation']]
        if len(rows)!=1:continue
        u=rows[0]
        if u.get('position_valid') is True and u['cell']==u['target'] and max(abs(a-b) for a,b in zip(owner['cell'],u['cell']))<=8:return p
    raise AssertionError('No current full-HP stationary own active pet in range; no business write')

def actual_proofs(rows,entry,slot,owner,mp,hp):
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from skill_cast import skill_alarm
        from pet_control import parse_pet_control
        packets=[bytes.fromhex(r['data']) for r in rows if r['epoch']==entry]
        target=[]
        for p in packets:
            if p[0] not in (0xbc,0xbd) or p[1]!=slot:continue
            e=parse_pet_control(p)
            if e['kind']=='active_stats' and e['stats'][10]==hp or e['kind']=='active_stat_delta' and e['index']==10 and e['value']==hp:target.append(p.hex())
        owner_mp=[p.hex() for p in packets if (len(p)==5 and p[:3]==bytes([0xbd,3,11]) and int.from_bytes(p[3:5],'little')==mp-70) or (len(p)==31 and p[:2]==bytes([0xbc,3]) and int.from_bytes(p[24:26],'little')==mp-70)]
        alarms=[p.hex() for p in packets if p[0]==0x99 and skill_alarm(p)==dict(caster_kind=3,target_kind=slot,target_id=owner,raw_result=1,skill=6)]
        require(target and owner_mp and alarms,'Actual pet HP / owner MP / matching99 missing')
        return dict(pet_hp=target,owner_mp=owner_mp,success99=alarms)
    finally:sys.path.pop(0)

def run(x,raw):
    p=x.page;p.goto(ORIGIN+'/',wait_until='domcontentloaded')
    p.wait_for_function('!!window.petHealUI && !!window.gameplay && !!window.worldPreview?.live')
    s=x.snapshot('fresh_gateway');require(s['phase']=='offline' and not s['connected'] and s['world'] is None,'Gateway occupied')
    x.click('#character-login','/api/login',{'select_character':True})
    s=x.wait(lambda s:s['phase']=='selecting');x.snapshot('actual_roster',s)
    rows=[r for r in s['character_selection']['characters'] if r['slot']==0 and r['name']=='arlen1707']
    require(len(rows)==1 and rows[0]['type']==0,'Owned roster differs')
    p.locator('#character-selection input[value="0"]').check()
    x.write('/api/characters/select',dict(epoch=s['epoch'],selection_id=s['character_selection']['selection_id'],slot=0,name='arlen1707'),lambda:p.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click())
    s=x.wait(complete);x.snapshot('fresh_entry',s);pet=choose(s)
    entry=s['epoch'];initial=deepcopy(s);reference=protected_assets(s['world']);counts=writes(s);extra_state(initial,s,70)
    require(not s['world']['combat']['target'] and not s['world']['pickup_pending'] and s['pending'] is None,'Peaceful idle required')
    p.wait_for_function('worldPreview.live.ready && petHealUI.bound()');x.panel('skills');p.locator('#pet-heal-choice').select_option(str(pet['slot']))
    n=len(x.report['requests']);p.locator('#pet-heal-select').click();x.shot('target-preview')
    p.locator('#pet-heal-cancel').click()
    require(len(x.report['requests'])==n and writes(x.state())==counts,'Cancel must send no command')
    x.report['cancel_zero_POST']=True
    s=x.snapshot('before_cast');require(s['epoch']==entry and protected_assets(s['world'])==reference,'Pre-cast assets changed')
    pet=choose(s);p.locator('#pet-heal-choice').select_option(str(pet['slot']));p.locator('#pet-heal-select').click()
    mp=s['world']['player']['stats'][11];target={k:pet[k] for k in ('slot','generation','resource')}
    expected=dict(skill=6,level=5,mp=mp,hp=pet['hp'],max_hp=pet['max_hp'])
    require(p.evaluate('petHealUI.preview.mp')==mp,'UI preimage changed; stop without resend')
    offset=raw.stat().st_size
    x.click('#pet-heal-confirm','/api/skill/heal-pet',dict(epoch=entry,expected=expected,target=target),fresh=True)
    s=x.wait(lambda s:s['epoch']!=entry or (s.get('world') or {}).get('skill_operation',{}).get('status') in ('confirmed','rejected','conflict','unconfirmed'))
    x.snapshot('cast_result',s);require(s['epoch']==entry,'Unexpected recovery; no further business write')
    op=s['world']['skill_operation']
    require(op['request_id']==x.report['requests'][-1]['body']['request_id'] and op['epoch']==entry and
            op['expected']==dict(mp=mp,hp=pet['hp'],max_hp=pet['max_hp'],cost=70) and op['kind']=='pet_heal' and op['status']=='confirmed' and op['target']==target and op.get('raw_result')==1 and all(op[k] for k in ('hp_observed','mp_observed','success_observed')),'Three authoritative proofs required')
    require(protected_assets(s['world'])==reference,'Full-HP cast changed protected assets');extra_state(initial,s,mp-70)
    expected_counts=counts|{'zone:send:152':counts.get('zone:send:152',0)+1}
    require(writes(s)==expected_counts,'Unexpected business write')
    with raw.open('rb') as f:f.seek(offset);rows=[json.loads(line) for line in f if line.strip()]
    x.report['raw_proofs']=actual_proofs(rows,entry,pet['slot'],s['world']['player']['entity_id'],mp,pet['hp'])
    x.report['cast_receipt']=deepcopy(op);x.save()
    p.wait_for_function('petHealUI.operation?.status==="confirmed" && !petHealUI.busy');x.shot('target-confirmed')
    n=len(x.report['requests'])
    x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s=x.wait(lambda s:complete(s) and s['epoch']>entry,timeout=60);x.snapshot('recovered',s)
    require(protected_assets(s['world'])==reference and writes(s)=={'zone:send:100':1,'zone:send:105':1},'Recovered assets changed or operation replayed')
    extra_state(initial,s,mp-70)
    x.report['mp_observation']=dict(before=mp,actual_consumed=mp-70,recovered=s['world']['player']['stats'][11],maximum=s['world']['player']['stats'][13],natural_regeneration_allowed=True)
    x.report['pet_vitals_observation']={k:dict(before=p['stats'][10:14],recovered=s['world']['pets'][k]['stats'][10:14]) for k,p in initial['world']['pets'].items() if p['storage']==0}
    require(len(x.report['requests'])==n+1,'Browser replayed operation')
    p.wait_for_function('worldPreview.live.ready && !petHealUI.busy');x.shot('recovered-pets')
    x.report.update(protected_assets_verified=True,recovery_verified=True)
    x.close();require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser errors or source drift')
    x.report.update(status='passed',source_hashes_stable=True);x.save()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--output');p.add_argument('--gateway-pid',type=int);a=p.parse_args()
    require(a.execute and a.output and a.gateway_pid and a.gateway_pid>0,'Explicit root-owned execution required')
    out=(ROOT/a.output).resolve();require(out.parent==ROOT/'var' and out.name.startswith('t716-pet-heal-actual'),'Dedicated fresh var output required');out.mkdir(exist_ok=False)
    report=dict(status='running',actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,ended_offline=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),limits=['One full-HP target only; no damaged-pet amount, rejection, unresolved cut, SQL save or Windows visual claim.'])
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);report['browser']=browser.version
        x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1050}),out,report,extra_sources=EXTRA)
        try:run(x,raw)
        except Exception as e:
            report.update(status='failed',failure={'type':type(e).__name__,'message':str(e)[:200] if type(e) is AssertionError else ''})
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as e:report['cleanup_error']=type(e).__name__
            if raw.exists():
                with raw.open('rb') as f:f.seek(offset);data=f.read()
                (out/'packets.ndjson').write_bytes(data);report['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save();browser.close()
    print(json.dumps({k:report.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False))
    return 0 if report['status']=='passed' else 1
if __name__=='__main__':raise SystemExit(main())
