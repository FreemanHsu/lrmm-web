"""Root opt-in: one ordinary3704 to a current injured own active pet.

Normal UI preview/cancel/confirm, actual85+BD, completed recovery, normal logout
and fresh roster login. No movement, attacks, purchases or ambiguous-use retry.
"""
import argparse,hashlib,json,subprocess,sys
from copy import deepcopy
from live_owned_session import ROOT,ORIGIN,OwnedSession,require,stable_assets,source_hashes
from test_pet_heal_live import complete,writes
from test_fireball_live import differences
EXTRA=(__file__,'tests/browser/test_pet_heal_live.py','tests/browser/test_fireball_live.py')

def choose(s):
    require(complete(s),'Complete current world required')
    w=s['world'];profiles=w.get('pet_consumable_capabilities',{}).get('profiles',[])
    p=[p for p in profiles if p.get('item')==3704 and p.get('target')=='own_active_pet']
    require(len(p)==1 and p[0]['amount']==65535 and p[0]['stat_index']==10,'Current ordinary pet-HP capability required')
    items=[r for r in w['inventory']['pocket'].values() if r['item']==3704 and r['count']>0
           and all(r[k]==0 for k in ('option','option_level','duration','synergy','synergy_level'))]
    require(items,'No ordinary current3704; no purchase or substitute')
    pets=[r for r in w['pets'].values() if r['storage']==0 and r['variant']==0 and r.get('status',0)==0
          and r['stats_current'] and 0<r['hp']<r['max_hp'] and r['hp']==r['stats'][10] and r['max_hp']==r['stats'][12]]
    require(pets,'No current injured status0 own active pet; no consumption')
    item=min(items,key=lambda r:r['slot']);pet=min(pets,key=lambda r:r['slot'])
    return deepcopy(item),{k:pet[k] for k in ('slot','generation','resource')},dict(status=0,hp=pet['stats'][10],mp=pet['stats'][11],max_hp=pet['stats'][12],max_mp=pet['stats'][13])

def proofs(rows,epoch,item,target,maximum):
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from gameplay import inventory_delta
        consumed=[];restored=[];expected=dict(item,count=item['count']-1) if item['count']>1 else None
        for row in rows:
            if row['epoch']!=epoch:continue
            b=bytes.fromhex(row['data'])
            if b[0]==0x85:
                slot,value=inventory_delta(b)
                if slot==item['slot'] and value==expected:consumed.append(row)
            if b==bytes([0xbd,target['slot'],10])+maximum.to_bytes(2,'little'):restored.append(row)
        return dict(source85=consumed,pet_hp_BD=restored)
    finally:sys.path.pop(0)

