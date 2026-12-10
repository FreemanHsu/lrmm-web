"""Root-only finite natural death/one ordinary C0/normal entry and recovery.
Uses the existing owned browser transport and normal bounded walking. No GM,
DB writes, purchases, pickup, skill casts, duplicate revival or hidden packet send.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import subprocess
from live_owned_session import ROOT, ORIGIN, OwnedSession, require, source_hashes
from test_fireball_live import walk
from test_pet_heal_live import complete

EXTRA=(__file__,'tests/browser/test_fireball_live.py','tests/browser/test_pet_heal_live.py',
       'tests/unit/test_hero_revival_live_driver.py','docs/research/t761-hero-death-revival.md')


def protected(world):
    """Separate death's HP/MP, position and experience from fixed owned assets."""
    p=world['player']
    fields=('name','type','level','gold','free_points','color','appearance','nickname')
    pets={k:{f:deepcopy(row[f]) for f in ('storage','slot','resource','name','level','sex','variant',
          'record91','experience','base_experience','next_experience','synergy','equipment_slots',
          'equipment_items','equipment_durations','stats')} for k,row in world['pets'].items()}
    return dict(player={k:p[k] for k in fields},stats=[v for i,v in enumerate(p['stats']) if i not in (10,11)],
                inventory=deepcopy(world['inventory']),pets=pets,skills=sorted(deepcopy(world['skills']),key=lambda x:x['skill']),
                skill_points=world['skill_points'],quests=deepcopy(world['quests']),
                techniques=deepcopy(world['synthesis_techniques']),section44=deepcopy(world['initial_sections']['0x44']))


def dead(s):
    w=s.get('world') or {}
    return bool(complete(s) and w.get('player',{}).get('status')==1 and s.get('hero_revival',{}).get('eligible') is True)


def walk_or_observed_death(x,goal,**options):
    try:return walk(x,goal,**options)
    except AssertionError as error:
        # Only these local navigation outcomes can mean an observed death
        # interrupted movement. Never swallow ambiguous HTTP/guard failures.
        if str(error) not in ('Movement session unavailable','Party stopped short or movement context changed; no automatic continuation'):
            raise
        s=x.state()
        if not dead(s) or x.report['errors'] or any(r.get('http_status')!=200 for r in x.report['requests']):raise
        return s


