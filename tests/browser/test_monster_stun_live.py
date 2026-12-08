"""Root opt-in: one normal fixed4lv6 cast, real end observation, recovery/logout.

Uses the shared owned session and normal monster approach. Never retries a
random/rejected/uncertain cast, changes database rules, or synthesizes effects.
"""
import argparse
from copy import deepcopy
import hashlib,json,subprocess,sys
from live_owned_session import ROOT,ORIGIN,OwnedSession,require,stable_assets,source_hashes
from test_pet_heal_live import complete,writes
from test_fireball_live import prepare_monster_target,choose,differences
EXTRA=(__file__,'tests/browser/test_fireball_live.py','tests/browser/test_pet_heal_live.py')

def select(s):return choose(s,stun=True)

def proofs(rows,entry,target,before_mp):
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from skill_cast import skill_alarm
        from skill_effects import skill_effects
        alarms=[];debits=[];ends=[];last=before_mp
        for i,row in enumerate(rows):
            if row['epoch']!=entry:continue
            b=bytes.fromhex(row['data'])
            if b[0]==0x99:
                a=skill_alarm(b)
                if (a['caster_kind'],a['target_kind'],a['target_id'],a['skill'])==(3,4,int(target['key'][2:]),4):alarms.append(a)
            value=None
            if len(b)==5 and b[:3]==b'\xbd\x03\x0b':value=int.from_bytes(b[3:5],'little')
            elif len(b)==31 and b[:2]==b'\xbc\x03':value=int.from_bytes(b[24:26],'little')
            if value is not None:
                if last-value==90:debits.append(dict(before=last,after=value,packet=b.hex()))
                last=value
            if b[0]==0x45:
                a=skill_effects(b)
                if a['kind']==4 and a['entity']==int(target['key'][2:]) and a['action']==1 and any(e['skill']==4 for e in a['effects']):ends.append(dict(packet=b.hex(),parsed=a))
        return dict(alarms=alarms,adjacent_mp_debits=debits,server_ends=ends)
    finally:sys.path.pop(0)

def run(x,raw):
    p=x.page;s=prepare_monster_target(x,select);require(p.evaluate('!!window.monsterStunUI'),'Normal stun UI missing')
    target=select(s);p.locator('#monster-list').select_option(target['key']);x.panel('skills')
    count=len(x.report['requests']);p.locator('#monster-stun-select').click();x.shot('preview');p.locator('#monster-stun-cancel').click()
    require(len(x.report['requests'])==count,'Cancel sent a request');x.report['cancel_zero_POST']=True
    s=x.snapshot('before_cast');before=deepcopy(s);entry=s['epoch'];target=select(s);identity={k:target[k] for k in ('key','resource','entry_generation')};mp=s['world']['player']['stats'][11];counts=writes(s)
    p.locator('#monster-list').select_option(target['key']);p.locator('#monster-stun-select').click()
    require(p.evaluate('monsterStunUI.preview?.mp')==mp,'Preview changed; no retry');offset=raw.stat().st_size
    x.click('#monster-stun-confirm','/api/skill/monster-stun',dict(epoch=entry,expected=dict(skill=4,level=6,mp=mp),target=identity),fresh=True)
    request=x.report['requests'][-1]['body']['request_id']
    s=x.wait(lambda s:((s.get('world')or{}).get('skill_operation')or{}).get('request_id')==request and (s.get('world')or{})['skill_operation']['status']!='pending');x.snapshot('cast_result',s)
    op=deepcopy(s['world']['skill_operation']);x.report['cast_receipt']=op
    require(op['kind']=='monster_stun' and op['epoch']==entry and op['target']==identity and 'damage' not in op and 'value' not in op,'Mismatched stun receipt')
    x.shot('server-result')
    if op['status']=='confirmed':
        require(op['raw_result']==1 and op['mp_observed'] and op['success_observed'],'Dual proof absent')
        require(writes(s)==(counts|{'zone:send:152':counts.get('zone:send:152',0)+1}),'Unexpected game command')
        def ended(s):
            e=(s.get('world')or{}).get('entities',{}).get(identity['key'],{});o=e.get('skill_observations')or{}
            return s['epoch']==entry and e.get('entry_generation')==identity['entry_generation'] and o.get('target')==identity and o.get('complete') is False and 4 in o.get('ended_skills',[]) and 4 not in o.get('active_skills',[])
        s=x.wait(ended,timeout=12);x.snapshot('server_effect_ended',s);x.shot('server-ended')
    with raw.open('rb') as f:f.seek(offset);rows=[json.loads(line) for line in f if line.strip()]
    evidence=proofs(rows,entry,identity,mp);x.report['raw_proofs']=evidence
    if op['status']=='confirmed':require(evidence['adjacent_mp_debits'] and evidence['server_ends'] and any(a['raw_result']==1 for a in evidence['alarms']),'Actual MP/99/45 proof absent')
    x.save()
    if s['epoch']==entry and s['ready']:x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s=x.wait(lambda s:complete(s) and s['epoch']>entry,timeout=60);x.snapshot('recovered',s)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Recovery replayed a command')
    require(len([q for q in x.report['requests'] if q['path']=='/api/skill/monster-stun'])==1,'More than one cast')
    require(all(not e.get('skill_observations') or e['skill_observations'].get('complete') is False and not e['skill_observations'].get('active_skills') and not e['skill_observations'].get('ended_skills') for e in s['world']['entities'].values()),'New entry inherited old monster observations')
    x.report['recovery_no_replay']=True;x.shot('recovered');final=x.snapshot('pre_logout');require(complete(final) and final['epoch']==s['epoch'],'Entry changed')
    x.report['asset_differences']=differences(stable_assets(before['world']),stable_assets(final['world']));x.close()
    require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser error or source drift')
    x.report.update(status='observed_'+op['status']+'_requires_asset_review',source_hashes_stable=True);x.save()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--output',required=True);p.add_argument('--gateway-pid',type=int,required=True);a=p.parse_args()
    require(a.execute and a.gateway_pid>0,'Explicit root-owned execution required');out=(ROOT/a.output).resolve();require(out.parent==ROOT/'var' and out.name.startswith('t742-stun-actual'),'Fresh dedicated output');out.mkdir(exist_ok=False)
    r=dict(status='running',actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,ended_offline=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),limits=['Exactly one cast; no random-outcome retry.','Server 45 end required for confirmed path; no timer-generated end.','Asset differences retained for root review; no SQL/Windows/remote-player proof.'])
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size if raw.exists() else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);r['browser']=browser.version;x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1050}),out,r,extra_sources=EXTRA)
        try:run(x,raw)
        except Exception as e:
            r.update(status='failed',failure={'type':type(e).__name__,'message':str(e)[:200] if type(e) is AssertionError else ''})
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as e:r['cleanup_error']=type(e).__name__
            if raw.exists():
                with raw.open('rb') as f:f.seek(offset);data=f.read()
                (out/'packets.ndjson').write_bytes(data);r['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save();browser.close()
    print(json.dumps({k:r.get(k) for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False));return 0 if r['status'].startswith('observed_') else 1
if __name__=='__main__':raise SystemExit(main())