def run(x,raw,*,normal_logout_first=False):
    p=x.page;p.goto(ORIGIN+'/',wait_until='domcontentloaded');p.wait_for_function('!!window.petStatItemUI')
    x.select_owned_character(0,'arlen1707');s=x.wait(complete);x.snapshot('fresh_entry',s)
    item,target,pet=choose(s);x.panel('bag')
    def preview(item,target):
        p.locator('#pet-stat-item-source').select_option(str(item['slot']))
        p.locator('#pet-stat-item-target').select_option(str(target['slot']))
        p.locator('#pet-stat-item-select').click()
    before_requests=len(x.report['requests']);preview(item,target);x.shot('preview');p.locator('#pet-stat-item-cancel').click()
    require(len(x.report['requests'])==before_requests,'Cancel sent a request');x.report['cancel_zero_POST']=True
    before=x.snapshot('before_use');entry=before['epoch'];item,target,pet=choose(before);preview(item,target)
    offset=raw.stat().st_size;counts=writes(before)
    x.click('#pet-stat-item-confirm','/api/inventory/use-pet-stat',dict(epoch=entry,source_slot=item['slot'],expected=item,target=target,expected_pet=pet),fresh=True)
    rid=x.report['requests'][-1]['body']['request_id']
    s=x.wait(lambda s:((s.get('world')or{}).get('inventory_operation')or{}).get('request_id')==rid and (s.get('world')or{})['inventory_operation']['status']!='pending')
    x.snapshot('use_result',s);op=deepcopy(s['world']['inventory_operation']);x.report['use_receipt']=op;x.shot('server-result')
    with raw.open('rb')as f:f.seek(offset);rows=[json.loads(line)for line in f if line.strip()]
    x.report['raw_proofs']=proofs(rows,entry,item,target,pet['max_hp'])
    require(op['kind']=='use_pet_stat' and op['target']==target and op['item']==item,'Unrelated receipt')
    if op['status']=='confirmed':
        require(op['observed']['source'] and op['observed']['stat'] and op['observed']['value']==pet['max_hp'],'Dual proof absent')
        require(all(x.report['raw_proofs'].values()),'Actual85/BD missing')
        require(writes(s)==(counts|{'zone:send:132':counts.get('zone:send:132',0)+1}),'Unexpected game command')
    x.save()
    if not normal_logout_first:
        if s['epoch']==entry and s['ready']:x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',entry))
        s=x.wait(lambda s:complete(s) and s['epoch']>entry,timeout=60);x.snapshot('recovered',s)
        require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Recovery replayed a command')
        x.report['recovery_differences']=differences(stable_assets(before['world']),stable_assets(s['world']))
        x.shot('recovered')
    else:
        require(s['epoch']==entry and s['ready'] and op['status']=='confirmed','Direct normal exit needs current confirmed result; no uncertain retry')
        require(not any(q['path']=='/api/resync' for q in x.report['requests']),'Unexpected recovery before normal exit')
    x.snapshot('pre_logout');x.close()
    x.report['completed_logouts']=[deepcopy(x.report['terminal_state'])];x.save()
    x.select_owned_character(0,'arlen1707',label='relogin');s=x.wait(complete);x.snapshot('relogged',s)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Relog replayed a command')
    if op['status']=='confirmed':
        expected=dict(item,count=item['count']-1) if item['count']>1 else None
        require(s['world']['inventory']['pocket'].get(str(item['slot']))==expected,'Persisted source consumption differs')
    x.report['relogged_pet_observation']=deepcopy(s['world']['pets'].get('0:'+str(target['slot'])))
    x.report['relogin_differences']=differences(stable_assets(before['world']),stable_assets(s['world']));x.shot('relogged');x.snapshot('final_assets');x.close()
    require(len([q for q in x.report['requests']if q['path']=='/api/inventory/use-pet-stat'])==1,'More than one use')
    require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser error or source drift')
    x.report.update(status='observed_'+op['status']+'_requires_asset_review',source_hashes_stable=True);x.save()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--normal-logout-first',action='store_true');p.add_argument('--output',required=True);p.add_argument('--gateway-pid',required=True,type=int);a=p.parse_args()
    require(a.execute and a.gateway_pid>0,'Explicit root-owned execution required');out=(ROOT/a.output).resolve();require(out.parent==ROOT/'var' and out.name.startswith('t747-pet-item-actual'),'Fresh output required');out.mkdir(exist_ok=False)
    r=dict(status='running',normal_logout_first=a.normal_logout_first,actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),limits=['One3704/one current injured own active pet; no ambiguous retry.','All asset differences retained for review; no SQL or MP item sample.'])
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size if raw.exists()else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright()as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);r['browser']=browser.version;x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1100}),out,r,extra_sources=EXTRA)
        try:run(x,raw,normal_logout_first=a.normal_logout_first)
        except Exception as e:
            r.update(status='failed',failure={'type':type(e).__name__,'message':str(e)[:200]if type(e)is AssertionError else ''})
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as e:r['cleanup_error']=type(e).__name__
            if raw.exists():
                with raw.open('rb')as f:f.seek(offset);data=f.read()
                (out/'packets.ndjson').write_bytes(data);r['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save();browser.close()
    print(json.dumps({k:r.get(k)for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False));return 0 if r['status'].startswith('observed_')else 1
if __name__=='__main__':raise SystemExit(main())