def run(x,raw):
    p=x.page;p.goto(ORIGIN+'/',wait_until='domcontentloaded')
    p.wait_for_function('!!window.worldPreview?.live && !!window.heroRevivalUI')
    x.select_owned_character(2,'1707120702');s=x.wait(complete);reference=deepcopy(s);x.snapshot('fresh_entry',s)
    w=s['world'];require(w['map'] in ('057','003','017') and w['player']['level']==15 and not w['inventory']['equipment']
                         and len(w['pets'])==6 and all(r['storage']==1 for r in w['pets'].values()),'Finite dedicated Lv15 empty-equipment/pocket-pet starting state required')
    fixed=protected(w);exp=w['player']['experience'];require(raw.exists(),'Non-authentication capture required')
    # Existing 057 east exit to003; no destination packet/teleport fabrication.
    if w['map']=='057':s=walk_or_observed_death(x,[180,84],transition='003',limit=32,allow_collision_replan=True,collision_replan_limit=16)
    if s['world']['map']=='003':s=walk_or_observed_death(x,[233,32],transition='017',limit=48,allow_collision_replan=True,collision_replan_limit=24)
    require(protected(s['world'])==fixed,'Assets changed before encounter')
    for goal in ([45,175],[65,150]):
        if dead(s):break
        enemies=[e for e in s['world']['entities'].values() if e['kind']==4 and e.get('status')!=1 and e.get('hp',0)>0 and e.get('level',0)>=5]
        if enemies:break
        s=walk_or_observed_death(x,goal,limit=12,allow_collision_replan=True,collision_replan_limit=16)
    if not dead(s):
        enemies=[e for e in s['world']['entities'].values() if e['kind']==4 and e.get('status')!=1 and e.get('hp',0)>0 and e.get('level',0)>=5]
        require(bool(enemies),'No suitable natural encounter in bounded survey; no invented death')
        e=max(enemies,key=lambda e:(e.get('level',0),e.get('hp',0)));x.report['selected_monster']=deepcopy(e);x.save()
        s=walk_or_observed_death(x,e['cell'],limit=12,allow_collision_replan=True,collision_replan_limit=16)
        if not dead(s):
            before=e;e=s['world']['entities'].get(e['key']);require(e and e.get('hp',0)>0 and e.get('status')!=1 and e['resource']==before['resource'] and e.get('entry_generation')==before.get('entry_generation'),'Encounter changed')
            p.locator('#pets-attack').uncheck();p.locator('#owner-attack').check();p.locator('#monster-list').select_option(e['key'])
            attack_start=s['bridge_ms'];actor_key='3:'+str(s['world']['player']['entity_id']);target_key=e['key']
            x.click('#battle-attack','/api/attack',dict(epoch=s['epoch'],target=target_key,expected_target=dict(resource=e['resource'],entry_generation=e['entry_generation']),actor=3))
            s=x.wait(lambda s:dead(s) or complete(s) and any(v['source']==actor_key and v['target']==target_key and v['received_ms']>=attack_start for v in s['world']['combat']['events']),timeout=45)
            if not dead(s):x.click('#battle-stop','/api/stop',dict(epoch=s['epoch']))
            s=x.wait(dead,timeout=150)
    require(dead(s) and not x.report['errors'],'No authoritative own death or browser failure')
    x.snapshot('actual_death',s);x.shot('actual-death');require(protected(s['world'])==fixed and s['world']['player']['experience']==exp,'Lv15 death changed protected assets or experience')
    epoch=s['epoch'];revision=s['hero_revival']['death_revision'];before=len(x.report['requests']);count=s['packet_counts'].get('zone:send:192',0)
    p.wait_for_function('!document.getElementById("hero-revival-select").disabled')
    p.locator('#hero-revival-select').click();p.locator('#hero-revival-cancel').click();require(len(x.report['requests'])==before,'Cancel submitted request')
    p.locator('#hero-revival-select').click();x.click('#hero-revival-confirm','/api/player/revive',dict(epoch=epoch,death_revision=revision),fresh=True)
    rid=x.report['requests'][-1]['body']['request_id']
    s=x.wait(lambda s:complete(s) and s['epoch']>epoch,timeout=50);x.snapshot('revived',s)
    op=s['hero_revival']['operation'];require(op and op['request_id']==rid and op['status']=='confirmed' and not op.get('prior_session') and op['to']['epoch']==s['epoch'],'Return was not confirmed by original connection entry')
    require(s['packet_counts'].get('zone:send:192',0)==count+1,'Expected exactly oneC0')
    require(protected(s['world'])==fixed and s['world']['player']['experience']==exp,'Revival changed protected assets/experience')
    require(s['world']['player']['hp']==s['world']['player']['stats'][12] and s['world']['player']['stats'][11]==s['world']['player']['stats'][13],'Entry not fully revived')
    x.shot('revived');x.report['revival_receipt']=deepcopy(op);x.save()
    require(s['world']['map']=='057','Actual return map not supported for bounded follow-up walk')
    c=next(r['cell'] for r in s['latest'] if r['slot']==0)
    s=walk(x,[c[0]+2,c[1]],limit=3,allow_collision_replan=True,collision_replan_limit=16);x.snapshot('post_revival_move',s)
    require(protected(s['world'])==fixed,'Post-revival movement changed assets')
    saved_map=s['world']['map'];saved_cell=deepcopy(next(row['target'] for row in s['latest'] if row['slot']==0))
    x.report['expected_saved_location']=dict(map=saved_map,cell=saved_cell);x.save()
    x.close();x.select_owned_character(2,'1707120702',label='relogin');s=x.wait(complete);x.snapshot('relogin_entry',s)
    require(protected(s['world'])==fixed and s['world']['player']['experience']==exp and s['world']['map']==saved_map and s['world']['player']['cell']==saved_cell
            and s['world']['player']['hp']==s['world']['player']['stats'][10]==s['world']['player']['stats'][12]>0
            and s['world']['player']['stats'][11]==s['world']['player']['stats'][13],'Relogin results differ')
    require(s['packet_counts'].get('zone:send:192',0)==0,'Relogin replayedC0')
    x.close();require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser/source integrity failure')
    x.report.update(status='passed',source_hashes_stable=True,protected_assets_verified=True,cancel_zero_POST=True,relogin_verified=True);x.save()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--output');p.add_argument('--gateway-pid',type=int);a=p.parse_args()
    require(a.execute and a.output and a.gateway_pid and a.gateway_pid>0,'Explicit root-owned execution required')
    out=(ROOT/a.output).resolve();require(out.parent==ROOT/'var' and out.name.startswith('t764-revival-actual'),'Fresh dedicated var output required');out.mkdir(exist_ok=False)
    r=dict(status='running',actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,
           source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),ended_offline=False,
           limits=['One ordinary Lv15 death/return only; no high-level penalty or special revival modes','Completed action relogin; no injected pending cut or SQL save in this driver'])
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);r['browser']=browser.version
        x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1050}),out,r,extra_sources=EXTRA)
        try:run(x,raw)
        except Exception as e:
            r.update(status='failed',failure={'type':type(e).__name__,'message':str(e)[:220] if type(e)is AssertionError else ''})
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as e:r['cleanup_error']=type(e).__name__
            if raw.exists():
                with raw.open('rb') as f:f.seek(offset);data=f.read()
                (out/'packets.ndjson').write_bytes(data);r['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save();browser.close()
    print(json.dumps({k:r.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False));return 0 if r['status']=='passed' else 1

if __name__=='__main__':raise SystemExit(main())
